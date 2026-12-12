"""Sequential, guarded execution of approved Experiment 3 MLX-LM LoRA runs."""
from __future__ import annotations
import argparse,hashlib,json,os,re,subprocess,sys,time
from datetime import datetime,timezone
from pathlib import Path
from typing import Any
import yaml

ROOT=Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0,str(ROOT))

from training.prepare_experiment3 import CATEGORIES, read_jsonl, sha256, DatasetError, validate_approval_json, validate_batch_approvals, validate_review_tracker, validate

SEEDS=(42,43,44)
APPROVED_CONFIG_SHA256="26650702fabb8b6f6525381bbe2bb1cf0c385d0f21423582ace0e3f6b8f2e5e7"
APPROVED_CONFIG={
    "model":"models/Qwen2.5-0.5B",
    "data":"data/experiment3/split/mlx",
    "train":True,
    "fine_tune_type":"lora",
    "optimizer":"adam",
    "optimizer_config":{"adam":{}},
    "mask_prompt":True,
    "num_layers":16,
    "batch_size":1,
    "iters":300,
    "learning_rate":1.0e-5,
    "val_batches":-1,
    "steps_per_report":10,
    "steps_per_eval":50,
    "save_every":100,
    "lora_parameters":{"rank":8,"scale":20.0,"dropout":0.0},
    "max_seq_length":2048,
    "trust_remote_code":False,
}
CHECKPOINT_STEPS=(100,200,300)
VAL_RE=re.compile(r"^\s*(\d{1,4})\s+val\s+([0-9]+(?:\.[0-9]+)?)\b",re.M)
ANSI_RE=re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")

class RunError(RuntimeError):pass

def file_sha(path:Path)->str:return sha256(path)

def model_hashes(model_dir:Path)->dict[str,str]:
    return {str(p.relative_to(ROOT)):file_sha(p) for p in sorted(model_dir.rglob('*')) if p.is_file()}

def validate_config_values(actual:Any,expected:Any,path:str="config")->None:
    if isinstance(expected,dict):
        if not isinstance(actual,dict):
            raise RunError(f"Approved config type mismatch at {path}: expected mapping, found {type(actual).__name__}")
        missing=sorted(set(expected)-set(actual))
        unexpected=sorted(set(actual)-set(expected))
        if missing:raise RunError(f"Approved config missing value(s) at {path}: {', '.join(missing)}")
        if unexpected:raise RunError(f"Unexpected config value(s) at {path}: {', '.join(unexpected)}")
        for key,value in expected.items():validate_config_values(actual[key],value,f"{path}.{key}")
        return
    if type(actual) is not type(expected) or actual!=expected:
        raise RunError(f"Approved config mismatch at {path}: expected {expected!r}, found {actual!r}")

def load_config(path:Path)->dict[str,Any]:
    try: cfg=yaml.safe_load(path.read_text(encoding='utf-8'))
    except Exception as exc: raise RunError(f"Could not parse training config: {exc}") from exc
    validate_config_values(cfg,APPROVED_CONFIG)
    digest=file_sha(path)
    if digest!=APPROVED_CONFIG_SHA256:
        raise RunError(f"Training config SHA-256 differs from approved value: expected {APPROVED_CONFIG_SHA256}, found {digest}")
    return cfg

def verify_recorded_config_hash(config_path:Path,environment_manifest_path:Path)->tuple[str,dict[str,Any]]:
    digest=file_sha(config_path)
    try: environment=json.loads(environment_manifest_path.read_text(encoding='utf-8'))
    except Exception as exc: raise RunError(f"Could not read environment manifest: {exc}") from exc
    recorded=environment.get('sha256',{}).get('training/experiment3_config.yaml')
    if recorded!=APPROVED_CONFIG_SHA256:
        raise RunError(f"Environment manifest approved config SHA-256 mismatch: expected {APPROVED_CONFIG_SHA256}, found {recorded!r}")
    if digest!=recorded:
        raise RunError(f"Active training config does not match its recorded SHA-256: {digest} != {recorded}")
    return digest,environment

def verify_split(dataset_path:Path,ledger_path:Path,tracker_path:Path,batch_path:Path,freeze_path:Path,auth_path:Path,split_dir:Path)->dict[str,Any]:
    if not dataset_path.is_file():raise RunError(f"Frozen dataset is missing: {dataset_path}")
    dataset=read_jsonl(dataset_path);ledger=read_jsonl(ledger_path)
    validate(dataset,ledger)
    digest=file_sha(dataset_path)
    validate_review_tracker(tracker_path,{x['blueprint_id'] for x in ledger})
    validate_batch_approvals(batch_path)
    validate_approval_json(freeze_path,kind='dataset-freeze',dataset_digest=digest)
    validate_approval_json(auth_path,kind='split-authorization',dataset_digest=digest)
    manifest_path=split_dir/'split_manifest.json'
    if not manifest_path.is_file():raise RunError(f"Approved split manifest is missing: {manifest_path}")
    manifest=json.loads(manifest_path.read_text(encoding='utf-8'))
    if manifest.get('source_dataset_sha256')!=digest or manifest.get('review_ledger_sha256')!=file_sha(ledger_path):raise RunError('Split manifest does not match frozen dataset/ledger checksums')
    if manifest.get('partition_seed')!=42 or manifest.get('train_count')!=108 or manifest.get('validation_count')!=12:raise RunError('Split manifest does not match approved 108/12 partition seed 42')
    expected_alloc={c:{'validation':1 if c in {CATEGORIES[0],CATEGORIES[1],CATEGORIES[2],CATEGORIES[6]} else 2,'training':14 if c in {CATEGORIES[0],CATEGORIES[1],CATEGORIES[2],CATEGORIES[6]} else 13} for c in CATEGORIES}
    if manifest.get('allocation')!=expected_alloc:raise RunError('Split category allocation mismatch')
    train_path=split_dir/'mlx'/'train.jsonl';valid_path=split_dir/'mlx'/'valid.jsonl'
    if not train_path.is_file() or not valid_path.is_file():raise RunError('Split train/valid JSONL is missing')
    if file_sha(train_path)!=manifest.get('train_sha256') or file_sha(valid_path)!=manifest.get('validation_sha256'):raise RunError('Split JSONL checksum mismatch')
    train=read_jsonl(train_path);valid=read_jsonl(valid_path)
    if len(train)!=108 or len(valid)!=12:raise RunError('Split row count mismatch')
    ids_train=set(manifest.get('train_ids',[]));ids_valid=set(manifest.get('validation_ids',[]))
    if len(ids_train)!=108 or len(ids_valid)!=12 or ids_train&ids_valid or ids_train|ids_valid!={x['blueprint_id'] for x in ledger}:raise RunError('Split ID coverage/disjointness mismatch')
    return {'dataset_sha256':digest,'ledger_sha256':file_sha(ledger_path),'train_sha256':file_sha(train_path),'validation_sha256':file_sha(valid_path),'split_manifest_sha256':file_sha(manifest_path),'split_manifest':manifest}

def metal_check()->dict[str,Any]:
    try:
        import mlx.core as mx
    except Exception as exc:
        raise RunError(f"MLX/Metal unavailable in this process: {exc}. Run from the user's actual Mac Terminal with the existing .venv; do not install or switch frameworks.") from exc
    if not mx.metal.is_available():raise RunError('MLX imported, but mx.metal.is_available() is False')
    device=mx.default_device()
    if device.type!=mx.DeviceType.gpu:raise RunError(f"Metal is available but default MLX device is not GPU: {device}")
    return {'metal_available':True,'default_device':str(device),'device_info':mx.device_info()}

def environment_versions()->dict[str,str|None]:
    import importlib.metadata as md
    result={}
    for name in ('mlx','mlx-lm','numpy','PyYAML','transformers','tokenizers','sentencepiece','safetensors','huggingface-hub'):
        try:result[name]=md.version(name)
        except md.PackageNotFoundError:result[name]=None
    return result

def parse_validation_history(log_path:Path)->list[dict[str,Any]]:
    text=ANSI_RE.sub('',log_path.read_text(encoding='utf-8',errors='replace'))
    found=[]
    for step,loss in VAL_RE.findall(text):
        item={'iteration':int(step),'validation_loss':float(loss)}
        if item not in found:found.append(item)
    return found

def update_manifest(path:Path,value:dict[str,Any])->None:
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def run_all(args)->list[dict[str,Any]]:
    config_path=args.config.resolve();dataset_path=args.dataset.resolve();ledger_path=args.ledger.resolve();split_dir=args.split_dir.resolve()
    cfg=load_config(config_path)
    config_digest,expected_env=verify_recorded_config_hash(config_path,args.environment_manifest.resolve())
    verify=verify_split(dataset_path,ledger_path,args.review_tracker.resolve(),args.batch_approvals.resolve(),args.freeze_approval.resolve(),args.split_authorization.resolve(),split_dir)
    model_dir=(ROOT/cfg['model']).resolve()
    if not model_dir.is_dir():raise RunError(f"Local model directory missing: {model_dir}; no model download will be attempted")
    for required in ('config.json','tokenizer.json','tokenizer_config.json','vocab.json','merges.txt','model.safetensors'):
        if not (model_dir/required).is_file():raise RunError(f"Required local model/tokenizer file missing: {required}")
    before=model_hashes(model_dir)
    expected_model={k:v for k,v in expected_env.get('sha256',{}).items() if k.startswith('models/Qwen2.5-0.5B/')}
    for path,digest in expected_model.items():
        if before.get(path)!=digest:raise RunError(f"Model/tokenizer checksum changed from recorded environment: {path}")
    current_versions=environment_versions()
    recorded=expected_env.get('versions',{})
    for package, expected_version in recorded.items():
        if current_versions.get(package)!=expected_version:raise RunError(f"{package} version differs from recorded environment: {current_versions.get(package)} != {expected_version}")
    metal=metal_check()
    adapter_root=args.adapter_root.resolve();log_dir=args.log_dir.resolve()
    paths=[]
    for seed in SEEDS:
        adapter=adapter_root/f'seed{seed}';log=log_dir/f'seed{seed}.log';manifest=log_dir/f'seed{seed}_manifest.json'
        if any(p.exists() for p in (adapter,log,manifest)):raise RunError(f"Refusing to overwrite existing run artifact for seed {seed}")
        paths.append((seed,adapter,log,manifest))
    adapter_root.mkdir(parents=True,exist_ok=True);log_dir.mkdir(parents=True,exist_ok=True)
    run_summaries=[]
    for seed,adapter,log,manifest_path in paths:
        if model_hashes(model_dir)!=before:raise RunError(f"Model/tokenizer checksum changed before seed {seed}; no new run started")
        if file_sha(config_path)!=config_digest:raise RunError(f"Configuration checksum changed before seed {seed}")
        current_split=verify_split(dataset_path,ledger_path,args.review_tracker.resolve(),args.batch_approvals.resolve(),args.freeze_approval.resolve(),args.split_authorization.resolve(),split_dir)
        if any(current_split[key]!=verify[key] for key in ('dataset_sha256','ledger_sha256','train_sha256','validation_sha256','split_manifest_sha256')):
            raise RunError(f"Frozen dataset/split checksum changed before seed {seed}")
        if environment_versions()!=current_versions:raise RunError(f"Software environment changed before seed {seed}")
        start=datetime.now(timezone.utc);t0=time.monotonic()
        command=[sys.executable,'-m','mlx_lm','lora','--config',str(config_path),'--seed',str(seed),'--adapter-path',str(adapter)]
        record={'schema_version':1,'experiment':'Experiment 3','seed':seed,'status':'running','command':command,'config_path':str(config_path),'config_sha256':config_digest,'dataset_sha256':verify['dataset_sha256'],'ledger_sha256':verify['ledger_sha256'],'split_manifest_sha256':verify['split_manifest_sha256'],'train_sha256':verify['train_sha256'],'validation_sha256':verify['validation_sha256'],'model_identifier':str(model_dir),'model_sha256':before,'software_versions':current_versions,'metal':metal,'start_time_utc':start.isoformat(),'end_time_utc':None,'duration_seconds':None,'interrupted':False,'failure':None,'validation_loss_history':[],'checkpoint_selection':None,'checkpoints':{},'log_path':str(log),'log_sha256':None}
        with manifest_path.open('x',encoding='utf-8') as mf:json.dump(record,mf,indent=2);mf.write('\n')
        try:
            with log.open('x',encoding='utf-8') as stream:
                proc=subprocess.Popen(command,cwd=ROOT,stdout=stream,stderr=subprocess.STDOUT,text=True,env={**os.environ,'TOKENIZERS_PARALLELISM':'true'})
                code=proc.wait()
            record['end_time_utc']=datetime.now(timezone.utc).isoformat();record['duration_seconds']=round(time.monotonic()-t0,3)
            record['validation_loss_history']=parse_validation_history(log)
            if code!=0:raise RunError(f"MLX-LM exited with status {code}; log preserved at {log}")
            required_steps={50,100,150,200,250,300}
            found={x['iteration'] for x in record['validation_loss_history']}
            missing=required_steps-found
            if missing:raise RunError(f"Validation history missing expected steps {sorted(missing)}; log preserved")
            for step in CHECKPOINT_STEPS:
                path=adapter/f'{step:07d}_adapters.safetensors'
                if not path.is_file() or path.stat().st_size==0:raise RunError(f"Missing or empty required checkpoint: {path}")
                record['checkpoints'][str(step)]={'path':str(path),'sha256':file_sha(path),'bytes':path.stat().st_size}
            final=adapter/'adapters.safetensors'
            if not final.is_file() or final.stat().st_size==0:raise RunError('Final adapter file missing or empty')
            record['final_adapter']={'path':str(final),'sha256':file_sha(final),'bytes':final.stat().st_size}
            after=model_hashes(model_dir)
            if after!=before:raise RunError('Model/tokenizer files changed during training; preserve run and investigate')
            record['status']='completed_and_verified'
            record['log_sha256']=file_sha(log)
            selected_step=min(CHECKPOINT_STEPS,key=lambda step:(next(x['validation_loss'] for x in record['validation_loss_history'] if x['iteration']==step),step))
            selected_loss=next(x['validation_loss'] for x in record['validation_loss_history'] if x['iteration']==selected_step)
            record['checkpoint_selection']={'rule':'lowest validation loss at 100/200/300; earlier step breaks ties','selected_step':selected_step,'selected_validation_loss':selected_loss,'selected_checkpoint_sha256':record['checkpoints'][str(selected_step)]['sha256']}
            update_manifest(manifest_path,record)
            run_summaries.append(record)
        except KeyboardInterrupt:
            record['status']='interrupted';record['interrupted']=True;record['end_time_utc']=datetime.now(timezone.utc).isoformat();record['duration_seconds']=round(time.monotonic()-t0,3);record['log_sha256']=file_sha(log) if log.exists() else None;update_manifest(manifest_path,record);raise
        except Exception as exc:
            record['status']='failed_or_verification_failed';record['failure']=str(exc);record['end_time_utc']=record['end_time_utc'] or datetime.now(timezone.utc).isoformat();record['duration_seconds']=record['duration_seconds'] or round(time.monotonic()-t0,3);record['log_sha256']=file_sha(log) if log.exists() else None;update_manifest(manifest_path,record)
            raise RunError(f"Seed {seed} failed/failed verification. Its artifacts and manifest were preserved; later seeds were not started: {exc}") from exc
    return run_summaries

def main()->int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',type=Path,default=Path('training/experiment3_config.yaml'))
    parser.add_argument('--dataset',type=Path,default=Path('data/experiment3/dataset_frozen.jsonl'))
    parser.add_argument('--ledger',type=Path,default=Path('data/experiment3/review_ledger.jsonl'))
    parser.add_argument('--review-tracker',type=Path,default=Path('evaluation/experiment3_review_progress.csv'))
    parser.add_argument('--batch-approvals',type=Path,default=Path('data/experiment3/batch_approval_log.csv'))
    parser.add_argument('--freeze-approval',type=Path,default=Path('data/experiment3/dataset_freeze_approval.json'))
    parser.add_argument('--split-authorization',type=Path,default=Path('data/experiment3/split_authorization.json'))
    parser.add_argument('--split-dir',type=Path,default=Path('data/experiment3/split'))
    parser.add_argument('--environment-manifest',type=Path,default=Path('data/experiment3/environment_manifest.json'))
    parser.add_argument('--adapter-root',type=Path,default=Path('adapters/experiment3'))
    parser.add_argument('--log-dir',type=Path,default=Path('logs/experiment3'))
    args=parser.parse_args()
    try:
        summaries=run_all(args)
    except (RunError,DatasetError,FileNotFoundError,ValueError) as exc:
        parser.exit(2,f"ERROR: {exc}\n")
    print(f"Completed and verified sequential runs: {', '.join(str(x['seed']) for x in summaries)}")
    return 0
if __name__=='__main__':raise SystemExit(main())

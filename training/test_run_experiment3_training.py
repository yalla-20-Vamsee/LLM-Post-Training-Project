"""Offline tests for E3 training orchestration; all trainer calls are mocked."""
from __future__ import annotations
import json,tempfile,types,unittest,subprocess,sys
from pathlib import Path
from unittest.mock import patch
import yaml
from training import run_experiment3_training as runner
from training.prepare_experiment3 import prepare
from training.test_prepare_experiment3 import fixture

class TrainingOrchestratorTests(unittest.TestCase):
    def args(self,root):
        base=fixture(root)
        split=root/'split';prepare(*base[:2],split,*base[2:])
        config=root/'config.yaml'
        cfg=dict(runner.APPROVED_CONFIG)
        config.write_text(yaml.safe_dump(cfg,sort_keys=False))
        env=root/'env.json';env.write_text(json.dumps({'sha256':{'models/Qwen2.5-0.5B/config.json':'fixture-hash','training/experiment3_config.yaml':runner.file_sha(config)},'versions':{'mlx':'fixture','mlx-lm':'fixture'}}))
        return types.SimpleNamespace(config=config,dataset=base[0],ledger=base[1],review_tracker=base[2],batch_approvals=base[3],freeze_approval=base[4],split_authorization=base[5],split_dir=split,environment_manifest=env,adapter_root=root/'adapters',log_dir=root/'logs')

    def test_direct_script_invocation_resolves_project_package_import(self):
        project_root=Path(runner.__file__).resolve().parent.parent
        result=subprocess.run([sys.executable,str(Path(runner.__file__).resolve()),'--help'],cwd=project_root,text=True,capture_output=True,timeout=15)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn('Sequential, guarded execution',result.stdout)

    def test_approved_configuration_and_recorded_hash_match(self):
        config=Path(runner.__file__).resolve().parent/'experiment3_config.yaml'
        env=json.loads((config.parent.parent/'data/experiment3/environment_manifest.json').read_text())
        self.assertEqual(runner.file_sha(config),runner.APPROVED_CONFIG_SHA256)
        self.assertEqual(env['sha256']['training/experiment3_config.yaml'],runner.APPROVED_CONFIG_SHA256)
        self.assertEqual(runner.load_config(config),runner.APPROVED_CONFIG)

    def test_config_rejects_changed_value(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'changed.yaml';cfg=dict(runner.APPROVED_CONFIG);cfg['learning_rate']=2e-5
            p.write_text(yaml.safe_dump(cfg,sort_keys=False))
            with self.assertRaisesRegex(runner.RunError,'learning_rate'):
                runner.load_config(p)

    def test_config_rejects_missing_value(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'missing.yaml';cfg=dict(runner.APPROVED_CONFIG);cfg.pop('max_seq_length')
            p.write_text(yaml.safe_dump(cfg,sort_keys=False))
            with self.assertRaisesRegex(runner.RunError,'missing.*max_seq_length'):
                runner.load_config(p)

    def test_config_rejects_unexpected_value(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'unexpected.yaml';cfg=dict(runner.APPROVED_CONFIG);cfg['accelerator']='cpu'
            p.write_text(yaml.safe_dump(cfg,sort_keys=False))
            with self.assertRaisesRegex(runner.RunError,'Unexpected.*accelerator'):
                runner.load_config(p)

    def test_config_rejects_byte_change_even_when_values_match(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'byte-change.yaml';p.write_text(Path(runner.__file__).resolve().parent.joinpath('experiment3_config.yaml').read_text()+'# harmless text change\n')
            with self.assertRaisesRegex(runner.RunError,'SHA-256 differs'):
                runner.load_config(p)

    def test_manifest_config_hash_mismatch_is_rejected_without_split_or_training(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);config=root/'experiment3_config.yaml';config.write_bytes((Path(runner.__file__).resolve().parent/'experiment3_config.yaml').read_bytes())
            env=root/'environment.json';env.write_text(json.dumps({'sha256':{'training/experiment3_config.yaml':'0'*64}}))
            with self.assertRaisesRegex(runner.RunError,'Environment manifest approved config SHA-256 mismatch'):
                runner.verify_recorded_config_hash(config,env)

    def test_validation_parser_handles_rich_ansi_and_steps(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'run.log';p.write_text('\x1b[36m  100 val 2.375 0.23s\x1b[0m\n  200 val 2.200 0.25s\n')
            self.assertEqual(runner.parse_validation_history(p),[{'iteration':100,'validation_loss':2.375},{'iteration':200,'validation_loss':2.2}])

    def test_sequential_runs_manifest_and_checkpoint_selection_with_fake_trainer(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);args=self.args(root);commands=[]
            def fake_popen(command,**kwargs):
                commands.append(command);stream=kwargs['stdout'];adapter=Path(command[command.index('--adapter-path')+1]);adapter.mkdir(parents=True)
                for step,loss in [(1,3.0),(50,2.8),(100,2.0),(150,1.9),(200,1.5),(250,1.8),(300,1.5)]:stream.write(f'  {step:4d} val {loss:.3f} 0.20s\n')
                for step in (100,200,300):(adapter/f'{step:07d}_adapters.safetensors').write_bytes(f'fake {step}'.encode())
                (adapter/'adapters.safetensors').write_bytes(b'fake final')
                return types.SimpleNamespace(wait=lambda:0)
            with patch.object(runner,'APPROVED_CONFIG_SHA256',runner.file_sha(args.config)),patch.object(runner,'verify_split',return_value={'dataset_sha256':'d','ledger_sha256':'l','split_manifest_sha256':'s','train_sha256':'t','validation_sha256':'v'}),patch.object(runner,'model_hashes',return_value={'models/Qwen2.5-0.5B/config.json':'fixture-hash'}),patch.object(runner,'environment_versions',return_value={'mlx':'fixture','mlx-lm':'fixture'}),patch.object(runner,'metal_check',return_value={'metal_available':True}),patch.object(runner.subprocess,'Popen',side_effect=fake_popen):
                summaries=runner.run_all(args)
            self.assertEqual([s['seed'] for s in summaries],[42,43,44])
            self.assertEqual([c[c.index('--seed')+1] for c in commands],['42','43','44'])
            self.assertEqual([s['checkpoint_selection']['selected_step'] for s in summaries],[200,200,200])
            self.assertTrue(all(s['status']=='completed_and_verified' for s in summaries))
            self.assertTrue(all((root/'logs'/f'seed{x}_manifest.json').exists() for x in (42,43,44)))

    def test_failed_seed_preserves_manifest_and_stops_sequence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);args=self.args(root);commands=[]
            def fail_first(command,**kwargs):
                commands.append(command);kwargs['stdout'].write('  50 val 2.4 0.1s\n');return types.SimpleNamespace(wait=lambda:7)
            with patch.object(runner,'APPROVED_CONFIG_SHA256',runner.file_sha(args.config)),patch.object(runner,'verify_split',return_value={'dataset_sha256':'d','ledger_sha256':'l','split_manifest_sha256':'s','train_sha256':'t','validation_sha256':'v'}),patch.object(runner,'model_hashes',return_value={'models/Qwen2.5-0.5B/config.json':'fixture-hash'}),patch.object(runner,'environment_versions',return_value={'mlx':'fixture','mlx-lm':'fixture'}),patch.object(runner,'metal_check',return_value={'metal_available':True}),patch.object(runner.subprocess,'Popen',side_effect=fail_first):
                with self.assertRaisesRegex(runner.RunError,'later seeds were not started'):
                    runner.run_all(args)
            self.assertEqual(len(commands),1)
            manifest=json.loads((root/'logs/seed42_manifest.json').read_text())
            self.assertEqual(manifest['status'],'failed_or_verification_failed')
            self.assertTrue((root/'logs/seed42.log').exists())
            self.assertFalse((root/'logs/seed43_manifest.json').exists())

if __name__=='__main__':unittest.main()

"""Read-only check of the active Python/MLX environment and local E3 base model."""
from __future__ import annotations
import hashlib,importlib.metadata as md,json,platform,sys
from pathlib import Path

MODEL=Path('models/Qwen2.5-0.5B')
FILES=('config.json','tokenizer.json','tokenizer_config.json','vocab.json','merges.txt','model.safetensors')
PACKAGES=('mlx','mlx-lm','numpy','PyYAML','transformers','tokenizers','sentencepiece','safetensors','huggingface-hub')
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
 return h.hexdigest()
def main():
 report={'python_executable':sys.executable,'python_version':sys.version,'architecture':platform.machine(),'platform':platform.platform(),'packages':{},'model_path':str(MODEL),'model_files':{},'metal_available':False,'default_device':None,'device_info':None,'error':None}
 for p in PACKAGES:
  try:report['packages'][p]=md.version(p)
  except md.PackageNotFoundError:report['packages'][p]=None
 errors=[]
 if not MODEL.is_dir():errors.append(f'Local base model missing: {MODEL}')
 else:
  for name in FILES:
   path=MODEL/name
   if not path.is_file():errors.append(f'Model/tokenizer file missing: {path}')
   else:report['model_files'][name]={'bytes':path.stat().st_size,'sha256':sha(path)}
 try:
  import mlx.core as mx
  report['metal_available']=bool(mx.metal.is_available())
  report['default_device']=str(mx.default_device())
  if report['metal_available']:
   try:report['device_info']=mx.device_info()
   except Exception as e:report['device_info_error']=str(e)
  if not report['metal_available'] or mx.default_device().type!=mx.DeviceType.gpu:
   errors.append('MLX did not select an available Metal GPU device')
 except Exception as e:
  report['error']=str(e)
  errors.append(f'MLX/Metal initialization failed: {e}')
 print(json.dumps(report,ensure_ascii=False,indent=2))
 if errors:
  print('ENVIRONMENT CHECK FAILED: '+'; '.join(errors),file=sys.stderr)
  return 2
 print('ENVIRONMENT CHECK PASSED: local model files and Metal GPU are available; no inference was run.')
 return 0
if __name__=='__main__':raise SystemExit(main())

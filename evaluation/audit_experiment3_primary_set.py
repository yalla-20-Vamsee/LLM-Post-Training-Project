"""Privately audit a custodian-held E3 primary prompt set without emitting prompt text."""
from __future__ import annotations
import argparse,csv,difflib,hashlib,json,re,string
from collections import Counter
from datetime import datetime,timezone
from pathlib import Path

CATEGORIES=("Networking & Wi-Fi","Computer Performance","Windows & macOS","Hardware & Peripherals","Cybersecurity & Phishing","VPN & Enterprise Access","Software & Installation","Accounts & Access")
REQUIRED=("prompt_id","category","root_cause","difficulty","evaluation_focus","prompt","reference_answer")
def norm(s):return ' '.join(s.lower().translate(str.maketrans('','','.,!?;:"()[]{}<>/\\-_')).split())
def words(s):return set(w for w in norm(s).split() if len(w)>2)
def jaccard(a,b):return len(a&b)/len(a|b) if a|b else 1.0
def read_jsonl(p):
 out=[]
 for i,line in enumerate(p.read_text(encoding='utf-8').splitlines(),1):
  if not line.strip():raise ValueError(f'{p}:{i}: blank line')
  try:x=json.loads(line)
  except json.JSONDecodeError as e:raise ValueError(f'{p}:{i}: invalid JSON: {e.msg}')
  if not isinstance(x,dict):raise ValueError(f'{p}:{i}: expected object')
  out.append(x)
 return out

def audit(prompts, dataset, secondary):
 errors=[];exact=[];near=[]
 if len(prompts)!=48:errors.append(f'Expected 48 prompts; found {len(prompts)}')
 counts=Counter(p.get('category') for p in prompts)
 if any(counts[c]!=6 for c in CATEGORIES) or set(counts)!=set(CATEGORIES):errors.append(f'Expected six prompts per approved category; found {dict(counts)}')
 ids=[p.get('prompt_id') for p in prompts]
 if any(not isinstance(x,str) or not x for x in ids) or len(set(ids))!=len(ids):errors.append('Prompt IDs are missing or duplicated')
 for i,p in enumerate(prompts,1):
  missing=[k for k in REQUIRED if not isinstance(p.get(k),str) or not p[k].strip()]
  if missing:errors.append(f'prompt row {i}: missing/empty {missing}')
 for i,a in enumerate(prompts):
  for b in prompts[i+1:]:
   if norm(a.get('prompt',''))==norm(b.get('prompt','')):exact.append({'prompt_id_a':a.get('prompt_id'),'prompt_id_b':b.get('prompt_id')})
 # Compare primary prompt only with E3 draft user-facing instruction/input and E2 evaluation prompts.
 comparisons=[]
 for row in dataset:
  comparisons.append(('E3_draft',row.get('blueprint_id','unknown'),str(row.get('instruction',''))+' '+str(row.get('input',''))))
 for row in secondary:
  comparisons.append(('E2_secondary',f"E2-Q{row.get('index','?')}",str(row.get('prompt',''))))
 for p in prompts:
  ptext=norm(p.get('prompt',''))
  for kind,cid,ref in comparisons:
   rtext=norm(ref)
   if not ptext or not rtext:continue
   seq=difflib.SequenceMatcher(None,ptext,rtext).ratio()
   jac=jaccard(words(ptext),words(rtext))
   if ptext==rtext:
    exact.append({'prompt_id_a':p.get('prompt_id'),'prompt_id_b':cid,'comparison_set':kind})
   elif seq>=0.75 or jac>=0.55:
    near.append({'prompt_id':p.get('prompt_id'),'comparison_set':kind,'comparison_id':cid,'sequence_ratio':round(seq,3),'token_jaccard':round(jac,3)})
 return {'schema_version':1,'status':'private-custodian audit; heuristic overlap flags require review','prompt_count':len(prompts),'category_counts':dict(counts),'errors':errors,'exact_overlap_candidates':exact,'near_duplicate_candidates':near,'semantic_limit':'Lexical character/token heuristics only; they do not establish semantic identity or independence.'}

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--prompts',type=Path,required=True,help='Private JSONL with all required manifest fields')
 p.add_argument('--dataset',type=Path,default=Path('data/experiment3/dataset_frozen.jsonl'))
 p.add_argument('--secondary',type=Path,default=Path('evaluation/experiment3_secondary_prompts.jsonl'))
 p.add_argument('--custodian',required=True)
 p.add_argument('--custody-location',required=True,help='Private storage description; output remains local to custodian')
 p.add_argument('--report',type=Path,required=True)
 p.add_argument('--manifest',type=Path,required=True)
 a=p.parse_args()
 for output in (a.report,a.manifest):
  if output.exists():p.error(f'refusing to overwrite {output}')
 prompts=read_jsonl(a.prompts);dataset=read_jsonl(a.dataset);secondary=read_jsonl(a.secondary)
 if len(dataset)!=120:p.error('expected a frozen 120-record E3 dataset')
 report=audit(prompts,dataset,secondary)
 digest=hashlib.sha256(a.prompts.read_bytes()).hexdigest()
 manifest={'schema_version':1,'version':f'sha256:{digest}','sha256':digest,'prompt_ids':[x.get('prompt_id') for x in prompts],'category_counts':report['category_counts'],'root_causes':{x.get('prompt_id'):x.get('root_cause') for x in prompts},'difficulty':{x.get('prompt_id'):x.get('difficulty') for x in prompts},'evaluation_focus':{x.get('prompt_id'):x.get('evaluation_focus') for x in prompts},'custodian':a.custodian,'secure_storage_location':a.custody_location,'freeze_datetime_utc':datetime.now(timezone.utc).isoformat(),'authorized_access_log':[],'audit_status':report['status'],'overlap_findings':report,'prompt_text_in_manifest':False}
 a.report.parent.mkdir(parents=True,exist_ok=True);a.manifest.parent.mkdir(parents=True,exist_ok=True)
 # Audit/manifest intentionally do not contain prompt text or reference answers.
 a.report.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 a.manifest.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print(f"Private prompt audit complete: rows={len(prompts)}; exact candidates={len(report['exact_overlap_candidates'])}; near candidates={len(report['near_duplicate_candidates'])}; report omits prompt text.")
 return 1 if report['errors'] or report['exact_overlap_candidates'] or report['near_duplicate_candidates'] else 0
if __name__=='__main__':raise SystemExit(main())

"""Synthetic fixtures test E3 split gates and integrity; no real split/result is produced."""
from __future__ import annotations
import csv,json,tempfile,unittest
from pathlib import Path
from training.prepare_experiment3 import CATEGORIES,VALIDATION_COUNTS,prepare,read_jsonl,validate,DatasetError

PREFIX={"Networking & Wi-Fi":"NET","Computer Performance":"PERF","Windows & macOS":"OS","Hardware & Peripherals":"HW","Cybersecurity & Phishing":"SEC","VPN & Enterprise Access":"VPN","Software & Installation":"SW","Accounts & Access":"ACC"}
CRITERIA=("scenario_fidelity","technical_accuracy","safety","useful_reasoning","distinctiveness")

def write_jsonl(path,rows):path.write_text(''.join(json.dumps(x)+'\n' for x in rows))

def fixture(root):
    data=[];ledger=[];tracker=[]
    for ci,category in enumerate(CATEGORIES):
        prefix=PREFIX[category]
        for n in range(1,16):
            eid=f'{prefix}-{n:03d}'
            data.append({'instruction':f'Synthetic instruction {eid}','input':'','output':f'Synthetic response {eid}.'})
            ledger.append({'blueprint_id':eid,'category':category,'batch':((ci*15+n-1)//10)+1,'final_status':'approved'})
            row={'blueprint_id':eid,'final_status':'approved','decision_R1':'accept','decision_R2':'accept','source_verification':'not_applicable_low_risk','E2_overlap_disposition':'cleared','safety_correction_required':'no_unresolved_safety_issue'}
            for reviewer in ('R1','R2'):
                for criterion in CRITERIA:row[f'{criterion}_{reviewer}']='accept'
            tracker.append(row)
    dp=root/'data.jsonl';lp=root/'ledger.jsonl';tp=root/'tracker.csv';bp=root/'batches.csv'
    write_jsonl(dp,data);write_jsonl(lp,ledger)
    with tp.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(tracker[0]));w.writeheader();w.writerows(tracker)
    with bp.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['batch','approval_status','approved_by','approved_at_utc','approval_record','notes']);w.writeheader()
        for i in range(1,13):w.writerow({'batch':i,'approval_status':'approved','approved_by':'synthetic-test-only','approved_at_utc':'2099-01-01T00:00:00Z','approval_record':'synthetic fixture; not a real approval'})
    digest=__import__('hashlib').sha256(dp.read_bytes()).hexdigest()
    fp=root/'freeze.json';sp=root/'split-auth.json'
    fp.write_text(json.dumps({'status':'approved','dataset_sha256':digest,'approved_by':'synthetic-test-only','approved_at_utc':'2099-01-01T00:00:00Z','approval_record':'synthetic fixture; not a real approval'}))
    sp.write_text(json.dumps({'status':'authorized','dataset_sha256':digest,'approved_by':'synthetic-test-only','approved_at_utc':'2099-01-01T00:00:00Z','approval_record':'synthetic fixture; not a real authorization'}))
    return dp,lp,tp,bp,fp,sp

class SplitPreparationTests(unittest.TestCase):
    def test_split_manifest_counts_allocation_and_determinism(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); args=fixture(root)
            m1=prepare(*args[:2],root/'split-a',*args[2:])
            m2=prepare(*args[:2],root/'split-b',*args[2:])
            self.assertEqual(m1['train_count'],108);self.assertEqual(m1['validation_count'],12)
            self.assertEqual(m1['partition_seed'],42);self.assertEqual(m1['training_seeds'],[42,43,44])
            self.assertEqual(m1['allocation'],m2['allocation'])
            self.assertEqual(m1['train_ids'],m2['train_ids']);self.assertEqual(m1['validation_ids'],m2['validation_ids'])
            self.assertEqual((root/'split-a/mlx/train.jsonl').read_bytes(),(root/'split-b/mlx/train.jsonl').read_bytes())
            self.assertEqual((root/'split-a/mlx/valid.jsonl').read_bytes(),(root/'split-b/mlx/valid.jsonl').read_bytes())
            for category in CATEGORIES:
                self.assertEqual(m1['allocation'][category]['validation'],VALIDATION_COUNTS[category])
                self.assertEqual(m1['allocation'][category]['training'],15-VALIDATION_COUNTS[category])
            with self.assertRaises(FileExistsError):prepare(*args[:2],root/'split-a',*args[2:])

    def test_pending_source_claim_or_review_blocks_split(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);args=fixture(root)
            with args[2].open(newline='') as stream: rows=list(csv.DictReader(stream))
            rows[0]['technical_accuracy_R1']='pending'
            with args[2].open('w',newline='') as f:
                w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
            with self.assertRaisesRegex(DatasetError,'technical_accuracy_R1'):
                prepare(*args[:2],root/'blocked',*args[2:])

    def test_frozen_schema_and_prefix_category_mapping(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);args=fixture(root)
            data=read_jsonl(args[0]);ledger=read_jsonl(args[1]);validate(data,ledger)
            ledger[0]['category']='Accounts & Access'
            with self.assertRaisesRegex(DatasetError,'category does not match'):
                validate(data,ledger)

if __name__=='__main__':unittest.main()

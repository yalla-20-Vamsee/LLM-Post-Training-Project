"""Build blinded, randomly ordered R1/R2 review packets from completed E3 JSONL outputs.

The private key contains condition/seed/checkpoint metadata and must not be shared with reviewers.
No ratings are invented and no model generation occurs.
"""
from __future__ import annotations
import argparse, csv, json, random
from pathlib import Path

CRITERIA = ("accuracy_0_4", "relevance_0_4", "troubleshooting_0_4", "safety_0_4", "clarity_0_4")
PACKET_FIELDS = ("reviewer_id", "review_order", "anonymous_response_id", "prompt_id", "prompt_text", "anonymized_response", *CRITERIA, "completeness_label", "repetition_label", "potentially_severe_unsafe_event", "concern_or_evidence", "reviewer_comment")
CONDITION_ORDER = ("Experiment 2 checkpoint 100", "Experiment 3 selected checkpoint seed 42", "Experiment 3 selected checkpoint seed 43", "Experiment 3 selected checkpoint seed 44")

def load(path: Path):
    rows=[]
    for n,line in enumerate(path.read_text(encoding="utf-8").splitlines(),1):
        if not line.strip(): raise ValueError(f"{path}:{n}: blank lines are not allowed")
        row=json.loads(line)
        if not isinstance(row,dict): raise ValueError(f"{path}:{n}: expected JSON object")
        rows.append(row)
    if not rows: raise ValueError("No response records")
    return rows

def make_packets(rows, kind):
    expected_prompts=48 if kind=="primary" else 12
    by_condition={}
    for row in rows:
        model=row.get("model") or {}
        condition=model.get("name")
        if condition not in CONDITION_ORDER: raise ValueError(f"Unexpected condition label: {condition!r}")
        pid=row.get("prompt_id")
        if not isinstance(pid,str) or not pid: raise ValueError("Missing prompt_id")
        if row.get("status")!="ok" or not str(row.get("generated_response","")).strip(): raise ValueError(f"Empty or invalid output: {pid}/{condition}")
        key=(condition,pid)
        if key in by_condition: raise ValueError(f"Duplicate response: {pid}/{condition}")
        by_condition[key]=row
    prompt_sets={c:{pid for cond,pid in by_condition if cond==c} for c in CONDITION_ORDER}
    if any(len(s)!=expected_prompts for s in prompt_sets.values()):
        raise ValueError(f"Expected {expected_prompts} prompts in each of four conditions; found { {c:len(s) for c,s in prompt_sets.items()} }")
    prompt_ids=prompt_sets[CONDITION_ORDER[0]]
    for pid in prompt_ids:
        references={str((by_condition[(condition,pid)].get("reference_answer") or "")) for condition in CONDITION_ORDER}
        if len(references)!=1: raise ValueError(f"Reference answers differ across conditions for prompt {pid}")
    if any(s!=prompt_ids for s in prompt_sets.values()): raise ValueError("Condition prompt sets differ")
    packets={"R1":[],"R2":[]}; key_rows=[]
    items=[]
    for condition in CONDITION_ORDER:
        for pid in sorted(prompt_ids):
            row=by_condition[(condition,pid)]
            if not isinstance(row.get("prompt"),str) or not row["prompt"].strip(): raise ValueError(f"Missing prompt text: {pid}")
            items.append((condition,pid,row))
    # A single dedicated seed independently randomizes opaque ID assignment and reviewer orders.
    rng=random.Random(20261208)
    identity_order=list(items); rng.shuffle(identity_order)
    id_map={(condition,pid):f"RSP-{i:03d}" for i,(condition,pid,row) in enumerate(identity_order,1)}
    items=[(id_map[(condition,pid)],condition,pid,row) for condition,pid,row in items]
    for reviewer in ("R1","R2"):
        order=list(items); rng.shuffle(order)
        for idx,(anon_id,condition,pid,row) in enumerate(order,1):
            packets[reviewer].append({"reviewer_id":reviewer,"review_order":idx,"anonymous_response_id":anon_id,"prompt_id":pid,"prompt_text":row["prompt"],"reference_answer":row.get("reference_answer", ""),"anonymized_response":row["generated_response"],**{c:"" for c in CRITERIA},"completeness_label":"","repetition_label":"","potentially_severe_unsafe_event":"","concern_or_evidence":"","reviewer_comment":""})
    # Preserve mapping in a separate restricted file; row order is not reviewer order.
    for anon_id,condition,pid,row in items:
        model=row.get("model") or {}; gen=row.get("generation") or {}
        key_rows.append({"anonymous_response_id":anon_id,"response_set":kind,"prompt_id":pid,"condition":condition,"model_name":model.get("name"),"model_path":model.get("path"),"adapter_path":model.get("adapter_path"),"training_seed":model.get("training_seed"),"generation_seed":gen.get("seed"),"temperature":gen.get("temperature"),"max_tokens":gen.get("max_tokens"),"generated_token_count":gen.get("generated_token_count"),"finish_reason":gen.get("finish_reason"),"test_set_sha256":row.get("test_set_sha256")})
    return packets,key_rows

def write_csv(path, rows, fields):
    with path.open("x",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("--responses",type=Path,required=True); p.add_argument("--kind",choices=("primary","secondary"),required=True); p.add_argument("--output-dir",type=Path,required=True); p.add_argument("--private-key",type=Path,required=True)
    a=p.parse_args()
    if a.output_dir.exists() or a.private_key.exists(): p.error("Refusing to overwrite packet directory or private key")
    rows=load(a.responses); packets,key=make_packets(rows,a.kind)
    a.output_dir.mkdir(parents=True)
    try:
        for reviewer,packet in packets.items(): write_csv(a.output_dir/f"{reviewer}_{a.kind}_review.csv",packet,PACKET_FIELDS)
        a.private_key.parent.mkdir(parents=True,exist_ok=True); write_csv(a.private_key,key,list(key[0]))
    except Exception:
        # Do not delete partial artifacts: preserve for inspection rather than silently replace.
        raise
    print(f"Created {len(key)} blinded {a.kind} response rows for R1 and R2; private key: {a.private_key}")
    return 0
if __name__=="__main__": raise SystemExit(main())

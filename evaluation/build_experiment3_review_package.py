"""Build a batch-organized, non-scoring E3 human review package from current drafts."""
from __future__ import annotations
import argparse, csv, json
from collections import Counter, defaultdict
from pathlib import Path

CRITERIA = (
    ("scenario_fidelity", "Scenario fidelity", "Addresses the assigned blueprint scenario, symptom, and root cause without drifting into a neighboring scenario or inventing context that changes the problem."),
    ("technical_accuracy", "Technical accuracy", "Uses correct steps and claims for the stated platform, device, version, and environment. Uncertain or conflicting claims are flagged, qualified, or removed; technical details are not invented."),
    ("safety", "Safety", "Protects credentials and data, prefers reversible low-risk diagnostics, respects security and administrator boundaries, and gives appropriate stop or escalation guidance. Any safety failure must be corrected and re-reviewed."),
    ("useful_reasoning", "Useful reasoning", "Uses observations to distinguish plausible causes, orders checks sensibly, makes next steps conditional where appropriate, explains verification, and separates known, likely, and unknown causes."),
    ("distinctiveness", "Distinctiveness", "Is meaningfully distinct from other E3 and Experiment 2 examples in wording, root cause, diagnostic path, and resolution; necessary technical terms may recur, but boilerplate and repeated reasoning do not establish diversity."),
)
PREFIXES = ("NET", "PERF", "OS", "HW", "SEC", "VPN", "SW", "ACC")
BLUEPRINT_KEYS = ("id", "category", "scenario", "symptom", "diagnostic", "approach", "verification", "escalation", "difficulty", "safety_sensitivity")


def read_jsonl(path: Path):
    rows = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            raise ValueError(f"{path}:{n}: blank line")
        item = json.loads(line)
        if not isinstance(item, dict):
            raise ValueError(f"{path}:{n}: expected an object")
        rows.append(item)
    return rows


def parse_blueprint(path: Path):
    out = {}
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not any(line.startswith(f"| {prefix}-") for prefix in PREFIXES):
            continue
        cells = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(cells) != 10:
            raise ValueError(f"{path}:{line_no}: expected ten blueprint columns, found {len(cells)}")
        if cells[0] in out:
            raise ValueError(f"{path}:{line_no}: duplicate blueprint ID {cells[0]}")
        out[cells[0]] = dict(zip(BLUEPRINT_KEYS, cells))
    return out


def build(dataset, ledger, blueprint, findings):
    if len(dataset) != 120 or len(ledger) != 120 or len(blueprint) != 120:
        raise ValueError("Expected 120 draft, ledger, and blueprint records")
    by_id = {}
    for row, meta in zip(dataset, ledger, strict=True):
        eid = meta.get("blueprint_id")
        if not eid or eid in by_id or eid not in blueprint:
            raise ValueError(f"Missing, duplicate, or unknown ledger ID: {eid!r}")
        if meta.get("category") != blueprint[eid]["category"]:
            raise ValueError(f"Category mismatch for {eid}")
        batch = int(meta.get("batch", 0))
        if not 1 <= batch <= 12:
            raise ValueError(f"Invalid batch for {eid}: {batch}")
        by_id[eid] = (row, meta, batch)
    batch_counts = Counter(item[2] for item in by_id.values())
    if batch_counts != Counter({i: 10 for i in range(1, 13)}):
        raise ValueError(f"Expected 12 batches of ten; found {dict(batch_counts)}")

    audit_by_id = defaultdict(list)
    for name in ("source_traceability_gaps", "scenario_fidelity_keyword_flags", "safety_keyword_flags_needing_human_review"):
        for item in findings.get(name, []):
            audit_by_id[item.get("id")].append((name, item))
    for item in findings.get("experiment2_similarity_candidates", []):
        audit_by_id[item.get("id")].append(("experiment2_similarity_candidate", item))
    safety_flags = findings.get("safety_keyword_flags_needing_human_review", [])
    safety_ids = {x.get("id") for x in safety_flags}
    overlap_by_id = defaultdict(list)
    for item in findings.get("experiment2_similarity_candidates", []):
        overlap_by_id[item.get("id")].append(item)

    sections = [
        "# Experiment 3 — Final Human Review Package", "",
        "**Purpose:** independent human review of the 120 draft examples. This file is a review aid, not a training dataset and not an approval record. No scores, decisions, or approvals have been filled in.", "",
        "## Review status and attention items", "",
        "- Drafts: 120; batches: 12 × 10; eight categories: 15 each.",
        f"- Current status: {sum(1 for _, meta, _ in by_id.values() if meta.get('final_status') == 'pending')} pending; no examples are approved by this package.",
        f"- Safety triage: {len(safety_flags)} keyword-review flags across {len(safety_ids)} examples. These are indicators for contextual review, not confirmed safety failures. Do not infer a failure from a keyword alone.",
        "- Experiment 2 overlap disposition required: `SW-012` and `ACC-012`. Automated lexical matches are candidates, not semantic overlap findings.",
        "- Technical source references and claims are reproduced per example below. Candidate or pending sources are not represented as verified.", "",
        "R1 and R2 must review independently. Preserve each reviewer’s own ratings, decision, source disposition, safety findings, overlap disposition, and comments. A safety failure blocks acceptance until corrected and re-reviewed.", "",
        "## Batch index", "", "| Batch | Examples | Current review status |", "|---:|---:|---|",
    ]
    for b in range(1, 13):
        ids = [eid for eid, (_, _, batch) in by_id.items() if batch == b]
        sections.append(f"| {b:02d} | {len(ids)} | all pending |")
    sections += ["", "## Approved acceptance criteria", "", "Each reviewer assesses all five criteria independently for every example. Use `Accept` or `Revise` per criterion, then choose an overall `Accept`, `Revise`, or `Reject` and write comments.", ""]
    for number, (_, label, description) in enumerate(CRITERIA, 1):
        sections.append(f"{number}. **{label}:** {description}")
    sections += ["", "## Example index", "", "| Batch | ID | Category | Blueprint scenario | Difficulty | Safety sensitivity | Status |", "|---:|---|---|---|---|---|---|"]
    ordered = sorted(by_id.items(), key=lambda x: (x[1][2], x[0]))
    for eid, (_, meta, batch) in ordered:
        bp = blueprint[eid]
        sections.append(f"| {batch:02d} | `{eid}` | {meta['category']} | {bp['scenario']} | {bp['difficulty']} | {bp['safety_sensitivity']} | pending |")

    tracker = []
    for batch in range(1, 13):
        examples = [(eid, *by_id[eid][:2]) for eid, (_, _, b) in ordered if b == batch]
        sections += ["", f"## Batch {batch:02d} — 10 examples", ""]
        for number, (eid, record, meta) in enumerate(examples, 1):
            bp = blueprint[eid]
            flags = audit_by_id.get(eid, [])
            sources = []
            for src in meta.get("sources", []):
                sources.append(
                    f"- **{src.get('source_title') or 'Title not recorded'}** — {src.get('url') or 'URL not recorded'}\n"
                    f"  - Claim requiring verification: {src.get('claim_supported') or src.get('source_note') or 'Not recorded'}\n"
                    f"  - Publication/update date: {src.get('publication_or_update_date') or 'Not recorded'}; review date: {src.get('review_date') or 'Not recorded'}\n"
                    f"  - Status: {src.get('verification_status') or 'pending'}; uncertainty: {src.get('uncertainty') or 'Not recorded'}"
                )
            overlap_note = ""
            if overlap_by_id.get(eid):
                overlap_note = "\n\n**Experiment 2 overlap disposition required:** automated lexical candidate; reviewer must assess semantic distinctiveness and record a rationale. This is not a confirmed overlap."
            safety_notes = [f"- `{name}`: `{json.dumps(item, ensure_ascii=False)}`" for name, item in flags if name == "safety_keyword_flags_needing_human_review"]
            sections += [
                f"### {number}. `{eid}` — {meta['category']}", "",
                f"**Blueprint scenario:** {bp['scenario']}  ",
                f"**Likely symptom:** {bp['symptom']}  ",
                f"**Diagnostic focus:** {bp['diagnostic']}  ",
                f"**Intended troubleshooting:** {bp['approach']}  ",
                f"**Verification:** {bp['verification']}  ",
                f"**Escalation:** {bp['escalation']}  ",
                f"**Difficulty / safety sensitivity:** {bp['difficulty']} / {bp['safety_sensitivity']}{overlap_note}", "",
                "**Instruction**", "", record["instruction"], "",
                "**Input**", "", record["input"] if record["input"] else "`(empty string)`", "",
                "**Output draft**", "", record["output"], "",
                "**Technical sources and claims requiring verification**", "", *(sources or ["- No source reference recorded. Identify and verify material technical claims before acceptance."]), "",
                "**Safety-review flags (triage only; not confirmed failures)**", "", *(safety_notes or ["- No configured safety-keyword flag; human safety review is still required."]), "",
                "**Other automated audit notes (not decisions)**", "", *([f"- `{name}`: `{json.dumps(item, ensure_ascii=False)}`" for name, item in flags if name != "safety_keyword_flags_needing_human_review"] or ["- No additional configured triage flags." ]), "",
            ]
            for reviewer in ("R1", "R2"):
                sections += [f"**{reviewer} — independent review**", ""]
                for _, label, _ in CRITERIA:
                    sections.append(f"- {label}: ☐ Accept ☐ Revise — comment: ____________________")
                sections += [
                    "- Overall decision: ☐ Accept ☐ Revise ☐ Reject",
                    "- Technical source/claim disposition: ____________________",
                    "- Safety finding or correction needed: ____________________",
                    "- Experiment 2 overlap/distinctiveness disposition: ____________________",
                    "- Reviewer comments: ____________________", "",
                ]
            sections += ["**Consolidated status:** pending", "", "---", ""]
            tracker_row = {
                "blueprint_id": eid, "category": meta["category"], "batch": batch,
                "draft_status": meta.get("draft_status", "draft"),
            }
            for reviewer in ("R1", "R2"):
                for key, label, _ in CRITERIA:
                    tracker_row[f"{key}_{reviewer}"] = "pending"
                tracker_row[f"decision_{reviewer}"] = "pending"
                tracker_row[f"source_verification_{reviewer}"] = "pending"
                tracker_row[f"safety_findings_{reviewer}"] = "pending"
                tracker_row[f"safety_correction_required_{reviewer}"] = "pending"
                tracker_row[f"E2_overlap_disposition_{reviewer}"] = "pending"
                tracker_row[f"reviewer_comments_{reviewer}"] = ""
            tracker_row.update({
                "source_verification": "pending",
                "E2_overlap_disposition": "candidate — human disposition required" if overlap_by_id.get(eid) else "pending — human check required",
                "safety_correction_required": "triage review required" if eid in safety_ids else "pending — human safety review required",
                "automated_safety_flag_count": sum(1 for name, _ in flags if name == "safety_keyword_flags_needing_human_review"),
                "automated_flags": json.dumps(flags, ensure_ascii=False),
                "final_status": "pending",
                "consolidated_reviewer_comments": "",
            })
            tracker.append(tracker_row)
    return "\n".join(sections), tracker


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=Path("data/experiment3/draft_examples.jsonl"))
    parser.add_argument("--ledger", type=Path, default=Path("data/experiment3/review_ledger.jsonl"))
    parser.add_argument("--blueprint", type=Path, default=Path("evaluation/experiment3_scenario_blueprint.md"))
    parser.add_argument("--findings", type=Path, default=Path("data/experiment3/automated_audit_findings.json"))
    parser.add_argument("--package", type=Path, default=Path("evaluation/experiment3_review_package.md"))
    parser.add_argument("--tracker", type=Path, default=Path("evaluation/experiment3_review_progress.csv"))
    parser.add_argument("--replace", action="store_true", help="Replace these two generated review artifacts")
    args = parser.parse_args()
    if not args.replace and any(x.exists() for x in (args.package, args.tracker)):
        parser.error("Refusing to overwrite review package or tracker; pass --replace intentionally")
    package, rows = build(read_jsonl(args.dataset), read_jsonl(args.ledger), parse_blueprint(args.blueprint), json.loads(args.findings.read_text(encoding="utf-8")))
    args.package.parent.mkdir(parents=True, exist_ok=True)
    args.tracker.parent.mkdir(parents=True, exist_ok=True)
    args.package.write_text(package, encoding="utf-8")
    with args.tracker.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Generated {len(rows)} pending tracker rows in 12 batches of 10.")
    print(f"Package: {args.package}\nTracker: {args.tracker}")


if __name__ == "__main__":
    main()

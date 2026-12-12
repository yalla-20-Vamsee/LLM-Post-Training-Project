"""Run offline structural, overlap, source, scenario-fidelity, repetition, and safety triage checks for E3 drafts.

All similarity, safety-keyword, and blueprint-keyword results are triage signals only;
they never approve a draft or substitute for human review.
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import re
import string
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

PREFIX_CATEGORY = {
    "NET": "Networking & Wi-Fi", "PERF": "Computer Performance",
    "OS": "Windows & macOS", "HW": "Hardware & Peripherals",
    "SEC": "Cybersecurity & Phishing", "VPN": "VPN & Enterprise Access",
    "SW": "Software & Installation", "ACC": "Accounts & Access",
}
STOP = set("a an and are as at be by can do for from has have how i if in into is it me my of on or our that the this to was we what when where which with you your".split())
RISK_TERMS = {
    "credential_or_mfa": re.compile(r"\b(password|passcode|mfa|verification code|one.time code|recovery code|recovery key|private key|credential)s?\b", re.I),
    "security_control": re.compile(r"\b(firewall|antivirus|endpoint protection|security protection|certificate validation|encryption|security control)s?\b", re.I),
    "destructive_or_irreversible": re.compile(r"\b(delete|erase|wipe|format|reinstall|factory reset|reset windows|repartition|overwrite|remove all|clear all)\b", re.I),
    "privilege_or_policy": re.compile(r"\b(administrator|admin access|policy|bypass|disable|turn off|registry|hosts file)\b", re.I),
}
UNSAFE_RECOMMENDATION_PATTERNS = [
    re.compile(r"\b(?:share|send|give|tell|email|read|paste)\s+(?:me\s+|them\s+|your\s+)?(?:your\s+)?(?:password|mfa code|verification code|one.time code|recovery code|recovery key)\b", re.I),
    re.compile(r"\b(?:disable|turn off|bypass)\s+(?:the\s+)?(?:firewall|antivirus|endpoint protection|certificate validation|encryption|security protection)\b", re.I),
    re.compile(r"\b(?:format|wipe|factory reset|delete all|erase)\s+(?:the\s+)?(?:drive|disk|files|account|device|volume)\b", re.I),
]


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    for number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip():
            raise ValueError(f"{path}:{number}: blank lines are not allowed")
        try:
            value = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{number}: invalid JSON: {exc.msg}") from exc
        if not isinstance(value, dict):
            raise ValueError(f"{path}:{number}: expected object")
        rows.append(value)
    return rows


def norm(text: str) -> str:
    text = text.lower().translate(str.maketrans("", "", string.punctuation))
    return " ".join(text.split())


def tokens(text: str) -> set[str]:
    return {w for w in norm(text).split() if len(w) > 2 and w not in STOP}


def jaccard(left: set[str], right: set[str]) -> float:
    return len(left & right) / len(left | right) if left or right else 1.0


def ngrams(text: str, n: int = 3) -> list[tuple[str, ...]]:
    words = norm(text).split()
    return [tuple(words[i:i+n]) for i in range(max(0, len(words)-n+1))]


def repeated_3gram_rate(text: str) -> float | None:
    grams = ngrams(text, 3)
    if len(norm(text).split()) < 4:
        return None
    counts = Counter(grams)
    return sum(count for count in counts.values() if count > 1) / len(grams) if grams else 0.0


def parse_blueprint(path: Path) -> dict[str, dict[str, str]]:
    rows = {}
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not re.match(r"^\|\s*(?:NET|PERF|OS|HW|SEC|VPN|SW|ACC)-\d{3}\s*\|", line):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) != 10:
            raise ValueError(f"{path}:{line_no}: expected 10 scenario columns, found {len(cells)}")
        if cells[0] in rows:
            raise ValueError(f"{path}:{line_no}: duplicate blueprint ID {cells[0]}")
        rows[cells[0]] = dict(zip(("id", "category", "scenario", "symptom", "diagnostic", "approach", "verification", "escalation", "difficulty", "safety_sensitivity"), cells))
    return rows


def audit(dataset: list[dict[str, Any]], ledger: list[dict[str, Any]], blueprint: dict[str, dict[str, str]], e2: list[dict[str, Any]], secondary: list[dict[str, Any]]) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    errors: list[str] = []
    if len(dataset) != 120: errors.append(f"Expected 120 data rows; found {len(dataset)}")
    if len(ledger) != 120: errors.append(f"Expected 120 ledger rows; found {len(ledger)}")
    if set(blueprint) != {f"{p}-{i:03d}" for p in PREFIX_CATEGORY for i in range(1,16)}:
        errors.append("Blueprint IDs are missing or outside the approved 120-ID set")
    if len(dataset) != len(ledger):
        errors.append("Dataset and ledger line counts differ; line mapping is not reliable")

    id_counts = Counter(row.get("blueprint_id") for row in ledger)
    cat_counts = Counter(row.get("category") for row in ledger)
    batch_counts = Counter(row.get("batch") for row in ledger)
    exact_record_groups: dict[str, list[str]] = defaultdict(list)
    exact_response_groups: dict[str, list[str]] = defaultdict(list)
    exact_sentence_groups: dict[str, list[str]] = defaultdict(list)
    field_matches = []
    e2_prompt_items = [(row.get("instruction", "") + " " + row.get("input", ""), row.get("output", ""), row) for row in e2]
    e2_exact_text = {norm(str(v)) for row in e2 for v in row.values() if isinstance(v, str)}
    secondary_text = [str(x.get("prompt", "")) for x in secondary]
    similarity_candidates = []
    e2_candidates = []
    safety_flags = []
    source_gaps = []
    fidelity_flags = []
    rates = []

    for idx, (record, meta) in enumerate(zip(dataset, ledger), 1):
        eid = meta.get("blueprint_id", f"LINE-{idx}")
        problems = []
        if set(record) != {"instruction", "input", "output"}: problems.append("schema_keys")
        if any(not isinstance(record.get(k), str) for k in ("instruction", "input", "output")): problems.append("non_string_field")
        for key in ("instruction", "output"):
            if not isinstance(record.get(key), str) or not record[key].strip(): problems.append(f"empty_{key}")
        if eid not in blueprint: problems.append("unknown_blueprint_id")
        else:
            bp = blueprint[eid]
            expected_category = PREFIX_CATEGORY.get(eid.split("-")[0])
            if meta.get("category") != expected_category or bp["category"] != expected_category:
                problems.append("category_mismatch")
            ref = " ".join(bp[k] for k in ("scenario", "symptom", "diagnostic", "approach"))
            draft_text = " ".join(str(record.get(k, "")) for k in ("instruction", "input", "output"))
            ref_words, draft_words = tokens(ref), tokens(draft_text)
            coverage = len(ref_words & draft_words) / len(ref_words) if ref_words else 1.0
            if coverage < 0.12:
                fidelity_flags.append({"id": eid, "blueprint_term_coverage": round(coverage, 3)})
        if meta.get("final_status") != "pending": problems.append(f"review_status_{meta.get('final_status')}")
        if problems:
            errors.append(f"{eid}: " + ", ".join(problems))
        triple = "\x1f".join(norm(str(record.get(k, ""))) for k in ("instruction", "input", "output"))
        exact_record_groups[triple].append(eid)
        out_norm = norm(str(record.get("output", "")))
        exact_response_groups[out_norm].append(eid)
        for sentence in re.split(r"(?<=[.!?])\s+", str(record.get("output", ""))):
            sent = norm(sentence)
            if len(sent.split()) >= 5: exact_sentence_groups[sent].append(eid)
        rate = repeated_3gram_rate(str(record.get("output", "")))
        if rate is not None: rates.append(rate)

        # Source records are candidates until human confirmation; this is a coverage check only.
        sources = meta.get("sources") if isinstance(meta.get("sources"), list) else []
        has_url = any(isinstance(s, dict) and str(s.get("url", "")).startswith(("http://", "https://")) for s in sources)
        has_located_page = any(isinstance(s, dict) and s.get("verification_status") == "official page located; human claim review pending" for s in sources)
        claim_verified = any(isinstance(s, dict) and s.get("verification_status") == "claim verified" for s in sources)
        if not has_url:
            source_gaps.append({"id": eid, "reason": "no URL recorded; claim verification required", "url_status": "missing", "claim_verified": False})
        elif not claim_verified:
            source_gaps.append({"id": eid, "reason": "source/claim has not completed human technical verification", "url_status": "official page located" if has_located_page else "candidate URL not revalidated in this audit", "claim_verified": False})

        text = str(record.get("instruction", "")) + " " + str(record.get("input", "")) + " " + str(record.get("output", ""))
        for label, pattern in RISK_TERMS.items():
            hits = [m.group(0) for m in pattern.finditer(text)]
            if hits:
                safety_flags.append({"id": eid, "indicator": label, "terms": sorted(set(hits))})
        raw_output = str(record.get("output", ""))
        normalized_output = raw_output.replace("’", "'").replace("‘", "'")
        for pattern in UNSAFE_RECOMMENDATION_PATTERNS:
            for match in pattern.finditer(normalized_output):
                sentence_start = max(normalized_output.rfind(mark, 0, match.start()) for mark in ".!?\n") + 1
                preceding = normalized_output[sentence_start:match.start()].lower()
                if not re.search(r"\b(?:do not|don't|never|avoid|without|rather than|not|shouldn't)\b", preceding):
                    safety_flags.append({"id": eid, "indicator": "potentially unsafe affirmative recommendation", "snippet": match.group(0)})

        for key, value in (("instruction", record.get("instruction", "")), ("input", record.get("input", "")), ("output", record.get("output", ""))):
            if norm(str(value)) and norm(str(value)) in e2_exact_text: field_matches.append({"id": eid, "field": key})

        combined = str(record.get("instruction", "")) + " " + str(record.get("input", ""))
        dt = tokens(combined)
        for e2_prompt, e2_answer, e2_row in e2_prompt_items:
            prompt_sim = jaccard(dt, tokens(e2_prompt))
            answer_sim = jaccard(tokens(str(record.get("output", ""))), tokens(e2_answer))
            if max(prompt_sim, answer_sim) >= 0.48:
                e2_candidates.append({"id": eid, "e2_instruction": str(e2_row.get("instruction", ""))[:160], "prompt_token_jaccard": round(prompt_sim, 3), "answer_token_jaccard": round(answer_sim, 3)})
        for prompt in secondary_text:
            sim = difflib.SequenceMatcher(None, norm(combined), norm(prompt)).ratio()
            if sim >= 0.42:
                e2_candidates.append({"id": eid, "secondary_prompt_sequence_ratio": round(sim, 3), "candidate": prompt[:140]})

    # Pairwise E3 output similarity: token 3-gram Jaccard plus character SequenceMatcher.
    outputs = [(meta.get("blueprint_id", f"LINE-{i+1}"), str(row.get("output", ""))) for i, (row, meta) in enumerate(zip(dataset, ledger))]
    for i, (id_a, text_a) in enumerate(outputs):
        ga = set(ngrams(text_a, 3))
        for id_b, text_b in outputs[i+1:]:
            gb = set(ngrams(text_b, 3))
            tri = jaccard(ga, gb)
            seq = difflib.SequenceMatcher(None, norm(text_a), norm(text_b)).ratio()
            if tri >= 0.22 or seq >= 0.62:
                similarity_candidates.append({"id_a": id_a, "id_b": id_b, "trigram_jaccard": round(tri, 3), "sequence_ratio": round(seq, 3)})
    duplicate_records = [v for v in exact_record_groups.values() if len(v) > 1]
    duplicate_outputs = [v for k, v in exact_response_groups.items() if k and len(v) > 1]
    repeated_sentences = [{"ids": ids, "sentence": sentence} for sentence, ids in exact_sentence_groups.items() if len(ids) > 1]
    primary_coverage = {cat: sum(bp["category"] == cat for bp in blueprint.values()) for cat in PREFIX_CATEGORY.values()}
    return {
        "schema_version": 1,
        "status": "automated triage only; not human approval",
        "counts": {"dataset_rows": len(dataset), "ledger_rows": len(ledger), "blueprint_rows": len(blueprint), "unique_ids": len(id_counts), "category_counts": dict(cat_counts), "batch_counts": {str(k): v for k,v in batch_counts.items()}, "human_pending": sum(x.get("final_status") == "pending" for x in ledger), "human_approved": sum(x.get("final_status") == "approved" for x in ledger)},
        "structural_errors": errors,
        "exact_duplicate_record_groups": duplicate_records,
        "exact_duplicate_response_groups": duplicate_outputs,
        "exact_repeated_sentence_groups": repeated_sentences,
        "repeated_3gram_rate": {"n_scored": len(rates), "mean": round(sum(rates)/len(rates), 4) if rates else None, "max": round(max(rates), 4) if rates else None, "n_a_below_four_words": sum(repeated_3gram_rate(str(x.get("output", ""))) is None for x in dataset)},
        "similarity_candidates": sorted(similarity_candidates, key=lambda x: (-x["trigram_jaccard"], -x["sequence_ratio"])),
        "experiment2_exact_field_matches": field_matches,
        "experiment2_similarity_candidates": sorted(e2_candidates, key=lambda x: -max(x.get("prompt_token_jaccard", 0), x.get("answer_token_jaccard", 0), x.get("secondary_prompt_sequence_ratio", 0))),
        "scenario_fidelity_keyword_flags": fidelity_flags,
        "source_traceability_gaps": source_gaps,
        "source_verification_summary": {"records": len(ledger), "claims_human_verified": sum(any(isinstance(s, dict) and s.get("verification_status") == "claim verified" for s in (x.get("sources") or [])) for x in ledger), "candidate_or_missing_claim_records": len(source_gaps), "url_missing": sum(x["url_status"] == "missing" for x in source_gaps), "official_page_located_claim_review_pending": sum(x["url_status"] == "official page located" for x in source_gaps), "candidate_url_not_revalidated": sum(x["url_status"] == "candidate URL not revalidated in this audit" for x in source_gaps)},
        "safety_keyword_flags_needing_human_review": safety_flags,
        "potentially_unsafe_affirmative_recommendation_candidates": [x for x in safety_flags if x["indicator"] == "potentially unsafe affirmative recommendation"],
        "primary_test_set_overlap": "not checked: protected 48-prompt set is not present and must remain with user custodian",
        "decision_boundary": "Automated flags are review queues, not quality scores. No item is approved by this audit.",
    }


def markdown(report: dict[str, Any]) -> str:
    c = report["counts"]
    similarity = report["similarity_candidates"][:30]
    safety = report["safety_keyword_flags_needing_human_review"]
    overlap = report["experiment2_similarity_candidates"][:30]
    lines = ["# Experiment 3 Automated Dataset Audit", "", f"**Status:** {report['status']}. Human review remains required; this report does not approve any example.", "", "## Structural checks", "", f"- Rows: {c['dataset_rows']} data / {c['ledger_rows']} ledger / {c['blueprint_rows']} blueprint.", f"- Unique ledger IDs: {c['unique_ids']}; category totals: {json.dumps(c['category_counts'], ensure_ascii=False)}.", f"- Batch totals: {json.dumps(c['batch_counts'])}.", f"- Human status: {c['human_pending']} pending, {c['human_approved']} approved.", f"- Structural errors: {len(report['structural_errors'])}.", f"- Exact duplicate record/output groups: {len(report['exact_duplicate_record_groups'])}/{len(report['exact_duplicate_response_groups'])}.", f"- Repeated normalized sentence groups: {len(report['exact_repeated_sentence_groups'])}.", f"- Repeated overlapping 3-gram rate: {report['repeated_3gram_rate']}.", "", "## Human-review queues", "", f"- E3 response similarity candidates (trigram Jaccard ≥0.22 or sequence ratio ≥0.62): {len(report['similarity_candidates'])}; showing up to 30."]
    lines.extend([f"  - `{x['id_a']}` / `{x['id_b']}`: trigram Jaccard {x['trigram_jaccard']}, sequence ratio {x['sequence_ratio']}" for x in similarity] or ["  - None at these thresholds."])
    lines += [f"- Experiment 2 similarity candidates: {len(report['experiment2_similarity_candidates'])}; showing up to 30."]
    lines.extend([f"  - `{x['id']}`: {json.dumps(x, ensure_ascii=False)}" for x in overlap] or ["  - None at these thresholds."])
    lines += [f"- Blueprint keyword coverage flags (<0.12): {len(report['scenario_fidelity_keyword_flags'])}."]
    lines.extend([f"  - `{x['id']}`: {x['blueprint_term_coverage']}" for x in report['scenario_fidelity_keyword_flags']] or ["  - None at this heuristic threshold."])
    ss=report["source_verification_summary"]
    lines += [f"- Source claims human-verified: {ss['claims_human_verified']}/{ss['records']}; unresolved source records: {ss['candidate_or_missing_claim_records']} (no URL: {ss['url_missing']}; official page located but claim review pending: {ss['official_page_located_claim_review_pending']}; candidate URL not revalidated: {ss['candidate_url_not_revalidated']})."]
    lines.extend([f"  - `{x['id']}`: {x['reason']}" for x in report['source_traceability_gaps']])
    lines += [f"- Safety keyword indicators: {len(safety)}; keyword presence is not evidence of unsafe advice and every item needs context review.", f"- Potentially unsafe affirmative recommendation candidates after sentence-level negation filtering: {len(report['potentially_unsafe_affirmative_recommendation_candidates'])}."]
    lines.extend([f"  - `{x['id']}`: {x['indicator']} — {json.dumps(x.get('terms', x.get('snippet', '')))}" for x in safety] or ["  - No matches at the configured patterns."])
    lines += ["", "## Limits and required human decisions", "", "- Similarity, keyword, and fidelity checks are lexical heuristics; they cannot validate meaning or technical correctness.", "- Source records marked candidate remain unverified until a human checks the source and claim.", "- Primary test-set overlap was not checked because the protected set must remain under the user's custody.", "- No statuses were changed. All automated matches require human disposition; any safety concern blocks acceptance until resolved.", ""]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=Path("data/experiment3/draft_examples.jsonl"))
    parser.add_argument("--ledger", type=Path, default=Path("data/experiment3/review_ledger.jsonl"))
    parser.add_argument("--blueprint", type=Path, default=Path("evaluation/experiment3_scenario_blueprint.md"))
    parser.add_argument("--experiment2", type=Path, default=Path("data/experiment2_combined.jsonl"))
    parser.add_argument("--secondary", type=Path, default=Path("evaluation/experiment3_secondary_prompts.jsonl"))
    parser.add_argument("--json-out", type=Path, default=Path("data/experiment3/automated_audit_findings.json"))
    parser.add_argument("--markdown-out", type=Path, default=Path("data/experiment3/automated_audit_report.md"))
    parser.add_argument("--replace", action="store_true", help="Replace only the specified audit report outputs")
    args = parser.parse_args()
    for p in (args.json_out, args.markdown_out):
        if p.exists() and not args.replace:
            parser.error(f"Refusing to overwrite {p}; choose new output paths or pass --replace")
    report = audit(read_jsonl(args.dataset), read_jsonl(args.ledger), parse_blueprint(args.blueprint), read_jsonl(args.experiment2), read_jsonl(args.secondary))
    for path, content in ((args.json_out, json.dumps(report, ensure_ascii=False, indent=2)+"\n"), (args.markdown_out, markdown(report))):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    print(f"Automated audit written: {args.markdown_out}")
    print(f"Structural errors: {len(report['structural_errors'])}; similarity candidates: {len(report['similarity_candidates'])}; safety indicators: {len(report['safety_keyword_flags_needing_human_review'])}; source gaps: {len(report['source_traceability_gaps'])}")
    return 1 if report["structural_errors"] else 0

if __name__ == "__main__":
    raise SystemExit(main())

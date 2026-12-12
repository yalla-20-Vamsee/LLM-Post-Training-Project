"""Validate an approved E3 dataset and create the fixed stratified split.

This command is intentionally gated. It only accepts a frozen source JSONL and
a matching review ledger whose 120 entries all have final_status='approved'.
It writes only to a new output directory and refuses to overwrite files.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


CATEGORIES = (
    "Networking & Wi-Fi",
    "Computer Performance",
    "Windows & macOS",
    "Hardware & Peripherals",
    "Cybersecurity & Phishing",
    "VPN & Enterprise Access",
    "Software & Installation",
    "Accounts & Access",
)
VALIDATION_COUNTS = {
    "Networking & Wi-Fi": 1,
    "Computer Performance": 1,
    "Windows & macOS": 1,
    "Hardware & Peripherals": 2,
    "Cybersecurity & Phishing": 2,
    "VPN & Enterprise Access": 2,
    "Software & Installation": 1,
    "Accounts & Access": 2,
}
SEED = 42
REQUIRED_KEYS = {"instruction", "input", "output"}


class DatasetError(ValueError):
    """Raised when the frozen source or its review ledger fails validation."""


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        raise FileNotFoundError(path)
    rows = []
    with path.open(encoding="utf-8") as stream:
        for number, raw in enumerate(stream, 1):
            try:
                row = json.loads(raw)
            except json.JSONDecodeError as exc:
                raise DatasetError(f"{path}:{number}: invalid JSON: {exc.msg}") from exc
            if not isinstance(row, dict):
                raise DatasetError(f"{path}:{number}: expected an object")
            rows.append(row)
    return rows


def validate(dataset: list[dict[str, Any]], ledger: list[dict[str, Any]]) -> None:
    if len(dataset) != 120 or len(ledger) != 120:
        raise DatasetError("Frozen dataset and ledger must each contain exactly 120 rows")
    ids = []
    counts: Counter[str] = Counter()
    for number, (record, review) in enumerate(zip(dataset, ledger, strict=True), 1):
        if set(record) != REQUIRED_KEYS:
            raise DatasetError(f"dataset line {number}: keys must be exactly {sorted(REQUIRED_KEYS)}")
        if any(not isinstance(record[key], str) for key in REQUIRED_KEYS):
            raise DatasetError(f"dataset line {number}: all values must be strings")
        if not record["instruction"].strip() or not record["output"].strip():
            raise DatasetError(f"dataset line {number}: instruction/output cannot be empty")
        example_id = review.get("blueprint_id")
        category = review.get("category")
        if not isinstance(example_id, str) or not isinstance(category, str):
            raise DatasetError(f"ledger line {number}: blueprint_id/category required")
        if review.get("final_status") != "approved":
            raise DatasetError(f"{example_id}: final_status is not approved")
        expected_category = {
            "NET": "Networking & Wi-Fi", "PERF": "Computer Performance", "OS": "Windows & macOS",
            "HW": "Hardware & Peripherals", "SEC": "Cybersecurity & Phishing",
            "VPN": "VPN & Enterprise Access", "SW": "Software & Installation", "ACC": "Accounts & Access",
        }.get(example_id.split("-")[0])
        if category != expected_category:
            raise DatasetError(f"{example_id}: category does not match its approved ID prefix")
        ids.append(example_id)
        counts[category] += 1
    if len(set(ids)) != 120:
        raise DatasetError("Ledger blueprint IDs must be unique")
    expected_ids = {
        f"{prefix}-{number:03d}"
        for prefix in ("NET", "PERF", "OS", "HW", "SEC", "VPN", "SW", "ACC")
        for number in range(1, 16)
    }
    if set(ids) != expected_ids:
        raise DatasetError("Ledger IDs do not match the approved 120-ID blueprint")
    if set(counts) != set(CATEGORIES) or any(counts[c] != 15 for c in CATEGORIES):
        raise DatasetError(f"Category counts are not 15 each: {dict(counts)}")



def read_csv_rows(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        raise FileNotFoundError(path)
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def validate_review_tracker(path: Path, expected_ids: set[str]) -> list[dict[str, str]]:
    rows = read_csv_rows(path)
    by_id = {row.get("blueprint_id", ""): row for row in rows}
    if len(rows) != 120 or set(by_id) != expected_ids:
        raise DatasetError("Review tracker must contain exactly one row for every approved blueprint ID")
    required = [f"{criterion}_{reviewer}" for reviewer in ("R1", "R2") for criterion in (
        "scenario_fidelity", "technical_accuracy", "safety", "useful_reasoning", "distinctiveness")]
    required += ["decision_R1", "decision_R2", "source_verification", "E2_overlap_disposition", "safety_correction_required", "final_status"]
    for example_id, row in by_id.items():
        for field in required:
            value = (row.get(field) or "").strip().lower()
            if field.startswith("scenario_") or field in required[:10]:
                if value not in {"accept", "accepted"}:
                    raise DatasetError(f"{example_id}: {field} is not accepted")
        if row.get("decision_R1", "").strip().lower() not in {"accept", "accepted"} or row.get("decision_R2", "").strip().lower() not in {"accept", "accepted"}:
            raise DatasetError(f"{example_id}: both independent reviewer decisions must be accept")
        if row.get("source_verification", "").strip().lower() not in {"verified", "not_applicable_low_risk"}:
            raise DatasetError(f"{example_id}: source verification is unresolved")
        if row.get("E2_overlap_disposition", "").strip().lower() not in {"cleared", "accepted_with_rationale"}:
            raise DatasetError(f"{example_id}: Experiment 2 overlap is unresolved")
        if row.get("safety_correction_required", "").strip().lower() not in {"no_unresolved_safety_issue", "corrected_and_rechecked"}:
            raise DatasetError(f"{example_id}: safety review/corrections are unresolved")
        if row.get("final_status", "").strip().lower() != "approved":
            raise DatasetError(f"{example_id}: tracker final_status is not approved")
    return rows


def validate_batch_approvals(path: Path) -> list[dict[str, str]]:
    rows = read_csv_rows(path)
    expected = {str(i) for i in range(1, 13)}
    if len(rows) != 12 or {row.get("batch", "") for row in rows} != expected:
        raise DatasetError("Batch approval log must contain one row for each of the 12 batches")
    for row in rows:
        if row.get("approval_status", "").strip().lower() != "approved" or not row.get("approved_by", "").strip() or not row.get("approved_at_utc", "").strip() or not row.get("approval_record", "").strip():
            raise DatasetError(f"Batch {row.get('batch')}: explicit approval evidence is incomplete")
    return rows


def validate_approval_json(path: Path, *, kind: str, dataset_digest: str) -> dict[str, Any]:
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise
    except json.JSONDecodeError as exc:
        raise DatasetError(f"Invalid {kind} JSON: {exc.msg}") from exc
    required_status = "approved" if kind == "dataset-freeze" else "authorized"
    if record.get("status") != required_status or record.get("dataset_sha256") != dataset_digest:
        raise DatasetError(f"{kind} record must say {required_status} and match the frozen dataset SHA-256")
    if not record.get("approved_by") or not record.get("approved_at_utc") or not record.get("approval_record"):
        raise DatasetError(f"{kind} record is missing approver/time/evidence")
    return record


def prepare(dataset_path: Path, ledger_path: Path, output: Path, review_tracker_path: Path, batch_approval_path: Path, freeze_approval_path: Path, split_authorization_path: Path) -> dict[str, Any]:
    dataset = read_jsonl(dataset_path)
    ledger = read_jsonl(ledger_path)
    validate(dataset, ledger)
    dataset_digest = sha256(dataset_path)
    expected_ids = {row["blueprint_id"] for row in ledger}
    review_rows = validate_review_tracker(review_tracker_path, expected_ids)
    batch_rows = validate_batch_approvals(batch_approval_path)
    freeze_approval = validate_approval_json(freeze_approval_path, kind="dataset-freeze", dataset_digest=dataset_digest)
    split_authorization = validate_approval_json(split_authorization_path, kind="split-authorization", dataset_digest=dataset_digest)
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite existing split directory: {output}")

    groups: dict[str, list[tuple[dict[str, Any], dict[str, Any]]]] = defaultdict(list)
    for record, review in zip(dataset, ledger, strict=True):
        groups[review["category"]].append((record, review))
    rng = random.Random(SEED)
    train_pairs, valid_pairs = [], []
    for category in CATEGORIES:
        pairs = groups[category]
        rng.shuffle(pairs)
        count = VALIDATION_COUNTS[category]
        valid_pairs.extend(pairs[:count])
        train_pairs.extend(pairs[count:])

    # Keep each selected subset in frozen source order after sampling membership.
    source_order = {review["blueprint_id"]: i for i, review in enumerate(ledger)}
    train_pairs.sort(key=lambda pair: source_order[pair[1]["blueprint_id"]])
    valid_pairs.sort(key=lambda pair: source_order[pair[1]["blueprint_id"]])
    if len(train_pairs) != 108 or len(valid_pairs) != 12:
        raise DatasetError("Internal split-size validation failed")
    train_ids = {review["blueprint_id"] for _, review in train_pairs}
    valid_ids = {review["blueprint_id"] for _, review in valid_pairs}
    if train_ids & valid_ids or train_ids | valid_ids != set(source_order):
        raise DatasetError("Train/validation ID disjointness or coverage check failed")
    train_category_counts = Counter(review["category"] for _, review in train_pairs)
    valid_category_counts = Counter(review["category"] for _, review in valid_pairs)
    for category in CATEGORIES:
        if valid_category_counts[category] != VALIDATION_COUNTS[category] or train_category_counts[category] != 15 - VALIDATION_COUNTS[category]:
            raise DatasetError(f"Category allocation mismatch for {category}")

    output.mkdir(parents=True, exist_ok=False)
    train_dir = output / "mlx"
    train_dir.mkdir()
    for filename, pairs in (("train.jsonl", train_pairs), ("valid.jsonl", valid_pairs)):
        with (train_dir / filename).open("x", encoding="utf-8") as stream:
            for record, _ in pairs:
                prompt = (
                    "### Instruction:\n\n" + record["instruction"].strip()
                    + "\n\n### User:\n\n" + record["input"].strip()
                    + "\n\n### Assistant:\n\n"
                )
                stream.write(json.dumps({"prompt": prompt, "completion": record["output"].strip()}, ensure_ascii=False) + "\n")

    manifest = {
        "schema_version": 1,
        "source_dataset": str(dataset_path),
        "source_dataset_sha256": sha256(dataset_path),
        "review_ledger": str(ledger_path),
        "review_ledger_sha256": sha256(ledger_path),
        "review_tracker_sha256": sha256(review_tracker_path),
        "batch_approval_log_sha256": sha256(batch_approval_path),
        "dataset_freeze_approval_sha256": sha256(freeze_approval_path),
        "split_authorization_sha256": sha256(split_authorization_path),
        "dataset_freeze_approved_by": freeze_approval["approved_by"],
        "split_authorized_by": split_authorization["approved_by"],
        "approved_batch_count": len(batch_rows),
        "reviewed_record_count": len(review_rows),
        "split_method": "deterministic category-stratified; random membership within category",
        "partition_seed": SEED,
        "training_seeds": [42, 43, 44],
        "train_count": len(train_pairs),
        "validation_count": len(valid_pairs),
        "allocation": {
            category: {"validation": VALIDATION_COUNTS[category], "training": 15 - VALIDATION_COUNTS[category]}
            for category in CATEGORIES
        },
        "train_ids": [review["blueprint_id"] for _, review in train_pairs],
        "validation_ids": [review["blueprint_id"] for _, review in valid_pairs],
        "train_sha256": sha256(train_dir / "train.jsonl"),
        "validation_sha256": sha256(train_dir / "valid.jsonl"),
    }
    with (output / "split_manifest.json").open("x", encoding="utf-8") as stream:
        json.dump(manifest, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=Path("data/experiment3/dataset_frozen.jsonl"))
    parser.add_argument("--ledger", type=Path, default=Path("data/experiment3/review_ledger.jsonl"))
    parser.add_argument("--output", type=Path, default=Path("data/experiment3/split"))
    parser.add_argument("--review-tracker", type=Path, default=Path("evaluation/experiment3_review_progress.csv"))
    parser.add_argument("--batch-approvals", type=Path, default=Path("data/experiment3/batch_approval_log.csv"))
    parser.add_argument("--freeze-approval", type=Path, default=Path("data/experiment3/dataset_freeze_approval.json"))
    parser.add_argument("--split-authorization", type=Path, default=Path("data/experiment3/split_authorization.json"))
    parser.add_argument(
        "--generate-approved-split", action="store_true",
        help="Acknowledge dataset-freeze approval and separate split-generation authorization",
    )
    args = parser.parse_args()
    if not args.generate_approved_split:
        parser.error("split generation is gated; pass --generate-approved-split only after both approvals")
    manifest = prepare(args.dataset, args.ledger, args.output, args.review_tracker, args.batch_approvals, args.freeze_approval, args.split_authorization)
    print(f"Created {manifest['train_count']} training and {manifest['validation_count']} validation rows")
    print(f"Split manifest: {args.output / 'split_manifest.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

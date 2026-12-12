"""Generate instrumented, standardized Experiment 3 JSONL evaluation results."""
from __future__ import annotations

import argparse
import hashlib
import json
import logging
from pathlib import Path
from typing import Any
from datetime import datetime, timezone

LOG = logging.getLogger("experiment3_evaluation")


def load_prompts(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        raise FileNotFoundError(f"Prompt dataset does not exist: {path}")
    records: list[dict[str, Any]] = []
    errors: list[str] = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append(f"line {number}: invalid JSON ({exc.msg})")
            continue
        if not isinstance(item, dict):
            errors.append(f"line {number}: expected JSON object")
            continue
        prompt_id, prompt = item.get("prompt_id"), item.get("prompt")
        reference = item.get("reference_answer", item.get("completion", ""))
        if not isinstance(prompt_id, str) or not prompt_id.strip():
            errors.append(f"line {number}: prompt_id must be a non-empty string")
        if not isinstance(prompt, str) or not prompt.strip():
            errors.append(f"line {number}: prompt must be a non-empty string")
        if not isinstance(reference, str):
            errors.append(f"line {number}: reference_answer/completion must be a string")
        if (isinstance(prompt_id, str) and prompt_id.strip()
                and isinstance(prompt, str) and prompt.strip()
                and isinstance(reference, str)):
            records.append({"prompt_id": prompt_id, "prompt": prompt, "reference_answer": reference})
    if errors:
        raise ValueError("Invalid prompt file:\n" + "\n".join(f"- {e}" for e in errors))
    if not records:
        raise ValueError("Prompt dataset contains no records")
    ids = [row["prompt_id"] for row in records]
    if len(set(ids)) != len(ids):
        raise ValueError("prompt_id values must be unique")
    return records


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True, help="Local base model directory")
    parser.add_argument("--adapter", type=Path, help="Optional local LoRA adapter directory")
    parser.add_argument("--dataset", type=Path, required=True, help="JSONL with prompt_id, prompt, optional reference_answer")
    parser.add_argument("--output", type=Path, required=True, help="New JSONL result path; existing files are refused")
    parser.add_argument("--model-name", required=True, help="Condition label recorded in each result")
    parser.add_argument("--seed", type=int, default=42, help="Generation RNG seed; distinct from the training seed")
    parser.add_argument("--training-seed", type=int, help="Training seed for adapter condition, when applicable")
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--max-tokens", type=int, default=200)
    parser.add_argument("--test-set-version", help="Optional custodian-assigned test-set version; defaults to its SHA-256")
    parser.add_argument("--log-level", choices=("DEBUG", "INFO", "WARNING", "ERROR"), default="INFO")
    args = parser.parse_args()
    logging.basicConfig(level=getattr(logging, args.log_level), format="%(levelname)s: %(message)s")
    if args.temperature < 0 or args.max_tokens <= 0:
        parser.error("temperature must be non-negative and max-tokens must be positive")
    prompts = load_prompts(args.dataset)
    test_set_sha256 = hashlib.sha256(args.dataset.read_bytes()).hexdigest()
    test_set_version = args.test_set_version or f"sha256:{test_set_sha256}"
    if args.output.exists():
        raise SystemExit(f"Refusing to overwrite existing output: {args.output}")
    if not args.model.is_dir():
        raise SystemExit(f"Local model directory does not exist: {args.model}")
    if args.adapter is not None and not args.adapter.is_dir():
        raise SystemExit(f"Local adapter directory does not exist: {args.adapter}")
    args.output.parent.mkdir(parents=True, exist_ok=True)

    # Import MLX only after all file and schema checks; this requires local Metal access.
    try:
        import mlx.core as mx
        from mlx_lm import load, stream_generate
        from mlx_lm.sample_utils import make_sampler
    except Exception as exc:
        raise SystemExit(f"Could not initialize MLX-LM/Metal: {exc}") from exc

    mx.random.seed(args.seed)
    model, tokenizer = (
        load(str(args.model), adapter_path=str(args.adapter))
        if args.adapter else load(str(args.model))
    )
    sampler = make_sampler(temp=args.temperature)
    try:
        output_stream = args.output.open("x", encoding="utf-8")
    except FileExistsError as exc:
        raise SystemExit(f"Refusing to overwrite existing output: {args.output}") from exc
    written = 0
    with output_stream:
        for index, item in enumerate(prompts, 1):
            LOG.info("Generating %s (%d/%d)", item["prompt_id"], index, len(prompts))
            chunks = []
            token_count = None
            finish_reason = None
            for chunk in stream_generate(
                model, tokenizer, item["prompt"], max_tokens=args.max_tokens, sampler=sampler
            ):
                chunks.append(chunk.text)
                token_count = chunk.generation_tokens
                if chunk.finish_reason is not None:
                    finish_reason = chunk.finish_reason
            response = "".join(chunks)
            result = {
                "schema_version": 1,
                "output_timestamp_utc": datetime.now(timezone.utc).isoformat(),
                "test_set_version": test_set_version,
                "test_set_sha256": test_set_sha256,
                "index": index,
                "prompt_id": item["prompt_id"],
                "model": {
                    "name": args.model_name,
                    "path": str(args.model),
                    "adapter_path": str(args.adapter) if args.adapter else None,
                    "training_seed": args.training_seed,
                },
                "generation": {
                    "seed": args.seed,
                    "seed_type": "generation_rng_seed",
                    "temperature": args.temperature,
                    "max_tokens": args.max_tokens,
                    "generated_token_count": token_count,
                    "finish_reason": finish_reason,
                },
                "prompt": item["prompt"],
                "reference_answer": item["reference_answer"],
                "generated_response": response,
                "status": "ok" if response.strip() else "missing_response",
            }
            output_stream.write(json.dumps(result, ensure_ascii=False) + "\n")
            output_stream.flush()
            written += 1
    LOG.info("Saved %d results to %s", written, args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

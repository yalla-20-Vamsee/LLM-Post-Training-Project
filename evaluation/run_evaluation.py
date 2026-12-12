"""Generate standardized evaluation outputs with MLX-LM."""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path
from typing import Any, Callable, Iterable

LOGGER = logging.getLogger("evaluation")
PROJECT_ROOT = Path(__file__).resolve().parent.parent


class DatasetValidationError(ValueError):
    """Raised when an evaluation JSONL file does not match the expected schema."""


def load_dataset(path: Path) -> list[dict[str, Any]]:
    """Load and validate prompt/completion JSONL records before inference."""
    if not path.is_file():
        raise FileNotFoundError(f"Evaluation dataset does not exist: {path}")

    records: list[dict[str, Any]] = []
    errors: list[str] = []
    with path.open(encoding="utf-8") as stream:
        for line_number, raw_line in enumerate(stream, start=1):
            if not raw_line.strip():
                continue
            try:
                record = json.loads(raw_line)
            except json.JSONDecodeError as exc:
                errors.append(f"line {line_number}: invalid JSON ({exc.msg})")
                continue
            if not isinstance(record, dict):
                errors.append(f"line {line_number}: expected a JSON object")
                continue
            prompt = record.get("prompt")
            completion = record.get("completion", "")
            if not isinstance(prompt, str) or not prompt.strip():
                errors.append(f"line {line_number}: 'prompt' must be a non-empty string")
            if not isinstance(completion, str):
                errors.append(f"line {line_number}: 'completion' must be a string when provided")
            if isinstance(prompt, str) and prompt.strip() and isinstance(completion, str):
                records.append({"prompt": prompt, "completion": completion})

    if errors:
        details = "\n".join(f"  - {error}" for error in errors)
        raise DatasetValidationError(f"Invalid evaluation dataset {path}:\n{details}")
    if not records:
        raise DatasetValidationError(f"Evaluation dataset contains no records: {path}")
    return records


def build_result(
    *,
    index: int,
    example: dict[str, str],
    response: str,
    model_name: str,
    model_path: Path,
    adapter_path: Path | None,
    temperature: float,
    max_tokens: int,
) -> dict[str, Any]:
    """Create one versioned, consistent evaluation record."""
    return {
        "schema_version": 1,
        "index": index,
        "model": {
            "name": model_name,
            "path": str(model_path),
            "adapter_path": str(adapter_path) if adapter_path else None,
        },
        "generation": {"temperature": temperature, "max_tokens": max_tokens},
        "prompt": example["prompt"],
        "reference_answer": example["completion"],
        "generated_response": response,
        "status": "ok" if response.strip() else "missing_response",
    }


def write_results(path: Path, results: Iterable[dict[str, Any]]) -> None:
    """Write JSONL without replacing an existing file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("x", encoding="utf-8") as stream:
            for result in results:
                stream.write(json.dumps(result, ensure_ascii=False) + "\n")
    except FileExistsError as exc:
        raise FileExistsError(f"Refusing to overwrite existing output: {path}") from exc


def run_evaluation(
    *,
    examples: list[dict[str, str]],
    model_path: Path,
    adapter_path: Path | None,
    output_path: Path,
    temperature: float,
    max_tokens: int,
    model_name: str,
    load_model: Callable[..., tuple[Any, Any]],
    generate_response: Callable[..., str],
    make_sampler: Callable[..., Any],
) -> list[dict[str, Any]]:
    """Run inference using injected MLX functions (also testable with fakes)."""
    if output_path.exists():
        raise FileExistsError(f"Refusing to overwrite existing output: {output_path}")
    if not model_path.exists():
        raise FileNotFoundError(f"Base model path does not exist: {model_path}")
    if adapter_path is not None and not adapter_path.exists():
        raise FileNotFoundError(f"LoRA adapter path does not exist: {adapter_path}")

    LOGGER.info("Loading model %s%s", model_path,
                f" with adapter {adapter_path}" if adapter_path else "")
    load_options = {"adapter_path": str(adapter_path)} if adapter_path else {}
    model, tokenizer = load_model(str(model_path), **load_options)
    sampler = make_sampler(temp=temperature)
    results = []
    for index, example in enumerate(examples, start=1):
        LOGGER.info("Generating response %d/%d", index, len(examples))
        response = generate_response(
            model, tokenizer, example["prompt"], max_tokens=max_tokens,
            sampler=sampler, verbose=False,
        )
        if not isinstance(response, str):
            raise TypeError(f"Generator returned {type(response).__name__}, expected str")
        results.append(build_result(
            index=index, example=example, response=response, model_name=model_name,
            model_path=model_path, adapter_path=adapter_path,
            temperature=temperature, max_tokens=max_tokens,
        ))
    write_results(output_path, results)
    return results


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True, help="Local base model directory")
    parser.add_argument("--adapter", type=Path, help="Optional local LoRA adapter directory")
    parser.add_argument("--dataset", type=Path, required=True, help="Prompt/completion JSONL")
    parser.add_argument("--output", type=Path, required=True, help="New JSONL output path")
    parser.add_argument("--model-name", help="Display name recorded in each output row")
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--max-tokens", type=int, default=200)
    parser.add_argument("--log-level", choices=("DEBUG", "INFO", "WARNING", "ERROR"), default="INFO")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    logging.basicConfig(level=getattr(logging, args.log_level), format="%(levelname)s: %(message)s")
    if args.temperature < 0:
        raise SystemExit("--temperature must be non-negative")
    if args.max_tokens <= 0:
        raise SystemExit("--max-tokens must be positive")
    try:
        examples = load_dataset(args.dataset)
    except (OSError, DatasetValidationError) as exc:
        raise SystemExit(str(exc)) from exc

    # Import only after input and output preflight; importing MLX requires Metal.
    if args.output.exists():
        raise SystemExit(f"Refusing to overwrite existing output: {args.output}")
    try:
        from mlx_lm import generate, load
        from mlx_lm.sample_utils import make_sampler
    except Exception as exc:
        raise SystemExit(f"Could not initialize MLX-LM (is a Metal device available?): {exc}") from exc

    model_name = args.model_name or args.model.name
    try:
        results = run_evaluation(
            examples=examples, model_path=args.model, adapter_path=args.adapter,
            output_path=args.output, temperature=args.temperature,
            max_tokens=args.max_tokens, model_name=model_name,
            load_model=load, generate_response=generate, make_sampler=make_sampler,
        )
    except (OSError, TypeError, ValueError) as exc:
        raise SystemExit(str(exc)) from exc
    LOGGER.info("Saved %d validated responses to %s", len(results), args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

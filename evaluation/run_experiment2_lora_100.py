import json
from pathlib import Path

from mlx_lm import load, generate
from mlx_lm.sample_utils import make_sampler

PROJECT_ROOT = Path(__file__).resolve().parent.parent

MODEL_PATH = PROJECT_ROOT / "models" / "Qwen2.5-0.5B"
ADAPTER_PATH = PROJECT_ROOT / "adapters" / "evaluation_checkpoint_100"
VALIDATION_PATH = PROJECT_ROOT / "data" / "mlx_experiment2" / "valid.jsonl"
OUTPUT_PATH = PROJECT_ROOT / "evaluation" / "experiment2_lora_100_results.jsonl"

MAX_TOKENS = 200
TEMPERATURE = 0.0

print("Loading base model with LoRA checkpoint 100...")

model, tokenizer = load(
    str(MODEL_PATH),
    adapter_path=str(ADAPTER_PATH),
)

sampler = make_sampler(temp=TEMPERATURE)

examples = []

with VALIDATION_PATH.open("r", encoding="utf-8") as f:
    for line in f:
        if line.strip():
            examples.append(json.loads(line))

print(f"Validation examples: {len(examples)}")
print(f"Temperature: {TEMPERATURE}")
print(f"Max generated tokens: {MAX_TOKENS}")
print("-" * 60)

results = []

for i, example in enumerate(examples, start=1):
    prompt = example["prompt"]

    print(f"\n[{i}/{len(examples)}] Generating response...")

    response = generate(
        model,
        tokenizer,
        prompt,
        max_tokens=MAX_TOKENS,
        sampler=sampler,
        verbose=False,
    )

    result = {
        "index": i,
        "prompt": prompt,
        "lora_response": response,
        "reference_answer": example.get("completion", ""),
        "model": "Qwen2.5-0.5B + LoRA checkpoint 100",
        "temperature": TEMPERATURE,
        "max_tokens": MAX_TOKENS,
    }

    results.append(result)

    print("\nLORA RESPONSE:")
    print(response)
    print("-" * 60)

with OUTPUT_PATH.open("w", encoding="utf-8") as f:
    for result in results:
        f.write(json.dumps(result, ensure_ascii=False) + "\n")

print("\n" + "=" * 60)
print("LORA CHECKPOINT 100 EVALUATION COMPLETE")
print(f"Examples evaluated: {len(results)}")
print(f"Results saved to: {OUTPUT_PATH}")
print("=" * 60)

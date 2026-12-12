import json
from pathlib import Path

source_file = Path("data/technical_support_sft.jsonl")
output_dir = Path("data/mlx")

output_dir.mkdir(parents=True, exist_ok=True)

with open(source_file, "r", encoding="utf-8") as f:
    examples = [json.loads(line) for line in f]

formatted_examples = []

for example in examples:
    prompt = f"""### Instruction:
{example["instruction"].strip()}

### User:
{example["input"].strip()}

### Assistant:
"""

    completion = example["output"].strip()

    formatted_examples.append({
        "prompt": prompt,
        "completion": completion
    })

train_examples = formatted_examples[:-1]
valid_examples = formatted_examples[-1:]

with open(output_dir / "train.jsonl", "w", encoding="utf-8") as f:
    for example in train_examples:
        f.write(json.dumps(example, ensure_ascii=False) + "\n")

with open(output_dir / "valid.jsonl", "w", encoding="utf-8") as f:
    for example in valid_examples:
        f.write(json.dumps(example, ensure_ascii=False) + "\n")

print("MLX prompt-completion dataset prepared!")
print(f"Training examples: {len(train_examples)}")
print(f"Validation examples: {len(valid_examples)}")
print("Prompt masking can now be used.")

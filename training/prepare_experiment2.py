import json
import random
from pathlib import Path

# Experiment 2 dataset
source_file = Path("data/experiment2_combined.jsonl")

# Separate output directory so Experiment 1 files remain untouched
output_dir = Path("data/mlx_experiment2")
output_dir.mkdir(parents=True, exist_ok=True)

# Reproducibility
SEED = 42
random.seed(SEED)

# Load dataset
with open(source_file, "r", encoding="utf-8") as f:
    examples = [json.loads(line) for line in f]

# Shuffle reproducibly
random.shuffle(examples)

# Format for MLX prompt-completion training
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

# 90/10 split
validation_size = int(len(formatted_examples) * 0.10)

valid_examples = formatted_examples[:validation_size]
train_examples = formatted_examples[validation_size:]

# Save training dataset
with open(output_dir / "train.jsonl", "w", encoding="utf-8") as f:
    for example in train_examples:
        f.write(json.dumps(example, ensure_ascii=False) + "\n")

# Save validation dataset
with open(output_dir / "valid.jsonl", "w", encoding="utf-8") as f:
    for example in valid_examples:
        f.write(json.dumps(example, ensure_ascii=False) + "\n")

print("=" * 45)
print("EXPERIMENT 2 DATA PREPARATION")
print("=" * 45)
print(f"Total examples:      {len(formatted_examples)}")
print(f"Training examples:   {len(train_examples)}")
print(f"Validation examples: {len(valid_examples)}")
print(f"Random seed:        {SEED}")
print(f"Output directory:    {output_dir}")
print("=" * 45)
print("Dataset preparation complete!")

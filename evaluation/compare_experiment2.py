
import csv
from pathlib import Path

BASE = Path("evaluation")
baseline_file = BASE / "experiment2_baseline_scores.csv"
lora_file = BASE / "experiment2_lora_100_scores.csv"

criteria = [
    "technical_accuracy",
    "relevance",
    "troubleshooting_quality",
    "safety",
    "clarity",
]

def load_scores(path, id_column):
    with path.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    return {int(row[id_column]): row for row in rows}

baseline = load_scores(baseline_file, "index")
lora = load_scores(lora_file, "question_number")

if set(baseline) != set(lora):
    raise ValueError("Question numbers do not match between files.")

comparison = []
for number in sorted(baseline):
    base = baseline[number]
    tuned = lora[number]

    row = {
        "question_number": number,
        "topic": tuned["topic"],
        "baseline_score": int(base["total_score"]),
        "lora_score": int(tuned["total_score"]),
    }

    row["score_change"] = row["lora_score"] - row["baseline_score"]

    for criterion in criteria:
        row[f"baseline_{criterion}"] = int(base[criterion])
        row[f"lora_{criterion}"] = int(tuned[criterion])
        row[f"change_{criterion}"] = (
            int(tuned[criterion]) - int(base[criterion])
        )

    comparison.append(row)

output_file = BASE / "experiment2_comparison.csv"

with output_file.open("w", newline="", encoding="utf-8") as file:
    writer = csv.DictWriter(file, fieldnames=comparison[0].keys())
    writer.writeheader()
    writer.writerows(comparison)

baseline_total = sum(row["baseline_score"] for row in comparison)
lora_total = sum(row["lora_score"] for row in comparison)

print("\nEXPERIMENT 2 COMPARISON")
print("-" * 35)
print(f"Questions evaluated: {len(comparison)}")
print(f"Baseline: {baseline_total}/240 ({baseline_total / 240:.2%})")
print(f"LoRA:     {lora_total}/240 ({lora_total / 240:.2%})")
print(f"Difference: {lora_total - baseline_total:+d} points")

print(f"\nSaved comparison: {output_file}")

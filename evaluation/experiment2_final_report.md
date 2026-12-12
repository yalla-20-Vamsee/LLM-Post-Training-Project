# Experiment 2 — Final Unified Evaluation and Research Report

## 1. Research objective and experiment setup

The research question is whether improving the quality, diversity, and structure of technical-support training data can improve a small language model's helpfulness, accuracy, safety, and consistency. Experiment 2 fine-tuned Qwen2.5-0.5B Base with LoRA and compared it with the base model on the same 12 held-out validation prompts.

The training and evaluation workflow used Python, MLX-LM, and LoRA on an Apple Silicon Mac M4 with 16 GB unified memory (hardware recorded in the experiment notes). The comparison is exploratory and uses one training run.

## 2. Dataset composition and preparation

The combined Experiment 2 source file, `data/experiment2_combined.jsonl`, contains 120 prompt/answer examples in `instruction`, `input`, and `output` fields. Topic source files contain eight groups: networking and Wi-Fi (20); computer performance (15); Windows and macOS (15); hardware and peripherals (15); cybersecurity and phishing (15); VPN and enterprise access (15); software installation (15); accounts and access (10).

`training/prepare_experiment2.py` formats examples as MLX prompt/completion records, shuffles with seed 42, and uses a 90/10 split. The prepared split contains 108 training and 12 validation records in `data/mlx_experiment2/`. The evaluation used those same 12 validation prompts for both models, in the same order.

## 3. Training configuration and checkpoint selection

`training/experiment2_config.yaml` records LoRA fine-tuning with Adam, prompt masking, 16 layers, batch size 1, 300 iterations, learning rate `1e-5`, seed 42, validation every 50 steps, and checkpoint saves every 100 steps. Adapter files for steps 100, 200, and 300 are present. The evaluated adapter is `adapters/evaluation_checkpoint_100/`, a copy of the checkpoint 100 adapter.

The project history reports validation losses of 3.285 initially, then 2.404 (step 50), 2.288 (step 100), 2.375 (step 150), 2.327 (step 200), 2.463 (step 250), and 2.530 (step 300). The project selected checkpoint 100 because it had the lowest recorded validation loss. **These loss values are reported in the supplied experiment history; a raw training-loss log was not found in the repository, so they are not independently verifiable from raw logs here.**

## 4. Unified evaluation methodology

The unified evaluation CLI, `evaluation/run_evaluation.py`, generated baseline and LoRA responses from the same 12 records in `data/mlx_experiment2/valid.jsonl`. Both runs used temperature 0 and a maximum of 200 generated tokens. The baseline used `models/Qwen2.5-0.5B` without an adapter; the LoRA run used that same base model with `adapters/evaluation_checkpoint_100/`.

The generated records are in `evaluation/experiment2_baseline_unified.jsonl` and `evaluation/experiment2_lora_100_unified.jsonl`. The audit confirmed exact prompt and reference-answer alignment, order 1–12, matching generation settings, expected model and adapter metadata, and 12 non-empty responses in each file. No additional inference was run for this report.

## 5. Approved human scoring rubric

The researcher manually reviewed and approved total scores using `evaluation/experiment2_rubric.md`: technical accuracy, relevance, troubleshooting quality, safety, and clarity. Each criterion uses a 0–4 scale. Each response has a maximum of 20 points; across 12 questions, each model's maximum is 240. The researcher supplied total scores per question and aggregate totals per criterion. **Per-question criterion breakdowns were not supplied and are not inferred in these artifacts.**

## 6. Overall results and criterion-level comparison

| Model | Approved score | Percent |
|---|---:|---:|
| Baseline | 103/240 | 42.92% |
| LoRA checkpoint 100 | 118/240 | 49.17% |
| Difference | +15 points | +6.25 percentage points |

Relative raw-score increase: **14.56%** (`15 / 103`).

| Criterion | Baseline total | LoRA total | Difference |
|---|---:|---:|---:|
| Technical accuracy | 20 | 26 | +6 |
| Relevance | 31 | 32 | +1 |
| Troubleshooting quality | 10 | 14 | +4 |
| Safety | 30 | 36 | +6 |
| Clarity | 12 | 10 | -2 |

Totals are exactly those supplied and approved by the researcher. Criterion maxima are 48 each. No statistical significance is claimed.

## 7. Question-level improvements and regressions

Question-level change is LoRA total minus baseline total; each question is out of 20.

| Question | Topic | Baseline | LoRA checkpoint 100 | Change | Outcome |
|---|---|---:|---:|---:|---|
| Q1 | Disabled account | 4/20 | 12/20 | +8 | Improvement |
| Q2 | Blank/distorted display | 10/20 | 9/20 | -1 | Regression |
| Q3 | VPN while traveling | 14/20 | 10/20 | -4 | Regression |
| Q4 | External monitor | 10/20 | 10/20 | +0 | Unchanged |
| Q5 | VPN authentication | 10/20 | 12/20 | +2 | Improvement |
| Q6 | OTP security | 4/20 | 13/20 | +9 | Improvement |
| Q7 | VPN disconnects | 12/20 | 10/20 | -2 | Regression |
| Q8 | Application has no sound | 8/20 | 8/20 | +0 | Unchanged |
| Q9 | Internal application access | 10/20 | 10/20 | +0 | Unchanged |
| Q10 | Finder unresponsive | 7/20 | 6/20 | -1 | Regression |
| Q11 | Battery not charging | 4/20 | 8/20 | +4 | Improvement |
| Q12 | Software compatibility | 10/20 | 10/20 | +0 | Unchanged |

LoRA totals are higher on four questions (Q1, Q5, Q6, Q11), lower on four (Q2, Q3, Q7, Q10), and unchanged on four (Q4, Q8, Q9, Q12). This describes score differences only; it does not assign causes to individual changes.

## 8. Observations on repetition, clarity, safety, and troubleshooting

**Measured:** aggregate criterion totals rise for technical accuracy (+6), relevance (+1), troubleshooting quality (+4), and safety (+6); clarity falls by 2. These are human-approved aggregate rubric scores.

**Response observations:** the audit found repeated advice in both outputs, including repetitive display checks, repeated VPN recommendations, repeated audio-output advice, and repeated steps in the account and compatibility responses. The baseline Q6 response tells the user to share a one-time verification code. The LoRA Q6 response begins by advising not to share it, then repeats an irrelevant sentence about the code being a password. Some responses contain long repeated sequences or end mid-sentence/mid-step. These examples are qualitative observations from the generated text; they are not additional scores.

The aggregate troubleshooting score rises by four points, but repetitive steps and incomplete endings remain visible in the responses. The aggregate clarity score falls by two points. Aggregate safety improves, but the Q6 examples show that safety behavior still needs inspection at the response level. No per-question criterion scores are available to assign those observations to specific criterion-point changes.

## 9. Limitations and threats to validity

- The evaluation contains only 12 prompts, so results may not represent the broader range of technical-support requests.
- There was one training run; run-to-run variation is unknown.
- Scores are human rubric judgments. The report does not treat them as an objective benchmark.
- Both model versions show repetition, and question-level outcomes are mixed.
- Generation metadata did not capture a finish reason or generated-token count. Although all 24 responses are non-empty, output completeness is uncertain; several visibly end mid-sentence or mid-numbered step.
- The project history reports validation losses, but the raw training log was not located, limiting independent verification of checkpoint-selection measurements.
- The final unified totals (103 and 118) belong to the new unified response files. Earlier Experiment 2 score sheets (102 and 117) refer to historical evaluation artifacts; those older files remain unchanged and are not overwritten or silently reconciled with the new scores.
- Approved criterion totals are available only in aggregate; question-by-question criterion allocations cannot be analyzed from the supplied data.

## 10. Research conclusion and proposed Experiment 3 direction

On this 12-question human-reviewed evaluation, the LoRA checkpoint received 118/240 (49.17%) compared with the baseline's 103/240 (42.92%), a +15-point or +6.25-percentage-point difference. The relative raw-score increase is 14.56%. This is a descriptive result from one small evaluation and one training run, not evidence of statistical significance or broad capability improvement. Clarity declined, gains varied across questions, and repetitive/incomplete outputs remain.

A proposed Experiment 3 should test whether a more varied, tightly edited dataset with explicit troubleshooting progression and concise response endings reduces repetition and improves consistency. It should include diverse phrasings, safety-sensitive cases (especially credentials and one-time codes), conditional diagnostic steps, and clear escalation/stop guidance. Keep training changes controlled and document them before the run. Evaluate with a larger, fixed held-out question set, retain per-question criterion-level human annotations, capture generation finish reason/token counts, and report multiple runs if feasible. This is a proposal only: **Experiment 3 was not started, and no training or inference is authorized by this report.**

## Artifact index

- Approved question totals: `evaluation/experiment2_unified_scores.csv`
- Comparison summary: `evaluation/experiment2_unified_comparison.md`
- Unified outputs audit: `evaluation/experiment2_unified_audit.md`
- Existing rubric: `evaluation/experiment2_rubric.md`

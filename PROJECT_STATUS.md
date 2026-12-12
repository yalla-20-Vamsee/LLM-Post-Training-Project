# Project Status

**Status date:** 2026-12-08  
**Research question:** Can improving the quality, diversity, and structure of technical-support training data improve a small language model's helpfulness, accuracy, safety, and consistency?

This status distinguishes **repository-verified** facts (files or values inspected in this workspace), **reported** facts (provided in the project brief or existing experiment notes), and **unverified** details for which supporting raw artifacts were not found.

## Current state

### Completed

- A local Qwen2.5-0.5B model directory and MLX LoRA adapters are present.
- Experiment 1's report describes a small proof-of-concept LoRA run and records qualitative observations.
- Experiment 2's 120-example combined JSONL dataset, 108/12 prepared split, training config, checkpoints, generated baseline and LoRA outputs, rubric, score sheets, and comparison CSV are present.
- The two Experiment 2 score CSVs each contain 12 entries. Their totals are 102/240 (baseline) and 117/240 (LoRA checkpoint 100), matching the recorded comparison.

### Planned

- Phase 2: a reusable evaluation pipeline with validated records, complete generation metadata, and safe output handling.
- Experiment 3 research design and construction protocol are approved. A 120-record AI-assisted draft, consolidated reviewer package, audit findings, and gated offline execution tools exist; all entries remain pending human review. No dataset freeze, split, training, or inference has occurred.
- Remaining Experiment 3 work includes human review, dataset-freeze and separate split authorization, sequential training, evaluation, blinded scoring, and statistical analysis. Current Codex shell cannot access Metal.

## Experiment 1 — small proof of concept

**Purpose:** demonstrate that the local MLX LoRA training and adapter inference path works.

**Recorded setup:** Qwen2.5-0.5B Base; MLX-LM; LoRA; 4 training examples and 1 validation example; 50 iterations; batch size 1; learning rate `1e-5`. These details are reported in `evaluation/first_lora_results.md`. Adapter files for steps 25 and 50 and adapter configuration are present under `adapters/technical-support-lora/`.

**Recorded outcome:** the report says training completed, adapter files were saved and loaded, and a test on an unseen password-verification email showed repetition, incomplete safety guidance, and no demonstrated meaningful improvement. This is a qualitative result, not a measured benchmark.

**Limitations:** the dataset was extremely small (4 training examples); the report describes one qualitative test and provides no systematic scoring, raw training log, or quantitative generalization evidence. The report's hardware description is recorded there but is not independently corroborated by machine telemetry in this repository.

## Experiment 2 — diverse technical-support dataset

**Dataset (repository-verified):** `data/experiment2_combined.jsonl` has 120 records with `instruction`, `input`, and `output` fields. The `data/mlx_experiment2/` split has 108 training records and 12 validation records. `training/prepare_experiment2.py` specifies a deterministic shuffle with seed 42 and a 90/10 split. Eight topic-specific JSONL files are also present. The records do not contain a category field, so topic membership is represented by source files rather than verified from each combined record.

**Training configuration (repository-verified):** `training/experiment2_config.yaml` specifies the local Qwen2.5-0.5B model, LoRA, Adam, prompt masking, 16 layers, batch size 1, 300 iterations, learning rate `1e-5`, evaluation every 50 steps, adapter saves every 100 steps, and seed 42. Adapter files exist for steps 100, 200, and 300 under `adapters/experiment2_lora/`. A copy of checkpoint 100 exists under `adapters/evaluation_checkpoint_100/` and is referenced by the LoRA evaluation script.

**Loss measurements:** the supplied project brief reports initial validation loss 3.285 and values at steps 50–300, with the minimum recorded at step 100 (2.288). No raw training log or structured loss-history file was found in the repository during this audit. These values are therefore **reported but not independently verified here**; they are not recreated or extended in this report.

**Evaluation (repository-verified):** baseline and checkpoint 100 response JSONL files each contain 12 records. The scoring rubric uses five criteria, each scored 0–4: technical accuracy, relevance, troubleshooting quality, safety, and clarity. The CSV totals are:

| Model | Human-reviewed points | Percent of maximum |
|---|---:|---:|
| Baseline | 102/240 | 42.50% |
| LoRA checkpoint 100 | 117/240 | 48.75% |
| Difference | +15/240 | +6.25 percentage points |

These are recorded human rubric scores, not objective benchmark scores. They are not statistically significant evidence. The score files and comparison artifact are preserved as found; no scores were changed for this documentation phase.

**Limitations recorded in the project brief and notes:** only 12 evaluation questions, one training run, remaining repetitive outputs, inconsistent per-question gains, and occasional failure to identify root causes. The small evaluation set and human-reviewed rubric limit generalization. The repository does not establish an independent scoring audit trail.

## Repository inventory

- `training/`: two dataset preparation scripts and the Experiment 2 YAML config; no general training launcher or captured raw training log was found.
- `data/`: 120-example Experiment 2 combined source; eight topic-specific source files; a five-example Experiment 1 dataset; prepared MLX splits for both experiments.
- `models/`: local Qwen2.5-0.5B model files.
- `adapters/`: Experiment 1 adapters, Experiment 2 checkpoint files 100/200/300, and evaluation checkpoint 100 copy.
- `evaluation/`: separate baseline and LoRA generation scripts, a comparison script, score-sheet scripts, two response JSONL files, score CSVs, comparison CSV, rubric, and qualitative experiment notes.
- No experiment registry, project-level dependency manifest, automated test suite, charting scripts, or reports/figures directory was found in the inspected tree.

## Reproducibility notes and risks

- Dataset preparation scripts write to fixed paths. Re-running them may replace prepared split files.
- Evaluation generation scripts use fixed output paths and can replace response artifacts.
- The comparison script writes a fixed CSV path. Use a copy or a future safe-output workflow when recalculating.
- The score-generation scripts include score values in source code; preserve existing score artifacts and require human review for any new scores.
- The project uses an existing `.venv/`; this documentation phase did not install or change packages.
- There is no Git repository metadata in this workspace, so commit history and tracked-file state could not be checked.

## Roadmap

1. **Phase 1 — documentation and reproducibility:** this status, README, and changelog. Completed 2026-12-04.
2. **Phase 2 — evaluation pipeline:** reusable CLI and standard output schema are implemented; seven lightweight tests pass. A 12-question inference run has not been performed and requires user approval.
3. **Phase 3 — score management and reports:** validate human-approved CSVs, calculate comparisons and criterion-level changes, and create Markdown output without inventing judgments.
4. **Phase 4 — visualizations:** chart only traceable training/evaluation measurements; obtain raw loss history before presenting a loss curve as verified experimental data.
5. **Experiment 3 execution:** proceed through human dataset review, freeze and split gates, then the approved sequential runs and evaluation; no training or inference has yet occurred.

## Phase 2 evaluation tool

`evaluation/run_evaluation.py` accepts explicit model, optional adapter, dataset, and output paths plus temperature, max-token, and model-name settings. It validates JSONL prompt/completion records before loading MLX-LM, checks local model/adapter paths before inference, creates standardized JSONL records with `schema_version`, model and adapter paths, generation settings, prompt, reference answer, generated response, and response status, and refuses to overwrite an existing result file. `evaluation/test_run_evaluation.py` uses the Python standard library and fake generation functions; it does not load model weights.

The lightweight suite passed (7 tests). The existing 12-record Experiment 2 validation JSONL passed preflight. No inference was run. In this execution environment MLX-LM import reported that no Metal device was available; a full run needs an environment where MLX can access Metal. See the README for the proposed baseline and adapter commands, both using temperature 0 and 200 max tokens.


## Experiment 3 current execution status

The approved blueprint has been drafted into `data/experiment3/draft_examples.jsonl` (120 records; 15 per category; 12 batches of 10). The separate review ledger has 120 pending rows. Mechanical checks confirm the exact E2-compatible three-string-field schema, unique IDs, quota counts, and zero exact normalized copies against the E2 source and original 12 secondary prompts. These checks do not replace required human technical, safety, semantic-distinctness, or protected-test-set review. No record is marked approved, and no frozen copy or split files exist.

`training/experiment3_config.yaml` and `training/prepare_experiment3.py` preserve the approved settings and split gate. `evaluation/run_experiment3_evaluation.py` is prepared to record prompt IDs, model/adapter, training and generation seeds, token counts, finish reason, generation settings, UTC timestamps, and test-set hash/version. Reviewer instructions and blank score/adjudication templates are also prepared. The E2 secondary prompts have been copied unchanged to a new E3 prompt file. Model and environment SHA-256/version snapshots are under `data/experiment3/`.

The current shell identifies macOS 15.6 and arm64 but MLX 0.32.5 fails to load a Metal device. A prior user-provided direct Mac diagnostic reported Apple M4, 16 GB unified memory, and available Metal. Training and inference were not attempted in this Codex command session. See `evaluation/experiment3_final_report.md` and `evaluation/experiment3_runbook.md` for pending gates and commands.


## Experiment 3 execution readiness (2026-12-08)

The complete current status is in `evaluation/experiment3_final_report.md`. The audit found 120 structurally valid drafts, 15 per category and 12 batches of 10; zero exact duplicates, zero repeated normalized sentence groups, and zero E3 response-similarity candidates at the configured lexical thresholds. It found two lexical E2 overlap candidates for human disposition. All 120 source claims are unverified, the primary test-set overlap check remains pending with the custodian, and all 120 records remain `pending`. Automated risk keywords are triage indicators, not findings; human safety review is required.

Offline utilities now cover audit, gated category-stratified split creation, sequential training preflight and run orchestration, generation metadata, blinded R1/R2 packet creation, and the approved statistical analysis. The blinded packet builder and statistical analyzer have synthetic-only tests; they have not been run on study outputs. The protocol's four conditions remain in force despite a conflicting five-condition instruction.

No dataset-freeze approval, split, training run, inference, response packet, human rating, adjudication, or statistical result exists. The protected 48-prompt primary set remains with the user. Current Codex-shell MLX reports no Metal device; the user-provided direct Mac check earlier reported Metal available. Do not conflate those environments. The actual Mac Terminal should run `./.venv/bin/python training/diagnose_experiment3_environment.py` before gated model work.

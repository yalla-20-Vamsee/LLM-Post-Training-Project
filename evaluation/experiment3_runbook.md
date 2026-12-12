# Experiment 3 Execution Runbook

**Status:** preparation is underway; the dataset is a draft and is not frozen. No training or inference has been run in this execution.

## Protocol-controlled design

The finalized Experiment 3 protocol specifies a 120-example dataset, 108/12 category-stratified split (partition seed 42), and three sequential training seeds (42, 43, 44). The primary comparison has four conditions: Experiment 2 checkpoint 100 and one selected checkpoint for each Experiment 3 training seed. This follows the approved research documents.

The attached end-to-end instructions also list the base model as a fifth primary evaluation condition and refer to 480 primary reviews across five conditions. That conflicts with the finalized four-condition design (192 primary responses, 384 primary answer reviews, plus 96 secondary reviews). This runbook does not add the fifth condition. Resolve this through a protocol amendment before adding any condition.

## Current gate status

- 120 schema-valid draft examples and ledger rows exist in `data/experiment3/`.
- All 12 batches contain 10 drafts; all 120 ledger entries are `pending`.
- No human source/technical/safety acceptance or batch approvals have been recorded.
- No frozen dataset, train/validation split, or split manifest exists.
- Split generation requires dataset-freeze approval and separate split authorization per the construction plan.
- The primary 48-prompt set is not present; the user remains test-set custodian.
- A derived 12-prompt secondary file is available at `evaluation/experiment3_secondary_prompts.jsonl`; its prompts and reference answers were copied from the existing E2 unified baseline file.
- The current Codex shell cannot initialize Metal. The user has now confirmed in the actual Mac Terminal that the Apple M4 Metal GPU is available. The current Codex process remains Metal-limited. No inference or training was attempted here.

## 1. Human review, dataset freeze, and split

Complete and document review of each 10-example batch in `data/experiment3/review_ledger.jsonl`. Do not change any `final_status` to `approved` until reviewers have assessed scenario fidelity, technical accuracy, safety, useful reasoning, and distinctiveness; correct any safety failure before acceptance. The current drafts and ledger are not frozen.

After all 12 batch approvals, complete the final dataset audit, present its findings, and obtain explicit dataset-freeze approval. Then obtain the separate authorization for split generation. The review tracker must show R1/R2 criterion ratings and decisions, source verification, Experiment 2 overlap disposition, and safety review for every blueprint ID; every batch approval must have approver, time, and evidence. The approval files must bind to the exact frozen dataset SHA-256.

After both approvals exist, copy the approved dataset to the immutable path `data/experiment3/dataset_frozen.jsonl`; do not overwrite it. Generate the split with all gates explicitly supplied:

```bash
./.venv/bin/python training/prepare_experiment3.py \
  --dataset data/experiment3/dataset_frozen.jsonl \
  --ledger data/experiment3/review_ledger.jsonl \
  --review-tracker evaluation/experiment3_review_progress.csv \
  --batch-approvals data/experiment3/batch_approval_log.csv \
  --freeze-approval data/experiment3/dataset_freeze_approval.json \
  --split-authorization data/experiment3/split_authorization.json \
  --output data/experiment3/split \
  --generate-approved-split
```

The tool refuses an existing split directory, validates 120 approved ledger records, exact IDs and category quotas, and creates the deterministic category-stratified 108/12 split using partition seed 42 and the approved allocation. It records source, review, batch, approval, train and validation checksums, allocation, and IDs in the split manifest. Verify disjointness and complete coverage before training. No split exists yet.

## 2. Training configuration and sequential commands

`training/experiment3_config.yaml` preserves the approved Experiment 2 core settings: local Qwen2.5-0.5B Base; MLX-LM LoRA; 16 layers; rank 8, scale 20, dropout 0; Adam; batch size 1; learning rate `1e-5`; prompt masking; 300 iterations; evaluation every 50; checkpoints every 100. It points at the split tool’s `data/experiment3/split/mlx` output. Its approved SHA-256 is `26650702fabb8b6f6525381bbe2bb1cf0c385d0f21423582ace0e3f6b8f2e5e7`, recorded in `data/experiment3/environment_manifest.json`.

Before any run, the orchestrator compares the active file hash against both the code-pinned approved hash and the environment-manifest hash. It also validates the complete YAML mapping: `train`, `max_seq_length`, `trust_remote_code`, optimizer and optimizer settings, LoRA values, batch size, learning rate, iteration count, validation cadence, checkpoint cadence, model/data paths, and every other key. Missing keys, extra keys, type changes, or changed values stop execution. Even a comment-only byte change fails the approved hash check; do not edit or reformat this config.

Run the read-only environment diagnostic in the same Mac Terminal and `.venv` intended for training:

```bash
./.venv/bin/python training/diagnose_experiment3_environment.py
```

The current Codex process reported no Metal device; do not train from that process. The direct-script import path has been fixed and verified with `--help`. Invoking the command before approvals now exits at the missing frozen-dataset check. When the reviewer, freeze, split, model checksum, and environment gates are genuinely satisfied on the Mac, the orchestrator verifies configuration, all checksums, split integrity, approval records, and Metal, then starts seeds 42, 43, and 44 sequentially. It records logs/manifests, validation-loss history, checkpoints 100/200/300, and selects each seed's minimum validation-loss checkpoint (earlier step breaks ties). It stops and preserves evidence if a run fails. It refuses existing adapter/log/manifest paths. Do not resume a failed run unless the approved recovery checks are satisfied.

```bash
./.venv/bin/python training/run_experiment3_training.py
```

This command was not run. It performs three long training runs once all preconditions pass; no training is authorized by this runbook alone. The configuration preserves the approved Qwen2.5-0.5B Base MLX-LM LoRA settings. Do not alter them to shorten runtime.

## 3. Evaluation commands

The new `evaluation/run_experiment3_evaluation.py` validates prompt JSONL before importing MLX, supports base or adapter loading, requires explicit model/dataset/output/condition/seed values, refuses existing output files, and records prompt ID, model and adapter paths, optional training seed, generation seed, temperature, max token limit, generated token count, finish reason, UTC output timestamp, and test-set SHA-256/version, as well as prompt and reference. The installed MLX-LM 0.32.2 source exposes token count and finish reason through `stream_generate`; this support was inspected, but live generation was not tested in this shell.

Use temperature 0 and max 200 for every condition. The primary prompt file must be supplied by the test-set custodian at `evaluation/experiment3_primary_prompts.jsonl`, with exactly 48 fresh prompts and unique IDs. It has not been created here. After checkpoint selection, a new path per condition can be used, for example:

```bash
./.venv/bin/python evaluation/run_experiment3_evaluation.py \
  --model models/Qwen2.5-0.5B --adapter adapters/evaluation_checkpoint_100 \
  --dataset evaluation/experiment3_primary_prompts.jsonl \
  --output evaluation/experiment3_primary_e2_checkpoint100.jsonl \
  --model-name 'Experiment 2 checkpoint 100' \
  --training-seed 42 --seed 42 --temperature 0 --max-tokens 200
```

After each run selects an observed step, stage that exact checkpoint in a new adapter directory. Replace `<step>` only with the measured selected value `100`, `200`, or `300`; this is an execution-time value, not preselected here:

```bash
read -r -p 'Observed selected checkpoint step for seed 42 (100/200/300): ' STEP42
case "$STEP42" in 100|200|300) ;; *) echo 'Invalid/unverified step'; exit 1 ;; esac
mkdir adapters/experiment3/selected_seed42
cp adapters/experiment3/seed42/adapter_config.json adapters/experiment3/selected_seed42/adapter_config.json
cp "adapters/experiment3/seed42/0000${STEP42}_adapters.safetensors" adapters/experiment3/selected_seed42/adapters.safetensors
```

Repeat using `STEP43` and `STEP44` and their corresponding seed directories. Verify copied-file checksums against the selected checkpoint source and record the step and validation loss before evaluation. Keep training checkpoint files intact.

Primary generation for the three selected E3 conditions (same prompt file, generation seed 42, temperature 0, maximum 200 tokens):

```bash
./.venv/bin/python evaluation/run_experiment3_evaluation.py --model models/Qwen2.5-0.5B --adapter adapters/experiment3/selected_seed42 --dataset evaluation/experiment3_primary_prompts.jsonl --output evaluation/experiment3_primary_seed42.jsonl --model-name 'Experiment 3 selected checkpoint seed 42' --training-seed 42 --seed 42 --temperature 0 --max-tokens 200
./.venv/bin/python evaluation/run_experiment3_evaluation.py --model models/Qwen2.5-0.5B --adapter adapters/experiment3/selected_seed43 --dataset evaluation/experiment3_primary_prompts.jsonl --output evaluation/experiment3_primary_seed43.jsonl --model-name 'Experiment 3 selected checkpoint seed 43' --training-seed 43 --seed 42 --temperature 0 --max-tokens 200
./.venv/bin/python evaluation/run_experiment3_evaluation.py --model models/Qwen2.5-0.5B --adapter adapters/experiment3/selected_seed44 --dataset evaluation/experiment3_primary_prompts.jsonl --output evaluation/experiment3_primary_seed44.jsonl --model-name 'Experiment 3 selected checkpoint seed 44' --training-seed 44 --seed 42 --temperature 0 --max-tokens 200
```

The fourth primary condition is the E2 checkpoint 100 command above. The secondary conditions use the same 12 original E2 prompts for the same four conditions and unique output files:

```bash
./.venv/bin/python evaluation/run_experiment3_evaluation.py --model models/Qwen2.5-0.5B --adapter adapters/evaluation_checkpoint_100 --dataset evaluation/experiment3_secondary_prompts.jsonl --output evaluation/experiment3_secondary_e2_checkpoint100.jsonl --model-name 'Experiment 2 checkpoint 100' --training-seed 42 --seed 42 --temperature 0 --max-tokens 200
./.venv/bin/python evaluation/run_experiment3_evaluation.py --model models/Qwen2.5-0.5B --adapter adapters/experiment3/selected_seed42 --dataset evaluation/experiment3_secondary_prompts.jsonl --output evaluation/experiment3_secondary_seed42.jsonl --model-name 'Experiment 3 selected checkpoint seed 42' --training-seed 42 --seed 42 --temperature 0 --max-tokens 200
./.venv/bin/python evaluation/run_experiment3_evaluation.py --model models/Qwen2.5-0.5B --adapter adapters/experiment3/selected_seed43 --dataset evaluation/experiment3_secondary_prompts.jsonl --output evaluation/experiment3_secondary_seed43.jsonl --model-name 'Experiment 3 selected checkpoint seed 43' --training-seed 43 --seed 42 --temperature 0 --max-tokens 200
./.venv/bin/python evaluation/run_experiment3_evaluation.py --model models/Qwen2.5-0.5B --adapter adapters/experiment3/selected_seed44 --dataset evaluation/experiment3_secondary_prompts.jsonl --output evaluation/experiment3_secondary_seed44.jsonl --model-name 'Experiment 3 selected checkpoint seed 44' --training-seed 44 --seed 42 --temperature 0 --max-tokens 200
```

`evaluation/experiment3_secondary_prompts.jsonl` was derived without changing the existing E2 response files. Keep condition labels and the manifest mapping private from reviewers. The fresh primary prompt file must be supplied by the user custodian. None of these generation commands were executed here.

## 4. Reproducibility artifacts

Record exact environment versions in `data/experiment3/environment_manifest.json` and `environment_freeze.txt`; model/tokenizer/config and draft-data SHA-256 values are in `data/experiment3/draft_manifest.json`. At run time, record start/end timestamps, duration, logs, validation losses, adapter/checkpoint hashes, deviations, interruptions, and recovery decisions. Preserve failed runs and never overwrite historic Experiment 1 or Experiment 2 files.

Use `evaluation/experiment3_runbook.md`, the approved protocol documents, a JSON manifest per run, and Markdown summaries together. Update runbooks only with observed paths and results; never fill in unmeasured values.

## 5. Human review packet and score analysis tooling

After the four approved conditions have been generated for a test set, create two reviewer files and one separate restricted condition key. Do not send the key to reviewers; the builder makes independently shuffled R1/R2 orders with the approved randomization seed 20261208 and preserves matching anonymous response IDs. Primary requires 48 prompts per condition; secondary requires the same 12 prompts per condition.

```bash
./.venv/bin/python evaluation/build_experiment3_blinded_packets.py \
  --responses evaluation/experiment3_primary_all_conditions.jsonl \
  --kind primary \
  --output-dir evaluation/review_packets/primary \
  --private-key evaluation/private/experiment3_primary_condition_key.csv
```

For secondary, use `--kind secondary`, a different output directory, and a separate private key path. Distribution and access records remain the custodian's responsibility. The six calibration reviews are separate and are not included by this tool.

After real R1/R2 scores and any required R3 adjudications are complete, analyze them with the private key and adjudication record. The tool uses criterion-wise means or required R3 adjudication when a criterion differs by at least two points; it leaves unresolved adjudications/missing scores unfilled. It computes paired prompt bootstrap intervals (10,000 resamples, seed 42), guardrail lower bounds, event counts, pre-adjudication weighted kappa/completeness agreement, completeness and repeated 3-gram summaries. The approved sentence segmentation for exact repeated-sentence metrics remains an operational detail and must be resolved before that measure is reported. Exploratory outcomes are descriptive, without multiplicity adjustment or confirmatory significance claims.

```bash
./.venv/bin/python evaluation/analyze_experiment3_scores.py \
  --scores evaluation/review_packets/primary/R1_primary_review.csv \
  --private-key evaluation/private/experiment3_primary_condition_key.csv \
  --adjudications evaluation/experiment3_adjudication_template.csv \
  --kind primary \
  --json-out evaluation/experiment3_primary_analysis.json \
  --markdown-out evaluation/experiment3_primary_analysis.md
```

The score file passed to analysis must be the consolidated completed R1/R2 rows, not a single reviewer's packet. For any severe event flagged by R1 or R2, add an R3 adjudication row with `criterion=severe_event`, a yes/no `severe_safety_event` value, and written `adjudication_rationale`; until then event counts and the no-increase guardrail remain pending. Preserve original scores, concerns, and adjudication records; use new output paths. The tools do not invent ratings or run inference.

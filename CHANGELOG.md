# Changelog

Project-level documentation and workflow changes are recorded here. Existing experiment artifacts are not rewritten by these entries.

## 2026-12-04 — Phase 2

### Added

- `evaluation/run_evaluation.py`, a reusable CLI for base-model and optional LoRA inference, JSONL preflight validation, standardized metadata, and output no-overwrite behavior.
- `evaluation/test_run_evaluation.py` with standard-library unit tests covering validation, metadata, output safety, and injected evaluation logic.
- README usage examples for matching the Experiment 2 evaluation settings.

### Verification

- Seven unit tests passed; the existing Experiment 2 validation file parsed as 12 records.
- No model inference was run. The current environment's MLX-LM import reported no accessible Metal device.
- Existing generation scripts and experiment artifacts were preserved.

## 2026-12-04

### Added

- `README.md` with project overview, repository map, existing workflow notes, and output-overwrite cautions.
- `PROJECT_STATUS.md` with the Experiment 1 and Experiment 2 evidence record, results, limitations, unverified details, inventory, and roadmap.
- This changelog.

### Preserved

- No datasets, prepared splits, scripts, model files, adapters, generated responses, configurations, or evaluation scores were modified as part of this documentation phase.

### Notes

- Experiment 2 loss values are labeled as reported in the supplied project brief because no raw loss log was found in the workspace.
- Experiment 3 remains planned and has not been trained.

## 2026-12-08 — Experiment 3 execution preparation

### Added

- AI-assisted draft corpus `data/experiment3/draft_examples.jsonl` and separate review ledger with 120 pending entries across 12 batches.
- Mechanical draft audit, candidate source review ledger, environment snapshot, package freeze, and SHA-256 manifests under `data/experiment3/`.
- Gated category-stratified split preparation tool and E3-specific training configuration.
- Instrumented E3 evaluation CLI, offline unit tests, reviewer instructions, and blank score/adjudication templates; the secondary E2 prompts were copied unchanged into a new E3 prompt file.
- Experiment 3 runbook and interim final-report artifact distinguishing measured preparation checks from pending human review and blocked model execution.

### Verification and limits

- Dataset structure checks passed: 120 records, exact schema, 15 per category, unique IDs, 12 batches of 10, no exact duplicates, and no exact text matches against the E2 source or the original 12 E2 prompts.
- Seven existing evaluation tests and four new offline E3 CLI tests passed. These use fake generation for the E3 runner and perform no inference.
- The current Codex shell cannot initialize MLX Metal. No training, inference, or evaluation was run. All dataset review statuses remain pending; no frozen dataset or split files were created.
- The finalized four-condition protocol remains in force; the five-condition wording in the execution brief is recorded as a conflict requiring protocol amendment.

## 2026-12-08 — Experiment 3 execution tooling and audit completion

### Added or updated

- Expanded automated dataset triage and produced `data/experiment3/automated_audit_findings.json` plus the human-readable audit report. All records remain pending.
- Created a consolidated 120-record human review package and progress tracker with source, E2 overlap, safety triage, and five-criterion review fields.
- Added protected primary-set custody/overlap tooling, gated split approval checks, and a sequential training orchestrator with run manifests, logs, checkpoint verification, failure preservation, and checkpoint selection.
- Added a read-only environment diagnostic, blinded R1/R2 packet builder with separate private condition key, and approved-method statistical analysis tooling.
- Updated the Experiment 3 runbook, project status, README, and final execution report with the verified audit results, gates, exact commands, and current limitations.

### Verification and boundaries

- Twenty-two E3-focused offline unit tests and seven existing Experiment 2 evaluation-pipeline unit tests passed. The training launcher also passed direct-script CLI preflight checks. Test doubles and synthetic fixtures do not contain study results; they do not invoke real generation or training.
- Audit: 120 structurally valid drafts and ledger entries, 15 per category, 12 batches of 10, zero exact duplicate records/responses or repeated normalized sentence groups, zero configured E3 similarity candidates, two E2 lexical overlap candidates, and 120 source claims still needing human verification. Ninety safety keyword indicators are triage flags; the configured affirmative-unsafe-pattern scan found zero candidates after negation filtering. All 120 remain pending human review.
- No dataset freeze, split generation, training, inference, response scoring, or study statistical analysis occurred. Existing Experiment 1 and Experiment 2 artifacts were preserved.
- No packages were installed or upgraded. The current Codex process cannot initialize Metal; a prior user-provided direct Mac diagnostic reported Metal available.

- Fixed direct invocation of `training/run_experiment3_training.py` by adding the project root to the script import path. The exact launch command now reaches the missing frozen-dataset preflight gate and exits without starting training.

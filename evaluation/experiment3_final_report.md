# Experiment 3 — Execution Status and Handoff Report

**Report date:** 2026-12-08  
**Status:** Execution preparation and offline tooling are complete to the extent possible without protected test prompts, independent human review, explicit dataset approvals, and a Metal-capable execution session. The study itself is not complete. No model inference, training, or study evaluation was performed in this work.

## 1. Approved research design

The protocol remains authoritative: Qwen2.5-0.5B Base; MLX-LM LoRA; 120 reviewed examples across eight categories; deterministic category-stratified 108/12 split with partition seed 42 and the approved allocation; three sequential training seeds (42, 43, 44); checkpoint selection by lowest validation loss among steps 100/200/300, earlier step breaking ties. The primary test set is 48 fresh custodian-held prompts and the secondary set is the original 12 Experiment 2 prompts.

There are exactly four primary and secondary conditions: Experiment 2 checkpoint 100 plus one validation-selected checkpoint for each Experiment 3 seed. Temperature is 0 and maximum output is 200 tokens. A fifth base-model condition appears in the execution attachment and conflicts with the finalized four-condition protocol. It was not added. A formal protocol amendment would be needed to change this.

The approved primary outcome is the troubleshooting/clarity composite, with a +0.5 practical-effect target. Accuracy and safety guardrails require the one-sided 95% lower confidence bound for paired differences to be at least -0.25, and severe unsafe-event counts must not increase. Bootstrap intervals use 10,000 resamples and seed 42. Other outcomes remain exploratory, without multiplicity adjustment or confirmatory significance claims.

## 2. Dataset state and automated audit

The artifacts under `data/experiment3/` contain AI-assisted **drafts**, not an approved dataset:

- `draft_examples.jsonl`: 120 records, the Experiment 2 schema (`instruction`, `input`, `output`), 15 per category, in 12 batches of 10.
- `review_ledger.jsonl`: 120 entries; every `final_status` remains `pending`.
- `source_review_ledger.csv`: candidate source/claim traceability records; sources have not been human verified.
- `dataset_freeze_approval_template.json` and `split_authorization_template.json`: pending templates, not approvals.

The automated audit is documented in `data/experiment3/automated_audit_report.md` and its machine-readable findings in `data/experiment3/automated_audit_findings.json`. It found:

| Check | Observed result |
|---|---:|
| Draft / ledger / blueprint rows | 120 / 120 / 120 |
| Category quotas and batch sizes | 15/category; 12 batches × 10 |
| Structural errors | 0 |
| Exact duplicate records / responses | 0 / 0 |
| Repeated normalized sentence groups | 0 |
| Repeated overlapping 3-gram rate | Mean 0.0021; maximum 0.0351; 120 scored |
| E3 response-similarity candidates at configured thresholds | 0 |
| E2 lexical-overlap candidates | 2 (SW-012, ACC-012), for human disposition |
| Blueprint keyword-coverage flags | 0 |
| Human-verified source claims | 0 of 120 |
| Missing source URL / claim review pending | 42 without a URL; all 120 still require claim verification |
| Potentially unsafe affirmative recommendation matches | 0 after sentence-level negation filtering |
| Safety-related keyword indicators | 90, all contextual human-review flags rather than findings of unsafe advice |
| Primary test-set overlap | Not checked; protected prompts were not supplied |

These lexical checks do not establish semantic distinctness, technical accuracy, source support, safety, or test-set isolation. The two E2 candidates and all source, safety-context, technical-accuracy, fidelity, and semantic-distinctness decisions remain for human review. No record was approved based on automation.

## 3. Review materials and human gates

The consolidated draft review package is `evaluation/experiment3_review_package.md`; the progress tracker is `evaluation/experiment3_review_progress.csv`. They pair every draft with its blueprint scenario, source information, preliminary risks, E2 overlap flags, five acceptance criteria, and R1/R2 review fields. The blank batch approval log has 12 pending batches. Reviewer instructions, scoring template, and adjudication template are also present.

The final 48 fresh test prompts remain under the user's test-set custody and were not created or inspected. `evaluation/experiment3_primary_testset_manifest_template.csv`, `evaluation/experiment3_testset_custody.md`, and `evaluation/audit_experiment3_primary_set.py` provide a separate metadata, custody, and local overlap-check workflow without exposing prompt text in audit findings.

Still required before dataset freeze: two genuine independent reviews of every example against all five acceptance criteria, source claim verification, E2 overlap dispositions, resolution of every safety issue, explicit approval for all 12 batches, final QC, and explicit researcher dataset-freeze approval. Split generation requires a separate authorization bound to the frozen dataset SHA-256. Neither the frozen dataset nor split files exist.

## 4. Engineering and reproducibility

Implemented or completed offline:

- `training/audit_experiment3_dataset.py`: structural, ID/category, exact/normalized duplicate, repeated sentence and overlapping 3-gram, lexical E3/E2 overlap, blueprint-keyword, source-status, and safety-keyword triage. It never approves records.
- `training/prepare_experiment3.py`: deterministic approved category-stratified split, with reviewer tracker, all-batch approval, dataset-freeze, and separate split authorization gates; records source and approval checksums and split membership.
- `training/run_experiment3_training.py`: exact YAML-field/type validation plus comparison to the code-pinned and environment-manifest config SHA-256; environment, model/tokenizer, approval, split-integrity, and Metal preflight; sequential seeds; logs/manifests; validation-history and checkpoint verification; checkpoint selection; preserves failures and stops before later seeds. The approved configuration hash remains `26650702fabb8b6f6525381bbe2bb1cf0c385d0f21423582ace0e3f6b8f2e5e7`.
- `evaluation/run_experiment3_evaluation.py`: validates JSONL inputs, supports base/adapters, records model and generation metadata, token counts and finish reasons when supplied by MLX-LM, and refuses output overwrite.
- `evaluation/build_experiment3_blinded_packets.py`: validates all four conditions and matched prompt IDs, generates anonymous response IDs and independently randomized R1/R2 orders using the approved randomization seed, and writes a separate condition key. This has not been run because generated response files do not exist.
- `evaluation/analyze_experiment3_scores.py`: analyzes genuine ratings only; applies criterion-level adjudication after >=2-point differences; reports missingness without imputation; computes paired prompt bootstrap intervals, guardrails, severe-event counts, quadratic weighted kappa, completeness agreement, completeness, and repeated 3-gram summaries. The exact repeated-sentence measure remains pending the approved operational sentence-segmentation rule. No actual scores were analyzed.
- `training/diagnose_experiment3_environment.py`: read-only environment/model/device diagnostic.

The exact local package versions and artifact hashes are recorded in `data/experiment3/environment_manifest.json`, `environment_freeze.txt`, and `draft_manifest.json`. Environment metadata: Python 3.13.7 arm64, macOS 15.6, MLX 0.32.5, MLX-LM 0.32.2; the user-reported hardware is Apple M4 with 16 GB unified memory. The current Codex command process cannot initialize MLX Metal (`No Metal device available`). The user has now rerun the diagnostic from the actual Mac Terminal and confirmed Python 3.13.7 arm64, MLX 0.32.5, MLX-LM 0.32.2, the Apple M4, and a Metal GPU. The direct training command initially failed because of its package import; that launcher issue was fixed. A subsequent direct-script invocation exited at the expected missing frozen-dataset gate, before training or Metal preflight. No dependency was installed or changed. No Git repository metadata exists in this workspace.

## 5. Verification performed

- Six targeted training-configuration tests passed: approved values and SHA-256; modified, missing, and unexpected values; byte-level changes; and environment-manifest hash mismatch. Python compilation and direct-script `--help` checks passed. The broader suite was not rerun during this config-only update because some integration tests create temporary split fixtures; no split preparation was run in this audit.
- The synthetic tests do not contain or represent experimental model responses, reviewer ratings, training measurements, or study outcomes.
- No training, inference, fresh prompt creation, split generation, real score analysis, or experiment evaluation occurred.

## 6. Remaining work and exact execution path

1. R1/R2 and the user/test-set custodian must complete the human-review and custody tasks listed above. Reviewer identities, availability, access permissions, calibration materials, and documented source verification remain operational prerequisites.
2. After each batch approval and final dataset-freeze approval, obtain separate split authorization. Only then run the gated split command in the runbook.
3. The user has verified Metal from the actual Mac Terminal using `./.venv/bin/python training/diagnose_experiment3_environment.py`. The Codex-shell Metal limitation is separate from that local result.
4. Only after all gates and local preflight pass, the user may run `./.venv/bin/python training/run_experiment3_training.py`. This starts seeds 42, 43, and 44 sequentially and stops on a failed run. It was not run here.
5. The user/custodian must supply the isolated, frozen 48-prompt set. Then generate the four approved conditions on both the primary and secondary sets using the commands in `evaluation/experiment3_runbook.md`.
6. Generate blinded packets, complete six calibration reviews and independent R1/R2 scoring, perform required R3 adjudications, and run the analysis tool on the genuine completed records.
7. Update this report with observed artifacts, results, deviations, and limitations after those operations. Do not claim significance for exploratory outcomes.

## 7. Current outcomes

The hypothesis is untested. Dataset approval/freeze: **no**. Split generated: **no**. Training runs completed: **0 of 3**. Experiment 3 inference/evaluation completed: **no**. Human ratings/adjudications: **none**. The project is prepared for human review and later gated execution, but the experiment is not complete.

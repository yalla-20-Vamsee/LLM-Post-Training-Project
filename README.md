# LLM Post-Training Research Project

This project studies whether higher-quality, more diverse, and better-structured technical-support examples can improve a small language model’s troubleshooting, clarity, completeness, accuracy, and safety.

## Research question and model

The experiments use **Qwen2.5-0.5B Base** and **LoRA fine-tuning with MLX-LM** on Apple Silicon. The recorded local setup is an Apple M4 Mac with 16 GB unified memory. Model weights, adapters, local datasets, and protected evaluation material are intentionally excluded from this public source repository.

## Experiments and current findings

### Experiment 1 — proof of concept

Experiment 1 used four training examples, one validation example, and 50 LoRA iterations. Its report describes a qualitative test and an operational demonstration of saving and loading an adapter. It does not establish reliable generalization or a measured quality improvement.

### Experiment 2 — initial dataset and comparison

Experiment 2 used a 120-example technical-support dataset, a deterministic 108/12 train/validation split, and one LoRA training run. Baseline and checkpoint 100 were compared on the same 12 validation prompts with temperature 0 and a 200-token maximum.

The final unified human-approved totals were **103/240 for the baseline** and **118/240 for LoRA checkpoint 100** (+15 points, or +6.25 percentage points). This is a descriptive result from 12 prompts and one training run; it is not evidence of statistical significance or broad capability improvement. The project also retains earlier historical score artifacts (102/240 and 117/240); those artifacts are distinct and were not overwritten or silently reconciled with the later unified evaluation. The public report explains the difference.

### Experiment 3 — approved protocol, execution pending

Experiment 3 asks whether structured, diverse, quality-reviewed technical-support examples improve troubleshooting and clarity while preserving accuracy and safety. Its approved design specifies:

- 120 examples across eight categories, 15 per category;
- a deterministic, category-stratified 108/12 split with **partition seed 42** and an approved category allocation;
- three independent MLX-LM LoRA training runs using training seeds **42, 43, and 44**, executed sequentially;
- checkpoint selection by lowest validation loss among iterations 100, 200, and 300, with the earlier checkpoint breaking ties;
- 48 fresh primary evaluation prompts and the original 12 Experiment 2 prompts as a secondary set.

The scenario blueprint, construction plan, approved research protocol, runbook, and offline preparation/evaluation tools are documented here. **Experiment 3 training, inference, and model evaluation have not occurred.** No frozen dataset or split is present in this project copy. The researcher reports that R1 and R2 completed independent reviews; the tracker in the available project files still shows pending decisions, so the completed assessments and any required R3 adjudications must be recorded and reconciled before dataset freeze. No dataset-freeze or split-generation authorization is recorded here.

Automated checks are triage only. In particular, safety keyword flags are not confirmed safety failures, and lexical overlap candidates are not semantic overlap decisions. Human source verification, documented review dispositions, adjudication where required, batch approvals, and the final freeze/split gates remain to be reconciled with the project records.

## Evaluation and research safeguards

- Experiment 2 human rubric scores are kept distinct from automated analysis; its final report separates measured totals from interpretation.
- Experiment 3 specifies blinded independent review, third-reviewer adjudication for approved cases, completeness labels separate from rubric scores, and a primary troubleshooting/clarity outcome.
- The Experiment 3 plan specifies paired analysis, percentile bootstrap confidence intervals, guardrails for accuracy and safety, and separate reporting of severe unsafe events.
- Dataset and model integrity use SHA-256 checksums, configuration verification, run manifests, validation/checkpoint verification, and immutable preservation of failed runs and historical results.
- Primary evaluation prompts are custodian-held and are not included in this repository. Review ledgers, draft examples, and protected response/score files are excluded as well.
- Do not interpret a successful unit test or mechanical dataset audit as evidence that model training, inference, or evaluation has occurred, or as a substitute for human review.

## Repository layout

```text
.
├── evaluation/   # Public research reports, protocols, runbooks, safe tooling, and tests
├── training/     # Preparation/audit/training source, approved YAML configurations, and tests
├── README.md
├── PROJECT_STATUS.md
└── CHANGELOG.md
```

The local working project also contains files deliberately omitted from this public repository: `data/`, `models/`, and `adapters/`; generated Experiment 2 prompts, responses, and score sheets; Experiment 3 draft examples and review records; and private test-set materials. The root `.gitignore` excludes these classes of files, but every proposed commit must still be reviewed before publication.

## Environment and setup

The recorded local environment used Python 3.13.7, MLX 0.32.5, and MLX-LM 0.32.2 on macOS 15.6 arm64. The project does not include a dependency lockfile or a virtual environment. For an Apple Silicon development machine, create a local environment and install MLX/MLX-LM versions appropriate to the macOS and Python versions; this public repository does not install packages or download model weights automatically.

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install "mlx==0.32.5" "mlx-lm==0.32.2" "PyYAML==6.0.4"
```

Place any separately obtained, license-compliant Qwen2.5-0.5B Base files in the expected local `models/Qwen2.5-0.5B/` path. Keep weights, adapters, datasets, reviewer records, and protected evaluation files out of Git. Training and inference require the approved human gates and a Metal-capable local runtime; no such operation is part of setup.

## Offline tests

The source-level tests use local fixtures and do not require model weights, data files, training, or inference. From the project root, run:

```bash
python -m unittest \
  training.test_audit_experiment3_dataset \
  training.test_prepare_experiment3 \
  training.test_run_experiment3_training \
  evaluation.test_run_evaluation \
  evaluation.test_run_experiment3_evaluation \
  evaluation.test_build_experiment3_blinded_packets \
  evaluation.test_analyze_experiment3_scores -v
```

## Further reading

- [Project status and historical evidence](PROJECT_STATUS.md)
- [Experiment 2 final report](evaluation/experiment2_final_report.md)
- [Experiment 3 research proposal](evaluation/experiment3_research_proposal.md)
- [Experiment 3 dataset design](evaluation/experiment3_dataset_design.md)
- [Experiment 3 evaluation plan](evaluation/experiment3_evaluation_plan.md)
- [Experiment 3 dataset construction plan](evaluation/experiment3_dataset_construction_plan.md)
- [Experiment 3 scenario blueprint](evaluation/experiment3_scenario_blueprint.md)
- [Experiment 3 runbook](evaluation/experiment3_runbook.md)

## License and data notice

No project-wide software license is declared in this repository. Model and dataset licenses remain with their respective owners and are not changed by this project. Do not infer permission to redistribute excluded datasets, weights, evaluation prompts, responses, or reviewer records from the presence of the source code or reports.

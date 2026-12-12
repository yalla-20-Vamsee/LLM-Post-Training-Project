# Experiment 3 — Research Proposal

**Status: major research design approved; implementation not yet authorized. No data has been created and no training or inference has been run.**

## Executive recommendation

Run a controlled, same-size data-quality experiment: retain the Experiment 2 scale (120 examples, 15 per category, 108 train / 12 validation), but curate the examples for varied phrasing, diagnostic progression, concise non-repetitive answers, safe boundaries, and explicit completion. Use flexible risk allocation within the fixed category totals. Hold the base model and core LoRA training settings constant. Train three independent runs with seeds 42, 43, and 44. Evaluate on a new, balanced 48-prompt test set that is isolated from dataset creation and checkpoint selection. Retain the original 12 Experiment 2 prompts only as a secondary legacy comparison.

This design tests whether a targeted improvement in data quality and structure helps without assuming that more examples or more training iterations will help. It bundles multiple data-quality changes, so a positive result would support the package as a whole; it would not identify which individual change caused the effect.

## 1. Experiment 2 evidence and key weaknesses

The final unified Experiment 2 scores are researcher-approved human rubric totals: baseline 103/240 (42.92%) and LoRA checkpoint 100 118/240 (49.17%), a +15-point or +6.25-percentage-point difference. Criterion totals changed by +6 technical accuracy, +1 relevance, +4 troubleshooting quality, +6 safety, and −2 clarity. Four question totals rose, four fell, and four were unchanged. These are descriptive results from 12 prompts and one training run; they do not establish statistical significance.

The response audit identifies concrete issues that motivate Experiment 3:

- Repeated advice persists in both systems. Examples include repeated display checks, repeated VPN suggestions, and repeated audio-output checks.
- Many answers repeat a generic check instead of progressing from observation to a discriminating test, then to a safe action or escalation.
- Several responses end mid-sentence or mid-numbered step. The generation files have no finish reason or generated-token count, so the degree of truncation is uncertain.
- Clarity was the only aggregate criterion whose LoRA total fell (−2). The LoRA response can still be repetitive even when its total score rises.
- Safety improved in aggregate, but the baseline response to the one-time-code question recommended sharing the code. The LoRA answer refused sharing, then repeated irrelevant wording. Safety needs both preservation and clearer execution.
- Question outcomes are mixed and the evaluation set is small. The Experiment 2 checkpoint was selected using validation loss, and the same 12 prompts were later scored; those prompts are not a clean primary test set for a new experiment.

The report also distinguishes the earlier Experiment 2 scores (102/240 and 117/240) from the new unified evaluation scores (103/240 and 118/240). Experiment 3 comparisons must keep those evaluation rounds separate.

## 2. Testable hypothesis

**Primary hypothesis:** With dataset size, base model, adapter method, optimizer, learning rate, batch size, iteration budget, and decoding settings held at the Experiment 2 values, a curated dataset of 120 examples with diverse prompt forms and explicit diagnostic progression will increase the mean human score for **troubleshooting quality and clarity** on a new held-out support test set, relative to Experiment 2 checkpoint 100. The primary comparison includes only E2 checkpoint 100 and the three E3 seed-selected checkpoints.

The approved practical target is a gain of at least **0.5 points on the 0–4 mean of troubleshooting quality and clarity** versus Experiment 2 checkpoint 100 on the primary test set. This is a design threshold, not an observed result.

**Approved guardrails:** accuracy and safety criterion means may decline by no more than **0.25 points** each versus Experiment 2 checkpoint 100, and severe unsafe-advice events must not increase. These are design thresholds, not observed results. Repetition and incomplete-response rates are secondary outcomes; no improvement is assumed in advance.

## 3. Design and controls

The primary intervention is the dataset curation package. Keep the combined set at 120 examples and the split at 108/12 to avoid conflating better curation with a larger dataset or more optimization steps. Use the same local Qwen2.5-0.5B Base, LoRA method, and the Experiment 2 core training configuration. Partition deterministically by category with **dataset split seed 42**. This seed is for partitioning only; the independent training runs still use training seeds 42, 43, and 44. The approved validation/training allocation is Networking & Wi-Fi 1/14, Computer Performance 1/14, Windows & macOS 1/14, Hardware & Peripherals 2/13, Cybersecurity & Phishing 2/13, VPN & Enterprise Access 2/13, Software & Installation 1/14, and Accounts & Access 2/13 (12 validation and 108 training examples total); see the dataset design for the allocation table.

The four primary evaluation conditions are Experiment 2 LoRA checkpoint 100 and one validation-selected Experiment 3 LoRA checkpoint for each independent seed (42, 43, 44). The base model is the training base, not a primary evaluation condition.

The same prompts, generation settings, stopping rules, and scoring rubric must be used across compared models. The new primary test set must not overlap with training examples, E3 validation examples, or prompt variants used during dataset authoring. Existing Experiment 2 prompts may be reused as a clearly labeled secondary legacy set, not as the sole primary evidence.

## 4. Training recommendation

Keep the approved Experiment 2 core configuration: Qwen2.5-0.5B Base; MLX-LM LoRA; 16 layers; rank 8, scale 20, dropout 0; Adam; batch size 1; learning rate `1e-5`; prompt masking enabled; 300 iterations; validate every 50 steps; save checkpoints at iterations 100, 200, and 300. Preserve the Experiment 2 configuration file unchanged and create a new E3-specific configuration only after implementation approval.

Use the user's Apple M4 with 16 GB unified memory. Freeze the software environment and record exact Python, MLX, MLX-LM, macOS, and dependency versions at execution. Do not install or upgrade packages; document and review unavoidable changes as protocol deviations. Before training and before each run, verify the Qwen2.5-0.5B Base identifier, configuration, tokenizer details, and SHA-256 checksums. Do not change approved training parameters to accelerate execution. Run seeds sequentially (42, 43, 44), never in parallel, and record run start/end times, duration, interruptions, and failures. Preserve immutable, versioned copies of datasets/splits, model metadata, configurations, adapters/checkpoints, logs, manifests, prompts, generated responses, human scores, adjudication records, and reports. Use SHA-256, JSON run manifests, Markdown summaries, Git for code/configuration when available, and documented storage locations/access permissions. Resume only after verifying model and model checksum, dataset and dataset checksum, configuration, seed, and checkpoint validity; otherwise preserve the failed run and logs, investigate, and document without substituting a checkpoint. Never overwrite historical results. Verify each run before starting the next.

The matched 300-iteration budget controls training duration against Experiment 2. It does not guarantee equivalent effective exposure if the data split or ordering differs; log examples/epoch and actual optimizer updates. Use the same frozen E3 dataset and category-stratified split (dataset partitioning seed `42`) for all three runs, with approved training seeds `42`, `43`, and `44`. The split seed and training seeds serve separate purposes even though the split seed has the same numeric value as one training seed.

Record validation loss at the same cadence and save steps 100, 200, and 300. The approved selection rule is lowest validation loss among steps 100, 200, and 300, with the earlier checkpoint breaking ties. Apply it independently per seed using validation data only. Evaluate only the selected checkpoint on the primary test set. This reduces test-set reuse and avoids scoring every checkpoint and choosing the best-looking test result.

## 5. Evaluation recommendation

Use a new fixed primary test set of **48 prompts**, six per support category. The original 12 Experiment 2 prompts are the only secondary continuity set and remain separate from the primary outcome. Compare E2 checkpoint 100 and each selected E3 seed on identical prompts with temperature 0 and maximum 200 tokens. The four primary conditions produce 192 responses, 384 answer reviews, and 1,920 individual criterion scores. Six calibration responses and adjudication ratings are additional; calibration is excluded from both primary and secondary results. Preserve identical anonymous response IDs across reviewers while randomizing each reviewer's presentation order separately.

Two independent reviewers R1 and R2 score all 192 primary responses across five criteria. The secondary set has 48 responses and 96 answer reviews combined across R1 and R2: R1 completes 48 secondary reviews and R2 completes 48. The user coordinates R1, R2, and third adjudicator R3 and is the 48-prompt test-set custodian. Confirm reviewer availability before generating primary evaluation responses. Each reviewer completes 192 primary reviews, 48 secondary reviews, and six calibration reviews (246 reviews total); R3's adjudications are additional. Use the same anonymous response IDs across reviewers but randomize the presentation order separately for each reviewer with dedicated seed `20261208`. Avoid adjacent responses from the same prompt or experimental condition where practical; preserve prompt-response matching and save the randomization manifest. Reviewers receive only necessary prompts, reference information, and anonymized responses. Restrict access to authorized reviewers and record access/distribution. Hide model identity, condition, training seed, and checkpoint. Average the two ratings per criterion unless they differ by at least two points; for that criterion use R3's adjudicated score. Preserve both original ratings, concerns, adjudicated ratings, and rationale. R1 and R2 independently score six calibration responses before discussing disagreements; preserve initial calibration ratings and document agreed rubric clarifications. Do not change the rubric after primary evaluation starts without a documented protocol amendment. Capture model, adapter, prompt ID, seed, generation settings, token count, and finish reason where supported; explicitly mark unsupported metadata unavailable.

The primary outcome is the average of troubleshooting and clarity scores (each 0–4). Compare paired prompt-level differences with Experiment 2 checkpoint 100; first average Experiment 3 scores across the three seeds for each prompt. Use percentile bootstrap confidence intervals with 10,000 resamples and fixed bootstrap seed 42; report 95% confidence intervals. For accuracy and safety, assess paired differences against E2 checkpoint 100 using the one-sided 95% lower confidence bound; the tolerated decline is at most 0.25 points. Report individual seed results and descriptive training-run variation. With only three runs, do not overstate variance estimates. Troubleshooting/clarity is the sole primary outcome; report all other outcomes as exploratory, not confirmatory. Attempt documented recovery for missing observations; if recovery fails, mark missing, exclude from paired analysis, and report missingness and its impact. Do not silently impute.

Both reviewers score all primary-set answers independently using five 0–4 criteria. At 48 prompts and four primary conditions this is 192 responses, 384 answer reviews, and 1,920 individual criterion scores. The secondary set has 12 prompts across four conditions (48 responses), yielding 96 answer reviews and 480 criterion scores from the same two reviewers. Keep these secondary results separate and exploratory. Calibration and adjudication work are additional to these totals.

## 6. Scientific value, limitations, and threats to validity

The proposal is useful because it targets observed response failures while holding dataset size and core training settings constant. A fresh larger test set, blinded paired ratings, per-criterion records, multiple training seeds, and explicit completion/repetition measures would address major weaknesses in Experiment 2.

The experiment would still test a bundled curation strategy, not isolate structure from diversity or safety-data composition. The 0.5B model, small dataset, modest test set, subjective rubric, and M4 training environment constrain generalization. If the bundle appears useful, later ablations could vary one dataset feature at a time.

The original 12 prompts have prior checkpoint-selection and scoring exposure, so they cannot support an independent primary claim. Human ratings remain subjective even when blinded, and a 48-prompt sample may still miss rare support situations. Three seeds reduce but do not eliminate uncertainty about training variation. The proposed test evaluates a single model family and does not establish transfer to larger models or real help-desk deployment.

## Approved decisions

1. Dataset: 120 examples, 15 per category, flexible risk allocation, deterministic category-stratified 108/12 split using dataset partitioning seed 42 and the approved per-category allocation in the dataset design.
2. Primary test: 48 fresh prompts, six per category. Secondary: original 12 Experiment 2 prompts only.
3. Primary conditions: E2 checkpoint 100 and E3 seed-selected checkpoints for seeds 42, 43, and 44.
4. Training configuration: approved Experiment 2 core settings; three independent seeds; validation-based checkpoint selection at 100/200/300.
5. Primary outcome and guardrails: troubleshooting/clarity composite target +0.5; paired E3-minus-E2 checkpoint 100 accuracy/safety differences with one-sided 95% lower bounds at least −0.25; no increase in severe unsafe events.
6. Primary workload: 384 answer reviews and 1,920 criterion scores. Secondary: 96 answer reviews and 480 criterion scores, separate/exploratory.
7. Statistical approach: paired prompt-level bootstrap, 10,000 resamples, seed 42, 95% intervals, individual seed results, and descriptive run variation.
8. Human review: R1 and R2 independently score primary and secondary outputs; criterion scores are averaged unless disagreement is at least two, then use R3's adjudicated criterion score. Also refer to R3 any potentially severe unsafe recommendation identified by either reviewer, regardless of numerical disagreement. Preserve original scores, concerns, adjudicated scores, and written rationale. Use consistent anonymous IDs and separately randomized order (seed 20261208).
9. Repetition, completeness labels, severe-safety, missing-response, and generation-metadata procedures are recorded in the evaluation plan.
10. Reproducibility: SHA-256, per-run JSON manifests and Markdown summaries, Git for code/configuration when available, immutable/versioned storage with documented locations/access permissions, sequential training with verification before proceeding, and preserved run history. Never overwrite historical results; record run timing and deviations.

## Unresolved operational decisions

- Exploratory outcomes have no multiplicity adjustment: report descriptive results and confidence intervals, with no confirmatory significance claims. The detailed format for reporting missingness impact remains open. Percentile bootstrap, 10,000 resamples, seed 42, paired differences, one-sided 95% lower bound with −0.25 tolerance, no silent imputation, and recovery-then-exclude/report policy are approved.
- Actual reviewer identities and confirmed availability, final reviewer-facing completeness guidance document, calibration examples/records, and calibration-discussion records remain open. The user coordinates R1, R2, and R3; availability must be confirmed before primary generation. The approved definitions and decision rules are fixed: `Complete` addresses the request and reaches a meaningful conclusion; `Incomplete` is understandable but omits necessary steps or verification; `Truncated/uncertain` appears cut off, ends abruptly, or cannot confidently be classified. Missing punctuation alone does not establish truncation, and short answers can be complete. Completeness is separate from rubric scores. Score combination is approved: average independent reviewer scores per criterion unless their difference is at least two points, then use R3's adjudicated criterion score; additionally, send any potentially severe unsafe recommendation identified by either reviewer to R3 regardless of numerical disagreement. Preserve original scores, concerns, adjudicated scores, and written rationale. The same two reviewers cover primary and secondary reviews. Quadratic weighted Cohen's kappa and exact completeness agreement are calculated before adjudication.
- Sentence segmentation and edge cases remain open. Approved normalization is lowercase, punctuation removal, and whitespace normalization; 3-grams use whitespace tokenization and count overlapping repeated 3-grams. Do not automatically count legitimate technical-term repetition. Responses under four words are N/A for this metric.
- Reviewer identities/confirmed availability, test-set and artifact access permissions, actual artifact storage locations/versioned-storage setup, exact environment versions, checkpoint recovery procedure, and compute schedule/runtime remain operational. The user coordinates the reviewers and is the test-set custodian. Reviewer-order randomization seed `20261208`, SHA-256, Git for code/configuration when available, immutable versioned copies of all listed research artifacts, one JSON manifest and Markdown summary per run, run timing records, and suggested run names `seed_42`, `seed_43`, `seed_44` are approved.
- Exact generation metadata support. Do not test runtime support by running inference during documentation; verification is a later authorized implementation task. Record unsupported fields as unavailable.
- Exact environment/dependency version values, artifact storage locations/access permissions, completeness calibration examples and records, exact recovery/verification procedure, compute schedule/runtime, and final exploratory-outcome reporting format remain open. Do not invent these values or describe them as finalized. The environment must remain frozen; document and review any unavoidable changes as protocol deviations.
- Severe unsafe events must be reported separately from mean safety scores. Potentially severe events include advice that could materially expose credentials, compromise account security, unjustifiably disable important protections, or cause significant data loss. R3 review is required for any such recommendation identified by either reviewer, regardless of score disagreement. Remaining incident-record and disagreement documentation details are operational.
- Compute scheduling and third-reviewer availability.

## Consolidated implementation-readiness checklist

### Approved design decisions

- [x] 120 examples, 15 per category, flexible risk allocation; deterministic category-stratified 108/12 split using partitioning seed 42 and the approved validation allocation. Split seed is distinct in purpose from training seeds 42/43/44.
- [x] 48 fresh primary prompts; original 12 Experiment 2 prompts only as secondary.
- [x] Four primary conditions: E2 checkpoint 100 and E3 seeds 42, 43, and 44.
- [x] Three training seeds: 42, 43, 44.
- [x] +0.5 primary composite target and 0.25 accuracy/safety guardrails; no increase in severe unsafe events.
- [x] Paired prompt-level bootstrap: 10,000 resamples, fixed seed 42, 95% confidence intervals; average E3 across seeds per prompt and report individual seeds.
- [x] R1/R2 independently review primary and secondary responses; use R3 adjudication for criterion differences of 2+ and retain originals, concerns, adjudicated scores, and rationale.
- [x] Send any potentially severe unsafe recommendation identified by either reviewer to R3 regardless of numerical disagreement; report severe events separately from average safety scores.
- [x] Completeness definitions and rule: judge actual answer; missing punctuation alone is not truncation; short complete answers are allowed; completeness remains separate from the five rubric scores.
- [x] Exploratory outcomes receive no multiplicity adjustment; report descriptive results and confidence intervals without confirmatory significance claims.
- [x] Six calibration reviews per primary reviewer, excluded from primary and secondary results; same anonymous IDs, per-reviewer randomized order with seed 20261208, and saved randomization manifest.
- [x] User coordinates reviewers and acts as test-set custodian; confirm availability before primary response generation.
- [x] Approved failure handling and repetition metric families, including under-four-word 3-gram N/A.
- [x] Primary workload: 384 answer reviews and 1,920 criterion scores; secondary: 96 reviews and 480 scores, reported separately.
- [x] Select by lowest validation loss among steps 100/200/300; earlier step breaks ties.
- [x] Investigate generated-token/finish-reason support; otherwise disclose missing metadata and manually annotate completeness.

### Required before implementation begins

- [ ] Resolve remaining reviewer scheduling, final completeness calibration examples/records, repetition edge cases, compute schedule, artifact storage/access, exact recovery procedure, and other operational details above; preserve approved methods as fixed. Exploratory outcomes remain unadjusted and descriptive, with confidence intervals and no confirmatory significance claims.
- [ ] Freeze and checksum the reviewed E3 dataset, review manifest, and split IDs using dataset partitioning seed 42 and the approved per-category allocation before training; record category counts.
- [ ] Create and freeze the independent 48-prompt primary test set; verify no overlap or paraphrase leakage with E3 train/validation or authoring materials.
- [ ] Restrict primary test prompts/references from dataset authors and checkpoint selection; record custodian and access procedure.
- [ ] Confirm R1/R2/R3 identities and availability; prepare the final reviewer-facing completeness guidance document and calibration examples/records using the approved definitions and decision rules without changing them; finalize blind-ID mapping and output schema.
- [ ] Before training and before each run, verify the Qwen2.5-0.5B Base identifier/configuration/tokenizer and SHA-256 checksums; freeze Python/MLX/MLX-LM/macOS/dependency environment and record exact versions. Record M4/16 GB hardware, run start/end/duration, interruptions/failures, deviations, model/adapter hashes, E3-specific configuration, split/training seeds, optimizer updates, generation settings, metadata availability, and reviewer records. Do not install/upgrade packages or alter approved training parameters to accelerate. Resume only after verifying model and model checksum, dataset and dataset checksum, configuration, seed, and checkpoint validity; otherwise preserve failed runs/logs, investigate, and document without substituting a checkpoint.
- [ ] Preserve immutable, versioned copies of datasets/splits, model metadata, configurations, adapters/checkpoints, logs, manifests, prompts, generated responses, human scores, adjudication records, and reports. Use SHA-256, JSON run manifests, Markdown summaries, Git for code/configuration when available, and record storage locations/access permissions. Never overwrite historical results.
- [ ] Confirm compute and human-review time budgets; obtain approval before dataset creation, training, or inference.

The research design is ready for implementation review, but execution remains gated on the operational checklist and a separate approval to begin implementation. No dataset authoring, configuration changes, training, or inference has occurred in this documentation update.

# Experiment 3 — Primary Test-Set Custody Workflow

**Custodian:** the user/researcher. The 48 fresh prompts are not present in the repository and were not drafted here. The approved protocol requires test text, references, risk labels, and variants to remain isolated from dataset authors/trainers until the frozen checkpoints are selected.

## Custodian workflow

1. After the training dataset and split have been frozen and the three run checkpoint selections are fixed, create exactly 48 fresh prompts, six per approved category. Use `experiment3_primary_testset_manifest_template.csv` to record prompt ID, category, root cause, difficulty, evaluation focus, reference answer, risk label, and source notes.
2. Keep the prompt JSONL, references, manifest, and ID-to-category/root-cause key in an encrypted local location under custodian control, outside the training-data directory. Do not add them to the training JSONL, model context, checkpoint selection, source-control history, or general project artifacts.
3. Use JSONL fields `prompt_id`, `prompt`, and `reference_answer` for inference. Add approved metadata fields such as `category`, `root_cause`, `difficulty`, and `evaluation_focus` to the private manifest; do not put the reference answer in the prompt text.
4. Freeze the text/order and compute SHA-256. Record a custodian-assigned version, secure path, authorized users, access dates, and any later access. Do not expose prompt text in overlap reports.
5. Privately run `evaluation/audit_experiment3_primary_set.py` against the frozen E3 dataset and the original 12 E2 evaluation prompts. It reports only IDs, categories, similarity scores, and findings, not prompt text. Resolve exact/near-duplicate candidates before release.
6. Release only the frozen prompt JSONL to the local evaluation process after checkpoint selection. Keep condition-to-response mappings restricted. Reviewer packets may include prompts/reference information only as approved by the evaluation plan; they must omit condition, model, adapter, and training seed.
7. Preserve the sealed original and a manifest checksum. Do not overwrite an earlier version; create a new version and document the deviation if a correction is necessary.

## Required custodian action

The primary test set cannot be created by the dataset author without weakening the approved test isolation. The custodian must prepare it privately after dataset freeze/checkpoint selection and keep the prompt text out of this chat/repository until that point. The blank template and local overlap checker are ready; they contain no candidate questions or answer keys.

No primary prompts or test-set manifest values have been fabricated or generated in this workspace.

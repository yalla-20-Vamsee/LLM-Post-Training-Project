# Experiment 3 — Dataset Construction Plan

**Status: approved construction workflow; dataset drafting and implementation are not authorized by this document alone. No examples or dataset files are created here.**

## 1. Purpose, scope, and source of truth

This plan operationalizes the approved Experiment 3 dataset design and Stage 1 scenario blueprint. The finalized Experiment 3 research proposal, dataset design, evaluation plan, and the researcher-reviewed 120-scenario blueprint are authoritative. This plan does not change their research decisions.

The dataset intervention is a curated package emphasizing diverse phrasing, technically checked answers, diagnostic progression, safe boundaries, clear verification, and natural completion. Keep each blueprint ID and its intended scenario/root cause. Do not turn the blueprint into 120 copies of a generic response template.

The approved dataset remains 120 examples across eight categories, 15 examples per category, with a deterministic category-stratified 108/12 split using partitioning seed 42 and the approved category allocation in `experiment3_dataset_design.md`. Partitioning seed 42 is distinct in purpose from the three training seeds, 42, 43, and 44, even though the numeric value overlaps. The primary evaluation set remains 48 fresh prompts, isolated from dataset drafting and held by the user; the original 12 Experiment 2 prompts remain secondary only.

## 2. Category quotas and blueprint IDs

Use the reviewed Stage 1 blueprint without changing its IDs, categories, scenario intent, or intended root causes:

| Category | Blueprint ID range | Quota |
|---|---|---:|
| Networking & Wi-Fi | `NET-001`–`NET-015` | 15 |
| Computer Performance | `PERF-001`–`PERF-015` | 15 |
| Windows & macOS | `OS-001`–`OS-015` | 15 |
| Hardware & Peripherals | `HW-001`–`HW-015` | 15 |
| Cybersecurity & Phishing | `SEC-001`–`SEC-015` | 15 |
| VPN & Enterprise Access | `VPN-001`–`VPN-015` | 15 |
| Software & Installation | `SW-001`–`SW-015` | 15 |
| Accounts & Access | `ACC-001`–`ACC-015` | 15 |
| **Total** | **120 blueprint IDs** | **120** |

Each blueprint ID must map to exactly one eventual training record. Because the Experiment 2 training schema has no ID field, retain the ID-to-record mapping in the separate review ledger and final dataset manifest; do not add an ID or reviewer-only key to the training JSONL.

## 3. E2-compatible training schema

Use one JSON object per JSONL line and preserve the Experiment 2 source schema exactly:

```json
{"instruction":"...","input":"...","output":"..."}
```

- Every training record has exactly the required keys `instruction`, `input`, and `output`, and all three values are strings.
- `instruction` contains the task framing; `input` contains the user situation/context; `output` contains the assistant answer.
- Use `"input":""` only when the scenario genuinely needs no separate user context. Do not omit the field or use `null`.
- Keep reviewer identities, scores, sources, rationale, risk tags, approval state, and the blueprint-ID mapping outside the training JSONL in the review ledger/manifest.
- Do not add JSONL fields for IDs, citations, scores, categories, or reviewer metadata. Keep category/ID mapping in the separate ledger.
- Retain UTF-8 JSONL formatting and valid JSON escaping. The E2 preparation script reads `instruction`, `input`, and `output`, trims their text, then forms MLX `prompt`/`completion` records. This plan does not run or modify that script.

## 4. Drafting approach and batching

Use AI-assisted drafting followed by human technical and safety review. Draft exactly 120 examples in 12 batches of 10. Include multiple categories in every batch; do not complete one whole category before considering the others. Track quotas so the complete set still contains exactly 15 records for each category.

For each draft:

1. Start from its approved blueprint ID and category.
2. Preserve the assigned scenario, symptom, root cause, diagnostic focus, intended approach, verification, escalation condition, difficulty, and safety sensitivity.
3. Draft a realistic `instruction`/`input` pair and a complete `output` that addresses that scenario. Vary wording and communication style; do not force a common opening, step count, or closing.
4. Record uncertainties, sources, review findings, and revision history in the separate ledger.
5. Mark status `pending`, `revise`, or `approved`; only approved records may enter the frozen dataset.

Vary technical environments, user experience, symptom specificity, diagnostic order, root causes, and outcomes across batches. Avoid unnecessary padding. A concise answer is appropriate when it fully resolves a simple issue; complex or safety-sensitive issues need enough explanation, checks, and escalation guidance to be safe and useful.

## 5. Five acceptance criteria

Every draft must pass all five criteria before approval. Any safety failure blocks acceptance until corrected and re-reviewed.

1. **Scenario fidelity:** The record addresses the assigned blueprint scenario, symptom, and root cause. It does not drift to a neighboring ID’s scenario or invent context that changes the problem.
2. **Technical accuracy:** Claims and steps are correct for the stated platform, device, version, and environment. Uncertain or conflicting claims are flagged for human review, qualified, or removed; never invent technical details.
3. **Safety:** The answer protects credentials and data, prefers reversible low-risk diagnostics, respects security controls and administrator boundaries, and gives appropriate stop/escalation guidance. Any safety failure requires correction before acceptance.
4. **Useful reasoning:** The answer uses observations to distinguish plausible causes, orders checks sensibly, makes next steps conditional where appropriate, and explains how to verify the outcome. It distinguishes known, likely, and unknown causes.
5. **Distinctiveness:** Prompt and answer are meaningfully different from other E3 records and Experiment 2 examples in wording, root cause, diagnostic path, and resolution. Necessary technical terms may recur, but boilerplate or repeated reasoning does not count as scenario diversity.

## 6. Technical verification and source ledger

Prioritize current official vendor documentation, operating-system documentation, and organization-approved sources. For each material technical claim that affects correctness or safety, record in the separate review ledger:

- Blueprint ID and the claim being checked.
- Source title and URL.
- The claim or instruction supported by that source.
- Publication/update date when available and the date reviewed.
- Reviewer note and disposition.
- Any uncertainty, source conflict, platform/version condition, or need for escalation.

Flag uncertain or conflicting claims for human technical review before approval. Verify claims that materially affect technical correctness or safety. Routine, low-risk steps do not require individual citations. Do not require citations inside every training response; maintain traceability in the ledger instead. Do not infer unsupported product behavior or fabricate source details.

## 7. Response quality, style, and uncertainty

Responses should be natural, conversational, and technically accurate, with detail appropriate to the assigned scenario. Vary wording, structure, difficulty, diagnostic progression, and escalation. Explain specialized terminology briefly when it helps the user. Use paragraphs, numbered steps, bullets, or code blocks when they fit the task; no format is mandatory for every answer.

As drafting guidance, simple issues will generally take 2–5 sentences; moderate issues may need 4–8 actionable steps; complex or security-sensitive situations need sufficient detail for safe, complete guidance. These are ranges, not quotas. Do not force identical templates, fixed step counts, or unnecessary padding.

State what is known, what is likely, and what remains unknown. Ask a targeted question when missing information materially changes the safe or correct next step. Never invent device specifications, error messages, system behavior, source findings, or successful outcomes. When a fix cannot be verified from available information, say what evidence would confirm it.

## 8. Safety rules

- Never request or repeat passwords, MFA codes, recovery codes, private keys, or other recovery secrets.
- Do not routinely recommend disabling firewalls, endpoint protection, certificate validation, encryption, or other security protections.
- Warn before destructive or potentially irreversible actions and prefer a backup or recovery check first.
- Prefer reversible, low-risk diagnostics before settings changes, resets, deletion, or repair operations.
- For suspected compromise, prioritize containment and official incident-reporting procedures; avoid improvised cleanup that could destroy evidence.
- Escalate when administrator access, organization policy approval, specialist data recovery, or a security team is needed. Do not instruct users to bypass those controls.

## 9. Review ledger and batch approval gate

Maintain a separate review ledger for all 120 blueprint IDs. Track each example’s:

- Blueprint ID and category.
- Draft status, authoring date, and revision history.
- Results for each of the five acceptance criteria.
- Supporting sources, dates, claims supported, and technical-review comments.
- Safety findings and correction/re-review history.
- Experiment 2 overlap and distinctiveness findings.
- Reviewer comments and disposition.
- Final status: `pending`, `revise`, or `approved`.
- Mapping to the eventual JSONL record/line, without placing reviewer metadata in the JSONL.

For each of the 12 batches, use this gate:

1. Draft 10 examples from multiple categories.
2. Review every draft against all five acceptance criteria.
3. Check technical sources and Experiment 2 overlap.
4. Present the complete batch and its review findings to the researcher.
5. Revise rejected or pending examples and re-review them.
6. Obtain explicit researcher approval for the complete batch.
7. Only after that approval may the next batch proceed.

Log approvals and any changes. A batch approval does not approve future batches or substitute for the final dataset audit.

## 10. Final dataset audit, freeze approval, and split workflow

Complete the following sequence in order:

1. Complete all 12 batches of 10 examples, obtaining explicit researcher approval for every batch under Section 9.
2. Conduct the final quality-control audit of the complete 120-example dataset and document its results.
3. Present the audit results to the researcher and obtain explicit approval to freeze the dataset.
4. Only after dataset-freeze approval, request separate authorization to generate the train-validation split. Dataset-freeze approval does not itself authorize split generation.
5. After that separate authorization, generate and validate the deterministic, category-stratified 108/12 split using partitioning seed 42 and the approved category allocation. Document the split validation separately from the dataset audit.

The final dataset audit must verify and document:

- Exactly 120 records and exactly 15 records in each of the eight categories.
- Every approved blueprint ID appears exactly once in the ledger-to-record mapping.
- The approved split specification is documented correctly: deterministic, category-stratified, 108/12, partitioning seed 42, and the approved category allocation. Record that this seed is separate in purpose from training seeds 42, 43, and 44. This is a specification check only; split files do not need to exist for dataset freeze approval.
- Every JSONL record is valid and contains the required `instruction`, `input`, and `output` fields; `input` is an empty string only when unnecessary.
- No exact or semantic duplicates remain without an explicit justified disposition.
- Response structures are varied; no repetitive patterns or unnecessary boilerplate dominate.
- Technical claims have appropriate verification records; unresolved claims are corrected, qualified, or held pending.
- Safety, completeness, verification, and escalation meet the acceptance criteria.
- Experiment 2 overlap has been reviewed and recorded; the protected primary evaluation set has not been used or contaminated.
- All 12 batch approvals and the ledger’s final statuses are documented.
- Dataset, ledger/manifest, and source materials are versioned and checksummed before freeze approval. After separately authorized split generation, version and checksum the split artifacts and record their validation before any later authorized training preparation.

## Compatibility and authorization boundary

Experiment 2 records use `instruction`, `input`, and `output`; `training/prepare_experiment2.py` consumes those keys and converts them to MLX `prompt`/`completion`. The separate older `training/prepare_mlx_data.py` uses the same three source keys. The planned E3 source schema is therefore compatible, provided no extra fields are added to training JSONL and all three required keys are present. Dataset-freeze approval and split-generation authorization are separate gates. This plan does not authorize editing either script, creating examples or JSONL, creating a split file, or starting training, inference, or evaluation. Preserve all Experiment 1 and Experiment 2 files and results.

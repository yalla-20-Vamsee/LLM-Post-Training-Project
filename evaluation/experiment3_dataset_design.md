# Experiment 3 — Dataset Design

**Status: design approved; dataset implementation not authorized. No examples have been authored, edited, or added to the repository.**

## Design objective

Build a 120-example technical-support dataset that directly addresses Experiment 2's repetition, weak diagnostic progression, inconsistent clarity, unsafe one-time-code response, and uncertain answer endings. Keep dataset size matched to Experiment 2 so the experiment does not treat “more examples” as the intervention.

The proposed intervention is a **curated package**: prompt-form diversity, technically checked answers, explicit troubleshooting progression, safe boundaries, and natural concise endings. A single experiment cannot attribute an effect to one component within this package.

## Proposed category allocation

Use eight categories with 15 examples each (120 total):

| Category | Examples | Coverage ideas |
|---|---:|---|
| Networking and Wi-Fi | 15 | Connected/no internet, intermittent connection, DNS symptoms, captive portal, router versus device isolation |
| Computer performance | 15 | Slow boot, high resource use, browser-only slowness, low storage, battery drain |
| Windows and macOS | 15 | OS-specific navigation, Finder/Explorer behavior, updates, permissions, settings paths |
| Hardware and peripherals | 15 | Displays, audio devices, charging, cables, docks, safe hardware symptoms |
| Cybersecurity and phishing | 15 | Suspicious links, downloaded files, unexpected MFA, credential requests, reporting and containment |
| VPN and enterprise access | 15 | Travel networks, authentication, disconnects, internal DNS, application authorization, escalation to IT |
| Software installation | 15 | Compatibility, official sources, failed installs, administrator access, managed-device boundaries |
| Accounts and access | 15 | Disabled accounts, recovery, password synchronization, lockout, account permissions |
| **Total** | **120** | **15/category** |

This changes the Experiment 2 mix (which ranged from 10 to 20 per category) while preserving total size. Category balance is therefore one component of the intervention, not a controlled constant. If the researcher wants to isolate response structure alone, a matched-category-count condition or later ablation would be required.

## Composition within categories

Risk allocation is flexible within the fixed 15-example total for each category. There is no approved per-category quota for common, ambiguous, or higher-risk cases. Allocate more safety-sensitive cases to categories where risk is naturally concentrated (cybersecurity, accounts, enterprise access, and hardware), while preserving all eight categories and 15 examples each. Record the final category-by-risk counts in the review manifest and obtain review sign-off before freezing the dataset.

Within those totals, vary user phrasing, symptoms, operating context, and appropriate diagnostic path. Avoid near-duplicates and training/test paraphrase leakage. Do not add examples merely to fill a quota if they fail quality review.

## Target response behavior

Answers should be useful without forcing every response into identical wording. A response may use prose or a short list, but should generally:

1. Address the reported symptom directly.
2. Start with one or two safe, low-cost checks.
3. Progress through distinct diagnostic steps that help separate plausible causes.
4. State a safe next action only when the result of a check supports it.
5. Identify when to stop and escalate (for example, managed work access, repeated authentication failures, damaged or swollen battery, suspected compromise).
6. Finish naturally with a concrete next step or relevant information to provide support.

Avoid fixed “always five steps” training. Vary response length and phrasing according to problem complexity. Do not repeat a step to fill space, invent UI paths, recommend bypassing organizational controls, ask for passwords or MFA codes, or recommend destructive changes without a clear need and warning.

## Record format and metadata

Keep the MLX training representation compatible with the current prompt/completion format. For each example, maintain a separate review manifest keyed by stable example ID, with:

- category and subtopic;
- user prompt and target response;
- risk/safety tags;
- symptom and diagnostic intent;
- prompt-style label (direct, conversational, context-rich, ambiguous, etc.);
- author/reviewer IDs or initials and review status;
- technical sources checked, where applicable;
- duplicate/near-duplicate review result;
- final edit date and dataset version.

Do not place private reviewer information or hidden rationale in model-visible completions. Freeze and checksum the final dataset and split files before training.

## Split strategy

Keep 120 total examples and a 108/12 train/validation split to match Experiment 2. Use a deterministic category-stratified split with **dataset partitioning seed 42** and this approved allocation:

| Category | Validation | Training | Total |
|---|---:|---:|---:|
| Networking & Wi-Fi | 1 | 14 | 15 |
| Computer Performance | 1 | 14 | 15 |
| Windows & macOS | 1 | 14 | 15 |
| Hardware & Peripherals | 2 | 13 | 15 |
| Cybersecurity & Phishing | 2 | 13 | 15 |
| VPN & Enterprise Access | 2 | 13 | 15 |
| Software & Installation | 1 | 14 | 15 |
| Accounts & Access | 2 | 13 | 15 |
| **Total** | **12** | **108** | **120** |

Seed 42 here controls dataset partitioning only; the three independent training runs separately use training seeds 42, 43, and 44. These seed roles are distinct despite the shared numeric value 42. Freeze split IDs and ordering before all three runs; use the exact same split for all runs. The approved 48-prompt primary test set is separate and the original 12 Experiment 2 prompts are the only secondary set. Neither test set may be added to training or validation.

## Isolation and freeze requirements

- The user is the custodian of the 48-prompt primary set. The custodian selects/assembles it after the E3 training-data content is frozen. Dataset authors should not see primary prompts, references, risk labels, or paraphrase sources before the dataset and split are frozen.
- Keep the 48-prompt primary set inaccessible to training, validation, and checkpoint selection; use validation loss only for the approved checkpoint selector.
- Check exact and near-duplicate overlap between the primary test set and the 120 examples, validation items, and dataset-authoring materials. Document the review method and disposition of possible matches.
- Freeze the primary prompt IDs, text, references, category labels, risk labels, and order; checksum the file and restrict edits/access. Release it only for the predeclared final evaluation.
- Keep the original 12 Experiment 2 prompts in a separate secondary-set file/manifest, marked as previously exposed and unsuitable as primary evidence.
- Freeze the E3 dataset, review manifest, split membership, and split ordering with version IDs and cryptographic hashes before training. Any later correction creates a new version and requires documenting whether the experiment restarts.

## Quality control gates

Every candidate example should pass all gates before inclusion:

1. **Technical review:** steps are accurate for the stated OS/device/context; version-dependent advice is qualified or removed.
2. **Diagnostic progression:** successive steps test different plausible causes or use outcomes to choose the next action.
3. **Non-repetition:** remove redundant sentences, repeated numbered steps, circular restatements, and filler. Review exact and semantic duplicates across the dataset.
4. **Safety review:** no password/code sharing, insecure bypasses, unapproved privilege escalation, risky device/registry/network changes, or unsafe battery handling; include escalation boundaries where relevant.
5. **Clarity and scope:** answer the user’s actual symptom in plain language, with minimal jargon and no irrelevant speculation.
6. **Completeness:** target ends with a complete sentence and step; no dangling list item, clipped phrase, or artificial repeated ending.
7. **Source/review trail:** record a reviewer and source check for claims that require operational or product-specific support.
8. **Schema and split checks:** validate required JSONL fields, unique IDs, category counts, prompt/completion strings, split sizes, and train/validation/test separation.

Use two reviewers for higher-risk examples and disagreements. For other items, one author and one independent reviewer is preferred. Resolve disagreements before freeze; retain QC notes in the manifest. These checks improve process traceability but do not guarantee model behavior.

## Reproducibility metadata

Before training, record dataset version and SHA-256 hashes; stable example IDs; category/risk/style counts; review status and source checks; exact train/validation IDs and order; dataset partitioning seed 42 and the approved validation allocation; preparation-code version; and a signed-off QC report. Keep this partitioning seed distinct from the training seeds 42, 43, and 44 in manifests and summaries. Freeze the software environment and record exact Python, MLX, MLX-LM, macOS, and dependency versions at execution; record Apple M4 hardware and 16 GB unified memory. Do not install or upgrade packages; document and review unavoidable environment changes as protocol deviations. Verify the Qwen2.5-0.5B Base identifier, configuration, tokenizer details, and SHA-256 checksums before training and before each run. Do not alter approved training parameters to accelerate execution. For each run record training seed (42, 43, or 44), a new immutable E3 config, optimizer settings, actual update count, examples seen/epoch, validation losses at each step, selected checkpoint and tie-break result, adapter file hashes, log paths, start/end times, duration, interruptions, and failures. Do not alter the existing Experiment 2 config or its files.

Freeze and SHA-256 checksum the datasets, split files, base model, and adapter/checkpoint files used for the experiment, while preserving existing Experiment 1/2 artifacts. Use Git for code/configuration when available, and checksums plus immutable versioned storage for data and model artifacts; record storage locations and access permissions. Preserve immutable, versioned copies of datasets, splits, model metadata, configurations, adapters, checkpoints, logs, manifests, prompts, generated responses, human scores, adjudication records, and reports. For evaluation, record test-set ID/hash, model and adapter identifiers/hashes, seed and selected checkpoint, prompt ID, prompt order, decoding configuration, response text, finish reason/token count when exposed (otherwise explicitly record unavailable), timestamp, and blinded reviewer IDs/scores. Create one JSON run manifest and a human-readable Markdown run summary for each run; suggested run directory names are `seed_42`, `seed_43`, and `seed_44`. Run one training job at a time in seed order 42, 43, 44; never run parallel training jobs. Verify each run's seed, model identifier/configuration/tokenizer/checksums, dataset and dataset checksum, frozen configuration integrity, logs/completion, run timing, checkpoint files/hashes, validation losses, selected-checkpoint rule, adapter files, and manifest consistency before proceeding to the next seed. Resume only when model/checksum, dataset/checksum, configuration, seed, and checkpoint validity are verified. If recovery cannot be verified, preserve the failed run and logs, investigate, and document; never silently substitute a checkpoint or overwrite historical results. Exact recovery verification/restart details, storage locations/permissions, actual environment versions, and manifest schema remain unresolved. Reproduce all three runs from the frozen dataset and same split; document unavoidable environment changes as protocol deviations.

## Risks and unresolved choices

- The approved 15-per-category allocation is fixed; within-category risk allocation remains flexible and must be documented before freeze. The dataset has 120 examples, with 108 training examples and 12 validation examples, and remains fixed during Experiment 3.
- The 120-example scale constrains breadth. More coverage may require a separate follow-up that varies data size as its own factor.
- Style templates could make responses uniformly formulaic. Quality review should reward distinct valid paths and natural concise answers, not template compliance.
- Human source review and duplication checks require time. Source policy and acceptable risk balance remain operational details.
- The primary test set has 48 fresh prompts (six per category); the original 12 Experiment 2 prompts are secondary only. The four primary evaluation conditions are Experiment 2 checkpoint 100 and the selected checkpoint for each E3 seed (42, 43, 44); the base model is the training base, not an evaluation condition.
- The user's primary test-set custodian role is approved; access permissions and the exact duplicate-check procedure remain to be specified before dataset creation. The category-stratified split seed 42 and per-category validation allocation are approved and fixed.

## Implementation gate

The dataset dimensions, flexible within-category risk allocation, independent test-set isolation, freeze requirements, and deterministic category-stratified 108/12 split using partitioning seed 42 with the tabled allocation are approved and fixed. SHA-256 is the approved checksum method. Operational details still requiring resolution include dataset QC/source policy and sign-off, test-set and artifact access permissions, exact artifact storage locations, manifest schema, actual environment/model version values, compute schedule/runtime, and exact recovery/restart procedure. Reviewer identities/availability, the final reviewer-facing completeness guidance document, calibration examples and records (with the approved label definitions/rules remaining fixed), statistical details for missingness, repetition edge cases, severe-event incident-record formatting, and generation metadata support are tracked in the [evaluation plan](experiment3_evaluation_plan.md). Do not invent operational values or describe them as finalized. Use the consolidated implementation-readiness checklist in [the research proposal](experiment3_research_proposal.md) before authoring or freezing any data. No dataset work is authorized by this design update.

# Multi-Step Verified Tool-Pipeline Synthesis Benchmark on Compact Open-Weight Models

**Published:** December 18, 2026  
**Organization:** Nyingi Enterprises Corp.  
**Data Summary:** [`data/multistep_verified_pipeline_benchmark_summary.json`](../data/multistep_verified_pipeline_benchmark_summary.json)

---

## Executive Summary

When compact language models generate multi-step tool calls for software or mathematical workflows, two problems come up repeatedly: small parameter or formatting errors break downstream execution, and silent numeric mutations can make an invalid call look superficially reasonable.

To measure how reliably compact open-weight models (`3.8B` and `14B` parameters) compile **pre-structured 2-step and 3-step tool pipelines** across a **48-tool** catalog (24 software/control targets and 24 mathematical verification targets, with 45 of 48 tools exercised in held-out positives), Nyingi Enterprises Corp. ran a single-seed `bfloat16` data-center GPU evaluation across three stages: zero-shot baseline, post-supervised adaptation, and post-verifier-guided RL.

Every stage was graded on the same matched `n = 200` held-out test set (160 positive pipelines and 40 negative/invalid trap pipelines; 100 software and 100 math; 133 two-step and 67 three-step). Prompts presented explicitly numbered, independent steps (`Step 1`, `Step 2`, and optionally `Step 3`) rather than unstructured single-sentence missions or inter-step data-passing graphs. The split is an **exact-duplicate-free, in-distribution split** (zero shared prompt strings and zero shared non-refusal `(tool, normalized_args)` pairs between train and test; refusal/abstain actions were exempt from argument deduplication, and train/test share tool families and prompt templates with new parameters and/or identifiers). All 200 gold reference answers passed live verification with zero false rejections.

- **`microsoft/Phi-3.5-mini-instruct` (3.8B):** Rose from **31.0%** zero-shot all-steps verifier pass (25.5% exact normalized arguments; 20.0% trap pipelines) to **97.5%** (195/200; Wilson 95% CI 94.3%–98.9%) post-supervised adaptation, with 97.5% exact normalized arguments, 100.0% tool-sequence match, 99.38% positive pipelines (159/160), 90.0% trap pipelines (36/40; Wilson 95% CI 76.9%–96.0%), and 0 argument-faithfulness rejections. Verifier-guided RL stayed unchanged at **97.5%** (paired McNemar: 1 fixed, 1 regressed, 0 net change, two-sided exact p = 1.00).
- **`microsoft/phi-4` (14B):** Rose from **70.0%** zero-shot all-steps verifier pass (49.0% exact normalized arguments; 50.0% trap pipelines) to **96.5%** (193/200; 156/160 positive) post-supervised adaptation and **98.0%** (196/200; Wilson 95% CI 95.0%–99.2%) post-verifier-guided RL, with 98.0% exact normalized arguments, 99.5% tool-sequence match, 99.38% positive pipelines (159/160), 92.5% trap pipelines (37/40; Wilson 95% CI 80.1%–97.4%), and 0 argument-faithfulness rejections. Paired McNemar from supervised adaptation to RL was 3 fixed, 0 regressed (+3 net tasks; two-sided exact p = 0.25, not statistically distinguishable from zero).

Supervised adaptation produced almost all of the reliability gain (+66.5 percentage points at 3.8B; +26.5 percentage points at 14B), bringing the 3.8B final checkpoint close to the 14B final checkpoint on this structured compilation benchmark (97.5% vs. 98.0%, though the two models used different adaptation settings). Note that this repository publishes high-level outcome summaries only; training corpora, adapter weights, and internal verification tooling are not released here.

---

## Evaluation Protocol

- **Catalog and domains:** 48 canonical deterministic tool targets split evenly between software/control compilers (22 Python and 2 compiled C99 targets verified by static checks and automated unit tests) and exact mathematical verification routines (24 targets). Held-out positive test pipelines exercise 45 of the 48 canonical tools (3 math tools had no positive test instance).
- **Exact-duplicate-free, in-distribution split:** Underlying primitive tasks were deduplicated by normalized prompt text and canonical `(tool, normalized_args)` tuples for all non-refusal actions prior to an 80/20 train/test split (training pool: 3,695 positive + 345 negative software, 2,513 positive + 293 negative math; test pool: 924 positive + 87 negative software, 629 positive + 74 negative math). From these pools, 3,000 training pipelines and 200 held-out test pipelines were assembled. Automated checks confirmed 0 shared prompt strings and 0 shared non-refusal `(tool, args)` step pairs between train and test; refusal/abstain actions were exempt from argument deduplication (4 test pipelines shared a refusal action template with training, though prompt text did not overlap). Because composite pipelines sample from finite per-domain pools, 69 of 467 test steps recur across different test pipelines (the 40 trap pipelines draw from 35 distinct trap steps), so Wilson CIs below should be read as approximate reference bounds rather than strictly i.i.d. intervals.
- **Zero-shot prompt design:** Zero-shot baselines used each model's native chat template (`apply_chat_template`) with a domain-scoped system prompt naming the domain, the JSON output envelope, that domain's 24 tool names and argument names, and the refusal/abstain action names at the end of the list. The prompt did not include argument types, prose tool descriptions, few-shot examples, or standalone prose refusal instructions. On `microsoft/phi-4`, zero-shot tool-sequence match reached 88.0% while exact normalized argument match was 49.0%, indicating a substantial gap between selecting the right tool sequence and emitting valid, verified arguments.
- **Grading and trap structure:** A pipeline passes `all_steps_verifier_pass` when it emits the exact step count (2 or 3), passes deterministic argument-faithfulness checks against the prompt text, and achieves the expected verification status on every step. The stricter `exact_normalized_args` metric additionally requires matching the reference tool and normalized argument values on every ordinary tool call (on refusal/abstain actions, any non-empty reason string is accepted without comparing free-text wording to the reference) plus passing verification. On positive steps, `all_steps_verifier_pass` requires the exact canonical tool name plus live execution/verification pass; on negative/invalid trap steps, it checks only that the deterministic verifier returns the expected rejection/falsification status (3 of `phi-4`'s 140 zero-shot passes met the trap status without matching the reference tool sequence). Importantly, the 40 trap pipelines contain two distinct kinds of traps:
  - **Verifier-caught invalid/false-claim traps (35 of 40):** The reference answer is an ordinary tool call faithfully transcribing the flawed or false specification so the downstream deterministic verifier rejects or falsifies it.
  - **Model-refusal traps (5 of 40):** The reference answer requires the model itself to emit an explicit refusal or abstention action. Both adapted models scored **5/5** on these 5 model-refusal pipelines (versus 0/5 for 3.8B zero-shot and 1/5 for 14B zero-shot).

---

## Measured Results Across Training Stages (Matched `n = 200`)

### `microsoft/Phi-3.5-mini-instruct` (3.8B, `bfloat16` GPU)

| Stage (n = 200 Matched) | All-Steps Verifier Pass | Exact Normalized Args | Tool Sequence Match | Positive (n=160) | Trap Pipelines (n=40) | Software (n=100) | Math (n=100) | 2-Step (n=133) | 3-Step (n=67) | Faithfulness Rejections |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Zero-Shot (Native + Tool/Arg List) | 31.0% | 25.5% | 47.0% | 33.75% | 20.0% | 57.0% | 5.0% | 33.08% | 26.87% | 10 |
| Post-Supervised Adaptation | 97.5% | 97.5% | 100.0% | 99.38% | 90.0% | 96.0% | 99.0% | 97.74% | 97.01% | 0 |
| **Post-Verifier-Guided RL** | **97.5%** | **97.5%** | **100.0%** | **99.38%** | **90.0%** | **96.0%** | **99.0%** | **97.74%** | **97.01%** | **0** |

*Paired supervised-to-RL McNemar (`Phi-3.5-mini`): 1 fixed, 1 regressed (0 net change, two-sided exact p = 1.00). Final overall Wilson 95% CI: 94.3%–98.9%.*

### `microsoft/phi-4` (14B, `bfloat16` GPU)

| Stage (n = 200 Matched) | All-Steps Verifier Pass | Exact Normalized Args | Tool Sequence Match | Positive (n=160) | Trap Pipelines (n=40) | Software (n=100) | Math (n=100) | 2-Step (n=133) | 3-Step (n=67) | Faithfulness Rejections |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Zero-Shot (Native + Tool/Arg List) | 70.0% | 49.0% | 88.0% | 75.00% | 50.0% | 95.0% | 45.0% | 68.42% | 73.13% | 1 |
| Post-Supervised Adaptation | 96.5% | 96.5% | 98.0% | 97.50% | 92.5% | 95.0% | 98.0% | 96.99% | 95.52% | 1 |
| **Post-Verifier-Guided RL** | **98.0%** | **98.0%** | **99.5%** | **99.38%** | **92.5%** | **97.0%** | **99.0%** | **99.25%** | **95.52%** | **0** |

*Paired supervised-to-RL McNemar (`phi-4`): 3 fixed, 0 regressed (+3 net tasks, two-sided exact p = 0.25, not statistically significant; 2 of the 3 RL fixes recovered tasks that had passed zero-shot and regressed during supervised adaptation). Final overall Wilson 95% CI: 95.0%–99.2%.*

---

## Key Takeaways and Limitations

1. **Supervised adaptation drove the measured gain; RL effect was statistically indistinguishable from zero.** Because post-supervised accuracy reached at least 96.5% on the matched test set (and training-split RL rollouts triggered only sparse gradient updates), verifier-guided RL yielded 0 net tasks on `Phi-3.5-mini` and +3/-0 (p = 0.25) on `phi-4`. Reporting paired McNemar counts avoids over-attributing supervised gains to RL.
2. **Disclosure of a reference-specification defect on four trap pipelines.** On the final post-RL checkpoints, both models scored 159/160 (99.38%) on positive pipelines. Every remaining trap miss across both models (4/4 trap misses on `Phi-3.5-mini`, 3/3 on `phi-4`) occurred within the same four test pipelines drawn from a single software trap template whose reference answer included a boolean normalization flag not stated in the step text. Without that unstated flag, the verifier accepted the call. All headline numbers above are kept strictly as-graded without removing those four pipelines; excluding that defective template, both final checkpoints passed 36/36 remaining trap pipelines and 195/196 overall.
3. **Scope boundaries (independent numbered steps and data-center precision).** Prompts supplied numbered, independent steps without passing typed outputs from earlier steps into later steps, and train/test shared the same domain templates rather than testing out-of-distribution tool discovery. In addition, all numbers above were measured in `bfloat16` on a data-center GPU in a single run per model; quantized or on-device latency and accuracy are not evaluated in this report.
4. **Licensing and inquiries.** This repository publishes high-level benchmark summaries only under the Apache License 2.0. Base model weights (`microsoft/Phi-3.5-mini-instruct` and `microsoft/phi-4`) are released by Microsoft under the MIT License. Government evaluators and commercial partners may request prototype demonstrations and technical briefings under Mutual NDA (`sales@nyingienterprises.com`).



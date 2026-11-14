# LLM usage and evaluation budget — 10 November 2026

This replaces the older 549/69/69 and pre-v0.20 planning numbers for budget purposes.
It covers silver-pair generation, optional pair screening, SFT checkpoint selection,
all requested translation configurations, source-free verbalization and LLM judging.
It does not authorize execution or change the frozen dataset split or runtime configs.

The saved split contains **1,766 train / 221 validation / 221 test judgments**, seed 42,
under `data/nl_packets/theft/v1/splits/`. Their packet assignments and hashes were read
without modification. These are available NL packets, not already accepted SFT pairs.

```text
Train + validation NL -> staged teacher -> candidate silver SRs        once
                     -> optional verbalizer + judge screening
Accepted train pairs -> local SFT -> checkpoints                       GPU work
Validation NL        -> 2 checkpoints + untuned baseline -> V + J       selection
Frozen test NL       -> 22 translation conditions -> V + J             final comparison
```

V denotes source-free verbalization; J compares original NL with the reconstruction.
Loss evaluation during training does not invoke either API. The checkpoint shortlist
uses one fixed direct prompt; both prompt styles are included in the final comparison.
If checkpoint selection also compares both styles, add another validation assessment
round rather than silently using the test set to choose a checkpoint.

## What changed in the evidence

The latest complete staged translation is `runs/development/v20t2di_lo_unpack`:
DeepSeek V4.1 Flash 1017 through the standard `deepinfra/fp8` route, few-shot,
low reasoning only for unpacking, none elsewhere. Both development cases passed
structure, without correction. This is not source-faithfulness acceptance.

| Measured component, two development cases | Calls | Input tokens | Billed output tokens | Thinking within output | Reported inference charge |
| --- | ---: | ---: | ---: | ---: | ---: |
| Staged v0.20 translation | 10 | 120,886 | 98,240 | 58,537 | $0.037213 |
| DeepSeek verbalizer v0.8 | 2 | 42,367 | 4,099 | 0 | $0.005150 |
| Haiku 5.5 judge v0.1 | 2 | 23,550 | 4,224 | 0 | $0.004467 |

The reconstruction pilot is `runs/development/v20t2_recon_ds_judge_haiku55`.
Both verbalizations completed; one judge report failed evidence validation, and the
other had both real findings and false failures. Its charges still count. The prepared
verbalizer v0.9 / judge v0.2 changes have **not** been measured. Their cost is approximated
from this older measured pilot, not presented as a successful new evaluation.

Reasoning is a substantial cost component: the 58,537 thinking tokens are already
included in output_tokens; adding them again would double-count them. The preceding
v0.18 no-reasoning run cost $0.019295 for the same two cases. That is historical context,
not an isolated reasoning ablation: prompts and intermediate outputs also changed.

## Prices used

Public endpoint rates were fetched on 10 November 2026. Values below are USD per
million tokens. They are route-specific, not the lowest headline price on a model page.

| Candidate and route | Uncached input | Output, including billable reasoning | Cache-read input |
| --- | ---: | ---: | ---: |
| DeepSeek V4.1 Flash 1017, `deepinfra/fp8` | $0.098 | $0.294 | $0.00294 |
| Haiku 5.5, `anthropic`, prompts up to 100K | $0.10 | $0.50 | $0.01 |
| Sonnet 5.5, `anthropic` | $2.00 | $10.00 | $0.10 |
| Opus 5.5, `anthropic` | $4.00 | $20.00 | $0.20 |

Sources: OpenRouter's public endpoint catalog for [DeepSeek](https://openrouter.ai/api/v1/models/deepseek/deepseek-v4.1-flash-1017/endpoints),
[Haiku](https://openrouter.ai/api/v1/models/anthropic/claude-haiku-5.5/endpoints),
[Sonnet](https://openrouter.ai/api/v1/models/anthropic/claude-sonnet-5.5/endpoints), and
[Opus](https://openrouter.ai/api/v1/models/anthropic/claude-opus-5.5/endpoints).
Haiku's input/output rates rise to $0.50/$2.50 when prompt length exceeds 100K;
the calculator handles that tier per predicted call. Cache writes, tools, image inputs,
and discounted batch processing are not assumed. All projections below assume no
cache hits, although the observed runs received some input-cache savings.

The DeepSeek snapshot advertises a 51% discount. Removing that discount is a stress
scenario, not a prediction or guaranteed future price. Do not substitute Flex or a
different provider price into a run configured for standard DeepInfra.

## Full translation matrix: 22 final conditions

Each untuned model is compared using direct/staged and zero-shot/few-shot. One selected
SLM is fine-tuned once, then evaluated with direct translation under both prompt styles.
The tuned model is not assumed to undergo two separate training jobs.

| Model / condition family | Final conditions | Model requests per test case | Where translation runs |
| --- | ---: | ---: | --- |
| Qwen3.5-4B, direct/staged x zero/few | 4 | 2 direct + 2 x 5 staged = 12 | Local SLM engine |
| Qwen3.5-9B, same variants | 4 | 12 | Local SLM engine |
| Gemma 4 E4B IT, same variants | 4 | 12 | Local SLM engine |
| Gemma SEA-LION v4.5 E2B IT, same variants | 4 | 12 | Local SLM engine |
| DeepSeek V4.1 Flash, same variants | 4 | 12 | External API |
| One selected tuned SLM, direct x zero/few | 2 | 2 | Local SLM engine |
| **Total** | **22** | **50 local + 12 external** | |

There is no per-token provider bill for local SLM requests; GPU time and electricity
are separate costs, not free compute. At 221 test cases, this means 11,050 local
requests, 2,652 teacher-comparison API requests, and 4,862 final SR outputs to evaluate.
Verbalizing and judging those outputs once adds 9,724 external calls. These are workload
counts, not evidence that the current configurations and context limits can complete
all cases. Invalid outputs stay in the evaluation denominator even if no V/J call is made.

## Complete budget using DeepSeek verbalization and Haiku judgment

| Phase | External requests | Estimated inference spend |
| --- | ---: | ---: |
| Staged teacher for 1,766 training candidates | 8,830 | $38.62 |
| Staged teacher for 221 validation references | 1,105 | $4.99 |
| Optional V + J screening of all 1,987 candidate pairs | 3,974 | $10.75 |
| Two shortlisted checkpoints + untuned baseline on 221 validation cases | 1,326 | $3.72 |
| DeepSeek direct/staged x zero/few on 221 test cases | 2,652 | $13.09 |
| V + J on all 22 x 221 final outputs | 9,724 | $26.15 |
| **Total including all-pair screening** | **27,611** | **$97.31** |
| **Total without all-pair screening** | **23,637** | **$86.57** |

Data generation is charged once and reused for the selected training job. Verbalization
and judging are not repeated at every optimizer update. If all 1,766 pairs were accepted,
effective batch 8 and 3 epochs would imply about 663 optimizer updates; that does not
multiply API costs. Acceptance/rejection, repeated sampling and replacement targets
could add calls and are not known from the two-case pilot.

The base budget assumes the student model has already been selected before checkpoint
assessment. If it must be chosen from all four direct SLM baselines under both prompt
styles, do that on validation: 8 untuned conditions + 2 shortlisted checkpoints = 10
unique validation conditions, reusing the selected untuned baseline. Compared with
the base three-condition shortlist, add 3,094 V/J API calls and 1,547 local direct
requests. With DeepSeek verbalization, this adds about $8.67 / $79.72 / $154.51 for
Haiku / Sonnet / Opus judging. Exploring the full direct/staged teacher/SLM matrix on
validation would add still more. Do not choose the student or prompting policy from
the final test scores to avoid this cost; define the selection scope first.

The direct DeepSeek translation charge is an **unmeasured proxy**: input = 4,096 prompt
tokens plus source characters / 3; output = modeled verbalizer-input size, used as an
SR-size allowance. It is not an observed direct-vs-staged result. The four final teacher
conditions cost $13.09 under this assumption; a matched direct pilot is still needed.

## Choosing a different verbalizer and a stronger judge

The following table is **final-test evaluation only**: one reconstruction and judgment
for each of 4,862 outputs. Rows select the verbalizer; columns select the judge.
These are alternatives, not sixteen required experiment conditions.

| Verbalizer / judge | DeepSeek | Haiku 5.5 | Sonnet 5.5 | Opus 5.5 |
| --- | ---: | ---: | ---: | ---: |
| DeepSeek V4.1 Flash | $23.90 | $26.15 | $243.95 | $473.21 |
| Haiku 5.5 | $26.45 | $28.70 | $246.50 | $475.76 |
| Sonnet 5.5 | $353.98 | $356.24 | $574.03 | $803.29 |
| Opus 5.5 | $698.76 | $701.01 | $918.81 | $1,148.07 |

Alternative models are repriced using the measured role's token-size proxy. Their actual
tokenizers, verbosity, reasoning and output quality can differ. This table does not
establish adapter readiness or judge reliability. A stronger general model is a candidate
for assessment, not an independently validated legal judge. Avoid automatically treating
teacher/self-judge agreement as correctness; Zheng et al. (2023) documents self-enhancement,
verbosity and other judging biases, and validates against humans in its own task [R4].

For an end-to-end comparison, using the same V/J pair for all-pair screening, checkpoint
assessment and final evaluation gives:

| Verbalizer + judge | Full inference budget | With 30% reserve and 5.5% credit-purchase fee |
| --- | ---: | ---: |
| DeepSeek + Haiku | $97.31 | $133.47 |
| DeepSeek + Sonnet | $434.87 | $596.43 |
| Haiku + Sonnet | $439.09 | $602.21 |
| DeepSeek + Opus | $790.19 | $1,083.75 |
| Sonnet + Opus | $1,303.62 | $1,787.92 |
| Opus + Opus | $1,839.90 | $2,523.42 |

The reserve is a planning allowance, not a confidence interval. OpenRouter charges its
[Standard 5.5% fee when credits are purchased](https://openrouter.ai/pricing), not on
each inference request. Taxes, FX, local GPU use and human work remain excluded.

A mixed policy is possible: keep DeepSeek + Haiku for initial target screening and use
DeepSeek + Sonnet for checkpoint selection and final evaluation: about **$345.56**.
Replacing that latter judge with Opus gives about **$606.88**. All budget components
remain separate in the JSON, so a chosen policy need not upgrade every phase together.

For a lower-cost audit, keep the economical full evaluation and add Opus judgments on
30 fixed test cases across all 22 conditions: **660 additional judge calls, about
$62.24**; reuse the existing reconstructions. Auditing only four predeclared conditions
on those 30 cases means 120 calls, about $11.32. Neither audit substitutes for a validated
primary judge. Judge/prompt development must use non-test data before that final audit.

Stronger-model reasoning is a separate sensitivity: another 10,000 billable Opus output
tokens per judgment would add roughly **$972.40** to the full final test alone. Do not
interpret a low/medium effort label or a maximum token budget as actual token usage.

If all four verbalizers and all four judges were actually compared on every final SR,
reuse each reconstruction across its four judges: 4 V + 16 J = 20 calls per SR, not
32 duplicated calls. That much larger evaluation study would be approximately **97,240
calls and $3,900.06** for the final test under the same token-size assumptions. It is
not included in the main budget and is unnecessary merely to choose an evaluator.

## 221 versus 100 test cases

Keep the existing train/validation/test allocation. A 100-case alternative below means
a fixed working subset of the existing test split; the other 121 cases remain held out.
They are not moved into training. Similarly, the 100-validation scenario uses a working
subset, not a resplit or a reassignment of the unused validation cases.

All following totals use DeepSeek verbalization, all-pair screening and 22 final
conditions; amounts are inference charges before reserve/credit fees.

| Working validation / test sizes | Haiku judge | Sonnet judge | Opus judge |
| --- | ---: | ---: | ---: |
| 221 / 221 | $97.31 | $434.87 | $790.19 |
| 221 / 100 | $75.83 | $294.14 | $523.94 |
| 100 / 100 | $70.38 | $266.46 | $472.87 |

For final-test V + J alone, 100 cases cost $11.83 / $110.39 / $214.12 under
DeepSeek + Haiku / Sonnet / Opus respectively. The main difference from the row totals
is that candidate generation and validation costs still exist even if the test shrinks.
The 100-case estimates use the full split's mean cost, not an already selected subset.

Under the cheap pair, reducing the test from 221 to 100 saves only about **$21.49**
end to end; under Sonnet it saves **$140.73**, and under Opus **$266.26**. A cheaper
working validation subset can save more, but validation loss still needs suitable
references for whichever validation cases are actually used.

## Justifying the allocation and evaluation size

80/10/10 is a resource-allocation choice, not a theorem or evidence of sufficient power.
Here it gives most available cases to training while keeping independent judgments for
model selection and final evaluation. Whole-judgment splitting and common held-out cases
across compared conditions matter more than calling the ratio standard. Model/prompt
selection belongs on validation; evaluating a tuned system repeatedly on test changes
what that test can support. See the scikit-learn guide [R1].

For a sense of precision, a per-system binary case-level pass rate near 50% has an
illustrative 95% Wilson half-width of about **9.6 percentage points with n=100**, versus
**6.5 points with n=221** [R2]. These assume independent judgments and concern one
proportion. They are not confidence bounds for paired improvements, LLM-judge validity,
training-seed variability or continuous faithfulness scores. Twenty-two outputs on
the same case do not create 22 independent case observations.

For comparing methods, predefine the important contrasts and a minimum meaningful
effect. Estimate variability from non-test pilot/validation cases; use prospective
power analysis to judge whether the planned n is adequate [R3]. Report paired
case-level uncertainty, for example a paired bootstrap, rather than treating every
statement in the same judgment as independent [R5]. With many conditions, avoid
declaring every pairwise ranking a confirmatory result without multiplicity controls.

Recommendation: retain all 221 test cases if using the cheap validated evaluator.
If a stronger evaluator makes the full matrix impractical, use a predeclared 100-case
test subset, or retain 221 for the primary contrasts and use an explicitly exploratory
subset for secondary variants. A 100-case set is defensible as a resource-limited
evaluation with appropriately limited claims; it is not inherently sufficient for small
effects or rare constructions. A fixed 100-case sample can use seeded random allocation
within four source-length bands (25 each), defined from input-only metadata. This
selection is proposed, not created. Choose the final policy before examining test
scores; expand for a declared budget/coverage plan, not until significance appears.

## Estimation method and limits

The calculator reads all 2,208 packet lengths: training mean 10,568 characters,
validation 11,236, test 10,551. It fits an affine input/output/thinking-token estimate
per stage to the two measured cases (4,159 and 14,095 characters), clips negatives
to zero, and applies current uncached route rates. This is a transparent interpolation
and extrapolation model, not a learned or validated population predictor. Some 429
training, 72 validation and 64 test cases lie outside that pilot length range.

The measured mean alone, the two-case size-adjusted forecast, and an actual corpus bill
are different quantities. Zero-shot uses the same few-shot usage proxy here; it may
reduce prompt overhead, but its output length and rejection rate have not been measured.
SLM SR size may differ substantially from teacher SR size. No automatic cap-based
truncation is assumed; the direct template's current 16,384 output limit is below some
observed SR-size proxies, so feasibility and complete source+target training lengths
must be profiled separately. No caps or inference configurations were changed.

The all-pair-screening forecast covers one candidate per input, not a guarantee of 1,987
accepted targets. Retries, replacement targets, repeated SFT jobs, multiple judge votes,
failed/incomplete attempts, changed prompts and a bad acceptance rate can increase costs.
The earlier high-reasoning interrupted request has unreported cost; exclude it from
the measured unit-cost calibration without pretending its charge was zero.

At the two-case mean, teacher generation for 1,987 candidates would take about 222
hours serially. That is a pilot-based planning figure, not a measured corpus ETA or
an assumption that concurrency gives linear speedup. Local SLM inference, training,
manual review and stronger-judge latency remain unmeasured for the full matrix.

Removing the currently advertised DeepSeek discount, while leaving all other settings
unchanged, raises the economical full-budget scenario from $97.31 to about **$180.11**
before reserve and fees. This stress calculation is in the JSON; it is not a quoted
future route price. A representative 20–30-case train/validation pilot, including long
packets, should replace these two-case assumptions before committing a large budget.

Recalculate from the project root with:

```bash
python -X utf8 analysis/2026-11-10-llm-budget/calculate.py
```

This fetches public pricing JSON and writes `estimates.json` beside the calculator.
It performs no model inference, training, prompt execution, split mutation or test run.
The machine-readable file includes the pilot usage, token-fit coefficients, split CSV
hashes, all role-pair/condition-count scenarios and caveats. This Markdown document is
a dated interpretation of that snapshot, not an automatically rewritten live quote.

## Research references

- **[R1]** Scikit-learn developers. *Cross-validation: evaluating estimator performance*.
  Official documentation, accessed 10 November 2026.
  https://scikit-learn.org/stable/modules/cross_validation.html
- **[R2]** NIST/SEMATECH. *e-Handbook of Statistical Methods*, section 7.2.4.1,
  *Confidence intervals*. https://www.itl.nist.gov/div898/handbook/prc/section2/prc241.htm
- **[R3]** Card, D., Henderson, P., Khandelwal, U., Jia, R., Mahowald, K., and Jurafsky, D.
  (2020). *With Little Power Comes Great Responsibility*. EMNLP, 9263–9274.
  https://aclanthology.org/2020.emnlp-main.745/
- **[R4]** Zheng, L., et al. (2023). *Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena*.
  NeurIPS Datasets and Benchmarks. https://arxiv.org/abs/2306.05685
- **[R5]** Dror, R., Baumer, G., Shlomov, S., and Reichart, R. (2018).
  *The Hitchhiker's Guide to Testing Statistical Significance in Natural Language Processing*.
  ACL, 1383–1392. https://aclanthology.org/P18-1128/

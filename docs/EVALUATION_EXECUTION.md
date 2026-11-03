# Run and inspect reconstruction evaluation

## Scope and verification status

The evaluator compares a full original source selection with its reconstructed NL̂.
It can run on saved text pairs or after translation and reconstruction in a configured
experiment. The two paths use the same procedure, judge prompt and validation rules.
Direct SR evaluation remains a draft and cannot be selected.

This increment received source inspection only. No tests, compilation, prompt calls,
fixture execution, model runs or deployment were performed. The integration and its
provider compatibility still require an explicitly authorized live verification.
Mechanical response validation is not independent confirmation of semantic fidelity.

## Standalone: evaluate saved text pairs

Use the existing experiment launcher with an explicit evaluation operation. The
examples under `configs/experiments/evaluation_reconstruction.example.json` and
`evaluation_pairs.example.json` contain placeholders. Replace the judge model,
source/candidate paths and experiment ID before requesting execution.

```json
{
  "format_version": 1,
  "operation": "evaluate",
  "experiment_id": "review_saved_outputs",
  "purpose": "evaluation",
  "manifest": "configs/experiments/my_evaluation_pairs.json",
  "evaluation": {
    "method": "reconstruction",
    "model": {
      "provider": "gemini",
      "name": "YOUR_JUDGE_MODEL",
      "temperature": 0.0,
      "max_output_tokens": 8192,
      "request_timeout_seconds": 120
    }
  },
  "execution": {"stop_on_failure": false}
}
```

The manifest has an `entries` list. Each entry requires a unique safe `evaluation_id`,
`source_file` and `candidate_file`; `origin_run` is optional provenance. Files are
UTF-8 text, resolved relative to the project root (absolute paths are accepted).
The caller must supply the actual original selected reasoning and matching saved
reconstruction. Pairing is explicit; the evaluator does not search earlier runs,
generate a candidate, or automatically extract a source from the entire judgment.

Example entry:

```json
{
  "evaluation_id": "bondowoso_candidate_a",
  "source_file": "data/evaluation/original_reasoning.txt",
  "candidate_file": "runs/development/earlier_run/05_final/reconstruction.txt",
  "origin_run": "earlier_run"
}
```

After configuration is complete and execution is desired, the ordinary launcher is:

```powershell
python scripts/run_experiment.py --config configs/experiments/my_evaluation.json --env-file .env.local
```

This command makes paid/model calls. The documentation example is not authorization
to execute it. A fresh output root is required. Saved source/candidate bytes and
file hashes are retained in each new run; originating runs are not modified.
Empty candidate text can receive a judgment. A missing file is an input failure,
not an invented empty candidate. Standalone execution is sequential for now.

## Integrated: judge after reconstruction

Existing translation configurations remain valid. To add evaluation, set
`reconstruction` to `true` and add the same `evaluation` object shown above. The
top-level `model` continues to configure translation/reconstruction; the nested
`evaluation.model` configures an independent judge runtime.

```text
Original packet -> translation -> validated SR -> reconstruction
      |                                                |
      +---------------- original source + candidate ---+
                                      |
                                      v
                               evaluation procedure
```

The source is a deterministic join of the original packet's target `passages` in
order, separated by blank lines. Source headings already present in those passages
are retained. No reference rewriting, external context, invented punctuation or
whole-document lookup is applied. The candidate is the actual reconstruction returned
by the verbalizer. The exact rendered pair is saved before the judge call.

Evaluation with translation-only or verbalize-only case execution is rejected because
the required source/candidate pair is unavailable. If a preceding stage fails,
evaluation is skipped and the dependency failure remains visible. Existing translation
and reconstruction outputs remain retained even if the subsequent judge fails.

## Judge configuration and shared transport

`execution/evaluation_configuration.py` resolves the judge separately. Supported
backends are the existing Gemini, OpenRouter and compatible chat endpoint adapters.
For OpenRouter/chat endpoints, supply the usual `connection_config`; optional
`generation_config` uses existing generation profiles. Credentials remain in the
explicit env file or existing connection credential references, never in the model
name or saved experiment JSON. Unsupported settings fail rather than downgrade output.

Defaults are temperature 0, 8,192 output tokens and a 90-second request timeout;
all can be configured. The response uses the evaluator's native JSON schema and
local semantic-report consistency checks. There is no automatic response correction
or extra semantic retry. Existing provider transport-attempt policy is unchanged.
An unconfirmed request termination stops further dispatch even when stop-on-failure
is false, following existing batch policy.

`models/runtime.py` supplies an explicit `JudgeRuntime` binding. For compatibility,
installed adapters use their existing default completion slot internally, but the
outer runtime records `judge` as the requested role. It owns a separate model
configuration and never borrows the translation runtime. Judge model metadata is
saved under `evaluation_models` without overwriting translation `requested_models`.
Concurrent integrated cases require chat-endpoint runtimes for both roles; other
judge providers stay sequential.

## Files and outcome boundaries

New runs use layout v5. Previous run files and layout versions are preserved.

```text
experiment/
  experiment.json
  summary.json
  evaluation_records.json
  evaluation_summary.json
  evaluation_cases.csv
  cases/<id>/<run_id>/
    01_inputs/                       saved source files or original packet
    06_evaluation/reconstruction/
      input.json                     exact source/candidate model input
      system.txt / user.txt          actual API role text
      prompt.txt                     combined readable inspection copy
      request.json                   credential-free provider request
      response.txt                   unchanged model output, even if invalid
      metadata.json                  provider details and available usage
      validation.json                response/evidence/consistency checks
      judgment.json                  accepted parsed report, only if valid
    run.json                         execution outcome, verdicts, hashes, paths
    failure.json                     if a technical failure occurs
```

Existing transport files, partial responses and reasoning are retained when supplied
by the adapter. A JSON/evidence failure retains raw output and validation errors;
it is never silently rewritten to become an accepted judgment. Evidence checks verify
that exact quotes occur in the appropriate text, not that their interpretation is true.

A valid judgment of `fail` is a completed evaluation and does not trigger technical
stop-on-failure. `uncertain` is also a valid semantic result. A model/transport error,
invalid JSON, mismatched evidence or inconsistent verdict is an execution failure
and contributes no accepted semantic verdict. `run.json` records LLM assessment,
not human verification. Source selection and evaluator qualification remain separate
research responsibilities.

## Aggregate results and regenerate them

The batch saves reports initially and after completed case workflows, including
failed workflows. Standalone evaluation also records the active item. Selected order
and not-run entries are retained. Duplicate IDs and mixed completed-judgment protocol
fingerprints are rejected. A protocol records the judge settings, prompt/template,
response schema and validation version; different experimental conditions should
have separate output directories.

`evaluation_summary.json` reports:

- Selected inputs and completed/failed/skipped/not-run/running counts.
- Pass/fail/uncertain counts for completeness, support and overall equivalence.
- Confirmed pass rates over completed valid judgments; uncertainty stays in this denominator.
- Uncertain rates, evaluation coverage over all selected inputs, and overall pass
  acceptance over all selected inputs as a separately named operational measure.
- Numerators and denominators alongside rates; no denominator produces `null`.
- Evaluation-only usage through shared normalized counters. Missing provider usage
  remains unknown. Native cost details, when supplied, remain in stage metadata.

`evaluation_cases.csv` contains one row per selected pair, execution status, verdicts,
failure category, run path, input text hashes and protocol hash. Detailed findings and
uncertainty explanations remain in case judgments. SHA fields in these rows describe
the decoded model input strings; standalone file-byte hashes are separately retained
in `run.json`. `summary.json` continues to describe the batch execution and references
the evaluation reports.

The code-only reaggregation API reads retained `evaluation_records.json` and replaces
the aggregate JSON/CSV files without contacting a model:

```python
from pathlib import Path
from spo_legal.evaluation.aggregation import reaggregate_evaluation

summary = reaggregate_evaluation(Path("runs/evaluation/review_saved_outputs"))
```

This recomputes from saved case records; it does not rerun the judge, reinterpret
findings, or change accepted judgments.

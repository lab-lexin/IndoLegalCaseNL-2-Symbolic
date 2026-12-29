# Runs

Run outputs are not in git. `python scripts/fetch_data.py translation eval` (and `rq3`
for the fine-tuning runs) puts ours here; a fresh run of a step writes to the same
places.

```text
runs/
  evaluation/   every test_100 and validation_100 run of the thesis
  training/     the four fine-tuning runs (RQ3): records and LoRA adapters
  report/subq/  the Chapter 4 scores and report (scripts/eval/03_score.py)
  report/selected/subq/  the scores of the conditions named on the command line
```

## Translation runs

One folder per condition, named in `configs/rq1/runs.json`, `configs/rq2/runs.json`
or by `scripts/rq3/` (`rq3-final-<config>-val100-...` for the checkpoint choice,
`rq3-final-<config>-<epoch>-test100-...` for the chosen one).

```text
<run>/
  experiment.json          resolved settings and config hashes
  packets.json             the cases in order, with packet hashes
  packet_validation.json   input checks
  resume_contract.json     what a resumed run must keep equal
  summary.json             per case: status, outcome, checks, tokens; totals
  cases/c0001/<run_id>/
    run.json               status, stages, usage, the accepted attempt
    01_inputs/packet.json  the case's packet
    02_translation/        one folder per model call: input, prompt, request,
                           raw response, parsed output, checks (validation.json)
    05_final/              representation.json, the accepted SR
```

A case whose SR fails a check keeps `05_final/candidate.json` and
`candidate_validation.json` instead of `representation.json`. Such a case is not
reconstructed and scores 0 in the "all 100" view.

## Reconstruction runs: `<prefix>-test100-recon-deepinfra`

Same top level as a translation run. Each case adds `03_reconstruction/` (the SR sent,
prompt, request, raw response and checks) and `05_final/reconstruction.json` (sentences
per element) with `reconstruction.txt`.

## Judge runs: `<prefix>-test100-subq-snap13`

```text
pairs/<packet_id>.json              the judge input: per element, the source passages
                                    and the reconstruction sentences
answers/<packet_id>/<element>.json  SubQ's raw answer, with its token usage
evaluation_records.json             the labels per case and element
summary.json                        cases, labels and tokens
```

See [scripts/eval/README.md](../scripts/eval/README.md) for how these are made and
checked, and [docs/EVALUATION.md](../docs/EVALUATION.md) for what they measure.

## Training runs: `runs/training/qwen35_9b_final_<config>_v001`

`resolved_config.json`, `run_manifest.json`, `status.json` and `metrics.jsonl` record
the training; `checkpoints/checkpoint-<step>/` holds the LoRA adapter at 0.5, 1, 1.5
and 2 epochs; `checkpoint_choice.json` records the validation scores and the choice. See
[scripts/rq3/README.md](../scripts/rq3/README.md).

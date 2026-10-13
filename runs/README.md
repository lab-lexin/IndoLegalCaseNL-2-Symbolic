# Run organization and retained evidence

Read this file from a standalone checkout of the project. `index.json` records the
current locations of the retained successful runs.

```text
runs/
  README.md
  index.json
  development/
    20261008-five-case-baseline/
      review.md
      summary.json
      packet_validation.json
      <packet_id>/<timestamp>_<id>/
    <new experiment>/<packet_id>/<timestamp>_<id>/
  manual/
    bondowoso/<timestamp>_<id>/
  fixtures/
    <timestamp>_<id>/
```

The five-case baseline retains all initial attempts, reference corrections, accepted
cores, model reconstructions, and reviews. The manual category retains the successful
source-free verbalization of a researcher-authored Bondowoso draft. Superseded failed
trials and generated fixture outputs were removed during the authorized cleanup.

Both retained experiments use the older single-Ad-2 scope and v0.1 core. They do not
demonstrate the newly agreed multi-element section organization or a new prompt version.
Structural success is different from semantic correctness.

## Start and read a new run

The CLI defaults to `runs/development`. Use `--output-dir` to name an experiment or use
`scripts/run_batch.py` for a manifest-based batch. That script requires a new explicit
output directory, validates source packets first, and never overwrites a prior batch.
Put offline fixture output under `runs/fixtures` and manual model verbalization under
`runs/manual`. Active scripts belong in `scripts/`, not inside retained outputs.

Within a run, read these artifacts in order:

| Artifact | Purpose |
| --- | --- |
| `run.json` | Status, stages, versions, settings, correction history, accepted-core filename |
| `packet.json`, `translator_input.json` | Stored source packet and the actual permitted translator data |
| `translator_raw.txt`, `representation.json`, `validation.json` | Initial output and its structural result |
| `reference_correction*` | Each correction's inputs, raw output, core, validation, and preservation check |
| `verbalizer_input.json`, `reconstruction.txt` | Accepted semantic core and resulting prose |
| `human_review.md` | Source/SPO/prose inspection; reviewer status matters |
| `*_system.txt`, `*_user.txt`, `*_prompt.txt` | Actual role text and a combined readable view |
| `*_request.json`, `*_metadata.json` | Credential-free sent request and provider/result metadata |
| `failure.json` | Recorded stage/category if a run failed |

Original `validation.json` may remain invalid even when a corrected run succeeds.
`run.json` identifies the accepted core. Do not silently replace initial outputs with
the corrected answer or claim a successful correction was first-pass success.

## Relocated historical artifacts

Raw per-run artifacts remain unchanged. Their source paths or request data may reflect
the layout when they were generated; they are evidence, not executable configuration.
Current source snapshots live in `data/sources/`, identified by the same source hashes.
The batch summary's navigation paths were rebased during relocation and record its old
location. The active runner is now `scripts/run_batch.py`; the obsolete embedded runner
was removed.

New outputs are ignored by Git. The selected baseline and successful manual run are
explicitly retained so a checkout includes the evidence linked by the documentation.
Clean obsolete experiments deliberately; retain the failed attempts within any kept
experiment because they explain its final result.

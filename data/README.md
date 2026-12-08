# Data for the NL to SR experiment

```text
Supplied XML -> audit -> Luna sectionization -> packet export -> dataset splits
```

| Location | Contents |
| --- | --- |
| `nl_packets/<dataset_id>/` | Created by the exporter: packets, manifest, inclusion/exclusion table and export settings. |
| `development/staged/` | Structured copies of six selected development cases with explicit article/element membership; no train/test role or new model output. |

Preparation code, audit evidence and the Luna workspace now live in root-level
`data_preparation/`; settings live in `configs/data/`, and the step scripts in
`scripts/data/` (run `python scripts/data/run_all.py`).
This `data/` folder is reserved for reusable dataset collections. Start with the
[data preparation guide](../docs/DATA_PREPARATION.md) for commands, file responsibilities
and review policy.

The older regex finder, pilot outputs and manual development data now live under
[`deprecated/`](../deprecated/README.md). Translation run records remain under `runs/`.
No dataset split has been assigned by the folder cleanup.

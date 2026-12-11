# Data

The data is not in git. `python scripts/fetch_data.py data sft` puts ours here, or the
steps make it again:

| Folder | Holds | Made by | Fetch group |
|---|---|---|---|
| `nl_packets/theft/v1/` | 2,208 theft packets (the court's reasoning per element of the charged article), the screening, and the split lists (`splits/`, incl. `test_100.csv`, `validation_100.csv`) | [scripts/data/](../scripts/data/README.md) | `data` |
| `sft/theft/` | The teacher's translations of the train and validation decisions, and the fine-tuning pairs made from them | [scripts/sft/](../scripts/sft/README.md) | `sft` |

The audit and the Luna sectionizer outputs that the packets come from are in
`data_preparation/outputs/` and `data_preparation/codex_luna_sectionizer/`, also in the
`data` group.

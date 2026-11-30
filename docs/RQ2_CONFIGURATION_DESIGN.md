# RQ2 translation workflows

The input is the selected judicial reasoning grouped by article analysis and element.
The output is the same section-based S-P-O representation in every condition.
The experiment compares how the model calls divide the translation work.

## Translation steps

- **Coreference (C)** inventories entities and resolves supported references
  in the selected passages. The five-call workflow splits inventory and rewriting
  into **Entities** and **References**.
- **Division (D)** divides the resolved reasoning into ordered descriptions and
  records which source fragments support each description.
- **Unpacking (U)** builds a property tree for each description. Simple statements
  need a single relation. Complex predications may use event nodes, explicit
  connectors and alternatives.
- **Labels (L)** supplies readable labels for new IDs used in the tree. Where a
  workflow returns labeled trees, the shared compiler turns the trees into SPO
  statements and groups.

## Active configurations

| ID | Model calls | Final SR |
| --- | --- | --- |
| a0 | One call processes the original text and returns the final SPO | Supplied by model |
| a1 | One call processes the original text and returns labeled trees | Compiled |
| a2 | Coreference → Division → Unpacking with labels | Compiled |
| a3 | Entities → References → Division → Unpacking → Labels | Compiled |
| b1 | Entities → References → Division → Unpacking once per section → Labels | Compiled |
| c1 | Entities → References → Division → Draft unpacking → Expand flagged subtrees if needed → Labels | Compiled |

**RQ2a** compares a0, a1, a2 and a3. **RQ2b** compares section-by-section
unpacking (b1) with case-wide unpacking (a3). **RQ2c** compares draft and optional
expansion (c1) with single-pass unpacking (a3). a3 supplies the same baseline
for all three. Other combinations of stages can be considered as later a3
ablations.

## Demonstrations and interpretation

All six configurations select views from the same ten fictional stories. A call
receives only the input and output for its own task. The story choices and example
counts per call are listed in the [prompt guide](PROMPTING.md#current-example-banks).

Compare final SR faithfulness on the same case IDs with the same evaluation
procedure. Report representation yield and token use alongside the scores.
a0 and a1 receive the same ten source stories, with different target outputs.
a2 and a3 use the same underlying stories across corresponding tasks, with
different output contracts and example exposure at each call. Their comparison
measures the workflows as configured. It cannot isolate the effect of the
number of calls.

See the [config and plan map](../configs/experiments/rq2/README.md) for runnable
files and [workflow details](WORKFLOW_EXPERIMENTS.md) for the handoffs and checks.

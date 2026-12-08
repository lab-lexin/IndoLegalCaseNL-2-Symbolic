# Development configurations for the workflow study

See [the RQ/configuration handover](../../../docs/WORKFLOW_EXPERIMENTS.md) for the
motivation, exact call plans, checks and unfinished decisions. These configurations
are prepared but unverified; no tests or model calls were run when adding them.

| Config | Question | Nominal translation calls |
| --- | --- | --- |
| w0_direct.json | Overall baseline | 1 |
| w1_direct_compiled.json | RQ2a: labeled trees plus compiler | 1 |
| w2_staged.json | RQ2a / shared staged baseline | 5 |
| w5_element.json | RQ2b: one unpacking output per section | m+4 |

All use Qwen 9B, the same validation_100 selection, few-shot prompts, observation,
correction off, nonthinking generation and serial cases. No final test sample or
new training condition is selected here. Existing experiment configs are unchanged.

The connection_config was copied from the current Qwen baseline and refers to a
private local serving connection. Confirm its endpoint/model identity or select the
appropriate exported connection before running. Model/provider settings remain in
the config; the workflows do not hardcode a model or credential.

From the project root, run one selected condition when authorized:

```powershell
python -B -X utf8 scripts/run_experiment.py --config configs/experiments/workflow-study/w2_staged.json --env-file .env.local
```

Outputs belong to runs/development/rq2_<condition>_validation100_v001. The existing
runner handles recording and compatible continuation. A changed code/config
fingerprint requires its documented fresh-run policy, not deleting checkpoints.

comparison.json selects all four pilot conditions using the existing comparison runner.
It is optional and does not launch anything on its own. Evaluation is separate;
every usable final SR uses the same fixed verbalizer/judge protocol. Keep invalid,
blocked and unassessed cases in the reported coverage denominators.

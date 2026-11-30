# RQ2 experiment configurations

These six translation-only configs use the same Qwen 3.5 9B serving profile and
test100 case manifest. a3 is the single five-call baseline for RQ2a, RQ2b and
RQ2c. Each config has a fresh experiment ID for the updated prompts and runner.

| Config | Calls | Individual serving plan |
| --- | --- | --- |
| [a0 Direct SPO](a0_direct_spo.json) | Original text → final SPO | [a0](../../experiment_plans/rq2/conditions/a0_direct_spo.json) |
| [a1 Compiled direct](a1_compiled_direct.json) | Original text → labeled trees | [a1](../../experiment_plans/rq2/conditions/a1_compiled_direct.json) |
| [a2 Staged core](a2_staged_core.json) | Coreference → Division → Unpack with labels | [a2](../../experiment_plans/rq2/conditions/a2_staged_core.json) |
| [a3 Five-call staged](a3_five_call_staged.json) | Entities → References → Division → Unpack → Label | [a3](../../experiment_plans/rq2/conditions/a3_five_call_staged.json) |
| [b1 Section unpacking](b1_unpack_by_section.json) | Entities → References → Division → Unpack each section → Label | [b1](../../experiment_plans/rq2/conditions/b1_unpack_by_section.json) |
| [c1 Progressive unpacking](c1_progressive_unpacking.json) | Entities → References → Division → Draft unpack → Optional expansion → Label | [c1](../../experiment_plans/rq2/conditions/c1_progressive_unpacking.json) |

The [main plan](../../experiment_plans/rq2/qwen35_9b_r2_main_test100.json) runs
a0, a1, a2 and a3. The [full plan](../../experiment_plans/rq2/qwen35_9b_r2_full_test100.json)
includes b1 and c1 and lists a3 once. See the [workflow design](../../../docs/RQ2_CONFIGURATION_DESIGN.md)
for which conditions answer each question.

From the project root on the serving host, run the full plan with a fresh run ID:

```sh
./work/serving/environments/vllm032/bin/python scripts/run_experiment_plan.py \
  --config configs/experiment_plans/rq2/qwen35_9b_r2_full_test100.json \
  --run-id rq2-q9b-full-reduced-test100-001
```

Add `--plan-only` to inspect the six selected conditions. The runner starts
its own Qwen server and writes the plan to
`work/experiment_plans/rq2-q9b-full-reduced-test100-001/`. The six result
directories under `runs/evaluation/` share that run ID as their prefix.
Repeat the command with the same code and settings to resume this run.

The [32 GiB plan from a1](../../experiment_plans/rq2/qwen35_9b_r2_from_a1_kv32_test100.json)
runs a1, a2, a3, b1 and c1 under a new run ID. The earlier a0 results
are in `runs/evaluation/rq2-q9b-full-reduced-test100-001_qwen35_9b_01`
and used 16 GiB of KV cache. Keep that serving difference in mind when comparing
throughput. The new plan starts a1 from its first selected case.

```sh
./work/serving/environments/vllm032/bin/python scripts/run_experiment_plan.py \
  --config configs/experiment_plans/rq2/qwen35_9b_r2_from_a1_kv32_test100.json \
  --run-id rq2-q9b-from-a1-kv32-test100-001
```

For an interrupted plan, `--leave-unfinished CASE` explicitly leaves an
interrupted workflow's remaining cases as they were and starts the next workflow
under the same run ID. List every unfinished case, with one flag per case. The
plan requires the later workflow directories to be unused and the experiment
configs, serving profile, and selected data to match. It records the handoff and
the changed runtime hashes in the plan. The interrupted workflow's artifacts
and case statuses stay intact. Use the ordinary resume command without these
flags after the handoff has been recorded.

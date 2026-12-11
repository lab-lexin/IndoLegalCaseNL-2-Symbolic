# Model serving

Starts a local vLLM server for one pinned model and writes a connection file that the
experiment runner reads (`chat_endpoint` provider). Linux with an NVIDIA GPU only.

The step scripts call this for you: `scripts/rq/01_install.py` installs the
environment, `02_download.py` downloads the weights, and the translation plans
(`scripts/run_experiment_plan.py`, used by `scripts/rq/` and `scripts/rq3/`) start a
server, run their experiments and stop it. By hand:

```text
python -m spo_legal.serving install  --profile configs/serving/models/qwen35_9b.json --workspace work/serving
python -m spo_legal.serving download --profile configs/serving/models/qwen35_9b.json --workspace work/serving
python -m spo_legal.serving serve    --profile configs/serving/models/qwen35_9b.json --workspace work/serving --run-dir work/serving/servers/<name>
python -m spo_legal.serving status   --run-dir work/serving/servers/<name> [--watch]
python -m spo_legal.serving stop     --run-dir work/serving/servers/<name>
```

`plan` prints what a profile would do without starting anything. Run `serve` with the
environment's Python (`work/serving/environments/vllm032/bin/python`).

## Profiles

`configs/serving/models/<model>.json` pins the Hugging Face repository and revision,
the served name, and the vLLM settings (context, KV cache size, number of sequences,
reasoning parser). `monitoring` sets the memory the server needs free before it starts
and while it runs. For a fine-tuned model, `scripts/rq3/` writes a profile that points
at a merged export (`training/export.py`); the server checks the export's manifest
hash before loading it.

## Files

| File | Does |
|---|---|
| `environment.py` | Creates the pinned vLLM environment (`configs/environments/vllm032.txt`) |
| `download.py`, `download_progress.py` | Downloads the pinned snapshot into `work/serving/cache/weights` |
| `server.py` | Starts, watches and stops one server; records its state in the run folder |
| `connection.py` | Writes the connection file (endpoint, served model, model identity) for a running server |
| `local_endpoint.py` | Readiness and metrics requests to the local server |
| `local_export.py` | Checks a merged fine-tuned export before serving it |
| `resources.py` | Memory and disk measurements for the guards |
| `config.py`, `records.py` | Profile loading and run records |

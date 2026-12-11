# Package lists of our two GPU environments

`pip freeze --all` of the environments on our machine (NVIDIA GB10, Python 3.12.3),
taken on 8 December 2026. Use them to compare a new environment with ours.

| File | Environment | Made by |
|---|---|---|
| `vllm032.txt` | `work/serving/environments/vllm032`: model serving for every translation run | `scripts/rq/01_install.py` (`vllm==0.32.0`, `torch==2.13.0` from the cu130 index); unchanged since its install on 26 October |
| `unsloth.txt` | `work/training/unsloth-environment`: fine-tuning (`unsloth==2026.11.4`, `trl==1.15.0`, `peft==0.21.3`) | set up on 16 November: a venv reading `vllm032`'s packages through a `.pth` file (torch comes from there), then `pip install -c unsloth-constraints.txt unsloth==2026.11.4`; `scripts/rq3/01_install.py` does the same |

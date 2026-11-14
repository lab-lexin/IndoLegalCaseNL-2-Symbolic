#!/usr/bin/env bash
# Start one Qwen 4B server; run in tmux if it should survive disconnection.
set -eu

cd "$(dirname "$0")/.."
ENGINE_PYTHON="${ENGINE_PYTHON:-$PWD/work/serving/environments/vllm032/bin/python}"
run_id="${1:-qwen4b-$(date -u +%Y%m%dT%H%M%SZ)-$$}"

case "$run_id" in
  ''|*[!a-zA-Z0-9_-]*) printf 'Invalid launch name: use letters, digits, _ or -.\n' >&2; exit 1 ;;
esac

run_dir="work/serving/servers/$run_id"
connection="work/serving/connections/$run_id.json"
printf 'Launch: %s\nPort: 8010\nRun directory: %s\nConnection: %s\n' "$run_id" "$run_dir" "$connection"
exec "$ENGINE_PYTHON" scripts/start_model.py \
  --config configs/serving/qwen35_4b_bf16_multi.json \
  --run-dir "$run_dir" --connection-output "$connection"

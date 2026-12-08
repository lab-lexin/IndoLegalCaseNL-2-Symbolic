#!/bin/bash
# work/training/run_sft_final.sh CONFIG [STAGE], run from tmux on the DGX.
# See configs/experiments/sft-final/README.md.
#   CONFIG: w1_zs | w1_fs | w0_zs | w0_fs  (zs / fs alone mean w1_zs / w1_fs)
#           w1 | w0 | all = those configs one after another, W1 before W0, zs before fs
#   STAGE : run     train 2 epochs -> export the checkpoints at 0.5, 1, 1.5 and 2 epochs ->
#                   inference of the four on the 100 validation inputs -> choose one
#                   (default for a single config)
#           valrest inference of the four on the other 107 inputs -> choose on 207
#           test    inference of the chosen checkpoint on test100 (last, once)
#           full    run, then test (default for w1, w0 and all)
# The data must be prepared and profiled. Completed steps are skipped, so running the
# same command again continues. Training resumes after a memory stop. With several
# configs, one that fails is reported and the next one starts.
STAGE=$2
case "$1" in
  zs|fs) LIST="w1_$1" ;;
  w1_zs|w1_fs|w0_zs|w0_fs) LIST=$1 ;;
  w1|w0) LIST="$1_zs $1_fs"; STAGE=${STAGE:-full} ;;
  all) LIST="w1_zs w1_fs w0_zs w0_fs"; STAGE=${STAGE:-full} ;;
  *) echo "usage: bash work/training/run_sft_final.sh w1_zs|w1_fs|w0_zs|w0_fs|w1|w0|all [run|valrest|test|full]"; exit 2 ;;
esac
STAGE=${STAGE:-run}
case "$STAGE" in run|valrest|test|full) ;; *) echo "unknown stage $STAGE (run|valrest|test|full)"; exit 2 ;; esac
CONFIG=$1
cd ~/projects/IndoLegalCaseNL-2-Symbolic || exit 1
P=work/training/unsloth-environment/bin/python
V=./work/serving/environments/vllm032/bin/python
L=work/training/logs_sft_final
mkdir -p "$L"
set -o pipefail
# systemd-oomd kills a whole tmux pane when the pane's memory stalls (3 December, w0_zs at
# update 47: the chain and its tmux went with the training process). Heavy steps therefore
# run in their own scope, so a kill ends that step only and the chain continues from the
# last checkpoint or finished case.
# Unsloth keeps one activation copy per layer in host memory. Pinned copies are rounded up to
# a power of two and the smaller, outgrown ones are never freed (a case over 65,536 tokens
# adds 32 GiB), and the GB10 shares that memory with the GPU. Unpinned copies have the exact
# size and are freed when they grow. The copied bytes, so the training, are the same.
export UNSLOTH_DISABLE_PINNED_MEMORY=1
OWN=""
systemd-run --user --scope --quiet --collect true 2>/dev/null && OWN="systemd-run --user --scope --quiet --collect"

field() { python3 -c "import json,sys; print(json.load(open(sys.argv[1])).get(sys.argv[2], ''))" "$1" "$2" 2>/dev/null; }
say() { echo "== [$CONFIG $STAGE] $* | $(date '+%F %T %Z')" | tee -a "$L/chain.log" "$L/chain_$CONFIG.log"; }
wait_gpu() {  # need_gib
  local need=$1 noted=0
  while pgrep -u "$USER" -f "spo_legal.serving serv[e]|m training trai[n]|m training expor[t]|run_experiment_pla[n]" >/dev/null; do
    [ $noted = 0 ] && { say "waiting for another serving/training/plan of $USER to finish"; noted=1; }
    sleep 300
  done
  until [ "$(awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo)" -ge "$need" ]; do
    [ $noted != 2 ] && { say "waiting for ${need} GiB free RAM"; noted=2; }
    sleep 60
  done
}

select_config() {  # w1_zs ...
  CONFIG=$1
  CFG=configs/training/qwen35_9b_final_$CONFIG.json
  NEED=62; case "$CONFIG" in w0_*) NEED=74 ;; esac
  DIR=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['run']['output'])" "$CFG") || return 1
  TOK=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['data']['tokenized'])" "$CFG") || return 1
  [ "$(field "$TOK/manifest.json" status)" = ready ] || { say "data not prepared/profiled ($TOK)"; return 1; }
}

train_stage() {
  local res=configs/training/qwen35_9b_final_${CONFIG}_resume.json log=$L/train_$CONFIG.log
  local tries=0 stuck=0 fresh=0 last=-1 step reached
  while [ "$(field "$DIR/status.json" status)" != completed ]; do
    tries=$((tries+1))
    [ $tries -gt 60 ] && { say "60 attempts used, giving up"; return 1; }
    wait_gpu $NEED
    if [ -f "$DIR/latest_checkpoint.json" ]; then
      step=$(field "$DIR/latest_checkpoint.json" step)
      reached=$(field "$DIR/progress.json" optimizer_step); [ -z "$reached" ] && reached=$step
      if [ "$reached" -le "$last" ]; then stuck=$((stuck+1)); else stuck=0; fi
      [ $stuck -ge 3 ] && { say "no further update after 3 resumes (reached $reached), giving up"; return 1; }
      last=$reached
      python3 - "$CFG" "$res" "$(field "$DIR/latest_checkpoint.json" checkpoint)" <<'PY'
import json, sys
c = json.load(open(sys.argv[1]))
c["run"]["resume_from_checkpoint"] = sys.argv[3]
json.dump(c, open(sys.argv[2], "w"), indent=2)
PY
      say "resume from checkpoint-$step (attempt $tries)"
      $OWN $P -B -u -m training train --config "$res" 2>&1 | tee -a "$log"
    else
      fresh=$((fresh+1))
      [ $fresh -gt 3 ] && { say "3 starts saved no checkpoint, giving up (see $log)"; return 1; }
      if [ -d "$DIR" ]; then
        mv "$DIR" "$DIR.nockpt_$(date +%Y%m%d-%H%M%S)"
        say "moved aside an earlier start that saved no checkpoint"
      fi
      say "start (attempt $tries)"
      $OWN $P -B -u -m training train --config "$CFG" 2>&1 | tee -a "$log"
    fi
    sleep 120
  done
  say "training completed"
}

export_stage() {  # tag epoch
  local tag=$1 epoch=$2 name=final_${CONFIG}_$1 step sha
  local out=work/training/exports/qwen35_9b_${name}_merged_v001 serve=configs/serving/sft-final/qwen35_9b_$name.json
  step=$(python3 - "$DIR/milestones.json" "$epoch" <<'PY'
import json, sys
m = json.load(open(sys.argv[1]))["epochs_by_update"]
print(next(s for s, e in m.items() if abs(e - float(sys.argv[2])) < 1e-9))
PY
) || { say "no milestone for epoch $epoch"; return 1; }
  if [ "$(field "$out/export_manifest.json" status)" != complete ]; then
    [ -d "$out" ] && mv "$out" "$out.partial_$(date +%Y%m%d-%H%M%S)"
    wait_gpu 40
    say "merged export of checkpoint-$step ($tag)"
    $OWN $P -B -m training export --run "$DIR" --checkpoint "$DIR/checkpoints/checkpoint-$step" --output "$out" --merge 2>&1 | tee -a "$L/export_$name.log" || return 1
  fi
  sha=$(sha256sum "$out/export_manifest.json" | cut -d' ' -f1)
  # Already pinned: leave the file alone, so a plan that started can still continue.
  grep -q "\"$sha\"" "$serve" || sed -i "s/\"manifest_sha256\": \"[^\"]*\"/\"manifest_sha256\": \"$sha\"/" "$serve"
  say "$tag pinned in $serve ($sha)"
}

plan() {  # plan-name run-id
  local attempt code
  case "$(field "work/experiment_plans/$2/summary.json" status)" in
    completed|completed_with_case_failures) say "inference plan $2 is already complete"; return 0 ;;
  esac
  # A server that exits (3 December: out of memory at vLLM's first CUDA call) is retried.
  # The plan is continuable, so finished cases are kept. Any other ending is not retried.
  for attempt in 1 2 3 4 5; do
    wait_gpu 50
    say "inference plan $2 (attempt $attempt)"
    $OWN $V scripts/run_experiment_plan.py --config configs/experiment_plans/sft-final/$1.json --run-id "$2" 2>&1 | tee -a "$L/plan_$2.log"
    code=${PIPESTATUS[0]}
    say "inference plan $2 ended ($code)"
    # 137: killed from outside (systemd-oomd). The plan is continuable, like the exit above.
    [ "$code" = 137 ] || tail -n 1 "$L/plan_$2.log" | grep -q '"category": "model_server_exited"' || break
    [ $attempt = 5 ] && { say "the plan was cut off 5 times, giving up"; break; }
    say "the model server exited or the plan was killed, retrying in 5 minutes"
    sleep 300
  done
  case "$(field "work/experiment_plans/$2/summary.json" status)" in
    completed|completed_with_case_failures) return 0 ;;
    *) say "inference plan $2 is not complete: run the same command again"; return 1 ;;
  esac
}

pick() {  # val100|val207
  python3 work/training/pick_checkpoint.py "$CONFIG" "$1" 2>&1 | tee -a "$L/chain.log" "$L/chain_$CONFIG.log"
}

run_stage() {
  local pair
  train_stage || { say "training did not complete"; return 1; }
  for pair in "e05 0.5" "e10 1.0" "e15 1.5" "e20 2.0"; do
    export_stage $pair || { say "export failed"; return 1; }
  done
  plan qwen35_9b_final_${CONFIG}_val100 rq3-final-${CONFIG//_/-}-val100-001 || return 1
  # A choice already made on all 207 inputs is kept.
  [ -f "$L/selection_${CONFIG}_val207.json" ] || pick val100 || { say "no checkpoint chosen"; return 1; }
}

valrest_stage() {
  local id=rq3-final-${CONFIG//_/-}
  if ls -d work/experiment_plans/$id-e??-test100-001 >/dev/null 2>&1; then
    say "test100 has already started, the choice cannot change any more"; return 1
  fi
  plan qwen35_9b_final_${CONFIG}_valrest $id-valrest-001 || return 1
  pick val207 || { say "no checkpoint chosen"; return 1; }
}

test_stage() {
  local tag
  tag=$(field "$L/selection_$CONFIG.json" chosen)
  [ -n "$tag" ] || { say "no checkpoint chosen yet"; return 1; }
  plan qwen35_9b_final_${CONFIG}_${tag}_test100 rq3-final-${CONFIG//_/-}-$tag-test100-001
}

# Drops our own cached weight files while a chain runs, so vLLM finds free memory.
# It stops by itself when no chain is running. Started before the lock is opened, so it
# cannot hold the queue.
# (An if, not "a || b &": that would leave a background bash named like the chain.)
if ! pgrep -u "$USER" -f "free_file_cach[e].py" >/dev/null; then
  nohup python3 work/training/free_file_cache.py >> "$L/file_cache.log" 2>&1 < /dev/null &
fi
exec 9>work/training/logs_zs_ep2/queue.lock   # the same queue as the earlier chains
if ! flock -n 9; then
  say "another chain holds the queue, waiting for it to finish"
  flock 9
fi
finish() { say "$1"; flock -u 9; exec 9>&-; exec bash; }
say "chain started: $LIST"
REQUEST=$1
RESULT=""
for C in $LIST; do
  select_config "$C" || { RESULT="$RESULT $C:not-ready"; continue; }
  case "$STAGE" in
    run) run_stage ;;
    valrest) valrest_stage ;;
    test) test_stage ;;
    full) run_stage && test_stage ;;
  esac
  if [ $? = 0 ]; then RESULT="$RESULT $C:done"; else RESULT="$RESULT $C:INCOMPLETE"; fi
  say "config finished"
done
CONFIG=$REQUEST
finish "chain finished:$RESULT"

# Generation stopping

These controls bound generation; they do not establish semantic correctness.
Whitespace/text guards apply to new OpenRouter and chat_endpoint chat requests.
Structured guards apply to JSON content. They check repeated keys in each JSON
object and look for cycles in SR objects dictionaries and statements arrays.

| Control | Default / source |
| --- | --- |
| Consecutive whitespace | 256 characters; outside JSON strings for JSON output |
| Exact text cycle | At least 32 repeats and 256 non-whitespace characters; pattern length up to 128 |
| Long exact text cycle | 8 repeats of a block over the short-pattern limit and up to 2048 non-whitespace characters |
| Sequential IDs in text | 128 unquoted, consecutive `s_` or `g_` IDs separated by commas or whitespace |
| Repeated SPO cycle | 12 repeats of a cycle of 1–8 complete statements |
| Repeated reference cycle | 32 repeats of a cycle of 1–8 complete statements |
| Duplicate JSON key | Stop on a second decoded key in the same object |
| Numbered event ID cycle | 12 repeats of a cycle of 1–8 records with consistent counter increments |
| Output-token ceiling | Per experiment/model; remaining_context uses context minus prompt |
| Total request deadline | request_timeout_seconds in the experiment |
| Idle read timeout | idle_timeout_seconds in the connection |

The current SLM configurations request remaining_context, a total request deadline
of 86400 seconds, and a serving-exported idle timeout of 1800 seconds.
Time and output budgets are separate from repetition detection.
Timeouts stay in transport diagnostics. The recorded timeout scope distinguishes
an explicit request deadline check from a timeout while reading the stream.

The long-text and sequential-ID checks use bounded windows in each stream,
including inside an open JSON string. The ID check compares the ID family and
the numeric increment. A JSON array of individually quoted ID strings does not
match the unquoted pattern. Both thresholds can be set in the connection
`stream_guard` settings. There is no new output-size cutoff.

## Structured detection

checks/generation/structured.py tracks JSON strings, escapes and containers across
stream chunks. It tracks up to 4096 keys across open objects, releasing each
object's keys when it closes. Decoded keys compare by exact string equality.
It decodes complete direct children of each statements array,
requiring exactly id and a three-argument spo. It resets history for each array.
Exact comparisons exclude only the enclosing statement ID, retaining all SPO values.
Multi-statement cycles catch alternating loops as well as consecutive duplicates.

The reference detector preserves objects, predicates and literal values. Only
references to previously observed statement IDs are represented as positional
offsets. A repeated offset pattern therefore catches c0063-style chains without
stripping numbers from quantities, dates or entity IDs. At least one statement
reference is required for this detector.

The numbered event detector compares consecutive object entries or SPOs. It
looks for recurring records whose `ev_…_<number>` IDs advance by the same
increments on each repeat. A fixed ID can recur in the same position. At least
one counter must advance. In SPOs it only looks at endpoints. Object labels
and predicates are compared verbatim, including dates and quantities. Detection
does not change any IDs in the saved output.

History is bounded: at most threshold × cycle-length signatures, 4096 recent
statement IDs (each at most 256 characters), and one statement buffer, default
65536 characters. Oversized/unusable records are skipped and break the consecutive
history; nesting beyond 256 disables structured inspection for that attempt.
These bounds are detector coverage limits, not reasons to accept or repair output.

Configure stream_guard in a connection JSON:

```json
{
  "stream_guard": {
    "enabled": true,
    "structured_enabled": true,
    "min_spo_repetitions": 12,
    "min_reference_repetitions": 32,
    "min_counted_id_repetitions": 12,
    "max_spo_cycle_length": 8,
    "max_statement_characters": 65536
  }
}
```

This fragment belongs inside the existing connection object. Omitted fields use
defaults. Set structured_enabled to false to disable the JSON checks, or enabled
to false to disable all stream guards. Cycle thresholds are provisional. A long legitimate
reference chain can resemble repetition; inspect stopped evidence before interpreting
it as a model-quality failure.

On a trigger the existing transport retains partial output and records the exact
reason and available evidence, such as the duplicate key or the cycle length and
threshold. It closes the stream,
does not automatically retry, and prevents dependent case stages. These are terminal
diagnostic case outcomes, recorded as client_aborted. The batch follows its
stop_on_failure setting; false lets other cases continue. Server cancellation
remains explicitly unconfirmed. This change does not introduce a provider
cancellation endpoint or claim that GPU work has ended. Actual uncertain transport
failures still use the existing batch uncertainty safeguard.

Changing policy/code changes experiment identity. Existing processes do not hot-reload.
Historical results and contracts are not migrated by this implementation.

## Stop one active case

From the project root on the serving host, point the command at the active
workflow's batch directory under `runs/evaluation/`.

```sh
./work/serving/environments/vllm032/bin/python scripts/stop_case_generation.py \
  --run-dir runs/evaluation/<batch-directory> \
  --case c0074 --reason "Repeated paragraph inside an SPO predicate"
```

Replace the batch path with the directory that contains the case's `cases/`.
The command writes a stop request for the current attempt. Check the attempt's
progress or completed case record for `manual_generation_stop` to confirm it
was acted on. The transport observes requests as it reads the stream. A blocked
read can delay the stop until data arrives or the read times out. A response
that finishes first proceeds normally.

The stop reason and partial response are retained. The runner records a terminal
failure, skips that case on resume, and continues when `stop_on_failure` is false.
Ctrl-C interrupts the batch and an unexpected disconnect retains its transport
failure handling. Stream closure does not independently confirm server-side
cancellation. The command requires a runner started with manual stop support.

# Generation stopping

These controls bound generation; they do not establish semantic correctness.
Whitespace/text guards apply to new OpenRouter and chat_endpoint chat requests.
Structured guards apply only to JSON content containing SR statements arrays.
They do not inspect reasoning text or arbitrary decomposition/tree records.

| Control | Default / source |
| --- | --- |
| Consecutive whitespace | 256 characters; outside JSON strings for JSON output |
| Exact text cycle | At least 32 repeats and 256 non-whitespace characters; pattern length up to 128 |
| Repeated SPO cycle | NEW: 12 repeats of a cycle of 1–8 complete statements |
| Repeated reference cycle | NEW: 32 repeats of a cycle of 1–8 complete statements |
| Output-token ceiling | Per experiment/model; remaining_context uses context minus prompt |
| Total request deadline | request_timeout_seconds in the experiment |
| Idle read timeout | idle_timeout_seconds in the connection |

The current SLM configurations request remaining_context, a total request deadline
of 86400 seconds, and a serving-exported idle timeout of 1800 seconds.
Time and output budgets are separate from repetition detection.

## Structured detection

models/structured_guard.py tracks JSON strings, escapes and containers across
stream chunks. It decodes complete direct children of each statements array,
requiring exactly id and a three-argument spo. It resets history for each array.
Exact comparisons exclude only the enclosing statement ID, retaining all SPO values.
Multi-statement cycles catch alternating loops as well as consecutive duplicates.

The reference detector preserves objects, predicates and literal values. Only
references to previously observed statement IDs are represented as positional
offsets. A repeated offset pattern therefore catches c0063-style chains without
stripping numbers from quantities, dates or entity IDs. At least one statement
reference is required for this detector.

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
    "max_spo_cycle_length": 8,
    "max_statement_characters": 65536
  }
}
```

This fragment belongs inside the existing connection object. Omitted fields use
defaults. structured_enabled disables just the two new detectors; enabled disables
all degeneration detectors. Thresholds are provisional heuristics. A long legitimate
reference chain can resemble repetition; inspect stopped evidence before interpreting
it as a model-quality failure.

On a trigger the existing transport retains partial output and records the exact
reason, cycle length, threshold, last statement and signature. It closes the stream,
does not automatically retry, and prevents dependent case stages. These are terminal
diagnostic case outcomes, recorded as client_aborted. The batch follows its
stop_on_failure setting; false lets other cases continue. Server cancellation
remains explicitly unconfirmed. This change does not introduce a provider
cancellation endpoint or claim that GPU work has ended. Actual uncertain transport
failures still use the existing batch uncertainty safeguard.

Changing policy/code changes experiment identity. Existing processes do not hot-reload.
Historical results and contracts are not migrated by this implementation.

"""Every check in the pipeline, grouped by the boundary it guards.

How a failed check behaves is decided by the call in ``policy.py``:

- 🛑 ``require``: stop. The dependent stages are blocked (``ContractError``).
- 🔧 ``repair``: code fixes the data exactly and records it (strict mode: stop).
- 📝 ``diagnose``: record only, nothing changes (strict mode: stop).
- ``skip_check``: record a check that could not run (``not_checked``).

Observe mode is the default. Only the final-SR verdict can reject an SR.

Where to look, in pipeline order:

| Boundary | Module |
| --- | --- |
| prepared packet and manifest | ``inputs/packet.py`` |
| selected translation input | ``inputs/prepared.py`` |
| few-shot example pairs | ``examples.py`` |
| shared field shapes (records, IDs, labels, issues) | ``fields.py`` |
| each model call's handoff | ``steps/<step>.py``, matching ``translation/steps/`` |
| tree compilation into SPOs and groups | ``compilation.py`` |
| final SR repairs, graph, sections, preservation, ``_unk_`` | ``final_sr/`` |
| stage reports and the per-case translation outcome | ``reports.py``, ``outcome.py`` |
| verbalizer response | ``reconstruction.py`` |
| judge inputs and responses | ``evaluation/`` |
| streaming degeneration guards | ``generation/`` |

``catalog.py`` explains every check code by step, with an example;
``scripts/render_checks_doc.py`` turns it into ``docs/CHECKS.md`` after checking
it against the code.
"""

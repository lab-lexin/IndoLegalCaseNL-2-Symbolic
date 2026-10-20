# Included development data

This folder includes five byte-preserved normalized judgment XML snapshots in `sources/`.
They support standalone packet verification. They are corpus XML, not verified original
court PDFs; section labels, punctuation, spellings, and offence metadata may be imperfect.

The [substantive manifest](selection_manifest_substantive.json) lists five manually
prepared inputs covering each judgment's complete targeted substantive-element discussion.
Packets retain original selected text, XML section labels, and line/character slices.
The earlier [Ad 2 manifest](selection_manifest.json) and packets remain available for
the historical baseline.

```powershell
rtk proxy python -X utf8 -m spo_legal check-packets --manifest data/selection_manifest_substantive.json
```

Run the command from the project root. It verifies agreement with included source bytes,
not legal accuracy or original-PDF fidelity.

## Corrected development examples

Start with the [five-case review](examples/reviewed_five_case_v02/review.md) to compare
the selected source with separately corrected v0.2 representations. Its
[manifest](examples/reviewed_five_case_v02/manifest.json) maps source passages to records,
identifies the accepted 2026-10-14 outputs by path/hash, and records unresolved source
interpretations. All manifest paths are relative to the project root.

These are Codex-assisted development drafts awaiting researcher confirmation, not
independent gold, new model outputs, or active few-shot demonstrations. The original
source packets and model artifacts are preserved. The drafts use the event/claim
conventions in [SYMBOLIC_REPRESENTATION.md](../SYMBOLIC_REPRESENTATION.md). Active prompts
now teach those conventions using separate fictional demonstrations; the corrected
case answers and review metadata remain outside the translator input.

## Prepared substantive inputs

| Packet | Exact selection | Original organization |
| --- | --- | --- |
| [Bondowoso](packets/bondowoso_substantive.json) | Lines 214–243 in `riwayat_tuntutan` | Taking, ownership, and the stated decision not to examine the subsequent element |
| [Wonosari](packets/wonosari_substantive.json) | Lines 216–226 | Separate Ad 2, Ad 3, and Ad 4 |
| [Sukoharjo](packets/sukoharjo_substantive.json) | Lines 123–135 | Separate Ad 2, Ad 3, and Ad 4 |
| [Bale Bandung](packets/bale_bandung_substantive.json) | Line 113 from column 64; lines 114–116, with line 115 split at its element boundary | Combined taking/ownership Ad 2, then unlawful-intention Ad 3 |
| [Sidoarjo](packets/sidoarjo_substantive.json) | Lines 238–241 | One combined Ad 2; the selected text matches the earlier packet |

These five packets contain 63 source slices. They exclude the `barangsiapa` analysis
and later overall-disposition and sentencing discussion. Context arrays are currently
empty; all selected substantive headings remain in the passage text. Bondowoso's stop
statement stays with its ownership discussion rather than becoming an invented fourth
element analysis. Bale Bandung's line 115 is stored as two exact slices: `p115a` contains
the Ad 2 conclusion (columns 0–63, end-exclusive), and `p115b` contains the Ad 3 heading
(columns 64–124). Its Ad 3 reasoning and conclusion remain in line 116. The XML is unchanged.

Packet IDs and case information identify the selection. `source` records the XML file
and hash; `passages` holds exact slices; `context` holds separately marked supporting
text when needed; `selection` records manually reviewed bounds and notes. There is no
single `element_heading` field in the multi-element packets. The model receives only
passage/context IDs and text, including headings occurring in that text.

Use `--manifest data/selection_manifest_substantive.json` with `scripts/run_batch.py`
to select this batch. Both the checker and runner still default to the earlier manifest.
These packets are compatible with the existing input mechanism. The active translator
uses v0.2 with shared objects and ordered sections; its instructions and demonstrations
are aligned to that format. The 2026-10-14 five-case batch completed, and its reviewed
errors motivated the separate corrected drafts above and the active prompt revision.
The [2026-10-20 development review](../runs/development/20261020-five-case-events-v07/review.md)
records the revised pipeline's four completed cases and one failed correction, alongside
remaining source-to-SPO and reconstruction errors. These are development findings.

## Earlier Ad 2 inputs

| Packet | Historical exact selection |
| --- | --- |
| [Bondowoso](packets/bondowoso_ad2.json) | Lines 214–222 in `riwayat_tuntutan` |
| [Wonosari](packets/wonosari_ad2.json) | Lines 216–220 |
| [Sukoharjo](packets/sukoharjo_ad2.json) | Lines 123–126 |
| [Bale Bandung](packets/bale_bandung_ad2.json) | Ad 2 slices inside lines 113–115, with adjacent headings/conclusions excluded |
| [Sidoarjo](packets/sidoarjo_ad2.json) | Lines 238–241 |

These are development selections centered on Ad 2. The latter two combine substantive
elements. All sections from a judgment must stay in one experimental split.

## Preserve source and section boundaries

Reasoning is selected by content rather than trusting `pertimbangan_hukum` labels.
Element boundaries may occur within one XML line. Record precise slices rather than
rewriting a line to manufacture a boundary. If a later input-cleaning step is adopted,
keep its versioned derivative and mapping to the original.

The agreed next output uses shared `objects` and ordered `sections`, each containing
`id`, `heading`, `statements`, and `groups`. Section organization is different from an
AND/OR relationship. The initial baseline will translate the selected sections together
in one call per judgment. Automated input discovery and cleanup are deferred.

## Technical section fixture

The [synthetic section fixture](examples/synthetic_sections.representation.json) is
fictional technical data for checking v0.2 traversal and cross-section grounds references.
It is not a translation result, a legal annotation, or an active few-shot demonstration.

## Historical researcher draft

The [Bondowoso core](examples/bondowoso_ad2.representation.json) and [source notes](examples/bondowoso_ad2.sources.json)
are a historical researcher-created development draft, not independent gold. Some choices
predate the current preference for direct unary fulfilment predicates. Do not treat the
draft as a required graph for future translations or silently rewrite retained runs to match it.

The defendant remains `terdakwa` because this selected packet supplies no identity context.
The unpunctuated witness-name sequence and awkward generic definition still need review.
Source notes remain outside the semantic core and verbalizer input.

Read [SYMBOLIC_REPRESENTATION.md](../SYMBOLIC_REPRESENTATION.md) for current conventions
and [PLAN.md](../PLAN.md) for the development/evaluation sequence.

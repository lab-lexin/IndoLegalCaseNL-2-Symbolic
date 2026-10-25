# Included development data

This folder includes 15 byte-preserved normalized judgment XML snapshots in `sources/`.
They support standalone packet verification. They are corpus XML, not verified original
court PDFs; section labels, punctuation, spellings, and offence metadata may be imperfect.

The reusable corpus-preparation pipeline starts in
[indo-law-cleaned/](indo-law-cleaned/README.md). It audits the supplied XML corpus,
then locates candidate article analyses and their element discussions across section
tags. Saved source reviews distinguish useful detections from unresolved boundaries.
The separate [Codex Luna sectionizer](indo-law-cleaned/codex-luna-sectionizer/README.md)
now contains dedicated [sectionizing instructions](indo-law-cleaned/codex-luna-sectionizer/SECTIONIZING.md),
a CSV coordinator prompt, source-selection schema and deterministic candidate packet
builder. Worker requests include the task instructions and schema directly.
The current sectionizer locates the outer reasoning block, then each examined
article/charge and its element discussions, including Ad 1. New packets keep the
existing `passages`/`context` interface and add an `analyses` index. Complete element
headings and reasoning are targets; routine setup is context. The final overall
conclusion stays outside the block. The nested pilot retains 14 candidates and one
label rejection; source review also found an ending error. The compact revision keeps
`charge`, removes verbatim-label rejection and saves common inputs/code once with
four case files: request, selection, report and valid packet. The 100-case compact
pilot retained 92 candidates and eight failures. Selection v4 now replaces boundary
quotes with explicit line/column positions and allows reasoning-only analyses. Its
100-case run produced 99 candidates and one skip, with no builder failures. Subsequent
naming changes preserve original XML names for snapshots and case IDs. The coordinator
reuses one output folder per batch and continues only `not_run` rows from its live
`cases.csv`; finished, failed and skipped cases stay closed. Collection CSVs hold at
most 250 cases. The first theft batch has 40 candidates, one skip and 209 unstarted
rows; progress preparation left those rows ready for continuation in the same folder.
A later continuation reached 83 candidates, one skip, one failure and 165 unstarted
rows. The sectionizer now executes each batch's authenticated archived code, allowing
workspace translation changes without changing that batch's builder behavior.
The 15 manual packets below keep their earlier substantive-only scope and remain separate.
It covers all categories and preserves the source files. Final passage selection,
text cleaning, automatic selection/review and final dataset export remain later work; the manually
prepared translation packets below remain separate.

The [substantive manifest](selection_manifest_substantive.json) lists 15 manually
prepared inputs covering each judgment's complete targeted substantive-element discussion.
Packets retain original selected text, XML section labels, and line/character slices.
The earlier [Ad 2 manifest](selection_manifest.json) and packets remain available for
the historical baseline.

The pool contains the original five theft inputs, five additional Pasal 362 inputs,
one Pasal 363 input, and four non-theft inputs. This is a deliberately selected
development pool, not a random sample or held-out evaluation set. The ten additions
were prepared on 2026-10-22; no model run was performed for them during preparation.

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

## Original five substantive inputs

| Packet | Exact selection | Original organization |
| --- | --- | --- |
| [Bondowoso](packets/bondowoso_substantive.json) | Lines 214–243 in `riwayat_tuntutan` | Taking, ownership, and the stated decision not to examine the subsequent element |
| [Wonosari](packets/wonosari_substantive.json) | Lines 216–226 | Separate Ad 2, Ad 3, and Ad 4 |
| [Sukoharjo](packets/sukoharjo_substantive.json) | Lines 123–135 | Separate Ad 2, Ad 3, and Ad 4 |
| [Bale Bandung](packets/bale_bandung_substantive.json) | Line 113 from column 64; lines 114–116, with line 115 split at its element boundary | Combined taking/ownership Ad 2, then unlawful-intention Ad 3 |
| [Sidoarjo](packets/sidoarjo_substantive.json) | Lines 238–241 | One combined Ad 2; the selected text matches the earlier packet |

The original five packets contain 63 source slices. They exclude the `barangsiapa` analysis
and later overall-disposition and sentencing discussion. Context arrays are currently
empty in these five; all selected substantive headings remain in the passage text. Bondowoso's stop
statement stays with its ownership discussion rather than becoming an invented fourth
element analysis. Bale Bandung's line 115 is stored as two exact slices: `p115a` contains
the Ad 2 conclusion (columns 0–63, end-exclusive), and `p115b` contains the Ad 3 heading
(columns 64–124). Its Ad 3 reasoning and conclusion remain in line 116. The XML is unchanged.

## Ten additional substantive inputs

Every added packet includes all supplied element discussions after the first for its
selected article analysis. All text is copied as exact source slices. Wrapped and
inline headings, `_unk_` tokens, spelling problems and incomplete source phrases are
preserved; packets do not contain repaired judicial text.

| Packet / judgment | Examined basis | Selected discussions and source bounds |
| --- | --- | --- |
| [Ciamis 180/Pid.B/2014](packets/ciamis_180_2014_substantive.json) | Pasal 362 KUHP | Ad 2–4; line 196 from column 89 through line 205 |
| [Ciamis 296/Pid.B/2017](packets/ciamis_296_2017_substantive.json) | Pasal 362 KUHP | Combined Ad 2, then Ad 3; line 62 from column 660 through line 64; line 63 split at Ad 3 |
| [Indramayu 117/Pid.B/2019](packets/indramayu_117_2019_substantive.json) | Pasal 362 KUHP | Ad 2–4; line 122 from column 89 through line 130; lines 124 and 126 split at headings |
| [Purworejo 21/Pid.B/2015](packets/purworejo_21_2015_substantive.json) | Pasal 362 KUHP | Ad 2–3; trailing `a d` at line 123 column 368 continues into line 124; line 128 split at Ad 3; ends line 130 |
| [Yogyakarta 91/Pid.B/2016](packets/yogyakarta_91_2016_substantive.json) | Pasal 362 KUHP | Ad 2–4; lines 197–208, retaining the incomplete phrase at line 201 |
| [Salatiga 116/Pid.B/2017](packets/salatiga_116_2017_substantive.json) | Pasal 363 ayat (1) ke-3 dan ke-5 KUHP | Ad 2–5; line 164 from column 499 through line 181; inline Ad 4 and Ad 5 split into exact slices |
| [Sleman 399/Pid.B/2019](packets/sleman_399_2019_substantive.json) | Pasal 378 jo. 55 ayat (1) ke-1 jo. 65 ayat (1) KUHP | Ad 2–4; lines 561–606; fraud, participation and concurrence |
| [Kebumen 52/Pid.B/2019](packets/kebumen_52_2019_substantive.json) | Pasal 480 ke-2 KUHP | Ad 2–3; line 254 from column 206 through line 272; line 262 split at Ad 3 |
| [Semarang 443/Pid.Sus/2018](packets/semarang_443_2018_substantive.json) | Pasal 112 ayat (1) UU 35/2009 | Ad 2–3; line 146 from column 384 through line 157; line 150 split at Ad 3 |
| [Madiun 55/Pid.Sus/2018](packets/madiun_55_2018_substantive.json) | Pasal 310 ayat (4), then ayat (3), UU 22/2009 | Separate Ad 2 discussions at lines 191–220 and 229–267; Ad 1 omitted from both charges |

The additions contain 214 target slices and five context slices; the full 15-packet
manifest contains 277 target slices. Madiun alone uses context: exact lines 184, 221,
222, 223 and 268 identify the two charges and their different outcomes. Those context
lines are not extra translation targets. Its `start_line`/`end_line` describe the
selection envelope; the `passages` array records the two actual noncontiguous ranges.
The primary charge's failure is not a whole-case acquittal.

Ciamis 296 and Purworejo contain selected reasoning under `fakta`. Purworejo's supplied
offence label is `penghinaan`, despite the selected discussion explicitly examining
Pasal 362. Selection follows the text. All 12 newly source-inspected candidates,
including the seven not selected, were added to the corpus-preparation development
exclusions to keep them outside future held-out selections.

The original five packets are unchanged. All added selections are Codex-assisted
development preparations, not independent legal annotations or verified PDF excerpts.

## Packet format and use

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
in one call per judgment. Corpus candidate discovery is separate from these manual
packets; automatic passage selection and cleanup are not integrated with translation.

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

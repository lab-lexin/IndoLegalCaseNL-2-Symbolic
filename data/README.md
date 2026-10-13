# Included development data

This folder includes five byte-preserved normalized judgment XML snapshots in `sources/`.
They support standalone packet verification. They are corpus XML, not verified original
court PDFs; section labels, punctuation, spellings, and offence metadata may be imperfect.

The [manifest](selection_manifest.json) records exact files, hashes, and boundaries.
Packets retain original selected text, XML section labels, and line/character slices.

```powershell
rtk proxy python -X utf8 -m spo_legal check-packets
```

Run the command from the project root. It verifies agreement with included source bytes,
not legal accuracy or original-PDF fidelity.

| Packet | Current exact selection |
| --- | --- |
| [Bondowoso](packets/bondowoso_ad2.json) | Lines 214–222 in `riwayat_tuntutan` |
| [Wonosari](packets/wonosari_ad2.json) | Lines 216–220 |
| [Sukoharjo](packets/sukoharjo_ad2.json) | Lines 123–126 |
| [Bale Bandung](packets/bale_bandung_ad2.json) | Ad 2 slices inside lines 113–115, with adjacent headings/conclusions excluded |
| [Sidoarjo](packets/sidoarjo_ad2.json) | Lines 238–241 |

These are development selections centered on Ad 2. The latter two combine substantive
elements. Broader Ad 2–4 selections are not yet prepared; the complete included sources
support that next step. All sections from a judgment must stay in one experimental split.

## Preserve source and section boundaries

Reasoning is selected by content rather than trusting `pertimbangan_hukum` labels.
Element boundaries may occur within one XML line. Record precise slices rather than
rewriting a line to manufacture a boundary. If a later input-cleaning step is adopted,
keep its versioned derivative and mapping to the original.

The agreed output shares objects while organizing statements by each judgment's actual
element sections. Section organization is different from an AND/OR relationship. Its
serialization and the joint/separate input mechanism remain open implementation choices.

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

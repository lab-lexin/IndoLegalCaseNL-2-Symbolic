# Locate the reasoning block, article analyses and element discussions

Read the assigned judgment XML. Locate the full legal-reasoning block, then each
actually examined article/charge analysis, then its complete element discussions.
Supply source locations; Python copies the text and builds the packet.

## Recognize the court's analysis

Find where the court assesses whether the defendant's conduct satisfies the charged
provisions: definitions, evidence assessment, factual findings, application and element
conclusions. An indictment alone, witness account alone or article citation alone does
not establish an examined article. Retain those accounts when used inside the analysis.

Read the whole XML before selecting. Use bounded reads with original 1-based physical
XML line numbers, counting markup and blank lines. Inspect text hidden by truncation.
Tags, metadata, spacing and headings can be wrong. Follow the text across incorrect
tags, merged lines and headings split over several lines.

## First: locate one outer block

Start at the court's introduction to its assessment of the charged offence, including
the examined article and element inventory before Ad 1. If absent, start at the first
clear analysis, including its complete element heading.

Follow every actually examined charge, including failed primary and later subsidiary
analyses. End after the last examined element's reasoning and its conclusion or stopping
decision, where present. Exclude the final overall offence/charge conclusion and later
sentencing, detention, evidence disposition and operative decision.

Keep one continuous outer range. An intermediate primary-charge rejection does not
end this range when the court proceeds to a subsidiary charge. Read before and after
both boundaries. Do not invent a missing element conclusion.
If the final element has no separate conclusion, end at its last reasoning text.
Do not extend it into a later whole-charge conclusion merely to obtain a finding.

## Second: divide the examined article/charge analyses

Record analyses in source order. Each analysis has:

- `articles`: the charged provision citation(s) actually examined together, identified
  from the analysis. Keep a joint citation together. Supporting provisions
  used to define a term are not additional charged-article analyses.
- `charge`: a source-based description such as `dakwaan primair` or `dakwaan tunggal`,
  or `null` when unclear. It need not repeat the source's exact phrasing.
- `span`: from that analysis's article/charge introduction through its last relevant
  reasoning. Include an intermediate rejection and transition before the next analysis.
- `elements`: its actual element discussions, including Ad 1.
- `reasoning`: substantive reasoning outside those element spans, normally `[]`.

If a later analysis explicitly adopts earlier element findings rather than writing
new discussions, keep `elements: []` and select its adoption statement in `reasoning`.
Do not invent new discussions or duplicate the earlier text under the later analysis.
Every analysis needs at least one element discussion or substantive reasoning span.

Separate primary/subsidiary or other separately examined charges, even when their
article citations repeat. Keep jointly discussed provisions in one analysis. Do not
create analyses for charges merely listed in an indictment and never examined.

Analysis spans must be nonoverlapping, source-ordered and inside the outer block.
They may leave routine introductory text between them. Their article and charge
labels must accurately describe their own analysis; do not infer unmentioned charges.

## Third: divide complete element discussions

For each actual discussion, record `heading` and one continuous `span`:

- Start at the complete original heading, including an `ad` or number wrapping from
  the preceding line. Use its original heading as a readable `heading` label, allowing
  formatting differences; use `null` when no heading is stated. The selected source
  span must still include the complete original heading.
- Include the full discussion: definitions, accounts, evidence assessment, factual
  findings, application, expressed references to earlier reasoning and its conclusion.
- End before the next element heading or substantive discussion outside this element.
  A conclusion before the next heading belongs to the preceding element.
- Follow the source's divisions. Keep combined elements together. Do not create absent,
  unexamined elements merely because they appear in the opening inventory.
- Without a heading, locate a discussion only when its boundaries are clear from the
  text. A clearly joint discussion may be one unheaded chunk. Do not manufacture
  separate element boundaries.

A physical XML line is not a chunk. If one line ends Ad 2 and starts Ad 3, end the Ad 2
span before the Ad 3 heading and start the Ad 3 span at that heading. Likewise separate
routine setup from an inline first-element heading. Record the exact character
columns within that line. Never attach the preceding conclusion to the next element.

Each element span must be inside its own analysis. Element spans are source-ordered
and nonoverlapping. Do not pick scattered sentences or omit repeated material inside
a discussion. Ad 1 is included.

## Separate reasoning targets from routine setup

Element spans, including their original headings, become translation `passages`.
Preserve substantive reasoning outside them in that analysis's `reasoning` spans:
shared reasoning, an intermediate charge rejection, or an explicit stopping decision
not already part of an element. These spans must be source-ordered, inside the analysis
and disjoint from every element span.

Routine openings, article introductions, bare element inventories and announcements
that the court will examine the elements become `context` automatically. Everything
inside the outer block outside the selected reasoning spans is retained there. A pure
announcement is context; a legal definition or assessment is reasoning. Do not move
substantive text into context merely because it lies between headings.

The top-level `context` field is only for necessary supporting spans outside the outer
block. Normally use `[]`. Do not repeat internal setup there.

## Save the source locations

Save exactly one JSON object matching the supplied schema:

| Field | Value |
| --- | --- |
| `version` | `packet-selection-v4` |
| `decision` | `select` or `skip` |
| `passage` | One outer `start`/`end` span; `null` for skip |
| `analyses` | Article analyses described above; nonempty for select, `[]` for skip |
| `context` | Supporting spans outside the outer block; `[]` for skip |
| `notes` | Brief observable limitations or selection reasons; otherwise `[]` |
| `reason` | `null` for select; a nonempty explanation for skip |

Every span uses this shape:

```json
{
  "start": {"line": 123, "column": 0},
  "end": {"line": 126, "column": 57}
}
```

The numbers above illustrate the format, not a source selection. Lines are original
1-based physical XML lines. Columns are 0-based Python Unicode character positions
in the original decoded line, including any indentation or markup before the text.
Do not count displayed line-number prefixes, UTF-8 bytes or visual editor columns.
A tab counts as one character.

Start points to the first included character. End points immediately after the last
included character on the final included line. To include a whole final line, use
`len(lines[end_line - 1])`; do not use column 0 on the following line. A start column
must be inside its line; an end column is positive and may equal its line's length.

Calculate positions with Python from the actual source, not by counting characters
mentally or rebuilding damaged sentences. For example:

```python
from pathlib import Path

lines = Path(xml_path).read_bytes().decode("utf-8-sig").splitlines()
line = lines[line_number - 1]
positions = [i for i in range(len(line)) if line.startswith(marker, i)]
print(repr(line), positions)
```

Inspect all matching positions and choose the occurrence belonging to the intended
boundary. Repeated wording is allowed: the selected column identifies the occurrence.
Use source slices to calculate the exclusive ending, rather than assuming the first
matching conclusion or correcting the source's spelling.

Preserve damaged spelling, spacing, `_unk_` and numerical discrepancies in source
selections. Python assigns IDs and coordinates and splits lines at the supplied
boundaries. Descriptive labels may differ in phrasing; extracted source text stays
unchanged. Do not rewrite the source or supply packet IDs and text yourself.

## Check the selection before building

Read the entire proposed outer range again. Confirm that:

- Every actually examined article and every actual element discussion, including Ad 1,
  is represented under the correct analysis.
- Each element is complete, with no conclusion or heading assigned to its neighbour.
- Reasoning outside elements is in `reasoning`; text left as context is routine setup.
- The final element ending is retained and the final overall conclusion is excluded.

Use `skip` if the full XML cannot be inspected, the relevant analysis is absent or
the article/element boundaries cannot be located reliably. Set `passage` to `null`,
`analyses` and `context` to `[]`, and explain the limitation. Broken tags or damaged
spacing alone do not require skipping when the boundaries remain clear. Preserve
source inconsistencies and note them; do not repair the court's reasoning.

Use a JSON serializer to write `selection.json`, then parse the saved file once before
invoking the builder. It must contain one object followed only by optional whitespace.
For a select decision, before that single builder call import `frozen_runtime` from
this experiment's `scripts/` directory. Obtain the assigned batch's archived builder
with `frozen_runtime.load_batch(Path(batch_dir))[0]` and use its `Document` helpers.
Parse the original bytes, resolve every saved outer,
article, element, reasoning and context span, and inspect its `pieces` output. Confirm
the first/last text and neighbouring context for each boundary. Correct invalid or
misplaced coordinates before building; keep the final saved attempt afterwards.

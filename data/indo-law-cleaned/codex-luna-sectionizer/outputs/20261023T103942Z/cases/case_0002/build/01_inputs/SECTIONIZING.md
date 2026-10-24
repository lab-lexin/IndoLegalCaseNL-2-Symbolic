# Select one complete legal-reasoning passage

Read the assigned judgment XML and locate one continuous legal-reasoning block.
Include the introduction, examined articles, element lists and every actual element
discussion, including Ad 1. End after the last examined element's reasoning and
conclusion, before the final overall conclusion about the offence or charge.

## Understand the court's reasoning

Recognize `pertimbangan hukum` by its function: the court considers whether the
defendant's conduct satisfies the charged provisions, interprets their elements,
examines facts or evidence and explains its assessment. Follow the provisions and
reasoning stated in this judgment, preserving missing or imperfect reasoning as written.

An indictment describes an accusation and a witness account reports evidence. Those
are not automatically the court's legal analysis. When accounts, definitions, evidence
or quotations occur inside the court's analysis, keep them as part of the whole block.
Other legal considerations after element examination, such as sentencing and detention,
are outside this target.

Read the whole XML before choosing boundaries. Tags, metadata, punctuation, paragraph
breaks and heading spelling may be wrong. Use bounded reads with original 1-based XML
line numbers, counting markup and blank lines, and inspect portions hidden by truncation.
Interpret the text's function across incorrect tags and merged or split lines.

## Find the beginning

Start where the court begins considering whether the defendant committed the charged
offence, including the introduction of the examined article and any element list before
Ad 1. If that introduction is absent, use the first clear beginning of this analysis,
including the first element's complete heading.

Use surrounding meaning to distinguish this beginning from an earlier indictment,
standalone factual summary or list of evidence. A heading or XML tag alone does not
establish the start. Inspect preceding text for heading words or introductions that
wrap into the next line.

## Find the final element ending

Follow all actually examined charges through the last element the court considers.
Include unproved elements, repeated reasoning, combined elements, and decisions not
to examine later elements. Preserve the source's divisions and numbering.

When a primary charge fails and a subsidiary charge is examined, keep the first
analysis, its rejection and transition, the next charge introduction and its Ad 1
onward inside the same range. An intermediate charge conclusion is needed to preserve
this flow; it does not end the case's reasoning block.

End after the final examined element's last relevant text, including its conclusion
or explicit stopping decision where supplied. Exclude the subsequent final overall
finding that all elements are satisfied or that the defendant is guilty or acquitted,
and later sentencing, detention, evidence-disposition and operative decision text.

Read beyond a proposed ending to distinguish a final element finding from a hypothetical
or intermediate statement. A conclusion can be on the next line, or share a line with
a later heading. Split at the exact character boundary when element reasoning and the
final overall conclusion share a physical line. Preserve an absent element conclusion
as absent; do not invent one.

## Keep one continuous range

Return one start and one end for the whole block. Keep every textual part between
them, including Ad 1, definitions, evidence accounts, applications, element conclusions
and transitions between examined charges. Do not choose separate snippets per element
or jump over repeated material. Element headings remain inside this passage.

The range may cross XML tags or start/end within a line. Preserve original spelling,
damaged spacing, `_unk_` and numerical discrepancies. XML markup and blank lines can
be omitted by the builder; textual content inside the range stays in source order.
The builder produces the existing packet's per-line `passages` automatically.

## Save the source locations

Save exactly one JSON object conforming to the supplied schema:

| Field | Value |
| --- | --- |
| `version` | `packet-selection-v2` |
| `decision` | `select` or `skip` |
| `passage` | One object containing `start` and `end`; `null` for `skip` |
| `context` | Only necessary supporting spans outside the main range; normally `[]`, always `[]` for `skip` |
| `notes` | Brief observable limitations or selection reasons; otherwise `[]` |
| `reason` | `null` for `select`; a brief nonempty reason for `skip` |

Each anchor contains an original `line` number and a `quote` copied exactly from that
line, including case and punctuation. The quote must occur once on its line; extend it
until unique. Start includes the quote's first character; end includes its last
character. Use original line numbers even when displaying part of a long line.
Displayed line-number prefixes and XML markup are not part of a quote.

Context uses the same start/end span format. Keep it source-ordered and nonoverlapping,
outside the main range. Context does not replace text omitted from inside the range.

## Check coverage and save valid JSON

Read the selected range back from its proposed start to end. Check that the opening
introduction and Ad 1 are retained, every intervening discussion and charge transition
is present, and the final element conclusion is included. Inspect text immediately
before and after both boundaries to confirm that the final overall conclusion and
later sections are outside the target.

Use `skip` if the full source cannot be inspected, the whole reasoning range cannot
be located reliably, or no such analysis is supplied. Broken tags, unfamiliar headings
or damaged spacing alone are not reasons to skip when the boundaries remain clear.
Return uncertainty rather than reconstructing missing text or legal findings.

Use a JSON serializer to write `selection.json` and parse the saved file once before
invoking the builder. It must contain one JSON object followed only by optional
whitespace. The builder copies the source text; the worker supplies its locations.

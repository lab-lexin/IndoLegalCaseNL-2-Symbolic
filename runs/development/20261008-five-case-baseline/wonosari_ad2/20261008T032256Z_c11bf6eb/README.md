# Read this run

Status: **completed**. Mode: `translate_then_verbalize`.

Start with the final outputs, then trace the stages to inspect how they arose.
A structurally accepted representation is not a semantic correctness result.

| Folder | What to inspect |
| --- | --- |
| [05_final/](05_final/) | Accepted representation, validation, and completed reconstruction |
| [01_inputs/](01_inputs/) | Original source packet or supplied representation |
| [02_translation/](02_translation/) | Permitted input, instructions, request, response, and checks |
| [03_corrections/](03_corrections/) | Numbered attempts, each with its input, output, and checks |
| [04_verbalization/](04_verbalization/) | Source-free input, instructions, request, and model prose |

## Available results

- [representation.json](05_final/representation.json)
- [validation.json](05_final/validation.json)
- [reconstruction.txt](05_final/reconstruction.txt)

## Trace and review

- [run.json](run.json): versions, settings, status, and accepted-attempt path.
- [review.md](review.md)
- [run.original.json](run.original.json)
- [layout_migration.json](layout_migration.json)

Each model stage keeps `input.json`, separate `system.txt`/`user.txt`, a readable
`prompt.txt`, the sent `request.json`, raw `response.txt`, and `metadata.json`
when available. Translation/correction stages also keep the parsed
`representation.json` and `validation.json`; corrections keep `preservation.json`.

Correction `input.json` identifies the selected source, previous response, and
validation feedback. The saved role files and request show the exact model input.
Failed or incomplete stages retain the artifacts produced before failure.

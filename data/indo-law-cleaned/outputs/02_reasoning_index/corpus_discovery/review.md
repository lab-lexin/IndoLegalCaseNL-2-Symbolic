# Corpus reasoning-index discovery

Rule-generated candidates; semantic accuracy and recall are not measured. No training/evaluation split has been assigned.

- Selected files: 22,630
- Indexed files: 22,630
- Failed files: 0
- Files with candidate analyses: 20,272
- Indexed files without candidates: 2,358
- Candidate analysis blocks: 24,509
- Candidate element spans: 53,828
- Article occurrences: 346,111

Use `cases.csv` for all sources, including no-candidate and failed files. Join `reasoning_spans.csv`, `element_spans.csv`, and `article_mentions.csv` by source_path and their local IDs. Counts and category coverage are in `summary.json`; configuration and source/code fingerprints are in `run.json`.

Review fresh detected passages and no-candidate documents before selecting translation inputs. A no-candidate result is not evidence that the court did not examine an article. Content inspected for rule development must remain outside a later held-out evaluation.

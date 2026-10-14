# Indonesian judicial reasoning → SPO → reconstruction

This standalone research prototype investigates how faithfully a model can translate
explicit Indonesian judicial reasoning into a readable, reusable symbolic representation.
A separate model reconstructs Indonesian prose from the representation alone. Review
compares the source, representation, and reconstruction to identify lost or changed meaning.

The current research scope covers substantive theft elements discussed in judgments
using the old KUHP: taking an item, ownership, and intention to possess unlawfully. The
`barangsiapa` analysis is outside the target for now. Preserve each judgment's own element
divisions, including combined elements.

```text
Exact selected reasoning + marked context
                    ↓
              SPO translator
                    ↓
       objects / statements / AND-OR groups
                    ↓
       structural validation and bounded repair
                    ↓
         source-free Indonesian verbalization
                    ↓
          source / SPO / prose inspection
```

## Start with the research, then the implementation

| Document | What it explains |
| --- | --- |
| [SYMBOLIC_REPRESENTATION.md](SYMBOLIC_REPRESENTATION.md) | Phase 2 baseline, paper adaptation, general conventions, section organization, and open work |
| [PLAN.md](PLAN.md) | Objectives, research phases, current evidence, and the next development iteration |
| [PROMPTING.md](PROMPTING.md) | Current translator/correction/verbalizer instructions and planned alignment |
| [CODEBASE.md](CODEBASE.md) | How the code moves data through one run |
| [data/README.md](data/README.md) | Included XML snapshots, exact selected passages, and manual draft |
| [runs/README.md](runs/README.md) | Retained evidence, artifact reading order, and output layout |
| [AGENTS.md](AGENTS.md) | Local rules for maintaining this project |

Technical readers support flat **v0.1** and section-based **v0.2**. The latter shares
objects while organizing statements/groups inside ordered sections. Validation,
reference repair, verbalizer input, and fixture rendering preserve that organization.
The active translator still requests v0.1: its v0.5 instructions and fixed demonstrations
will be aligned with v0.2 in the next approved work item. Input discovery and cleanup
are deferred; five substantive inputs have been prepared manually. One joint translation
call per judgment is the chosen next baseline.

## Run locally without a model

Run commands from this folder. Python 3.10+ and the standard library are sufficient.
The five included source XML snapshots make packet verification independent of other folders.

```powershell
rtk proxy python -X utf8 -m spo_legal check-packets
rtk proxy python -X utf8 -m spo_legal validate data/examples/bondowoso_ad2.representation.json
rtk proxy python -X utf8 -m spo_legal validate data/examples/synthetic_sections.representation.json
rtk proxy python -X utf8 -m spo_legal run --packet data/packets/bondowoso_ad2.json --provider fixture --representation data/examples/bondowoso_ad2.representation.json --output-dir runs/fixtures
rtk proxy python -X utf8 -m unittest discover -s tests
```

The fixture path exercises validation and saved artifacts using a supplied representation.
Its reconstruction is deterministic SPO notation, not model-generated Indonesian.
The supplied Bondowoso representation is a historical researcher draft, not gold.
The [section fixture](data/examples/synthetic_sections.representation.json) is fictional
technical data illustrating a cross-section grounds reference, not a model translation.

## Run a model experiment

Copy `.env.example` to an ignored `.env.local`, then supply credentials and stage model
names. No env file is automatically discovered. Model commands incur API usage.

```powershell
rtk proxy python -X utf8 -m spo_legal run --packet data/packets/wonosari_ad2.json --provider gemini --env-file .env.local --output-dir runs/development/translator-baseline
rtk proxy python -X utf8 -m spo_legal verbalize --representation data/examples/bondowoso_ad2.representation.json --provider gemini --env-file .env.local --output-dir runs/manual/bondowoso
```

The example above uses the earlier Wonosari Ad 2 packet. Five complete substantive inputs
are now listed in [data/selection_manifest_substantive.json](data/selection_manifest_substantive.json).
For a new batch over those manually prepared inputs:

```powershell
rtk proxy python -X utf8 scripts/run_batch.py --manifest data/selection_manifest_substantive.json --env-file .env.local --output-dir runs/development/new-five-case-iteration
```

The batch runner requires a new directory and verifies packets before calling a model.
Its default manifest still selects the earlier Ad 2 inputs. The new packets can already
enter the current pipeline, but automatic translation remains flat until its prompt and
demonstrations are aligned with v0.2. Supplied v0.2 cores can already be checked and read.
It reads only local project data and explicit configuration. Installing this package
with `rtk proxy python -m pip install .` is optional; direct module execution works from the checkout.

| Setting | Current behavior |
| --- | --- |
| Credentials | Process `GEMINI_API_KEYS` or `GEMINI_API_KEY`, otherwise the explicitly supplied env file |
| Models | CLI stage override, stage env setting, then shared `NL2LEGAL_MODEL` |
| Translator | Few-shot with two fixed synthetic pairs; `--prompt-style zero-shot` omits them |
| Output mode | Schema by default; `--output-mode json` is an explicit alternative |
| Temperature | Default 1.0; `--temperature` accepts 0–2 and applies to every model stage |
| Request timeout | Default 90 seconds per attempt; maximum 120 |
| Reference repair | At most two eligible corrections; `--reference-corrections 0` or `1` changes the bound |
| New CLI outputs | Timestamped directories under `runs/development`, or the explicit `--output-dir` |

Invalid final output stops before verbalization. Reference correction preserves existing
IDs/labels and unaffected records, with each attempt retained separately. It checks
reference integrity and edit boundaries, not source meaning. HTTP retries are separate
from correction calls; there is no automatic model or schema fallback.

## What has been demonstrated

The retained [five-case batch review](runs/development/20261008-five-case-baseline/review.md)
records five completed Ad 2 round trips using translator v0.4, correction v0.3, verbalizer
v0.2, and schema v0.1. One core passed initially, three after one correction, and one
after two. Reviews still found omitted qualifications, missing links, and reconstruction
supplying meaning absent from the graph. Researcher confirmation remains pending.

The [run index](runs/index.json) also identifies the successful manual-draft verbalization.
Requests, responses, and cores remain byte-preserved in the staged run layout. Current translator v0.5 and
verbalizer v0.4 have not been assessed by a new live batch. Correction v0.4 and verbalizer
v0.4 add format support; the translator template and its demonstrations are unchanged.

The project has no held-out semantic accuracy result or independent legal inference
result. The next approved work is translator prompt/demonstration alignment, followed
by offline verification and a five-case development run. Each item is discussed and
approved separately before implementation; frozen evaluation on fresh judgments comes later.

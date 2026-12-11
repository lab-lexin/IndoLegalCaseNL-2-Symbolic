"""Build one Decisions payload per element: shared rules + that element, one Choice per unit.

Each question is written to be answerable from the state plus its own instructions
(whether questions see each other is not documented), so it carries its own task,
target ID and target text. The state holds only the matching element, so other
elements cannot be mistaken for support. Options: pass/partial/fail.

v14.3 (7 December): both questions (rules and task lines) add v13's checks: "about the
same people and things, and as exactly and as surely" / "no more exactly or surely".
Level 1 (v14.2) did not move agreement. Labels stay valid.
v14.2 (7 December): both "partial" options say "at least one detail" (the Decider passed
long passages missing one small detail under "some is missing"). Labels stay valid.
v14.1 (7 December): the support option "partial" also names "said more exactly or more
surely than the passages" (in v14 only in the rules; the Decider then missed dropped
`sekitar`/`dapat`). Rules otherwise unchanged, so labels made under v14 stay valid.
v14 (7 December): rewritten with the author as a plain faithfulness check. Source passages
are the ground truth; one direct question per side ("is everything it says also said on
the other side?"), the label lines, three steps, what "same meaning" requires and what to
ignore, nine examples. The task lines and options are the same words as the rules. The
judged element calls the sentences `sentences`. Ignored: `majelis berpendapat` (the
court's voice); what a sentence leaves out never affects its support. No background on
how the sentences were made. v13 kept in manual_judge_review/archive/jev_v13_prompt.
v13 (4 December): from the v12 disagreements on the 15-section pack. Task lines and
options now carry the checks Jev missed (exact or certain beyond the passages, wider
definitions) and say a name for a role word is that participant (Jev marked such
sentences down: mean P(pass) 0.70 vs 0.94). Rules: back references, a count of one and
shortened element names are form on both sides; a relied-on witness statement is the
court's finding; announcing and cut-off passages; "X adalah X" or a repeated heading is
support pass, only a sentence with no sensible reading is fail. Checked on 15 held-out
sections (pack_heldout). v12 kept in manual_judge_review/archive/jev_v12_prompt.
v12 (3-4 December): rules rewritten with the author around one test ("read the unit on
its own; would it follow from the other side?"), qualifiers, attribution, headings and
"no claim" spelled out; question lines and options rewritten to match. Kept as the same
text in manual_judge_review/guidelines.md. v11 kept in manual_judge_review/archive.
v11 (candidate, 2 December): v10 plus a "Claims, not words" section and five examples,
agreed with the author on one practice section; tasks and options are v10's.
v10 is kept in manual_judge_review/archive/jev_v10_prompt.

v10: every passage that was sent to the translator is judged, title lines included;
no heading is moved out of the state. The pair's ``heading_passage_ids`` stays only
as a label on the results (backend), so completeness can be reported with and
without title lines. v9 = v7's text with three options (uncertain dropped; v7 never
chose it). The mirrored v8 text lowered completeness agreement on the 60-section
sample and was not kept (runs/development/mjr-sample-jev-v8 holds it).
"""

from __future__ import annotations

import json

from spo_legal.errors import InputError
from spo_legal.checks.evaluation.pairs import validate_pairs
from spo_legal.evaluation.results import JEV_VERDICTS
from spo_legal.prompts.common import digest, load_template

QUESTION_VERSION = "14.3"

# side -> (unit list in the judged element, assessment key, dimension, task for the target unit)
SIDES = {
    "source": (
        "source_passages", "source_assessments", "completeness",
        "Completeness: is everything `target_text` (a source passage) says also said in "
        "`element.sentences`, about the same people and things, and as exactly and as surely?",
    ),
    "candidate": (
        "sentences", "candidate_assessments", "support",
        "Support: is everything `target_text` (a sentence) says also said in "
        "`element.source_passages`, about the same people and things, and no more exactly "
        "or surely?",
    ),
}


def _valid_option(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def question_resources() -> tuple[str, dict, str]:
    """Load Jev's shared meaning rules and native Choice option definitions."""
    rules, _ = load_template(__package__, "reconstruction_judge.md")
    text, criteria_hash = load_template(__package__, "criteria.json")
    try:
        criteria = json.loads(text)
    except ValueError:
        raise InputError("invalid_jev_criteria") from None
    if not isinstance(criteria, dict) or set(criteria) != set(SIDES):
        raise InputError("invalid_jev_criteria")
    for options in criteria.values():
        if (not isinstance(options, dict) or set(options) != set(JEV_VERDICTS)
                or not all(_valid_option(value) for value in options.values())):
            raise InputError("invalid_jev_criteria")
    # The fingerprint covers every text a question carries: rules, options and tasks.
    tasks = "\n".join(task for *_, task in SIDES.values())
    return rules, criteria, digest(rules + "\n" + criteria_hash + "\n" + tasks)


def judged_element(pair: dict) -> dict:
    """The element as Jev sees it: every passage the translator got, every sentence."""
    return {"element_id": pair["element_id"],
            "source_passages": pair["source_passages"],
            "sentences": pair["candidate_sentences"]}


def compile_element(pair: dict, rules: str, criteria: dict) -> tuple[dict, list[dict]]:
    """One request body for one element; question keys restart per element."""
    element = judged_element(pair)
    questions, mapping = {}, []
    for side, (units, assessments, dimension, task) in SIDES.items():
        for unit in element[units]:
            key = f"q{len(mapping) + 1:04d}"
            questions[key] = {
                "type": "choice",
                "instructions": {
                    "task": task,
                    "target_id": unit["id"],
                    "target_text": unit["text"],
                },
                "criteria": criteria[side],
            }
            mapping.append({
                "question_id": key, "element_id": pair["element_id"],
                "assessment_key": assessments, "dimension": dimension,
                "unit_id": unit["id"],
            })
    state = {"rules": rules, "element": element}
    return {"state": state, "questions": questions}, mapping


def compile_questions(pairs: list[dict]) -> tuple[list[tuple[dict, list[dict]]], str]:
    """Return (payload, mapping) for every element, in element order."""
    pairs = validate_pairs(pairs)
    rules, criteria, template_hash = question_resources()
    return [compile_element(pair, rules, criteria) for pair in pairs], template_hash

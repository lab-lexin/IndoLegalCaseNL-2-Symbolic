"""Every translation stage ID and prompt version, in one table.

Stage IDs are saved values: artifact folders, ``stage_generation_configs`` keys,
checkpoints and run metadata use them. Never rename an ID; rename only the
Python constant. Bump a prompt version whenever its instructions or examples change.
"""

from __future__ import annotations

# ----- stage IDs --------------------------------------------------------------
TRANSLATOR = "translator"    # 02_translation/ root: the whole selected input is saved here
DIRECT_SR = TRANSLATOR                           # a0: its only call returns the final SR
DIRECT_TREES = "translation_tree"                # a1: the model returns labelled trees
ENTITIES = "translation_entities"
REFERENCES = "translation_references"
ENTITIES_AND_REFERENCES = "translation_coreference"   # a2, extra-a5: Entities + References
DIVISION = "translation_division"
UNPACKING = "translation_unpacking"
SECTION_UNPACKING_PREFIX = UNPACKING + "__"     # b1: translation_unpacking__<section_id>
UNPACKING_WITH_LABELS = "translation_unpacking_labeled"  # a2: Unpack + Label in one call
DRAFT_UNPACKING = "translation_unpacking_draft"  # c1
EXPAND_TARGETS = "translation_unpacking_expand"  # c1, skipped without pending targets
LABELS = "translation_encoding"                  # historical ID: this call once encoded SPOs
ASSEMBLY = "translation_assembly"                # deterministic, no model call

FIVE_CALL_STAGES = (ENTITIES, REFERENCES, DIVISION, UNPACKING, LABELS)

# ----- prompt versions --------------------------------------------------------
FIVE_CALL_PROMPT_VERSION = "0.27"     # a3, the basis: every other workflow copies its shared text
# The rest were realigned to a3 on 22 November (scripts/check_prompt_alignment.py).
COMBINED_CALL_PROMPT_VERSION = "0.3"  # a2's Entities+References and Unpack+Label
PROGRESSIVE_PROMPT_VERSION = "0.3"    # c1's draft and expansion
SECTION_UNPACKING_PROMPT_VERSION = "0.4"
DIRECT_TREES_PROMPT_VERSION = "0.6"
DIRECT_SR_PROMPT_VERSION = "0.15"

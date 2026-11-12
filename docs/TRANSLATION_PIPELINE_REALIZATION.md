# Translation realization: direct and staged systems

Current demonstration checkpoint: staged 0.26, direct 0.12, direct_compiled 0.2.
Each stage/endpoint owns explicit principle-grouped examples. Staged demonstrations
no longer derive later-stage inputs by executing earlier consumers. Direct adds a
whole-selection coverage example; duplicated endpoint answers stay independently
readable. See [the current example map](PROMPTING.md#current-example-banks).
Workflow, handoff shapes, SR v0.2 and observation behavior are unchanged. No tests,
compilation, prompt/example execution or model calls accompanied this update.
Earlier checkpoint descriptions below retain their historical example counts.

## Current code ownership after readability refactor

The model procedure and prompt/example contents are unchanged. Both direct variants
are in translation/direct; staged/stages.py has named response consumers. Shared
tree compilation and assembly are translation/compiler.py and assembly.py. Checks
live in translation/checks. See [the current code guide](CODEBASE.md) for the concise
input/output and ownership map; earlier version sections below are historical.

Division's exact-source audit runs once and is retained through later stages.
Unpacking checks new tree structure; encoding checks tree-to-SR retention. No
connector-word heuristic classifies argument counts. require blocks unusable
structure, while explicit audit_check calls can retain consumable errors in observe.
Unresolved source coordinates remain null and dependent checks remain not_checked.
Final candidate/acceptance policy, five calls, SR format and artifact paths remain.

Current staged checkpoint v0.25 broadens observation through source-audit failures.
Unpacking/encoding are version 0.25; inventory/references/division remain 0.24.
Five calls and SR v0.2 are retained. See the validation policy below. No tests,
compilation, prompt/example execution or model calls accompanied this increment.

## Current single-call realizations

The one-call methods are implemented alongside five-call staged v0.25:

```text
prepared packet analyses/passages
    -> fixed article/element sections with unchanged id/text passages
    -> direct_compiled: one call -> complete labels + property trees
                             -> code compiles SPOs/groups -> SR v0.2
    -> direct: one call -> complete final SR v0.2
```

Each method sees the complete selected reasoning, including all prepared elements,
without external context. Supported coreference, division and recursive unpacking
are internal decisions in the one call. No separate reference rewrite is made.
Both use the same general semantic instructions and paired fictional examples;
only their final response contract differs. The prompts request no written
reasoning trace. Both prepared development profiles use provider low reasoning.

direct_compiled v0.1 returns objects plus an ordered sections array of id/trees.
Each tree node has id/edges and optional note; direct relationships remain direct
node edges, while needed event/state nodes collect occurrence-specific properties.
AND/OR and same-section content refs use the existing tree convention. Labels are
complete in the same call; there is no pending-label model call. Missing labels
remain errors. The shared compiler allocates stable SPO/group IDs, preserves
alternative bundles and declares explicitly wrapped literals. No source quotes or
rewrite are fabricated: source_spans_checked is false.

direct v0.11 returns only objects and ordered sections with fixed id/heading,
statements and groups. The model allocates these records and their references.
Code checks section ownership and the existing final SR contract. Correction remains
an independently configured legacy facility; both prepared profiles disable it.

Both methods preserve Indonesian relationship wording, qualification/scope,
connectors/endpoints and _unk_, and exclude implicit legal inference. These are
generation requirements, not certified semantic checks. Observation keeps usable
error-bearing outputs as candidates and does not accept or verbalize them.

The profiles direct_compiled_v001_retained_five.json and
direct_v011_retained_five.json reuse c0001 through c0005 from saved v23 packet
snapshots. They do not reinstate the reset train/test allocation. They request
the same model/route, few-shot style, low reasoning and 262144 output cap, with
correction/reconstruction/judge off. No tests, prompt/example execution, compilation
or model requests have been made for this increment. Evaluation components and
historical artifacts are unchanged.

Older milestone descriptions below retain their original call counts.

Status: realization notes updated on 10 November 2026. This file connects the
[conceptual design](TRANSLATION_PIPELINE_DESIGN.md) to concrete intermediate outputs
and the implementation boundary. It records decisions discussed in conversation; discussion
continues there, and this document is updated accordingly. It is not an executable
specification, a task queue, or an automatically loaded model prompt.

<a id="current-implementation-nested-spo-decomposition-v09"></a>

<a id="current-five-step-pipeline"></a>

## Previous implementation: task-scoped prompt cleanup (v0.24)

V0.24 keeps the v0.23 procedure and validation policy below. The five templates use
English instructions, retaining Indonesian source/representation wording. Qualification
definitions remain general; repeated inline narratives and validator implementation
details are removed. Eleven fictional chains keep their coverage with source-supported
labels and uncertainty in issues instead of provenance/inspection text in labels.
Supplied trees are not called semantically accepted. The direct system, verbalizer,
judge, providers and SR format are unchanged. Source inspection only; no tests,
compilation, prompt/example execution, new run profile or model calls.

The context remains the selected article/element reasoning. Five model calls share
one flat registry:

1. Inventory: flat entities only; no passage rewrite or identity clusters.
2. References: minimally resolve occurrences against that fixed registry, preserving
   meaningful naming variants; no independent extraction or preferred-name collapse.
3. Division: organize main predications with dependent scope; registry is read-only.
4. Unpacking: reuse known IDs and introduce only nodes needed to represent content.
5. Labels: name exactly pending IDs. Code compiles SPOs/groups and declares literals.

At the user's request, v0.21's identity grouping and final reconciliation call are
removed. Keep the other improvements: supported ID reuse, minimal substitutions,
preserved names/relationship assertions and inspection-only uncertainty. No independent
entity re-extraction at each stage. Eleven fictional chains illustrate the five handoffs;
the identity-group-specific chain is removed. Mechanical checks still do not establish
semantic identity or faithfulness.

Final SR v0.2 contains objects and sections with SPOs and logical AND/OR groups.
Element containers and AND/OR are unchanged. The shared v0.3 readers, verbalizer
v0.10 and correction v0.8 retain saved-output compatibility only. Direct also targets
v0.2, with its separate prompt/procedure. Old artifacts are not migrated.

Layout v9 uses 02_translation/06_assembly; recorded v8 paths still resolve to
06_identity/07_assembly. Top-level reconstruction/evaluation remain phases 03 and 04.
The retained v0.23 translation-only profile is staged_v023_train_random5_observe.json,
destination v23_train5_observe. It reuses the same five training packets sampled
with seed 20261110. Model/route, cap and low-only-unpacking policy are retained.
Correction/reconstruction/judging are off. No tests, compilation, fixture/prompt
execution, paid runs or commits accompanied this revision.

V0.23 preserves qualification and scope in division descriptions and unpacked
relations. A multiword qualified predicate remains one relationship when appropriate;
seolah olah memiliki must not be reduced to memiliki. More complex qualified content
stays attached to its governing relation. Labels retain source qualification in
activity heads where needed; IDs/notes cannot carry otherwise missing meaning.
The temporal predicate determines the endpoints before nesting: setelah A, B becomes
B --setelah--> A, whereas A kemudian B becomes A --kemudian--> B. State clauses
remain explicit states without inferred actions or causes. Two new fictional chains
illustrate these general principles. Verbalizer v0.11 and judge v0.3 are unchanged.

### Validation policy

Set translation.validation_mode to strict (default) or observe. Observation is
available for all three methods and requires correction:false. It adds no model calls or repair step.
execution configuration passes the policy through batch/case/TranslationServices;
checks/policy.py scopes a per-handoff collection to avoid shared worker state.


Observation retains the earlier consumable failures and now handles source-audit
errors independently of preparing semantic handoffs. Missing/malformed fragment
metadata, wrong passage citations, invalid occurrence values and unlocatable quotes
remain errors. Each unresolved link retains null start/end; no quote is repaired
or matched approximately. Division descriptions and fixed section ownership stay
available for unpacking, together with the full selected element text.

For example, source black_berry and a generated quote black berry do not align.
Observation retains source_quote_not_found, marks that description's source link
unresolved, and continues unpacking/labels/compilation. Downstream requests explicitly
identify unverified description IDs; the summary/quote is not treated as evidence.

Independent checks keep running. Continuity, source order and overlap
checks requiring unavailable offsets report status:not_checked with a reason.
Coverage and unknown-marker coverage are unavailable for affected passages, rather
than reported as passed or as proven gaps. Other passages still receive checks.
The weaker final section-level unknown-marker presence check remains available.
Stage validation.json, assembly validation and final candidate_validation.json
carry errors and skipped_checks. Source-link artifacts identify unresolved units,
links and checked/unavailable passages. coverage_check_complete:false and
source_spans_checked:false do not claim coverage/alignment success.

Malformed JSON/duplicate keys, missing computational fields or tree roots, unresolved
content dependencies, ambiguous identity conflicts and cycles still block their
consumers. The failed check remains recorded, and dependent stages get blocked:true,
blocked_by and can_continue:false. No missing semantic structure is fabricated.
Strict mode retains its rejection policy. This runtime change adds no repair call.

When all handoffs are consumable, code assembles the candidate even if checks failed.
Any recorded stage errors or final structural errors produce
05_final/candidate.json + candidate_validation.json, with pipeline_valid:false,
no accepted_representation, and translation_outcome:candidate_with_validation_errors.
Assembly also retains its candidate and combined stage errors. Case status remains
failed (exit 2); reconstruction/judging are not run on that unaccepted result.
This is distinct from a case that never produced a candidate. Batch
stop_on_failure:false allows the remaining cases to execute independently.
Error-free outputs use the existing accepted representation/final-validation paths.
Historical runs and strict-mode correction behavior are unchanged.

## Previous implementation: connector endpoints across units (v0.20)

The shared output side now uses verbalizer v0.9, reconstruction judge prompt/validation
v0.2 and artifact layout v7. These changes apply to direct and staged SRs without
changing translation or the SR schema. New case bundles place retained/generated
translation in 02_translation, reconstruction in 03_reconstruction and judging in
04_evaluation, with final artifacts in 05_final. See
[the execution guide](EVALUATION_EXECUTION.md#reconstruct-saved-srs-then-judge).
The fresh reconstruction_v020_deepseek_haiku_two_theft_v2.json profile is prepared
only; no tests, prompt/fixture execution or live runs for this revision.

Five model calls, intermediate JSON shapes, compiler, validators and final SR v0.2
are unchanged. Unpacking now explicitly identifies connector endpoints across the
whole element before writing roots. A leading selanjutnya can join an earlier
nested event to the current event; it does not ask for a later event inside the
current unit. Reuse the target's event ID and describe its properties at its own root.
The previous relevant event is a candidate, not an automatic attachment rule.
Discussion markers and ambiguous attachments must not create invented event links.

The ninth fictional chain demonstrates a nested source event and forward event ID
across two descriptions of one punctuation-free account. A final source scan checks
boundary connectors and trailing details. These are model instructions, not a new
semantic validator or a guarantee of complete content preservation.

The prepared full-run profile is
configs/experiments/staged_v020_deepinfra_high_unpacking_two_theft.json. It uses
standard deepinfra/fp8, high reasoning only for unpacking, none elsewhere, a
262,144-token output allowance and a 1,200-second request timeout. Correction,
reconstruction and judging remain disabled. The allowance is a ceiling, not a
request to consume that many tokens; actual reasoning/output usage is recorded.

The authorized focused trial starts from the exact retained v0.19 unpacking inputs
for Bondowoso and Sukoharjo, then runs unpacking, pending labels and compilation.
It does not regenerate inventory, references or division. Its separate evidence
directory is runs/development/v20u2di_high; the full-run profile's destination is
different. Changed prompt/examples, reasoning and cap are tested together, so this
trial cannot isolate which change causes a difference. Earlier run artifacts remain
untouched. Only normal live-run validations are authorized; no separate tests.
The [focused trial](../runs/development/v20u2di_high/review.md) is now terminal:
Bondowoso's partial tree contains dropping -> selanjutnya -> transport across units,
but generation emitted 406571 trailing whitespace characters inside incomplete JSON.
The client was stopped; server cancellation and final usage/cost are unconfirmed.
Sukoharjo was not started after that uncertain request. No labels, compilation,
accepted SR, correction, reconstruction, judge or separate automated tests followed.
The specific partial connection is encouraging; the high-reasoning setting is not
validated for complete runs. The prepared full-run profile remains unexecuted.

The user-run follow-up profile is
configs/experiments/staged_v020_deepinfra_low_unpacking_two_theft.json. It runs all
five stages afresh for both manifest cases, with low reasoning only for unpacking
and none elsewhere. It retains cap 262144, timeout 1200, standard DeepInfra and
disabled correction/reconstruction. Output: runs/development/v20t2di_lo_unpack.
This profile has been prepared but not executed; the user will run and report it.
It does not replay frozen upstream outputs or isolate reasoning from upstream variation.
The user subsequently completed this full low-reasoning run: both cases passed
first-pass structural checks, with ten calls/attempts and no unreported usage.
Source faithfulness has not been independently assessed. The prepared saved-SR
follow-up configuration is reconstruction_v020_deepseek_haiku_two_theft.json:
DeepSeek V4.1 Flash 1017 verbalization, then a separate Haiku 5.5 reconstruction
judge, without rerunning translation. See the
[execution guide](EVALUATION_EXECUTION.md#reconstruct-saved-srs-then-judge).

## Previous implementation: stricter unpacking conventions (v0.19)

This is a focused prompt/naming revision on top of v0.18. Five calls, intermediate
JSON shapes, compiler, validators, stage folders and final SR v0.2 are unchanged.
No event-type field or new semantic-validation rejection rule is added.

Unpacking explicitly inspects the subject/node, predicate, target, and wording that
would become a value or label. A hidden additional predication is separated into
connected relationships, retaining dependent purpose/condition/attribution scope.
Stop when each edge expresses one relationship/property. Do not shorten valid
multiword phrases such as belum sempat menjual or split actual identifying details
and quotations unnecessarily. Event nodes remain legitimate subjects of event properties.

New particular-event references use ev_ plus a descriptive body: ev_membawa_kamera_01,
ev_penyerahan_mobil_01. Ordinary entities/concepts/claims do not automatically get
that prefix. Existing inventory IDs remain unchanged, and legacy names still pass the
same validators. Prefix classification is model-directed, not mechanically verified.
An ev_ reference does not establish occurrence/completion. The label-completion prompt
preserves it exactly. All eight fictional chains are aligned through node IDs, target
references and pending-label keys; their source text/division excerpts are unchanged.

Verbalizer v0.8 receives the same symbolic core and treats ev_ only as a structural
hint. Labels and explicit relationships still supply all substantive content. It does
not infer an action from the remainder of the ID or require older events to be renamed.
No source text, metadata or new field is passed to the verbalizer.

The implementation initially had source inspection only. The later authorized
[v0.19 run](../runs/development/v19t2di_none/review.md) used
configs/experiments/staged_v019_deepinfra_none_two_theft.json with standard DeepInfra,
reasoning none, correction/reconstruction off. Bondowoso's unpacking was rejected for
selanjutnya -> null in a unit beginning with that connector, despite whole-element
context. Sukoharjo passed through label completion/compilation: 62 objects, 94 SPOs,
8 groups, 4 sections, with 23 ev_-prefixed IDs. Its money-use/daily-needs/purchase
relationships are omitted from the tree even though its source excerpt retains them.
Some inspected long predicates are separated; source faithfulness is not established.
Nine complete calls/attempts, 201.281 seconds, USD 0.01705356016 complete reported cost;
no provider/storage errors, retries or truncation. No additional automated tests,
corrections, reruns or independent judging. Verbalizer v0.8 was not executed and remains
unverified. Different stochastic upstream outputs prevent an unpacking-only comparison.

## Previous implementation: context-aware unpacking and code encoding (v0.18)

The five calls are inventory, references, division, unpacking and pending-object
labels. The last call retains the internal name translation_encoding and existing
05_encoding directory, but its response no longer contains statements or groups.
Code compiles those records from the accepted tree, then collects final SR v0.2.
No packet format, provider control, correction or reconstruction behavior is changed.

### Context and division

Each element is the context scope. Its resolved passages and divided units are
displayed together, followed by its accepted trees when requesting labels. A divided
unit is an output/source location, not an independent semantic context. Division
keeps manageable dependent continuations together; larger connected accounts can
still span units. Unpacking explicitly resolves a leading connector's two endpoints
from the entire element, reusing semantic IDs across roots. It does not connect
unrelated neighbours or infer chronology from order alone. Genuine ambiguity stays
in issues for review; no endpoint is invented automatically.

Eight fictional chains illustrate the policy. One keeps a relative continuation
with its antecedent; another preserves selanjutnya across two description roots.
The final responses in every chain contain only new_objects labels. Participant
roles and modifier attachment are also clarified in the unpacking instructions.

### Model output versus code output

| Boundary | Result | Owner |
| --- | --- | --- |
| Division | Same description/source_fragments format | Model; source partition checks in code |
| Unpacking | Same trees keyed by fixed description IDs | Model; structural checks in code |
| Final call | new_objects: exact pending ID-to-label dictionary, optional issues | Model; missing/extra keys rejected |
| Tree compilation | Placements of SPOs/groups, stable record IDs, record_sources paths | compilation.py |
| Literal declarations / collection | Explicit value labels, unchanged final SR v0.2 | Existing code |

For example, an accepted tree relationship:

```text
penilaian --berdasarkan--> AND(keterangan_saksi_adi, keterangan_saksi_budi)
```

becomes two berdasarkan SPOs and an AND group by code. The model does not choose
whether to emit that group. Nested target properties remain part of the compiled
contents. For OR, each complex alternative gets its own complete AND bundle so its
individual properties are not offered as alternatives. This is serialization of
the supplied operator structure, not inference of an unstated conjunction.

Content refs reuse records in the referenced unit, including forward refs; headings
and cyclic refs remain prohibited. Ordinary event-ID edges do not copy the other
event's tree. Identical triples are reused within a unit, with all tree locations
retained. IDs s_000001/g_000001 are allocated in deterministic traversal order while
avoiding semantic/unit IDs. No identity merging, canonicalization or source-based
relationship repair occurs in the compiler. Pending activity labels stay source
heads; other labels retain enough supported context to identify their referents.

### Inspection files and limits

Under 05_encoding, output.json is the model's labels. compiled.json contains the
code-produced placements after literal allocation, plus record_sources mapping each
statement/group ID to its unpacking tree path(s). declarations.json audits literal
values; inspection.json checks tree retention; source_links.json maps units to records.
Shared graph checks and any invalid candidate remain unchanged. The recorder permits
compiled.json explicitly; existing stage paths and old run artifacts are untouched.

An absent AND group was a serialization-contract defect in v0.17.1, not by itself
proof that both contents lost meaning. The compiler emits the agreed explicit groups
consistently. It also preserves a semantically wrong tree: source-to-tree fidelity,
correct connector attachments and label quality still require review. The existing
retention checker is a structural guard, not a full Boolean-equivalence proof.

The implementation initially received source inspection only. The later authorized
[v0.18 run](../runs/development/v18t2di_none/review.md) used
configs/experiments/staged_v018_deepinfra_none_two_theft.json: standard DeepInfra,
reasoning none, correction/reconstruction off. Both cases reached first-pass structural
acceptance. Bondowoso compiled 388 statements/45 groups; Sukoharjo 97 statements/9
groups. All tree-retention checks passed. The recorder saved compiled.json normally.
The live Bondowoso output includes OR; no content refs occur in either output, so
reference compilation was not exercised by this run.

Sukoharjo's bringing/handover/sale account is kept together and selanjutnya now links
handover to sale. This shows a connected merged unit, not a live cross-unit success.
Semantic defects remain: an activity node performs mengendarai, money-use/purpose
structure is flattened away, and Bondowoso uses whole-clause predicates. Ten calls
completed in 275.016 seconds, USD 0.01929474960 reported cost. No separate automated
tests, extra reruns, reconstruction or judge followed. See the review for exact
source passages, triples, counts and limits; source-faithful translation is not established.

## Previous implementation: portable schema, full local checks (v0.17.1)

The first authorized v0.17 run failed at inventory for both cases: DeepInfra returned
`Grammar error: Unimplemented keys: ["propertyNames"]`. No model output was generated;
neither case reached local result validation. Requests, errors and incomplete usage
are retained under `runs/development/v17t2di_none`.

V0.17.1 keeps the five calls, examples and SR unchanged. It removes the provider
requirement for propertyNames, schema negation and uniqueItems. This is an explicit
portable schema contract, not an automatic downgrade or fallback after an error.

| Requirement | Provider grammar | Local validation |
| --- | --- | --- |
| Scalar IDs | Shared ID pattern | Full ID match and contextual membership |
| Dictionary keys | Dynamic string keys | Full readable-ID match |
| Text | String, minimum length 1 | Nonblank text |
| Unary null | Allowed as a direct endpoint | Rejected for the known standalone links |
| Conjunctions | At least two non-null tree members | Same arity plus contextual checks |
| Group members | Readable IDs, nonempty array | Uniqueness, closure and tree retention |

The instructions state these local requirements explicitly. All previous local
checks remain active. No new model correction or retry on invalid output was added.
The authorized compatibility rerun uses
`configs/experiments/staged_v0171_deepinfra_none_two_theft.json` and is retained under
`runs/development/v17t2di_none_r2`. It keeps standard DeepInfra FP8, no reasoning,
131,072 output tokens, no correction and no reconstruction. No separate automated
test suite was run. Structural success still requires separate source-meaning review.
The [completed rerun review](../runs/development/v17t2di_none_r2/review.md) records nine
complete calls without provider/storage errors. Bondowoso reached encoding, where two
explicit AND groups were absent; Sukoharjo's unpacking still used selanjutnya -> null,
now caught locally. No accepted final SR exists. Selected source review finds further
semantic defects despite the structurally passing intermediate stages.

## Previous implementation: aligned syntax and contextual checks (v0.17)

The five calls, content/reference forms and final SR v0.2 are unchanged. V0.17
addresses schema/validator drift without adding another extraction layer. Infrastructure
and all retained run outputs stay unchanged.

| Requirement | Provider schema and local syntax checks | Additional local context |
| --- | --- | --- |
| Semantic IDs/dictionary keys | Shared lowercase underscore pattern; no free-text string in an ID slot | Membership/declaration and collision checks |
| Literal words | Explicit {value: nonblank text}; spaces are allowed inside the value | Code allocates an ID, preserving the label |
| Edges / SPOs | Two / three items; nonblank predicates; shared null-target rule | All required tree relationships must survive encoding |
| Standalone known links | Must have a non-null target, including untuk/selanjutnya | Correct meaning/attachment still requires semantic review |
| Conjunctions | At least two non-null tree targets/content members | Group membership and content-reference scope/cycles |
| Final groups | AND/OR, nonempty unique readable member IDs | Declared statement/group references and matching tree coverage |
| Division | Nonempty sections, descriptions and source-fragment arrays | Fixed sections, exact excerpts/order/coverage |

ID_PATTERN and the known-link pattern are shared definitions in contracts.py. They
are used by native schemas and local checks. Source passage/section identifiers retain
their supplied wording; semantic IDs have the stricter naming convention. The known
link set is intentionally not a complete grammar or semantic connector classifier.
Root/content-reference membership, cycles, source spans and tree-to-SR coverage need
the actual input and remain contextual checks. Native schema validity cannot certify them.
New native constraint support has not been verified by a model call in this increment.
[DeepInfra documents JSON Schema mode](https://docs.deepinfra.com/chat/structured-outputs)
but does not enumerate support for individual keywords on that page. In particular,
the new `not` and `propertyNames` constraints still need backend verification. Local
checks remain active; this update adds no silent schema downgrade or fallback call.

For a property-target AND of two activities, either group layout is accepted:

1. AND of the two connecting statements, with every nested detail still encoded.
2. AND of the full property bundles.

The first is preferred in the focused example. This removes an unnecessary hard
requirement that all nested details belong to one particular AND group. An empty
groups array still fails when the tree requires conjunction. Content-level conjunctions
and OR over complex alternatives retain their full contents/bundles; the retention
check is not a complete Boolean-scope equivalence proof.

The unpacking prompt is reduced from 6,124 to 3,563 characters; encoding from 4,962
to 3,110. These are character counts, not token/cost measurements. No new tree form
or call was added. Two of seven authored chains now demonstrate evidence IDs/literals
and intended purchases connected by AND, with their nested details outside that group.
Definition wording in the example now uses source predicate adalah consistently.

The v0.17 standard DeepInfra config keeps no reasoning, no correction/reconstruction,
131,072 output tokens and the same two-case manifest. It is prepared, not executed.
No tests, compilation, fixture/prompt execution or model calls accompanied this change.
Better source fidelity is not established by this source-only inspection.

## Previous implementation: retain connections during unpacking (v0.16)

Five calls remain. Division retains source connectors and dependent scope. Unpacking
attaches a connector as it encounters the connected content, then recursively unpacks
its target without dropping the link. A final source scan verifies existing attachments;
it is not a separate linking call. Literal cue presence alone never proves an attachment.

Participant conjunctions remain property targets: `kepada -> {and: [didik, hengki]}`.
Content conjunctions now work at a root, combining complete contents:

```json
{
  "trees": {
    "d_a1_u1_1": {
      "and": [
        {"id": "budi", "edges": [["mengendarai", "mobil_taksi"]]},
        {"ref": "d_a1_u1_2"}
      ]
    },
    "d_a1_u1_2": {
      "id": "membawa_01",
      "edges": [
        ["pelaku", "budi"],
        ["objek", "mobil_taksi"],
        ["untuk", {"id": "diserahkan_01", "edges": [["objek", "mobil_taksi"]]}]
      ]
    }
  }
}
```

This is an authored shape illustration, not a run result. A content `ref` denotes
another description's complete content for grouping. It is never a final SPO endpoint
or object declaration. References must stay in the same section, cannot point to headings,
and cannot form cycles. AND/OR content members are node expressions, nested conjunctions
or references; bare entity IDs belong only in property targets. No artificial event
wrapper is needed around the direct driving relation.

An event link crossing descriptions stays an ordinary edge to the semantic event ID
defined elsewhere, e.g. `membawa_01 --kemudian--> penangkapan_01`. No duplicate event
is created just to attach the connector. dan does not imply time, and sequence does
not imply cause or completed intention. Unclear scope is reported in issues.

Encoding copies the tree predicates/endpoints and groups the full member contents.
`preservation.py` checks every unpacked edge against its owning placement, including
literal labels, nested targets and cross-description content references. It requires
matching AND/OR group leaf coverage. Missing edges/groups reject the encoding handoff
with tree paths and expected triples. Successful reports are saved as encoding's
`inspection.json`. This is a structural retention check; it does not prove the
tree itself is source-faithful or all nested logical scopes are semantically correct.
It also does not reject unsupported extra assertions merely because all tree edges survive.

New activity labels name the source activity, such as membawa or diserahkan, rather
than paraphrasing participants/purpose/location. Those details belong in edges and
cannot be recovered from labels as a substitute for missing structure.

Seven connected fictional chains cover direct relations, content AND across roots,
content OR within a coarse unit, participant conjunction, nested purpose, event sequence
across descriptions, uncertainty, definitions and _unk_. The v0.16 DeepInfra config is
prepared only. No tests, compilation, fixture/prompt execution or model calls were run.
Final SR v0.2 and identity-grouping deferral are unchanged.

## Previous implementation: source descriptions to property trees (v0.15)

Five calls remain separate: entity inventory, reference resolution, division, unpacking
and encoding. Division identifies manageable activities/states/relationships/propositions
in the selected reasoning. Each fixed ID owns its description and exact source excerpts.
Unpacking breaks down THAT SOURCE into properties, recursively unpacking embedded content.
It neither replaces the division description nor has to complete the object registry.

| Stage | Required output | Structural responsibility |
| --- | --- | --- |
| Inventory | entities: flat ID-to-label dictionary | Nonempty labels/readable IDs; no kind wrapper |
| References | Complete resolved passages, optional issues | Passage IDs/order, line breaks and _unk_; deterministic diff, not semantic certification |
| Division | Sections of descriptions with exact source_fragments | Fixed sections, continuous excerpts, ordered full partition; code assigns IDs |
| Unpacking | trees keyed by fixed description IDs, optional issues | Node/edge shape and root membership; collect pending object names without requiring declarations |
| Encoding | new_objects and SPO/group placements per description | Complete object declarations, valid graph references/groups/types, no content cycles |
| Code assembly | Final candidate and mappings | Persist the checked SR v0.2 candidate; shared controller decides structural acceptance |

### Minimal unpacking result

```json
{
  "trees": {
    "d_a1_u2_5": {
      "id": "barang_sesuatu",
      "edges": [["tidak perlu mempunyai", "harga_ekonomis"]]
    }
  }
}
```

The matching division record already contains the unchanged description and exact source
excerpt. id is a readable semantic name, not a mandatory label-plus-description record.
Each node has id, edges and optional note when clarification is necessary. A node can
contain further nodes, and/or target combinations, explicit value targets or unary null.
There is no sources dictionary or duplicated source text per participant/child.

New names such as barang_sesuatu and harga_ekonomis are allowed. inspection.json records
them in pending_objects with their exact tree locations. A pending name is not accepted
as a proven entity/meaning; it is an encoding task to resolve from the source. The initial
entity inventory is deliberately incomplete. Existing inventory IDs retain their labels.

Encoding declares additional objects it actually uses, for example:

```json
{
  "new_objects": {
    "barang_sesuatu": "barang sesuatu yang dibahas dalam uraian",
    "harga_ekonomis": "harga ekonomis yang disebut dalam uraian"
  },
  "placements": [{
    "unit_id": "d_a1_u2_5",
    "statements": [{"id": "s_harga", "spo": ["barang_sesuatu", "tidak perlu mempunyai", "harga_ekonomis"]}],
    "groups": []
  }]
}
```

These are shape illustrations, not model-run results. A bare target name might instead
need to become a predicate; encoding must not declare every pending item blindly. Source
roles/scopes matter: a person is accused of an offence, not the element being defined;
a state is not the person who bears responsibility. Explicit {value: text} targets are
declared by code with an audit. There is no guessed label for an unresolved final ID.

### Files to inspect

Each stage retains input.json, output.json, validation.json and the shared request/log
records. input.json now projects task-relevant fields instead of copying the whole runner
state. system.txt/user.txt remain the exact prompt; input.json is its structured input.

- References: rewrite_audit.json. The next stage's input contains the resolved handoff;
  no duplicate resolved.json is saved.
- Division: descriptions.json adds stable IDs without rewriting descriptions. source_links.json
  gives exact positions and coverage, without inherited empty statement/group maps.
- Unpacking: output.json is the authoritative tree. inspection.json links roots to source
  locations and lists pending names/paths. No duplicate tree.json or child source list.
- Encoding: declarations.json audits literal allocations. If final graph validation fails,
  candidate.json and every graph error are retained. Error entries identify that artifact,
  exact JSON paths and record IDs. On success, ordinary final/translation artifacts contain
  the checked representation and code assembly saves mappings.

Malformed records can stop at the first invalid structure, with an exact node/edge path;
final graph validation collects its full error list. Error reports distinguish missing
fields from unknown references. This is not semantic evaluation or automatic correction.
The shared run controller still rejects an invalid final candidate, or invokes its existing
final-reference repair only if explicitly enabled. The prepared v0.15 configuration disables
correction; no intermediate repair or automatic paid retry was added.
No identity grouping/deduplication is implemented. Original runs keep their old contracts.

### Annotation policy and evidence

Division's granularity is a project annotation policy, not unrestricted model choice.
The working rule is one main predication (activity, state or relationship with its
participants) with attached qualifications whose scope must survive. Distinct coordinated
activities can separate; nested purpose/condition/attributed content remains connected.
The LLM applies this policy; boundary correctness still needs semantic review.

[Graphene](https://aclanthology.org/C18-1195/) motivates clause/phrase decomposition with
contextual relationships retained. [RED guidelines](https://github.com/timjogorman/RicherEventDescription/blob/master/guidelines.md#when-many-words-relate-to-one-event)
show why multiple words need not mean multiple events and why semantic decisions differ
from selecting annotation spans. These inform our adaptation; neither validates a unique
Indonesian judicial-text decomposition or our exact JSON convention.

Five connected fictional examples cover multi-activity passages, nested purposes,
conjunction, direct SPOs, suffixes, uncertain pronouns, generic definitions, pending
declarations and _unk_. configs/experiments/staged_v015_morph_none_two_theft.json is
prepared but unexecuted. This increment has source inspection only: no tests, compilation,
fixture/prompt execution or model calls. Evaluation protocols and final SR v0.2 are unchanged.

## Previous implementation: five tasks with compact trees (v0.14)

The five model calls remain separate: inventory, references, semantic division,
recursive unpacking and SPO encoding. Code then assembles final SR v0.2. The new
config configs/experiments/staged_v014_morph_none_two_theft.json was used for the
[authorized non-reasoning pilot](../runs/development/v14t2morph_none/review.md).
Eight calls returned with zero reasoning tokens, USD 0.014074266 total, in 242.359
seconds. Division passed with 65/25 descriptions, but both cases stopped at unpacking
for missing declarations. Bondowoso reference output changed; Sukoharjo stayed unchanged.
Neither reached encoding/literal declaration/assembly, so those new paths remain
unexercised by real cases. No separate tests, correction or paid rerun followed.

Division now returns description plus exact source_fragments. A description names
one main activity, state, relationship or proposition, retaining attached qualifications.
One punctuation-free passage can yield multiple descriptions. The fixed example chain
demonstrates leaving a taxi with a purpose, driving it, and bringing it for a handover
as distinct descriptions within one passage. Code still checks partition/source order
and assigns description IDs. These IDs are bookkeeping, not semantic object IDs.

Unpacking returns a compact semantic forest and a separate trace:

```json
{
  "trees": {
    "d_a1_u1_1": {
      "id": "membawa_mobil",
      "description": "kegiatan membawa mobil yang disebut dalam uraian",
      "edges": [
        ["pelaku", "terdakwa"],
        ["objek", "mobil_taksi"],
        ["untuk", {
          "id": "penyerahan_mobil",
          "description": "penyerahan mobil yang disebut sebagai tujuan",
          "edges": [["objek", "mobil_taksi"], ["kepada", {"and": ["didik", "hengki"]}]]
        }]
      ]
    }
  },
  "sources": {
    "penyerahan_mobil": [{"passage_id": "p1", "text": "untuk diserahkan kepada didik dan hengki"}]
  }
}
```

This is a shape illustration, not a new empirical result. Root nodes inherit their
division source excerpts. Nested nodes require their own source entry in the same
element. Existing entity nodes need no repeated description; new IDs require one.
Targets are declared IDs, nested nodes, explicit {value: text}, and/or conjunctions,
or unary null. A structural heading can map to null. Bare unknown string references
are rejected by tree inspection. Properties need no source ordering or parent-span
containment: the trace establishes evidence separately. No per-participant quote
arrays or separate inter-node connections array remain. Cross-root links use semantic
node IDs in ordinary edges. Each edge can be atomic; a full path can contain several SPOs.

Encoding remains a separate LLM call, not a deterministic tree compiler. It receives
the resolved source, description index/trace, inventory and compact trees. It returns
new_objects plus exactly one placement per division description, collecting all nested
relationships at their supporting root. Conjunction targets expand into statements
and AND/OR statement groups, never final groups of bare object IDs. Node definitions
already declare new referents. null-tree placements must be empty.

Code declares explicitly marked literal targets, allocates collision-safe readable
value IDs and saves declarations.json. Original value strings are retained exactly.
An undeclared raw ID is not assigned a guessed label; it remains invalid. Semantic
errors such as a health state acting as a responsible person still require review.

No entity/occurrence grouping or deduplication is implemented. Distinct IDs and their
descriptions remain available for a later explicit same-referent grouping operation;
surface similarity must not silently merge individuals, groups or intended/actual acts.
More elaborate coreference mention clustering remains deferred. The four connected
fictional chains now demonstrate multi-description passages, direct SPOs, nested
purpose, conjunction, suffix resolution, ambiguity, unary state and literal _unk_.

Code owners: contracts.py defines schemas; trees.py inspects compact trees and declares
values; handoffs.py derives each input; prompts.py selects the focused task and its
connected examples. The earlier v0.13 pilot remains evidence for its own contracts,
not a verified result for this representation revision.

## Previous implementation: five separate tasks (v0.13)

Each prepared packet makes five sequential model calls. There is no grouping of
tasks and no API recursion per node. Models see the whole selected discussion under
fixed article/charge/element containers. External packet context is retained only
in the original packet, not the model input. No new legal inference is introduced.

| Stage / folder below 02_translation | Model input | Required model output |
| --- | --- | --- |
| translation_entities / 01_entities | Original selected text and fixed section headings | entities: ID-to-description dictionary; optional issues |
| translation_references / 02_references | Original selected text, inventory and uncertainties | passages: all original IDs with complete minimally resolved text; optional issues |
| translation_division / 03_division | Resolved selected text, inventory and uncertainties | sections with descriptions, each containing only exact source_fragments |
| translation_unpacking / 04_unpacking | Resolved text, inventory, uncertainties and checked description roots | sections of recursive units, explicit connections and optional issues |
| translation_encoding / 05_encoding | Resolved text, inventory, uncertainties and checked unpacked structure | new_objects and placements of SPOs/groups on existing unit IDs |
| translation_assembly / 06_assembly | Code-derived encoded units and inspection mappings | Final objects/sections plus structural report; no model call |

### Entity inventory and reference handoff

The initial entities dictionary is deliberately incomplete. It establishes explicit
people/items/places/documents/concepts, not final graph objects or all mentions.
The reference call cannot rewrite that inventory or invent an identity for an unclear
expression. It preserves lexical heads: rumahnya can become rumah adi, with house
identity deferred. It keeps descriptive predicates such as adi adalah teman budi.
Original text remains saved; downstream model text is the resolved copy.

Code checks IDs/order, line breaks and _unk_ counts, then derives rewrite_audit.json.
No model-generated coordinates, token numbers or annotation tags are requested.
The diff does not certify correct identity or reference-only changes. An unresolved
issue is carried forward, not silently turned into a resolved identity.

### Description division

Each section has descriptions: [{source_fragments: [{passage_id, text, occurrence?}]}].
Fragments quote the resolved text exactly. Code assigns readable root IDs such as
d_a1_u1_1, checks ordered nonoverlapping spans, and requires no uncovered lexical text.
A description can span adjacent passages; it retains attached purpose/condition/etc.
Headings remain selected text and can later have no factual assertions. No summaries
or SPOs are returned here. The assigned roots are saved in tree.json.

### Recursive unpacking

Every root ID/span is fixed by division. Each recursive node has id, source_fragments,
description, relation, referent, participants and parts. relation is null at roots;
children name their parent relation. referent is an existing inventory entity or null.
participants contains {role, entity_id, source_fragments}. Participant evidence may
come from earlier text in the same element, allowing an explicitly shared subject
without adding source words or inventing the performer of a passive action.

connections contains {from_unit, to_unit, relation, source_fragments} for supported
links between nodes, including separate roots. Do not infer chronology from order.
Code checks IDs, exact source quotes, root preservation and child containment. A
relationship may need further unpacking; stop at clear relationships/participants,
not at an arbitrary depth. The tree is inspection structure, not automatic truth,
AND, causation or a final graph object per node. A handover under untuk stays a purpose.

### SPO encoding and assembly

Encoding returns new_objects plus exactly one {unit_id, statements, groups} placement
per unpacked node. Each graph record is placed once. Source units are not copied or
renamed by the model. Code attaches records to the retained nodes and reuses existing
source-span and SR validation. It derives unit/statement/group/section mappings.

A simple relationship can be one direct SPO. Multiple properties can share an entity
or activity object. A full root-to-leaf path can contain multiple SPO edges. Statement
references describe content attributed/assessed/cited as a ground; action time/place
must not attach to the actor-property statement. AND/OR groups contain statements
or groups, not bare object IDs. Semantic completeness remains subject to review.

### Prompts, configuration and prepared data

contracts.py owns response schemas; handoffs.py owns transitions and structural checks;
prompts.py selects exactly one template/schema and derives example inputs from checked
upstream responses. Five fictional chains cover direct relationships, article/element
scope, purposes, engine/vehicle distinction, ambiguity, conjunction and embedded -nya.
Each template describes its own task, without an essay about the rest of the pipeline.

The configuration used by the authorized development pilot is
configs/experiments/staged_v013_morph_none_two_theft.json. It uses the existing Morph
connection and reasoning_effort none for all five stages, 65,536 maximum output tokens,
concurrency one, correction/reconstruction off. Model/provider settings remain outside
translation. stage_generation_configs can independently override any of the five calls.

Versioned packets in data/development/staged/v013/packets/ add inspected unsur 1 to
all six development cases, including the combined Bale Bandung source line. Older
packet IDs/selection files and run artifacts remain untouched. Manifests select two
theft cases, all five theft cases, or all six cases. Original PDFs remain unverified.

The implementation initially had source inspection only. The later authorized
[non-reasoning pilot](../runs/development/v13t2morph_none/review.md) made nine calls,
all with zero reported reasoning tokens. Both reference outputs were unchanged.
Bondowoso failed unpacking source order; Sukoharjo completed encoding but failed
graph validation with 23 undeclared references. Neither reached accepted final SR.
No separate automated tests, fixture execution, correction or reconstruction followed.
Existing structural validators are runtime safeguards, not semantic acceptance. The more elaborate
mention/identity-clustering design remains deferred rather than implemented here.

## Previous implementation: minimal reference rewriting and nested SPO decomposition (v0.12)

Staged v0.12 makes two semantic calls for the complete prepared packet: references,
then recursive decomposition containing the actual SPOs and groups. Code collects
the result into unchanged final SR v0.2. There is no third graph-model call, per-node
API recursion, new classifier, implicit legal reasoning, correction/judge pass or
direct fallback. Direct translation and reconstruction semantics are unchanged.
The authorized [Morph/direct-rewrite pilot](../runs/development/v12t2morph/review.md)
records the v0.12 live outcome and limitations. The preceding
[coordinate/high-thinking pilot](../runs/development/v11t2h/review.md) retains its
historical contract. No separate tests, compilation or fixture execution accompanied
these runs. Structural completion does not establish semantic faithfulness.

| Boundary | Input | Output |
| --- | --- | --- |
| Reference call | Original selected passages/context inside fixed article/element scope | Entity-only referents and complete minimally rewritten passages; optional context/issues |
| Reference inspection | Model-written text and original input | Structural report, resolved handoff and code-derived rewrite_audit.json |
| Decomposition call | Whole resolved discussion, entities, fixed scope and reference issues | new_objects, ordered sections of nested units, optional issues |
| Deterministic assembly | Checked nested units and registry | Shared objects, ordered section statements/groups, derived mappings and structural report |

The response requires referents and passages, with optional context and issues. Every
passage contains its original id and complete rewritten text; omitted context is
carried unchanged. The model is instructed to substitute only supported entity
references and necessary suffix spacing. It must copy other spelling, quantities,
predicates, connectors, whitespace and _unk_ literally. No model-generated columns,
offsets, tags or occurrence searches remain. Thus rumahnya can become rumah terdakwa
while the house-to-person relationship remains available for decomposition.

Code checks entity record shapes, passage membership/order, exact line-break sequences
and unknown-marker counts. It then derives token/whitespace source/output differences
for rewrite_audit.json. These differences include both source and resolved coordinates,
calculated by code for inspection only. Alignment neither places replacements nor
repairs text. The audit explicitly leaves meaning and reference-only change validity
unverified; copying errors and wrong referents still require review.

The prompt resolves inner references before remaining mentions. Later rumah tersebut
can identify the supported house. It must not silently replace rumahnya with an
ownership assertion or confuse the entity inside pemiliknya with the whole owner phrase.
The preceding coordinate/flat-tag responses remain only in retained historical runs.

Generation profiles are independent of prompts. model.stage_generation_configs maps
known stage names to profile paths and merges each override over global controls.
The exact effective settings and profile fingerprints are recorded. The Morph pilot
configs/experiments/staged_v012_morph_rewrite_two_theft.json uses low reference reasoning
while retaining global high for decomposition. Its routing profile pins morph/fp8,
requires parameter support and disables fallback. Morph's catalog entry was checked
before dispatch. Changing host, reasoning and reference contract together is a
development check, not an isolated comparison of any one factor.

Observation mode/intermediate correction remain deferred. Structural errors still
stop invalid dependencies; the inspection diff does not introduce a semantic judge.

IDs use readable lowercase source-based names with underscores, such as membawa_tas
or penilaian_sertifikat. Source/context mention order controls registry presentation;
code does not renumber IDs or infer identity from labels. The reference schema and
parser accept only kind entity plus label, without antecedent fields. Activity,
request, allegation and proposition clauses, including their referring expressions,
remain literal for decomposition to interpret in context. Entity
referents enter final objects automatically. The registry is not the exhaustive object
inventory; decomposition can declare new supported participants/activities/concepts.

### Nested response contract

The top-level response requires new_objects and sections. Abstract reference bindings
are no longer part of either handoff; code does not rewrite statement endpoints.
Optional issues records
unresolved meaning or boundaries; it is not a semantic confidence score.

Each section has its supplied id and an ordered units list. Code copies the prepared
heading. Every unit contains these five fields:

| Field | Meaning |
| --- | --- |
| id | Readable analysis-unit ID, distinct from all object/statement/group IDs |
| source_fragments | Exact resolved-text {passage_id, text} quotes, optional 1-based occurrence |
| statements | Explicit {id, spo: [subject, predicate, target]} records |
| groups | Explicit {id, operator: AND or OR, members} records |
| parts | Smaller units recursively following this same shape |

An isolated relationship can be one direct SPO. Several properties can share an
existing entity. A particular activity/state gets an anchor when its participants,
circumstances, reference or scope require one. Descriptions are concise yet specific;
they do not replace the relationships they summarize. Use source-sensitive Indonesian
wording, preserving negation/modality and intended rather than assumed completed acts.
Statements about attributed/assessed content use statement/group references. A group
qualifying two assessments is a group of statements, not an ordinary paragraph object.

Unit source spans cover complete descriptions and their nested qualifications without
absorbing unrelated text. Parent spans enclose children; ancestor overlap is expected.
Siblings follow source presentation order and need not be disjoint. Cross-line spans
cover consecutive passages without skipping intervening wording. Code checks literal
matches, order, containment and passage coverage, reporting lexical gaps. Parent spans
covering all words do not prove correct boundaries or sufficient semantic decomposition.
Empty statement/group lists remain possible for structural headings/containers; the
prompt requires exposing meaningful omissions rather than inventing assertions.

Every semantic connection, including cross-unit links and shared scope, is an explicit
SPO. Tree edges themselves create no AND, chronology, causation or occurrence assertion.
Each record has one owning unit; code derives ownership mappings instead of asking
the model to repeat unit/connection bookkeeping. Forward statement/group references
are allowed, while final shared validation still rejects missing endpoints and cycles.
Unknown markers must be literally source-covered and reachable from represented
content in the unit/subtree that quotes them. These are structural safeguards only.

### Prompts, artifacts and integration

The prompt describes observable operations: understand the complete discussion,
identify coherent descriptions, apply direct-SPO sufficiency, recursively unpack
attachments, express explicit connections, and inspect omissions/additions. It returns
the structured tree, not a free-form reasoning essay. Four connected fictional chains
cover direct SPOs, cross-line purpose/non-completion and suffix/unknown references,
and literal claim anaphora with conditional grouped assessments. The added entity
span chain demonstrates rumahnya followed by rumah tersebut, standalone nya after
penasehat hukum, and a normal mobil mention in mesin mobil menyala. Real development answers
are not runtime demonstrations.

The recursive provider schema uses a compact $defs/unit with $ref. This avoids an
arbitrary fixed nesting depth. Gemini documents recursive structured schemas, but
provider limits can reject large/deep schemas; no live compatibility check accompanies
this change. See [Gemini structured output documentation](https://ai.google.dev/gemini-api/docs/structured-output).

Saved model artifacts stay in 02_translation/01_references and 02_decomposition.
Decomposition also saves source_links.json and its actual nested tree.json.
Code-produced mappings/validation go to 02_translation/03_assembly. Run metadata has
two translation_stage_statuses; translation_assembly is explicitly marked model_call:
false and has no prompt version or usage entry. Full final-SR eligibility and any
explicitly enabled final-reference repair remain owned by the shared execution runner.
Correction stays off by default; no intermediate repair was introduced.

The old numeric normalizer and active graph prompt were removed. Historical outputs,
three-call requests, failed runs and their recorded versions remain unchanged. The
earlier contracts and examples below document their own historical milestones.

The [v0.9 two-case rerun](../runs/development/v9t2/review.md) stopped at reference
annotation in both cases: nested rumahnya tags and mobil marked as a suffix. It did
not exercise decomposition. V0.10 addresses that task/format boundary through an
entity-only contract and code-derived suffix handling. Semantic entity selection,
correct antecedents and complete spans still require review; this increment has no
new execution evidence.

## Current implementation: explicit reference and predication handoffs (v0.8)

Historical v0.8 contract, superseded by v0.9 above. The heading remains for older links.

The research target remains faithful translation of explicit text into SPOs, not a
derived verdict or an inferred proof. The three calls still run once per prepared
packet, preserving its fixed article/element sections. A whole element is the reading
context; a line is only a source location. Default output allowance remains 24,576
tokens per call, with correction disabled. This increment has source review only:
no automated tests, compilation, fixture execution or model calls were performed.

| Step | Input | Output and deterministic work |
| --- | --- | --- |
| References | Exact selected text/context in prepared article/element containers | Model returns typed `referents` and full `<ref>`-annotated passages. Code verifies exact copying, replaces whole mentions, assigns sequential `rN` IDs and resolves antecedent source links. |
| Decomposition | Resolved text, referents, reference issues and retained scope | Exact `source_fragments`, central `predicate`, supported `arguments`, parent/qualification links, optional shared occurrences and explicit connections. Code derives locations, coverage and the inspection tree. |
| Graph | Checked decomposition, referents and retained scope | Direct/event/claim SPOs, new objects, abstract-reference bindings and unit/connection mappings. Code assembles sections, binds aliases and normalizes IDs only for a structurally valid core. |

### Full mention replacement

The first model copies text and inserts flat tags; it does not calculate offsets:

```text
Source:    rama mengambil kamera canon berwarna hitam
Annotated: <ref id="r1">rama</ref> mengambil <ref id="r2">kamera canon berwarna hitam</ref>
Resolved:  r1 mengambil r2
Registry:  r1 = {kind: entity, label: rama}
           r2 = {kind: entity, label: kamera canon berwarna hitam}
```

A tag replaces its entire mention, including multiple words. Removing tags must recover
the exact source. Tags cannot nest or overlap; each closes within its passage record.
Code derives coordinates and substitutes against the original text without position
drift. No token numbering or model-generated character positions are introduced.

For an embedded reference, retain the relational head:
`nenek<ref id="r1" form="suffix">nya</ref>` becomes `nenek r1`, not just `r1`.
Whole-phrase replacement is appropriate only when the selected span names that referent;
it must not swallow a separate ownership, purpose, attribution or action clause.
Ambiguous mentions remain literal and are reported in `issues`. `_unk_` remains literal.

### Identity registry versus graph inventory

`referents` maps each `rN` to `{kind, label}`. Entity includes concrete entities, people,
collectives and named concepts. It can be introduced on its first mention; this stage
need not discover every graph object in advance. The label preserves supported names,
aliases and identifying details without absorbing independent relationships.

Event and claim references additionally require `antecedents`: exact `{passage_id, text}`
quotes, with optional `area` and 1-based `occurrence`. For example, `pengambilan tersebut`
can refer to `rama mengambil kamera`, and `pernyataan tersebut` can refer to the content
`kamera itu milik dewi`. Preserve those antecedent clauses for decomposition; replace
only their referring expressions. Code checks the quotes and converts their boundaries
to resolved text. Original and resolved coordinates remain inspectable. A quote cutting
through a replaced mention, or a whole antecedent swallowed as one replacement, rejects
the stage. Source matching does not prove the identity decision itself.

Graph output contains `referent_bindings`, e.g. an event `r4 -> e1` and a claim
`r7 -> s3`. Entity referents become graph objects automatically. Event aliases bind to
event objects whose roles are expressed through SPOs; claim aliases bind to statements
or groups expressing their content. They do not become objects hiding whole clauses.
Context-only content is not additional translation material.

### Concrete decomposition and stable conventions

A predication is one central relation with its arguments. It can be an action, state,
ownership, property or definition. Each unit's `predicate` quotes the central wording
exactly, retaining negation/modality; `null` marks a heading, larger container or attached
qualifier without its own central predication. Arguments point to a source referent
or an embedded unit, exactly one target. For `rudi menyatakan [kamera milik dewi]`, the
ownership unit can be the content argument of the saying unit. This records attribution,
not an independently invented ownership finding.

One predication may need several binary SPOs. Use a direct SPO when sufficient. Create
an event only when shared participants/circumstances, reference, scope or event-to-event
links require an anchor. Flat independent predications are valid. Do not force causal
links, legal templates, a fixed number of units, or one unit per line/tuple.

Code orders graph records by their earliest supporting unit, preserving ties. Final
IDs are `o1, o2, ...` for ordinary objects/concepts/values, `e1, e2, ...` for event
anchors, `s1, s2, ...` for statements, and `g1, g2, ...` for groups. Object numbering
follows first graph use; unused declarations follow registry order. Section IDs/headings
are retained. `mappings.json` contains the alias bindings and old-to-final `id_map`.
This normalization changes identifiers only: it neither merges entities nor rewrites
predicates. Invalid candidates retain their original IDs for final validation.

Three fictional prompt chains demonstrate these contracts, including event/claim
anaphora. Real corrected development answers remain outside model prompts. Historical
runs retain their original formats and versions. Direct translation is unchanged.

Remaining work is empirical: run authorized development inputs, inspect each saved
handoff for identity, decomposition/scope and graph errors, then review source-free
reconstruction separately. SFT preparation and experimental comparisons follow a
stable convention; no dataset generation or training is performed by this increment.

## Implemented cross-line units and connections (v0.7)

The three calls remain references -> decomposition -> graph. They read the prepared
packet's article/element membership; there is no punctuation restoration, sentence
tokenizer, new classifier, automatic semantic correction or direct fallback.

- References copies `_unk_` literally and cannot wrap it in a replacement tag.
- Decomposition units contain `id`, `source_fragments`, `parent_id`, and `connector`,
  with optional `about` and `arguments`. Each source fragment is `{passage_id, text}`,
  optionally with a 1-based `occurrence`. Multiple fragments must cover consecutive
  lines without skipping intervening non-whitespace text. The model decides whether
  lines continue one meaning or describe separate meanings. Siblings retain source order.
- `connections` contains `{id, from, relation, to, cue}` records. Source order and
  event chronology are separate. Code locates literal cue candidates within/between
  endpoints, including a cue immediately before the first endpoint. Multiple matches
  are retained as ambiguous candidates rather than silently selecting one.
- `source_links.json` saves per-unit fragment coordinates, connection cue candidates,
  fragment-only coverage gaps, and unknown-marker positions. Gaps can include wording
  represented in connector metadata; neither coverage nor matching proves semantics.
- Graph output adds `connection_statements`, mapping every connection to nonempty
  graph records. Every unit containing `_unk_` must map to content reaching the marker.
  The assembled final core still contains only `objects` and ordered `sections`.
- Verbalizer v0.6 receives only the valid SR. Its prompt requires the exact `_unk_`
  spelling and damaged surrounding expression. `04_verbalization/preservation.json`
  records a literal-marker presence check. Missing `_unk_` rejects the reconstruction
  while retaining its raw response and accepted SR. This presence check does not prove
  that every unknown occurrence or surrounding amount was preserved correctly.

The two fictional prompt chains now use the new contracts. The first includes an
action broken across lines, separate adjacent meanings, explicit sequence/non-completion
connections, and an unrepaired unknown amount. Failed live outputs retain their original
prompt versions and bytes. No automated tests accompany this increment.

The authorized [focused development run](../runs/development/s7/review.md) completed
all three v0.7 stages and source-free verbalization on a fresh fictional passage:
11 units, one cross-line unit, three connections and 20 SPOs. The literal damaged
amount survived reconstruction. The preceding real Sleman Ad 4 v0.5 attempt failed
final SR validation with 46 undeclared-reference errors; v0.6 exposed an overly strict
connector-location check, corrected in v0.7. This is limited development evidence,
not demonstrated reliability on full judgments. Correction stayed off throughout.

## Agreed direction: one ordered tree per element

The [element-rooted design](TRANSLATION_PIPELINE_DESIGN.md#element-rooted-decomposition)
is the current conceptual target. Each complete prepared element discussion supplies
one tree root. Its children follow source presentation order; related material can
be decomposed further beneath a child. Meanings with no direct semantic connection
still belong to this same element tree.

```text
Article/charge context
`-- Element root (prepared section ID and heading)
    |-- First part of the reasoning, in source order
    |   `-- Smaller meanings and their attachments, where needed
    |-- Next part of the reasoning
    |-- Further parts ...
    `-- Stated element conclusion, if it occurs here in the source
```

This is textual ordering, not a timeline or proof. A conclusion stays wherever it
occurs, including before later discussion. Common indentation implies membership,
not AND, causation, or support for the conclusion. Explicit semantic connections
can refer across branches. The diagram is illustrative, not a new executable schema.

### Input terminology

| Term | Meaning |
| --- | --- |
| Element discussion / chunk | Complete selected reasoning for one element, or an actual prepared combined-element discussion; the tree's scope. |
| Source segment | Existing packet `passages[]` record; often a line or same-line slice, not necessarily a sentence. |
| Sentence or clause | Linguistic structure within the discussion; it can cross source-segment boundaries. |
| Meaning unit | A decomposed proposition, attached qualification, or connecting expression. |

Read all source segments of the element together and retain their IDs, exact wording
and positions. Do not require one sentence, one source segment and one tree child
to coincide. A chunk is a semantic scope; the number of chunks per model call is a
separate execution choice. Input packet preparation remains unchanged.

### Mapping the design to the existing staged output

The `sections[].units` contract supplies a prepared section with an
ordered unit list. `parent_id: null` units become children of that section in the
saved tree; nested units use parent links. The section is the organizational root,
not another content unit to invent. This shape can illustrate the agreed hierarchy,
and v0.7 checks sibling order and source spans. Exact semantic granularity and attachment
quality remain model decisions to inspect in retained outputs.

The final v0.2 section remains a container for statements/groups. The decomposition
tree stays intermediate: this agreement adds no tree field to the final SR and does
not make section IDs valid SPO content references.

Supported entity identities can be shared; a later duplicate-entity-ID reconciliation
step is optional and undecided. Events primarily organize local descriptions and
supported local references. Global event matching is not required. Local scope does
not change case-wide ID uniqueness or the shared dictionary's technical storage.
Connections between events use ordinary SPOs and retain intended/non-completed scope.

### Next design discussion and implementation boundary

Work through a complete element's ordered tree: the meaning units, attachments,
cross-references and their eventual SPO realization. Structural recognition inspired
by CoDe-KG can be integrated into decomposition; explicit classification can later
be compared with a baseline using the same output target. Graphene informs retention
of contextual connections. The design guide contains the references and scope decisions.

The initial documentation update introduced no executable changes. The subsequent
v0.7 increment above implements the revised contract and prompts, without a classifier,
entity reconciliation, canonicalization or repair stage. Source-free reconstruction is the primary planned fidelity
assessment, supplemented by structural checks and targeted source/SR inspection; it
does not by itself prove fidelity.

The following notes retain earlier implementation milestones. For current execution
configuration/provider support, consult [CODEBASE.md](CODEBASE.md) and
[EXPERIMENT_SYSTEM_PLAN.md](EXPERIMENT_SYSTEM_PLAN.md). Those concerns are independent
of the element-tree design.

## Earlier direct and staged milestones

The current direct implementation is translator v0.10: one joint initial translation call
per prepared packet, followed by eligible structural reference correction. The prompt
now places shared referent resolution/minimal mention substitution before connected
decomposition and graph construction, favoring events as subjects of their properties.
It returns only v0.2 SR JSON, without a saved reference rewrite or decomposition tree.
V0.10 prioritizes a direct SPO whenever sufficient, keeps identifying entity descriptions
in labels while decomposing relationships, checks argument roles and constructs event
statements before their groups. Its two revised fictional pairs include simple direct
and conceptual relationships. Its [five-case run](../runs/development/20261026-direct-v010-five-case/review.md)
accepted four SRs structurally and rejected Bale Bandung's correction-created cycle.
Source inspection found local role/item improvements alongside severe accepted repair
damage. No tests, reruns, fixes, reconstruction or independent judging were performed.
The preceding authorized [v0.9 five-case run](../runs/development/20261026-direct-v09-five-case/review.md)
exercised v0.9 and its preceding demonstrations: four structurally accepted
SRs and a rejected initial cycle in Bale Bandung, with one first-pass valid case.
Source inspection found substantial errors, including hidden definitions and incorrect
roles. No tests, reconstruction or independent semantic judging were run.

The earlier v0.8 implementation was extracted as the selectable `direct` system with
model execution supplied through a runtime interface. Its templates were initially
moved without rewriting their bytes. That refactor received source inspection first.
The later authorized [five-case direct check](../runs/development/20261025-direct-refactor-five-case/verification.md)
exercised the translation-only path: four accepted SRs and one cycle rejection after
correction, with no import, configuration or transport failures. Its five initial
request bodies matched the previous v0.8 run byte for byte. No reconstruction,
independent semantic judging or broad test suite was run.
The first staged implementation now provides the saved substitution, decomposition and
graph stages described below. Its first authorized [three-case run](../runs/development/20261027-staged-v01-hard-three/review.md)
stopped every case at reference validation: overlapping substitutions or nonexistent
quote occurrences. No resolved handoff, decomposition, graph or final SR was produced.
Three normal requests used 31,204 tokens; no fixes, reruns, tests or reconstruction.
Hosted adapters and model profiles remain proposed.

## Current staged implementation

The following is the historical v0.1-v0.8 implementation account. The current v0.9
contract and two-call routing are described at the top of this guide.

After the first v0.1 run, v0.2 changed the reference annotation mechanism. Decomposition and graph
receive no original text. References returns a complete reference-annotated copy instead
of an occurrence-based edit list. The later [annotation attempt](../runs/development/20261027-annot2/review.md)
received three normal responses, all rejected at references for nested tags or source
copy changes. Local path failures and their recovery are preserved; no paid response
was repeated. No code/prompt fixes, automated tests, corrections or downstream calls
were performed. Historical v0.1 requests/outputs remain unchanged.

The v0.3 prompt-only revision distinguishes a whole phrase
from the reference embedded inside it, preserves relational head words, requires flat
tags, and reinforces exact copying of noisy judicial text. Both fictional demonstration
chains and their downstream handoffs were updated together. Parser behavior and response
contracts were unchanged. The later [v0.3 run](../runs/development/20261027-a3/review.md)
completed Bale Bandung structurally, rejected Bondowoso's source changes and reached
MAX_TOKENS during Sleman's decomposition. Its source review found remaining semantic
errors. See [PROMPTING.md](PROMPTING.md) for the revision and its literature rationale.

The v0.4 scope increment introduced the projection of prepared `analyses`, retaining
article/charge and element membership through all three calls, and checks decomposition
against fixed container IDs, headings and passage membership. Article-level passages
outside element discussions retain their own ordered shared sections. Labels are
container metadata, not additional source assertions. One shared dictionary spans the
case; joint provisions and combined elements follow the prepared index. Missing scope
is rejected before the first model call rather than inferred automatically. The six
[structured development copies](../data/development/staged/README.md) supply manually
prepared membership without rewriting archived packets or selected text.

The staged default output ceiling is now 24,576 tokens per call. Single/batch
`--max-output-tokens` sets another positive integer; provider-specific model limits
still apply. Direct/standalone verbalization defaults remain 8,192. The request's neutral
setting reaches Gemini serialization and is saved with run/batch metadata. Correction
remains disabled by default, with no intermediate repair. V0.4 has source inspection
only: no tests, prompt-compilation checks or model calls have exercised it.

Select `--translation-system staged` in `translate`, `run`, or `scripts/run_batch.py`.
This first version makes three initial calls per complete prepared packet, keeping
element discussions organized within the decomposition. All three use the configured
translator model through the existing runtime; no provider/model is hardcoded in stages.
The original packet and upstream packet preparation stay unchanged. Model input presents
only IDs/text in clearly labelled CONTEXT and SELECTED PASSAGES blocks, retaining passage
order and exact text/newlines, inside prepared article/element containers derived from
the packet's `analyses` index. The upstream packet builder itself is unchanged.

| Stage | Model output | Code-produced inspection output |
| --- | --- | --- |
| References | Typed `referents`, full annotated `passages`, optional `context`/`issues` | `resolved.json` with complete resolved passages/context and resolved antecedents; `replacements.json` with code-derived source/resolved positions |
| Decomposition | `sections` of source-anchored units, `shared_occurrences`, `connections`, optional `issues` | `source_links.json`, plus a nested `tree.json` derived from parent links |
| Graph | `new_objects`, `referent_bindings`, `sections` of graph records, `unit_statements`, `connection_statements`, `occurrence_objects`, optional `issues` | `mappings.json` with bindings/ID map, followed by assembled v0.2 SR and final structural validation |

Stage schemas are defined in `spo_legal/translation/staged/contracts.py`; prompts and three
connected fictional demonstrations live in that folder's `prompt_templates/`. Demonstration
inputs for later stages are derived from the preceding reference/decomposition records.
Corrected development-case answers are not supplied as examples.

Reference response contract v4 contains typed referents and every selected passage as {id, text},
in the original order. Text is copied exactly with <ref id="r1">mention</ref> annotations.
Code strips only those tags and requires exact source equality, including whitespace,
punctuation, case and newlines. Unknown IDs, malformed/nested tags and ordinary mentions
cutting through words are rejected. There is no word-number/offset/occurrence generation
task for the LLM. The copied text is not HTML-escaped or parsed as arbitrary XML.

An attached suffix is marked as nenek<ref id="r1" form="suffix">nya</ref>.
Code replaces just nya (or -nya) with a space and the ID, preserving the lexical head
and surrounding punctuation. Standalone nya is a normal whole-mention annotation.
All references are rendered against the unchanged source in one pass, avoiding position
drift after earlier replacements. Optional context annotations use the same exact-copy
rule; omitted context is carried forward unchanged. Code derives both source and resolved
coordinates for inspection. Exact copying cannot establish antecedent/span correctness;
quantifiers or relationships wrongly swallowed by a tag remain semantic errors. No
omitted actors or other participants are inserted into the resolved passage.

Decomposition uses flat units with `id`, exact `source_fragments`, `predicate`, `parent_id`, and
`connector`. Each fragment carries `passage_id` and `text`; optional
`occurrence` distinguishes repeated fragments. Optional `about` identifies the object/unit
being qualified; `arguments` records supported referents or embedded-unit content separately from text.
Shared occurrences connect separate units discussing the same supported action. Parent
links must be acyclic and remain in one section. Every selected passage must have a unit;
this does not prove that every meaning was retained. Context cannot be quoted as a unit.
Code also saves a nested view; it is not a second independently generated decomposition.
Explicit `connections` remain separate from nesting and source order. The current
contract at the top of this document describes cross-line and cue-location checks.

Decomposition receives only the complete resolved passages/context and established
referents, without a second copy of original text. Graph construction receives only the
saved decomposition and referents. The prompt requires reporting missing/conflicting intermediate
information rather than silently bypassing it. Code carries entity identities and binds abstract referents, then
copies section order/headings from decomposition. A missing source heading is stored as
empty in decomposition and gets the neutral container label `Uraian pertimbangan` in the
final core, because existing v0.2 requires a nonempty heading. This label is not a source
quotation. Each unit needs a mapping entry; empty mappings remain visible, including
structural headings. Mappings refer to the initial assembled graph, not later repairs.

### Failure and correction controls

For staged execution, `enable_correction` defaults to false. CLI `--correction` enables
the existing **final-SR reference repair only**; `--no-correction` disables it.
`--reference-corrections 0|1|2` provides an explicit budget; otherwise staged defaults to
zero and direct to two. Explicit enabling with a zero budget is rejected. Intermediate
repair is not implemented. Invalid intermediate output stops that case and saves its
stage report; no silent retry, direct fallback or independent judge is added. Provider
transport retries remain a separate, recorded existing policy.

Batch `--stop-on-failure` defaults to true for staged and false for direct.
`--no-stop-on-failure` records a failed case and proceeds to the next case. Dependent
stages of the failed case remain unrun. Summary records retain unstarted packet IDs.
Failure categories, per-stage statuses, prompt versions, requests/responses and usage
are retained. Contract validation, model-reported issues and semantic review are distinct.

Staged v0.1 uses the live/injected model-runtime boundary. The existing fixture mode
accepts only a final SR, so it is rejected for staged execution before run creation;
it does not simulate the three stages. Saved-stage replay/resume and per-stage model
selection are not implemented. A live run or any tests require separate user authorization.

## Objective and starting boundary

Translate explicit judicial reasoning into faithful, connected SPO statements. Preserve
what the court states, including definitions, qualifications, evidence, conclusions,
and stated grounds. Do not supply missing premises or independently decide guilt.

Start with an already prepared packet and its selected element discussions. Input
selection is upstream, not another translation stage. Read a complete unsur discussion
before decomposing its parts, with supplied context available for reference resolution.
Preserve actual combined-element discussions and references across sections.

The direct projection keeps passage/context IDs and text. Staged v0.4 additionally
consumes the prepared `analyses` index and carries its fixed article/element containers
through each call. This uses existing packet metadata; it does not change the upstream
extraction experiment or rewrite selected passages.

## Concrete procedure and its outputs

```text
Prepared element discussion + relevant supplied context
                         |
                         v
Shared referents + passage with referent substitutions
                         |
                         v
Decomposition tree retaining wording, attachments and scope
                         |
                         v
Connected graph: shared objects/events + SPO edges and groups
                         |
                         v
The same graph packaged as v0.2 representation JSON
```

These are semantic responsibilities and proposed observable artifacts. They do not
require one model call each. Direct v0.9 instructs these responsibilities within one
call and exposes only the candidate SR; it does not save the intermediate rows below.
JSON packaging is formatting, not a separate interpretation.

| Responsibility | Input | Output |
| --- | --- | --- |
| Identify and reuse referents | Original passages, context, and available case referents | Shared object descriptions, substituted passages, and mention-to-source links |
| Decompose connected meanings | Resolved passages and object descriptions | A tree of clauses and attached relationships, with resolved-source links and cross-references |
| Construct the graph | Saved decomposition and referent descriptions | Event/object declarations, SPO statements, explicit AND/OR groups where needed, and tree-to-SPO mappings |
| Package the graph | Those declarations and records, plus source section membership | Candidate v0.2 `objects` and ordered `sections` |

The original text remains preserved beside derivatives. Referent substitution, decomposition,
and graph construction can reveal missing referents; extend the shared dictionary
without silently replacing established identities. Reuse relations for the same
meaning and direction, while preserving differences in qualification or scope.

## Worked reference substitution: Bondowoso p220

The source is [the substantive Bondowoso packet](../deprecated/data/packets/bondowoso_substantive.json),
passage `p220`. The complete unsur provides context; this example covers one passage.
It is an illustrative researcher draft, not gold or a new model result.
The displayed `p220` tree below is a local subtree within its complete element tree,
not a separate top-level reasoning tree. Other selected parts of that element remain
under the element root in source order, even without a direct relation to `p220`.

Original wording:

> bahwa terdakwa mengambil buah kelapa karena disuruh neneknya yaitu saksi karyati alias b niwati dengan maksud untuk dijual dan uang hasil penjualannya dipergunakan untuk membeli obat neneknya namun belum sempat dijual terdakwa telah ditangkap oleh pihak yang berwajib berdasarkan laporan saksi moh samsud berikut dengan barang bukti buah kelapa

The first transformation substitutes referents. It does not paraphrase the verbs,
change voice, simplify the account, or replace its connectors with new wording.
Descriptions of identified referents accompany the substituted text:

```json
{
  "terdakwa": "terdakwa dalam perkara ini",
  "buah_kelapa": "buah kelapa yang dibahas dalam pengambilan ini",
  "nenek": "nenek terdakwa, saksi karyati alias b niwati",
  "uang_hasil_penjualan": "uang hasil penjualan buah kelapa yang dimaksud",
  "obat_nenek": "obat nenek terdakwa",
  "pihak_berwajib": "pihak yang berwajib",
  "laporan_moh_samsud": "laporan saksi moh samsud",
  "moh_samsud": "saksi moh samsud"
}
```

Substituted wording, with line breaks added only for display:

```text
bahwa terdakwa mengambil buah_kelapa
karena disuruh nenek
dengan maksud untuk dijual
dan uang_hasil_penjualan dipergunakan untuk membeli obat_nenek
namun belum sempat dijual terdakwa telah ditangkap oleh pihak_berwajib
berdasarkan laporan_moh_samsud
berikut dengan barang bukti buah_kelapa
```

Replacing a descriptive noun phrase must not discard the description. The next
stage receives both the substituted wording and the object descriptions. Expressed
relationships inside descriptions, such as the grandmother relationship or the
report's author, may also need explicit graph edges.

Object descriptions identify referents; they must not become a place to hide entire
actions or claims. Do not resolve ambiguous mentions or merge different events merely
because their words or participants match.

## Worked decomposition tree

A complete element discussion supplies the organizational root. Within its ordered
children, identify clauses and inspect attached phrases/clauses recursively. A passage
or sentence is a source/linguistic boundary, not an atomic meaning. Retain what each
part qualifies; do not split mechanically at every comma or conjunction.

For this single-segment example, the local subtree is shown below. Its `p220` label
is a source anchor for the example, not a required extra node or a final-SR field:

```text
p220
|
|-- terdakwa mengambil buah_kelapa
|   |-- karena
|   |   `-- [terdakwa] disuruh nenek
|   `-- dengan maksud
|       |-- [buah_kelapa] dijual
|       `-- dan: uang_hasil_penjualan dipergunakan
|           `-- untuk
|               `-- membeli obat_nenek
|
`-- namun
    |-- [buah_kelapa] belum sempat dijual
    `-- terdakwa telah ditangkap
        |-- oleh
        |   `-- pihak_berwajib
        |-- berdasarkan
        |   `-- laporan_moh_samsud
        `-- berikut dengan barang bukti
            `-- buah_kelapa
```

Square brackets mark a recovered omitted referent, not new source wording. The sale
and medicine purchase remain inside the intended plan. The later sale mention refers
to the same proposed sale. The arrest is connected to its not having been possible
yet; this is not a claim that a sale could never happen.

Stop splitting when a relationship can be expressed clearly and its attachments have
a clear destination. A meaningful clause can require several SPOs. Do not turn every
leaf into an independently asserted fact or every connector into its own proposition.

A tree's element root and ordered children organize the discussion; deeper branches
preserve local attachments. Cross-references can record supported shared entities,
claims and local events across branches. Staged v0.1 introduced the parent-linked
contract above. The readable tree here remains an illustrative researcher draft;
ambiguous interpretation must be reported rather than resolved by a new premise.

## From tree branches to graph edges

Graph construction chooses direct relations, event referents, or claim references.
It does not turn every tree node into an event. An item's property can remain direct;
an event can connect participants and circumstances; a claim reference can receive
attribution, stated grounds or an assessment.

For the passage above, introduce event referents alongside the ordinary objects:

```text
e_ambil   = pengambilan buah kelapa dalam passage ini
e_jual    = penjualan buah kelapa yang dimaksud
e_beli    = pembelian obat yang menjadi tujuan penggunaan hasil
e_tangkap = penangkapan terdakwa dalam passage ini
```

The worked proposal uses events as subjects of their properties:

```text
e_ambil -- dilakukan_oleh ------> terdakwa
e_ambil -- barang_yang_diambil -> buah_kelapa
e_ambil -- karena_disuruh_oleh -> nenek
e_ambil -- dengan_maksud ------> e_jual

e_jual -- barang_yang_dijual --> buah_kelapa
e_jual -- hasil_yang_dimaksud -> uang_hasil_penjualan
uang_hasil_penjualan -- dimaksudkan_untuk -> e_beli
e_beli -- barang_yang_dibeli -> obat_nenek

e_tangkap -- dilakukan_oleh --------------> pihak_berwajib
e_tangkap -- terhadap --------------------> terdakwa
e_tangkap -- berdasarkan -----------------> laporan_moh_samsud
e_tangkap -- berikut_dengan_barang_bukti -> buah_kelapa
e_jual -- belum_sempat_dilakukan_ketika -> e_tangkap

nenek -- nenek_dari -> terdakwa
laporan_moh_samsud -- disampaikan_oleh -> moh_samsud
obat_nenek -- untuk -> nenek
```

Each line is an SPO edge; common IDs connect the graph. Predicate wording is a
proposal, not a fixed vocabulary. Creating an event ID does not itself assert that
the event happened. Preserve its intended, denied, conditional or attributed scope.
This event-first direction is now preferred by direct v0.9 and its fictional examples.
The edges above remain an illustrative researcher proposal, not a runtime answer
supplied for Bondowoso. Historical outputs are not rewritten.

A source link points to original packet wording, preferably a passage ID and an
exact character span. Keep original and rewritten coordinates distinct. A tree-to-SPO
link records which branches produced which statement IDs. These mappings remain
outside the final semantic core; they support inspection and do not prove fidelity.

The final core remains shared `objects` plus ordered `sections`, each containing
`id`, `heading`, `statements` and `groups`. JSON assembly adds no new meaning.

## Two selectable translation systems

The system choice concerns how initial translation is performed. Keep it
separate from model selection and from the outer validation/correction/reconstruction
workflow. Both systems sit inside the translation part of `translate` or `run`;
they do not replace the distinction between those commands and `verbalize`.

| System | Initial translation flow | Saved semantic outputs |
| --- | --- | --- |
| `direct` | Original packet -> referent resolution/substitution, decomposition and graph construction inside one main call -> candidate SR | Candidate SR only; no separately inspected rewrite or decomposition |
| `direct` with a separate rewrite stage (proposed) | Saved reference substitution -> one main translation call -> candidate SR | Object list, substituted input and source mapping, then candidate SR |
| `staged` | Reference substitution -> explicit decomposition -> graph construction -> deterministic packaging | Object list/substitutions, decomposition tree, graph/SPO records, mappings and candidate SR |

Both `direct` and `staged` are implemented. Direct remains the default; its referent
handling is internal. Staged exposes three saved semantic stages. A separate two-call
direct-with-rewrite variant remains proposed. There is no staged-to-direct fallback.

For current `direct`, this is one main logical model call. A future separately executed
reference-substitution stage would make two initial calls. Corrections, HTTP retries,
reconstruction and judging are additional work and must be counted separately. Staged
v0.1 makes three initial calls for the complete packet; sections stay inside those calls.
These counts describe one translation invocation. A case processed through several
element invocations can require more calls; record the actual number of input units.

Both systems consume the same selected-source boundary and return the same v0.2 SR
contract. A shared dictionary is scoped to the case, not recreated independently for
each element. Intermediate mappings and stage metadata are additional artifacts.

In the staged system, downstream work must actually consume the saved intermediate
output. Generating a tree for display while independently translating the source again
would not establish that the graph was constructed from that tree. The initial v0.1
design supplied original wording for support inspection. Since v0.2, downstream prompts
exclude it; original text remains available outside model inputs for external review.

## Code boundary and planned extensions

The layout separates translation systems from model execution. Planned files are
marked explicitly:

```text
spo_legal/
|-- translation/
|   |-- contracts.py          # shared translation input/result boundary
|   |-- registry.py           # select direct or staged explicitly
|   |-- direct/
|   |   |-- system.py
|   |   |-- prompts.py
|   |   `-- prompt_templates/
|   |-- staged/               # implemented v0.1; first run rejected reference outputs
|   |   |-- system.py
|   |   |-- contracts.py
|   |   |-- references.py
|   |   |-- decomposition.py
|   |   |-- graph.py
|   |   |-- prompts.py
|   |   `-- prompt_templates/
|   `-- references.py         # planned shared optional substitution stage
|
|-- models/
|   |-- contracts.py          # neutral request, response and model-runtime interface
|   |-- runtime.py            # construct installed adapters; profiles are future work
|   |-- transport.py          # shared urllib/DNS/TLS classification
|   `-- adapters/
|       |-- gemini/
|       |   |-- settings.py   # Gemini credentials and model-name handling
|       |   |-- client.py     # Gemini REST, retry/parsing and counter conversion
|       |   `-- runtime.py    # neutral request/stage binding
|       `-- chat_endpoint.py  # future adapter for a compatible hosted endpoint
|
|-- prompts/common.py        # reusable prompt structures, resources and formatting
|-- correction/              # procedure, edit policy, compiler and template
|-- reconstruction/          # procedure, source-free compiler and fixture rendering
|-- execution/
|   |-- case.py              # coordinate one packet or supplied SR
|   |-- batch.py             # reusable execute_batch() and CLI wrapper
|   |-- calls.py             # recorded model requests and completions
|   |-- recording.py         # artifact writing, metadata and structural reports
|   |-- layout.py            # deterministic artifact paths
|   `-- usage.py             # aggregate standardized token counters
|-- representation/
|   |-- __init__.py
|   `-- schema.py            # shared SR parsing and structural validation
|-- errors.py                # shared safe input/configuration categories
`-- diagnostics.py           # provider-neutral failure guidance
```

The direct, registry/contracts and model-runtime modules are implemented. The direct
procedure uses its own `translation/direct/prompts.py` compiler and templates. Shared
prompt utilities live in `prompts/common.py`; correction and reconstruction each own
their compiler/template. The root Gemini/network/prompt/correction implementations
have been relocated, with active imports and package resources updated. Shared SR
rules and genuinely shared preparation should not drift into duplicated versions.
The batch script is a thin entry point into `execution/runners/batch.py`. Its reusable
`execute_batch()` function owns selection checks, iteration, progress and aggregate
records; `main()` only handles CLI options/output. `execution/runners/case.py` coordinates the
selected translation and calls `correction/procedure.py` or
`reconstruction/procedure.py` when requested. Internal method stages are declared in
the translation contract rather than imported from staged code by the shared runner.
The 28 October extraction retains layout v3, existing prompts and generation controls;
new experiment configuration and revised output routing remain later work. No tests,
compilation, fixture runs or model calls were performed for this extraction.
The follow-up cleanup removes the root compatibility runner/helper files and moves
SR parsing/validation into `representation/schema.py`. Active imports, package
discovery and bundle inventories use that location. Sectionizer runtime 1.3 supports
both the original schema path in retained archives and the new dependency path in
builder 0.9.3 archives; historical archives and outputs are not rewritten. Review of
this cleanup is also source-only, without tests, compilation or model calls.

The implemented translation boundary is:

```text
TranslationSystem.translate(packet, prompt_style, services)
    -> TranslationResult(raw_representation, selected_input, schema_version)
```

`TranslationServices` supplies recorded input, output-artifact and generation callbacks. The
generation callback uses the injected `ModelRuntime` or the supplied fixture response.
`DirectTranslationSystem` invokes it once; `StagedTranslationSystem` invokes it three
times when all preceding stages pass their checks. Stage requests, responses and metadata are
saved by the outer controller; final validation and correction remain outside the system.

System code specifies the semantic stage, instructions and expected response contract.
It does not instantiate a particular provider client, choose model names, read API
keys, or own reconstruction and evaluation. The outer runner handles shared final
validation and the configured bounded correction policy. Detailed semantic correction
and acceptance policies remain a separate discussion.

Existing top-level artifact categories remain. Staged intermediate outputs live under
`02_translation/01_references`, `02_decomposition`, and `03_graph`. The artifact layout
version is now 3; existing paths are preserved. Any further runtime layout
change must update deterministic path mapping and recorded metadata; do not rearrange
historical evidence to resemble a newer system.

## Model selection as an independent choice

Current model names remain configurable through CLI/environment settings. The shared
controller now passes a neutral `ModelRequest` to `ModelRuntime.prepare()`, saves its
prepared body, and calls `configure()` / `complete()` when generation is entered.
`models/adapters/gemini/` owns its settings, REST transport and runtime binding.
The CLI still offers Gemini/fixture; the batch runner accepts an explicit `--provider`
from installed model providers, defaulting to Gemini. Changing a key or model name
alone still cannot select an unsupported endpoint protocol.

Python callers can supply their own runtime using
`execute(provider=<matching-name>, model_runtime=<runtime>)`. The runtime must implement
the contract in `models/contracts.py`, including credential-free request/response metadata.
Fixture runs do not accept a model runtime. An external runtime can own model selection
without modifying the direct translation system.

The proposed next configuration layer supplies model profiles outside each system.
A profile supplies the adapter, model identifier, endpoint where applicable, credential
environment-variable name, and generation settings. Stage-to-profile assignments can
initially point every stage to one profile; they need not require different models.

Illustrative future configuration, not accepted by the current CLI:

```json
{
  "translation": {
    "system": "direct",
    "reference_rewriting": false
  },
  "stage_models": {
    "references": "main",
    "translation": "main",
    "decomposition": "main",
    "graph": "main"
  },
  "model_profiles": {
    "main": {
      "adapter": "gemini",
      "model": "<configured-model-id>",
      "api_key_env": "GEMINI_API_KEY"
    }
  }
}
```

A future hosted small-model profile could instead specify:

```json
{
  "adapter": "chat_endpoint",
  "base_url": "http://127.0.0.1:8000/v1",
  "model": "<served-checkpoint-id>",
  "api_key_env": "HOSTED_MODEL_API_KEY"
}
```

The adapter must match the server's actual protocol. Local model-process launch,
weight loading and fine-tuning are outside the translation system. The runtime
interface can later be supplied by an external package or service without rewriting
the translation stages. Authentication is supplied only when the endpoint requires it.

Adapters translate a neutral prompt/response contract into provider-specific requests
and return text, finish status, returned model identity, usage and attempt information.
The Gemini client keeps native numeric `usage` and adds standardized `normalized_usage`;
shared aggregation reads only the latter. Existing runs keep their original saved
summaries. Reaggregating older raw metadata without normalized fields leaves those
counters unknown rather than importing provider aliases into shared usage code.
Support for structured output, context limits and generation parameters is adapter/model
specific: do not assume that every hosted model supports Gemini's request features.
Unsupported modes must be explicit, rather than silently switching models or formats.
Preserve exact credential-free requests and original responses. Unknown usage stays
unknown, not zero; secrets never enter artifacts.

## Experiment boundary and next implementation discussion

Changing `direct` to `staged` should not require changing the selected data, SR core,
verbalizer or evaluation interface. Changing the model profile should not require
editing the decomposition logic or system prompts. Record both choices independently,
including optional rewriting, stage prompts, generation settings, raw outputs, all
attempts, actual token usage and unresolved failures.

For a comparison of systems, hold the model and shared policies fixed where intended.
For a comparison of models, hold the translation system fixed where intended. Record
capability-driven differences rather than describing them as identical conditions.
Final semantic evaluation still uses the original judicial source; a good-looking tree,
valid JSON, or fluent reconstruction is not proof of preserved meaning.

Implementation status and remaining sequence:

1. Implemented: extract the direct path and inject model execution. The v0.8 refactor
   was exercised by the linked five-case run. Direct v0.9 subsequently updates the
   one-call prompt/examples with early referent handling and the tree-to-graph procedure;
   the linked five-case run records execution and remaining meaning errors. Shared
   correction policy remains v0.7.
2. Implemented: staged v0.1's reference substitution, decomposition and graph path,
   three stage contracts, connected examples and controls. The first three-case run
   rejected all reference outputs; downstream stages remain unexercised.
3. Next discussion: simplify the reference anchoring/selection contract, address the
   recorded meaning risks, then authorize any further implementation or runtime iteration.
4. Add a hosted-model adapter when its serving protocol and required capabilities are
   selected; model profiles remain external to both systems.

Intermediate contracts, graph-stage source access, initial call granularity and controls
are implemented as described above. Model-profile configuration and intermediate repair
remain future work. This document does not authorize model calls, tests, dataset generation
or new correction behavior.

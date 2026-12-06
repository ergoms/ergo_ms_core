# Scientific Concepts and Contribution Identity

Load for problem formulation, substantive terminology changes, diagnosis, or novelty review. For a local edit, inspect the affected concepts and their dependencies; do not build an unrelated glossary.

## Working distinctions

These are working distinctions for analysis, not universal normative definitions. First inspect the discipline, the supplied sources, and the author's explicit definitions. English `methodology` does not automatically mean Russian «методика». Preserve established disciplinary usage and explain material departures from the working distinctions below.

| Concept | Working meaning | What the manuscript should establish |
|---|---|---|
| Approach / подход | An orientation or family of choices for addressing a problem | Perspective, assumptions, selection rationale, and relation to concrete methods |
| Principle / принцип | A foundational rule or constraint guiding reasoning or construction | Rule, justification, applicability, and consequences |
| Method / метод | A justified way of obtaining a specified result or solving a class of problems | Problem class, underlying principle, inputs, operations, outputs, assumptions, and verification |
| Applied methodology / методика | An operational prescription for applying methods under specified conditions | Methods used, ordered procedures, parameters, tools, quality controls, and acceptance criteria |
| Methodology / методология | A framework for selecting, justifying, and relating research methods | Research assumptions, grounds for method choice, relations between methods, and validity criteria |
| Procedure / процедура | A bounded sequence of actions within a larger process | Preconditions, actions, responsible roles where relevant, completion criteria, and output |
| Algorithm / алгоритм | A precisely specified computational or formal procedure | Inputs, defined steps, outputs, correctness conditions, and termination or ongoing-operation conditions as appropriate |
| Model / модель | A purposeful representation of an object, process, or relations | Represented object, variables or entities, relations, assumptions, abstraction limits, and adequacy checks |
| System / система | Interacting elements considered within a defined boundary and environment | Purpose or observed function, boundary, elements, interactions, behavior, and external interfaces |
| Architecture / архитектура | The significant organization of a system and the decisions governing it | Components, responsibilities, relations, interfaces, constraints, and reasons for structural choices |
| Technology / технология | An organized means of carrying out a practical process to obtain a specified outcome | Process, methods, tools, resources, operating conditions, controls, and resulting product or service |

Do not infer a missing element merely from the noun the author uses. A detailed procedure is not automatically a new method; a diagram is not sufficient evidence of a functioning system. A legitimate domain definition may differ from this table.

## Concept map

For central or disputed concepts, record:

| Term and location | Author's definition / disciplinary source | Role and defining properties | Related concepts | Assessment |
|---|---|---|---|---|

Use assessments such as clear, underdescribed, conflicting, or not assessed. Keep source locations precise enough to revisit the original. If a definition is absent, distinguish an explicitly proposed working definition from one attributed to the author.

One research contribution can legitimately include several kinds of artifact. Describe their relationships instead of forcing a single label:

> A model represents the process; a method estimates its parameters; an algorithm implements the computation; a system integrates the implementation; its architecture explains the organization.

This is an example relationship, not a mandatory sequence for every study.

## Contribution check

1. Identify what is claimed in the title, goal, tasks, novelty, results, and conclusions.
2. Locate the actual definition, construction, derivation, implementation, or other artifact supporting that claim.
3. Determine which properties distinguish it from existing work and which were actually evaluated.
4. Check that evidence concerns the same artifact and level of abstraction as the conclusion.
5. Mark a missing description or unresolved classification explicitly; do not invent the underlying artifact to justify its label.

## Developing the described contribution

When asked to develop, explain, or strengthen a method/model/system, do not stop at naming its type or listing missing information. Reconstruct what the supplied work already establishes, then write the strongest coherent description supported by that material. Distinguish completed work from a proposed extension.

| Artifact | Development checks beyond the name |
|---|---|
| Model | What is represented and omitted? Define quantities/entities, relations, assumptions, domain, and the interpretation of outputs. Separate a model specification from evidence of adequacy. |
| Method | Connect the problem and solution principle to inputs, operations, outputs, applicability, and the actual validation. Explain why each material stage is needed. |
| Applied methodology / procedure | Make the existing method executable under stated conditions: sequence, parameters, controls, decision points, and acceptance criteria. Mark unspecified settings; do not choose experimental values retrospectively. |
| Algorithm | Translate the stated method into unambiguous operations and boundary behavior where the source supports it. Distinguish a proposed algorithm from implemented or tested code. |
| System / architecture | Connect purpose, boundaries, responsibilities, interactions, interfaces, and decisions. Separate the organization being proposed from the system actually built and evaluated. |
| Approach / methodology / principle | Explain the organizing idea, its assumptions, grounds for selecting methods, and relation to concrete research operations. Do not claim an executable method solely from a high-level orientation. |
| Technology | Explain how methods, tools, resources, and controls form an operational process, and which parts were demonstrated versus proposed. |

For each material element, separate **reported in the source**, **explicitly derived from it**, **proposed for development**, and **not established**. These are working distinctions, not a compulsory new registry. Definitions and logically entailed explanations can be improved without new experiments; unsupported empirical properties cannot.

Inspect relevant sections and appendices before deciding that a named artifact is only a different, simpler artifact. Lack of detail in the current paragraph is not sufficient reason to downgrade «архитектура» to «модель» throughout a manuscript. Preserve a defensible disciplinary definition even if another label sounds more familiar.

Close the loop from title and goal to tasks, description, results, novelty, and conclusions. A revision to the contribution's identity may require changes in several of those places. Do not call a specification implemented, an implementation validated, or a validated local result universally applicable without corresponding evidence.

Examples of material drift:

- «Предложена модель ... поэтому архитектура превосходит аналоги»: ask whether an architecture is defined and evaluated; a model metric alone does not establish architecture-wide superiority.
- «Разработан метод измерения»: if only an existing method's settings and step order changed, distinguish an adapted методика from a new method and inspect the claimed contribution before relabeling it.
- «Создана система»: if only equations are supplied, distinguish a system model from evidence that a system was implemented or studied as a whole.

## Revision rules

- Correct an unambiguous naming error consistently, including definitions and dependent claims. Explain meaning-changing corrections in the change map from `materials.md`.
- If several interpretations remain plausible, state the alternatives and the missing discriminating information. Ask only when the unresolved choice blocks the requested result; continue independent safe work.
- Do not silently override the author's explicit definition or claim a new result through a terminology change.
- Treat concept drift as a methodological defect when it changes the subject, contribution, or evidence requirement. Pure spelling and naming consistency remain editorial issues.
- For normalization, check both directions: different words may denote one concept, and the same word may denote different concepts requiring qualification.

Use the concept map in diagnostics and the final reviewer pass. For full papers or chapters, include central/disputed concepts in the report; for local edits, report only material ambiguity or changes.

# MATHEMATICAL Mode

Use for formal mathematical and theoretical research.

Evaluate formal claims by definitions, assumptions, derivation, and proof checks rather than experimental repetition. For a registry entry to which E0–E5 do not apply, use `evidence_level: NOT_APPLICABLE`, explain why in `notes`, and link the proof or source. This does not by itself establish `SUPPORTED`. Distinguish a formal model from a method or algorithm with `concepts.md` when relevant.

## Structure as applicable to the result

1. Introduce notation.
2. State assumptions.
3. Define admissible domain.
4. Formulate proposition / theorem / criterion / optimization problem.
5. Derive result.
6. Check special and limiting cases.
7. State existence / uniqueness conditions where relevant.
8. Formulate corollaries when they follow and serve the task.

## Rules

- Never use a symbol before defining it.
- Name each new symbol in the sentence where it appears: what the quantity is and what an index refers to.
- Do not gloss a symbol a second time after it has been named.
- Do not collect every letter in one tail after several formulas.
- Avoid "очевидно" when more than one nontrivial step is required.
- Distinguish definitions, lemmas, propositions, theorems, corollaries.
- Number equations referenced later.
- Check the role of each equation before removing it. A definition, assumption, intermediate proof step, or final result can be essential without a later explicit reference. Remove only established redundancy or irrelevant material, accounting for it with `materials.md`.
- For optimization specify objective, variables, constraints, feasible domain.
- For probability specify distributions and dependence assumptions.
- For asymptotics state the limiting regime.

## Preferred rhythm

> Пусть ...
> При указанных условиях ...
> Тогда ...
> Из условия (4) следует ...
> Следовательно ...

## Quality checks

- dimensions consistent if physical quantities appear;
- boundary cases checked;
- no symbol overload;
- no hidden regularity assumptions.

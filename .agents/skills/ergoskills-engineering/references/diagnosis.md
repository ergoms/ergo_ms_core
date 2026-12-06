# Diagnose and verify a defect

1. Identify the expected behavior and its source. Capture the actual behavior, input, entry point and affected revision. Reproduce the smallest observable difference with an authorized check. Keep the baseline result and record a missing prerequisite as BLOCKED when reproduction depends on it.
2. Trace the failure from the normal entry point to a specific cause. Test competing explanations only where they change the fix. For a localized defect, choose the smallest reversible change that addresses the cause and preserves the surrounding contract.
3. Rerun the same check that distinguished the original failure. Record the baseline and rerun with the inputs and revisions needed to reproduce both. Check adjacent boundary cases that the change can affect. If the original run was unavailable, state that limit and evaluate current behavior using the checks that are available.
4. Connect the relevant requirement and change to the actual observations and remaining conditions. For a localized reversible change, concise evidence is sufficient when the applicable Core stage conditions are met.

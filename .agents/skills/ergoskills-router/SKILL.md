---
name: ergoskills-router
description: Route ErgoSkills requests that need software engineering or research writing, coordination across those domains, explicit depth selection, checkpoint recovery, or verification and approval decisions. Use when the workflow or choice of skills affects how the task can be completed.
---

## ErgoSkills common policy

- Establish the goal, applicable project rules, authorized scope, and smallest sufficient context. Honor an applicable explicit skill choice. In mixed work, pass only the required evidence and its limits to the next skill.
- Use the highest applicable depth across the work required for acceptance. FAST covers clear, local, reversible work. STANDARD covers ordinary multi-step work. When one domain's conclusion depends on verification by another, choose at least STANDARD even if the check is local or the required skill is unavailable. DEEP covers substantial uncertainty, difficult defects, and research. CRITICAL covers high consequences, critical systems or data, and irreversible actions. Escalate as evidence changes. Lower depth after confirming and recording a changed premise.
- Apply environment and safety constraints first, then current user authority and applicable project policy, then Core and domain instructions. Resolve conflicts at the affected scope. Return changes to agreed requirements or architecture to the owner. Use separate explicit authority for publication, production changes, and irreversible operations.
- Confirm the deliverable and applicable acceptance criteria before execution. Use evidence from the current revision. Report BLOCKED for any required check whose skill, input, capability, or authorization is unavailable. Keep dependent conclusions pending and complete independent checks where possible.
- On resume, read the current task revision and recheck source versions, applicable policies and permissions. Preserve previous results as history. Reconfirm only affected checks and their dependents.
- For detailed guidance, use `references/routing-and-gates.md` and `references/resumption.md` in the installed `ergoskills-router` skill.


# ErgoSkills router

For an explicitly specified, reversible text correction with a direct local check, use FAST and perform and verify the edit directly. A file edit alone does not require the Engineering or Science entry.

1. Identify the requested outcome, applicable project rules, available evidence and capabilities. Select the smallest set of installed skills that covers the goal. Respect a direct skill request when it applies and the entry is available.
2. Select depth and apply the relevant stage conditions in [routing and gates](references/routing-and-gates.md). Report the chosen route and depth when they affect the result, indicate a blocker, or the user asks.
3. For research writing, scientific review, statistics, or the Claim Registry, use `soviet-scientific-writing`. For software requirements, architecture, implementation, defects, or test evidence, use `ergoskills-engineering` when available. Handle small tasks with the authorized context and tools that suffice.
4. For mixed work, order domain skills by evidence dependency. Let Engineering establish what the implementation and tests support. Let Science determine which scientific statements the evidence warrants. Reverse the order when a research requirement is the input to an engineering change. Keep scope, sources, version and verification references at each handoff.
5. On resume, use the Science continuation workflow for a saved manuscript and research map. Use [Core resumption](references/resumption.md) when a Core task record, cross-domain recovery, or authorization change needs checking. Revisit only the branches affected by changes.
6. If a necessary skill, input, or tool is unavailable, name the affected branch and criterion and mark the branch BLOCKED. If you include a dependent deliverable, label it pending beside the actual passage, result, or recommendation so it cannot be read as ready to use. Report any direct check separately as a local observation with evidence and limits. Complete independent work within authority while the required handoff remains open.

Read only the selected entry's instructions and relevant references. Ordinary requests with no applicable ErgoSkills workflow can proceed without loading domain skills.

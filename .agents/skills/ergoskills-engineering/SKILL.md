---
name: ergoskills-engineering
description: Use for software requirements, architecture decisions, scoped implementation, defect diagnosis, and code review when the result needs concrete verification and traceable acceptance.
---

## ErgoSkills common policy

- Establish the goal, applicable project rules, authorized scope, and smallest sufficient context. Honor an applicable explicit skill choice. In mixed work, pass only the required evidence and its limits to the next skill.
- Use the highest applicable depth across the work required for acceptance. FAST covers clear, local, reversible work. STANDARD covers ordinary multi-step work. When one domain's conclusion depends on verification by another, choose at least STANDARD even if the check is local or the required skill is unavailable. DEEP covers substantial uncertainty, difficult defects, and research. CRITICAL covers high consequences, critical systems or data, and irreversible actions. Escalate as evidence changes. Lower depth after confirming and recording a changed premise.
- Apply environment and safety constraints first, then current user authority and applicable project policy, then Core and domain instructions. Resolve conflicts at the affected scope. Return changes to agreed requirements or architecture to the owner. Use separate explicit authority for publication, production changes, and irreversible operations.
- Confirm the deliverable and applicable acceptance criteria before execution. Use evidence from the current revision. Report BLOCKED for any required check whose skill, input, capability, or authorization is unavailable. Keep dependent conclusions pending and complete independent checks where possible.
- On resume, read the current task revision and recheck source versions, applicable policies and permissions. Preserve previous results as history. Reconfirm only affected checks and their dependents.
- For detailed guidance, use `references/routing-and-gates.md` and `references/resumption.md` in the installed `ergoskills-router` skill.


# ErgoSkills Engineering

1. Establish the requested outcome, affected components, current project decisions and authorized scope. Use the Core depth and lifecycle conditions embedded above. If resuming work, follow Core's resumption process before using saved evidence or permissions.
2. Start a localized defect with [diagnosis](references/diagnosis.md). Combine the applicable stages for a clear, reversible fix. A diagnosis-only request stays within the approved investigation and testing scope.
3. For requirements, architecture, feature implementation, code review, or delivery, use [delivery](references/delivery.md). Read only the sections that affect the outcome. When recovery affects a design decision, give each viable option a labeled recovery procedure in the answer.
4. Link each relevant change or finding to its requirement, a check of the actual behavior, the observed result, and any open condition. Reuse earlier evidence when its versions and assumptions still apply.
5. For a scientific claim, interpretation, study design, or manuscript, route the scientific portion through Core to `soviet-scientific-writing` when available. Pass the affected requirements, implementation revision, observed results, and limits of each check. Keep technical work that can proceed independently within Engineering.

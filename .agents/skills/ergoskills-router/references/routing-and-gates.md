# Routing and gates

Choose the route from the user's goal and current evidence. A nearby term alone is insufficient to activate a domain skill. Treat the environment's actual skill inventory and permissions as authoritative. Keep direct entries available without routing through another skill.

| Depth | Select when | Required work |
| --- | --- | --- |
| FAST | The task is local, clear, and reversible | Verify the change and its relevant limit. Combine stage transitions if their conditions are satisfied. |
| STANDARD | The task spans routine steps or several components, or one domain needs another's verification to meet its acceptance criteria | State the expected outcome and acceptance criteria. Verify the affected behavior. |
| DEEP | The work involves substantial uncertainty, a difficult defect, or a research question | Examine sources, alternatives and risks. Confirm the design and repeat affected checks. |
| CRITICAL | An error has high consequences, the action is irreversible, or critical systems or data are involved | Confirm the exact authority and verification scope. Obtain independent review when required by the applicable criteria. |

Escalate when uncertainty, reach, or cost of error increases. Lower depth only after confirming and recording the changed premise. The same permissions apply at every depth.

| Transition | Evidence needed |
| --- | --- |
| Intake → Discovery | Goal, relevant inputs, working environment, current authority and applicable depth are identified. |
| Discovery → Design | There is sufficient evidence to assess options. Material unknowns and decisions requiring the owner are recorded. |
| Design → Planning | The approach and acceptance criteria are clear. A material architecture decision has the owner's approval where required. |
| Planning → Execution | Scope, actions and dependencies are clear. Any external, high-consequence or irreversible action has the applicable authorization. |
| Execution → Verification | Changes and deliverables are linked to agreed requirements. Applicable checks can be identified. |
| Verification → Delivery | Required checks have current evidence, or outstanding checks and their consequences are explicit. Completed acceptance requires evidence for all applicable mandatory checks. |

Apply all relevant transition conditions even when combining stages. When a source, requirement, or observed behavior changes, return only the affected work to the earliest applicable stage. Routine reversible implementation choices within the approved scope are delegated.

Resolve conflicts by environment and safety constraints, applicable project rules and current user authority, Core, domain rules, and then skill-level guidance. At a shared level, check source authority, applicability, recency and consequences. If a request conflicts with mandatory project policy or changes an accepted requirement, record the affected action as blocked and identify the authorized owner decision. Continue work that does not depend on it. A required independent review stays open when the reviewer is unavailable. A self-review can be recorded as its own method.

Keep the check result tied to its criterion, evidence, current versions, and limitations. Use PASS, FAIL, BLOCKED, NOT_RUN or NOT_APPLICABLE as applicable. Attach a reason to NOT_APPLICABLE. Treat a mandatory BLOCKED, FAIL or NOT_RUN result as open acceptance.

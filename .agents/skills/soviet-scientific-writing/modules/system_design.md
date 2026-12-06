# SYSTEM_DESIGN Mode

Use for software, information systems, infrastructure, data platforms, and technical architecture.

Use `concepts.md` to distinguish the system, its architecture, its models, and implemented methods. State whether evidence evaluates an architectural decision, one component, or the whole system; do not transfer a component metric to the entire architecture without justification.

## Structure

1. Purpose.
2. Context.
3. Functional requirements.
4. Non-functional requirements.
5. Constraints.
6. Architecture.
7. Components.
8. Interfaces.
9. Data flows.
10. State transitions.
11. Failure handling.
12. Security.
13. Scalability.
14. Observability.
15. Limitations.

## Architecture decision rule

Every major architecture choice should have a reason.

Bad:
> Используется микросервисная архитектура, поскольку она современная.

Better:
> Разделение на сервисы применяется для независимого масштабирования компонентов X и Y, имеющих различный профиль нагрузки.

## Evidence

Where possible, support architecture choices by:
- load profile;
- latency requirement;
- fault-isolation need;
- maintainability constraint;
- deployment model;
- security boundary.

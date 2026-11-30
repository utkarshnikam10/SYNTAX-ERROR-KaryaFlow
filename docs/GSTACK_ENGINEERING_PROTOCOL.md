# Engineering protocol

Adapted in original prose from Garry Tan and contributors' gstack v1.104.5.0, revision `0c47bd7`. The upstream digest and workflow instructions were used as process references. KaryaFlow runs on Django, PostgreSQL and standard browser APIs. [Repository and license](https://github.com/garrytan/gstack/tree/0c47bd777a6d35ff06b34ce1b07932a3856dbe76) · [Lightweight agent digest](https://github.com/garrytan/gstack/blob/0c47bd777a6d35ff06b34ce1b07932a3856dbe76/agents-digest/gstack-AGENTS.md)

| Upstream workflow | Local decision or evidence |
|---|---|
| office-hours | Product lead identifies the operator, real task, existing workaround and what would prove an improvement. |
| plan-ceo-review | Challenge the premise and proposed additions against the approved Job 104 demonstration. Reuse working paths. |
| plan-eng-review | Engineering lead traces ownership, request flow, locking order, failure boundaries, rollback and retry tests. |
| design-consultation | Design director compares visual directions and records typography, spacing, palette and voice states. |
| plan-design-review | Walk through uncertain recognition, accessibility, touch, small screens and confirmation before implementation. |
| design-review | Inspect rendered desktop, tablet and mobile captures. Record a concrete defect, fix it and revisit the same viewport. |
| review | Staff engineer inspects the actual diff or newly written source, public callers and relevant tests. Security engineer checks scoping, roles, CSRF, validation, transcript escaping and credentials. Deduplicate findings. |
| qa | Reproduce through the real UI. Exercise the success path and failures. Separate simulated recognition, browser microphone access and human speech evidence. |
| benchmark | For a performance claim, record fixture, environment, raw timings and comparable baseline. Without a baseline report observations only. |
| build-check | Implementation engineer runs project checks, migrations, PostgreSQL tests and browser checks for the slice. Fix confirmed causes and rerun. |
| document-release | Reconcile README, supported commands, demo script, pitch and known limitations with tested behavior. |
| ship | Release engineer checks an isolated clean Compose startup without keys, tests, licensing, compliance and evidence. Publication is a separate user decision. |
| retro | At milestone close, capture a useful failure, changed decision and next verification in HANDOFF.md. |

For a major milestone, identify the expected outcome, review the relevant architecture, implement, test, inspect the changes, correct defects, verify again and update the handoff. For a small edit, use only the relevant perspectives. Perspective names describe a responsibility. Multiple reviewers agreeing does not grant permission. Prefer the existing domain service, framework primitive or native API before adding infrastructure.

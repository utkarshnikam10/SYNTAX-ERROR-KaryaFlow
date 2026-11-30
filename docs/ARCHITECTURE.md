# Architecture

## System and module ownership

```mermaid
flowchart TD
    Operator[Workshop operator] --> Browser[Templates and local JavaScript]
    Browser --> Speech[Browser speech recognition and synthesis]
    Speech --> Transcript[Transcript with selected language]
    Browser --> Manual[Manual transcript fallback]
    Transcript --> HTTP[Django views: session, CSRF, input validation]
    Manual --> HTTP
    HTTP --> Voice[Voice service and deterministic parser]
    Voice --> Queries[Tenant-scoped read-only queries]
    Voice --> Draft[Versioned work-order dialogue]
    Voice --> Plan[Versioned production proposal]
    Draft --> Confirm[Explicit reviewed confirmation]
    Plan --> Confirm
    Confirm --> Transaction[Authorization, row locks, stale checks, atomic transaction]
    Transaction --> Orders[Shared work-order form]
    Transaction --> Executor[Allowlisted workflow handlers]
    Orders --> PG[(PostgreSQL)]
    Executor --> PG
    Queries --> PG
    PG --> Reply[Visual receipt and spoken readback]
    Reply --> Browser
```

| Directory | Responsibility |
|---|---|
| `apps/voice/` | Normalization, Hindi number vocabulary, intent parsing, contextual questions and versioned order intake. |
| `apps/workflows/` | Proposal compilation, authorization, locking, execution, cancellation and compensating reversals. |
| `apps/operations/` | Models, additive migrations, tenant-scoped queries, shared order form and invoice PDF rendering. |
| `config/` | Django settings, routes, HTTP validation, authentication/session boundaries and WSGI. |
| `templates/`, `static/` | Server-rendered interface, design tokens, local fonts, speech adapters and client interactions. |
| `docker/` | Installation-local credential initialization and runtime startup. |
| `tests/unit/`, `tests/integration/`, `tests/browser/` | Parser coverage, real PostgreSQL behavior and Chrome interaction checks. |
| `docs/` | Product specification, business invariants, design, demo materials and verification evidence. |
| `.github/workflows/` | Disposable Compose-based continuous integration. |

## Request and transaction boundaries

KaryaFlow uses Django 5.2 and PostgreSQL 16 as a modular monolith. Browser speech recognition and synthesis are replaceable input and output adapters. The transcript API receives text. Django resolves the caller's tenant and session, then the voice service routes normalized commands to query or workflow services. Framework views own HTTP validation, CSRF and serialization. They delegate business writes.

The operations app owns persistence. Work orders hold production limits and selling rates. Quality assigns a disposition to each batch, inventory records balances and movements, dispatch tracks preparation, and billing stores the draft invoice with its price and product snapshots. The workflow engine coordinates a production batch across those modules. Django sessions isolate fictional demo tenants, and the service checks the caller’s membership and role.

Spoken work-order creation and editing enter through `POST /api/voice/`. The dialogue collects an unused job number, existing customer and product, quantity and exact INR rate for a new order. Edits can change quantity and rate. A `VoiceOrderDraft` stores these answers and the version the caller reviewed, scoped to the authenticated voice session. Starting order intake withdraws an awaiting production proposal. On confirmation, `order_intake.py` locks the membership, voice session and draft, verifies the reviewed version, and checks the order revision for an edit. It reuses `OrderForm` validation and persistence inside the transaction. A retry of the confirmed draft returns its receipt. Reporting production on that order starts a separate proposal with its own confirmation. [Order dialogue](../apps/voice/order_dialogue.py) · [Order coordinator](../apps/voice/order_intake.py) · [Shared order form](../apps/operations/forms.py)

A proposal changes workflow metadata only. The service resolves the order in the caller's organization, constructs an allowlisted dependency chain, snapshots the order and stores the validated plan. Confirmation identifies a UUID and proposal version. In one atomic transaction the service locks the membership, workflow, order and stock balance in that order, rechecks role, dependencies and the snapshot, calls the registered handlers, and records committed results. A repeated confirmation of the same version returns the committed result. It cannot execute effects twice. Errors are recorded only after the business savepoint has rolled back.

Compose binds only to loopback. One initialization service generates persistent deployment-local credentials. A non-root Gunicorn process applies migrations, seeds demo data and serves collected static files. Browser speech, QA and agent tools are optional for startup.

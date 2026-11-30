# KaryaFlow independent technical review

30 November 2026 · SYNTAX ERROR · Scaler × Wispr Flow Build for Bharat

KaryaFlow is a local voice-first manufacturing prototype. A single Job 104 instruction proposes production, quality, finished-stock, dispatch-preparation and invoice-draft changes. Explicit confirmation is required before PostgreSQL posts those records. The demo fixture starts with an order for 100 units at ₹250 each. The signature flow produces 80, rejects 5, accepts and reserves 75, and drafts ₹18,750.

For a clean launch, extract the source, run `docker compose up --build`, and open `http://localhost:3000`. No `.env` file or developer API key is required. The first build needs access to base images and Python distributions. For the conventional test commands and Playwright setup, see [README](../README.md). See also the [product specification](../docs/PROJECT_SPEC.md), [business invariants](../docs/BUSINESS_RULES.md), [architecture](../docs/ARCHITECTURE.md), [design system](../docs/DESIGN_SYSTEM.md) and [implementation handoff](../docs/HANDOFF.md).

## Architecture

| Layer | Responsibility | Source |
|---|---|---|
| Browser | Django-rendered shell, local CSS and ES modules, workspace, editable transcript, speech controls, canvas metering, versioned preview and operational records | [templates](../templates/), [workspace.js](../static/js/workspace.js), [speech.js](../static/js/speech.js), [instrument.js](../static/js/instrument.js) |
| HTTP | Django routing, session membership, CSRF, input validation, snapshot delivery, response codes and PDF delivery | [config](../config/) |
| Voice | Deterministic normalization and classification, pending conversation fields, read-only queries and routing to the workflow engine | [voice](../apps/voice/) |
| Workflow | Allowlisted action compilation, snapshot and version guard, authorization, row locks, atomic posting and eligible compensation | [engine.py](../apps/workflows/engine.py) |
| Operations | Domain models and migrations, scoped read models, work-order form, seed and PDF rendering | [operations](../apps/operations/) |
| Runtime | Python and Gunicorn, WhiteNoise-collected local assets, PostgreSQL 16 and Docker-managed credentials and database volumes | [Dockerfile](../Dockerfile), [Compose](../docker-compose.yml), [startup scripts](../docker/) |

## Database relationships and invariants

| Record | Relationships and invariants |
|---|---|
| Organization and Membership | An organization owns customers, products, orders and voice activity. A Django user has at most one membership, with an owner, supervisor or operator role. |
| Customer and Product | Many per organization. Customer names and product SKUs are unique within the organization. |
| WorkOrder | Many per organization. Each references one customer and product. The job number is unique within the organization. The row carries the ordered and produced counts, Decimal unit rate and revision. Ordered quantity is positive and production cannot exceed it. |
| VoiceSession and WorkflowExecution | A UUID session belongs to one user and organization. Many workflows can reference the session, each with one order, a version and stored transcript, language, source, snapshot and result. A partial unique index allows one awaiting plan per session. |
| WorkflowAction and AuditEvent | Many per workflow. Action kinds and sequence positions are unique within a workflow. Actions carry dependencies and parameters. Audit events retain transitions, relevant text, action results and stock movements. |
| ProductionBatch and QualityInspection | At most one batch per workflow and one inspection per batch. The batch has a positive produced count and optional reversal timestamp. Inspected quantity must equal accepted plus rejected. |
| InventoryBalance and InventoryMovement | One balance per product. A balance has available and reserved counts and a movement ledger. A workflow can have at most one movement of each kind. Only accepted units enter finished stock. |
| DispatchOrder | At most one positive-quantity dispatch reservation per workflow, linked to the order. Status is prepared or cancelled. |
| Invoice and InvoiceItem | At most one UUID invoice per workflow, linked to the order. It stores a customer and subtotal snapshot with draft or void status. Items retain product name, quantity and Decimal unit rate. The voice workflow creates one line. |

Schema source and constraints are in [models.py](../apps/operations/models.py) and [0001_initial.py](../apps/operations/migrations/0001_initial.py). Session and auth tables use Django migrations.

## API and route catalogue

| Method and route | Contract |
|---|---|
| GET `/` or `/voice/` | Voice workspace. Opening a supported page without a signed-in user creates a fresh fictional organization and authenticated demo session. |
| GET `/overview/`, `/orders/`, `/production/`, `/quality/`, `/inventory/`, `/dispatch/`, `/billing/`, `/customers/`, `/analytics/`, `/audit/` | Command Centre, Work Orders, Production, Quality Control, Inventory, Dispatch, Billing, Customers, Business Intelligence and Audit History respectively. The workspace slug is allowlisted. |
| GET `/health/` | Runs a PostgreSQL `SELECT 1`. Responds with JSON status `ok`, or HTTP 503 and `unavailable`. |
| GET `/api/state/` | Authenticated, tenant-scoped organization, role, job context, totals, recent workflows and operational sections. Sections carry column and row arrays and, for invoices, download links. |
| POST `/api/voice/` | Accepts a JSON `transcript` (1–2,000 characters), `language` (`en-IN`, `hi-IN`, `en-US`) and `source` (`microphone` or `manual`). An optional `workflow_id` UUID requires a positive integer `version`. |
| POST `/api/workflows/<uuid>/<action>/` | `confirm`, `cancel` or `undo` on the current session's workflow. JSON includes a positive integer `version`. Confirmation and cancellation have button equivalents. The reversal button requires an additional browser confirmation. |
| POST `/demo/reset/` | A form with `confirmation=reset-demo` starts another fictional workspace. Existing database history is retained. Non-demo and unauthenticated requests are refused. |
| GET, POST `/orders/manage/` | Owner or supervisor form for creating an order. Fields include job number, scoped customer/product, positive ordered quantity and agreed INR rate. |
| GET, POST `/orders/manage/<number>/` | Scoped order edit. Job number, customer and product are fixed. The ordered count and rate are editable. A real edit increments the revision. |
| GET `/billing/drafts/<uuid>/pdf/` | Tenant-scoped PDF attachment for a draft or void invoice. Missing, unauthenticated and foreign records return 404. |
| GET `/static/…` | WhiteNoise serves the collected local JavaScript, CSS, fonts and icons. |

The application uses Django session authentication and CSRF for POST. The voice and workflow APIs return HTTP 401 for missing membership, 400 for malformed inputs and 409 for rejected workflow operations, with CSRF failures returning 403. Clarifications are normal successful HTTP responses. Voice payloads contain `kind` (`answer`, `clarification`, `preview`, `result` or `error`), display `message` and `speech`, with optional speech locale, workflow, suggestions and listening guidance. A serialized workflow includes its UUID, version, status, original transcript, job context, quantities, amount as a decimal string, and ordered actions with dependencies. The client-supplied source label describes the submission path and does not attest to a physical microphone event. [URL definitions](../config/urls.py) · [HTTP implementation](../config/views.py)

## Workflow execution sequence

1. The view resolves membership from the Django session. The voice service resolves or opens a matching voice session and interprets the transcript.
2. A complete production instruction resolves the work order in the caller's organization. The compiler validates the remaining quantity, rejected count, accepted count and optional actions. It uses the order's Decimal rate.
3. Proposal creation locks the member and voice session, cancels an older awaiting proposal in that session and stores the new versioned snapshot and actions. Status progresses `received → parsed → validated → awaiting_confirmation`. Preview and correction write workflow metadata and leave posted business records untouched.
4. The UI displays and can speak the readback. An explicit supported confirmation identifies the reviewed UUID and version. A correction to produced or rejected quantities, or adding an invoice, creates a new version. An unfinished production conversation blocks confirmation of an older preview.
5. Confirmation locks the membership, workflow, work order and product balance in that order. It rechecks role, UUID/session ownership, version, order snapshot, quantity limits and exact stored action sequence and dependencies. The engine transitions to `executing`.
6. An inner database savepoint contains the order and production update, inspection, optional stock receipt, optional reservation and draft. Invoice quantity equals accepted units. Reservation moves accepted stock from available to reserved. The engine writes action events and a `completed` receipt inside the transaction.
7. A later-stage workflow or database failure rolls back the savepoint. The outer transaction records a failed status after rollback. Duplicate confirmation of the same completed version returns the existing receipt; competing plans require a current snapshot.
8. Reversal is available for eligible completed workflows. It locks the same records, checks subsequent use of the order and stock, records compensating movements, marks the batch reversed, cancels the dispatch and voids the draft. Historical records remain inspectable.

The browser speaks after the result reaches it. Speech playback is outside the transaction. [Compiler, executor and reversal](../apps/workflows/engine.py) · [Transactional regression tests](../tests/integration/test_execution.py)

## Voice processing

1. The user activates the microphone. The browser requests permission, uses Web Audio for amplitude where available, and runs browser speech recognition with the selected locale, interim results and bounded recording. Manual fallback uses the same HTTP route.
2. The browser assembles final recognition segments and displays the submitted text. The frontend pauses capture during synthesis. A microphone-originated preview or focused question can resume listening after successful readback. With muted or unavailable synthesis, use the microphone button for the next turn.
3. The server normalizes NFKC text, Unicode digits, supported Indian or international grouping, work-order labels, spoken numbers and allowlisted phrases. Context-specific substitutions include `जब नंबर` as a job cue, `पीछे` as pieces within an accepted dispatch phrase, and `ड्रॉप` as draft within the supported creation phrase.
4. The parser separates work-order identifiers, quantities, optional actions, controls and queries. It rejects ambiguity and supports a bounded set of multilingual patterns. It returns intent, job, quantities and applicable action flags or a clarification classification.
5. The session retains a limited transcript chain and asks for a missing job, count or optional action decision. A recognized garbled count can retain the clear fields. Unsupported speech can surface editable examples instead of re-opening the microphone.
6. The response displays English status text, with Hindi spoken guidance for the supported flows when Hindi / Hinglish is selected. Browser synthesis provides voice output when available. Word recognition and voice quality depend on the browser and selected service or installed voices.

The UI exposes English (India) and Hindi (India) / Hinglish. The parser handles supported English, Romanized Hindi, Devanagari and code-switched variants, with no separate Hinglish recognizer. The API also accepts `en-US`. Marathi and additional providers are outside the implemented scope. [Speech adapter](../static/js/speech.js) · [Normalization](../apps/voice/normalization.py) · [Parser](../apps/voice/parser.py) · [Conversation](../apps/voice/service.py)

### Command catalogue

| Use | Example | Result |
|---|---|---|
| Record Job 104 | “Job 104 ke assi pieces ready hain, paanch reject hue. Dispatch ke liye reserve karo aur invoice draft banao.” | A five-step preview for 80 produced, 5 rejected, 75 accepted/reserved and ₹18,750. |
| Collect missing fields | “रिकॉर्ड जब 104”, then “80 pieces”, then “5” | Focused questions and an optional-action choice where needed. |
| Select optional actions | “Both”, “dispatch only”, “invoice draft only”, “production only” | Builds or narrows a pending plan. A separate confirmation is required. |
| Correct quantities | “Change production to 75”, “Five nahi, six reject hue hain” | Revises awaiting plan or fills a pending conversation field. |
| Add an invoice | “Invoice draft bhi bana do” | Adds a draft to a compatible awaiting plan. |
| Authorize | “Haan, confirm karo”, “हाँ कन्फर्म करो”, “Yes, confirm” | Executes the currently reviewed version when authorized. |
| Cancel | “Previous command cancel karo” | Cancels the partial instruction or the reviewed preview. |
| Read order | “Job 104 ka status batao”, “Usi job ka status batao” | Reads ordered, produced and remaining quantities for an explicit or contextual job. |
| Read production/QC | “Aaj kitne pieces ready hue?”, “Kitne pieces reject hue?” | Reads unreversed records, with local-day filtering when requested. |
| Read stock | “चेक फिनिश स्टॉक” | Reads available and reserved finished stock. |
| Read draft totals | “Total invoice draft amount batao” | Sums active invoice drafts. |
| Inspect or reverse | “Last workflow dikhao”, “Undo the last workflow” | Shows the latest session workflow or requests an eligible reversal. |
| Ask for help | “What can I say?”, “मदद” | Shows editable command suggestions. |

The [supported command catalogue](../docs/COMMANDS.md) supplies further examples and the hands-on microphone procedure. The archive contains separate sanitized transcript evidence for historical failures and current interpreter replays. Text replay checks interpretation only. A simulated browser speech event checks adapter integration only.

## Security architecture

- The local services bind HTTP to loopback, and PostgreSQL uses the internal Compose network. Django host validation and `DEBUG=False` are configured. Gunicorn runs as an unprivileged user.
- A network-disabled initialization service generates per-installation random credentials. Compose mounts the credential volume read-only in the web and database containers. Application settings read the files at runtime.
- Each new browser demo receives its own Django-authenticated user and workshop. Reads filter by organization. Workflow mutations recheck owner/supervisor membership, organization, user and voice-session scope. Order editing again checks role and locks the target order. Invoice PDFs use tenant-scoped UUID lookup.
- Django middleware enforces CSRF and sets HttpOnly and SameSite session behavior, clickjacking protection, and content-type sniffing protection. The app escapes record text and allows only its own fixed invoice path pattern for generated PDF links.
- Transcript and JSON sizes are bounded. The workflow engine dispatches fixed business handlers. It does not accept shell commands, arbitrary SQL or generated code. PostgreSQL constraints and transactional tests provide defense in depth for business integrity.
- Submitted transcripts can enter tenant-visible workflow audit records. Raw audio is not stored by the server. The native browser speech service may process captured audio remotely. A production privacy and retention policy, onboarding design, HTTPS transport and broader hardening are outside the local demo configuration.

[Django settings](../config/settings.py) · [Credential initialization](../docker/init.py) · [Authorization and HTTP tests](../tests/integration/test_http.py)

## Dependency inventory

| Scope | Dependency and purpose |
|---|---|
| Infrastructure | Python 3.13-slim, PostgreSQL 16 Alpine, Docker and Compose. The base image tags are moving tags. |
| Pinned Python runtime | Django 5.2.19 (HTTP, ORM, templates, auth), psycopg[binary] 3.3.9 (PostgreSQL), Gunicorn 27.0.1 (WSGI), WhiteNoise 6.12.0 (static assets). |
| Runtime image observation | Asgiref 3.13.0, sqlparse 0.6.1 and psycopg-binary 3.3.9 were also installed. Image tooling included pip 26.2.2. |
| Pinned Python development | pytest 9.2.0, pytest-django 4.14.0 and Ruff 0.17.6. |
| Browser runtime | Standard DOM, Fetch, Canvas, Web Audio, speech recognition and synthesis APIs. Local Inter, Space Grotesk and JetBrains Mono fonts have bundled license notices. |
| Browser QA | External development-only Node.js, Playwright and Chrome. Node packages do not enter the application image or startup path. |

[Runtime manifest](../requirements.txt) · [Development manifest](../requirements-dev.txt) · [Font notices](../static/fonts/)

## Limitations and outstanding findings

| Finding | Evidence and impact |
|---|---|
| Human speech after the repair is still an open acceptance gate | The first physical test produced five failed browser transcripts. Automated replays and simulated speech integration cannot establish how often the corrected build recognizes real speech, or how audible its readbacks are on the operator's machine. |
| A combined production/QC question returns one metric | A source replay of “How many units were produced and rejected today?” returned `query_rejected` with the date cue. Separate production and rejection questions are supported. Query priority can omit the other requested measure. [Parser](../apps/voice/parser.py) |
| Interpretation is bounded | Unknown paraphrases prompt help or clarification. The parser expects one work order, labelled whole-number quantities and supported action language. “Are any units left for Job 104?” fell outside the accepted query cues in a source replay. Ambiguous or approximate quantities, arbitrary rates, custom reservation quantities and shipment control are unsupported. |
| Business modules are demo-sized | Work-order intake uses an existing customer/product catalogue. Customers have a read-only activity view. The record tables and recent activity use fixed limits with no pagination or export beyond draft PDFs. There is no shipment completion, stock adjustment UI, final GST invoice, or payment handling. |
| Draft PDF text has bounded script coverage | The PDF generator uses Helvetica/WinAnsi and replaces characters outside its encoding. The demo names are Latin-script. The invoice remains a one-page review draft. |
| Production and optional specification features are incomplete | There are no user provisioning UI, tenant switching, public deployment, paid services, optional Whisper/Sarvam adapters, LLM interpreter, Marathi command coverage, advanced command palette, or light mode. Eligible workflow reversal is implemented. |

These findings describe the packaged prototype. The pitch PDF, editable pitch content, demonstration script, competition checklist and durable engineering instructions are included under [docs](../docs/). The short demonstration video and competition submission are separate deliverables and are listed as pending in the [competition checklist](../docs/HACKATHON_REQUIREMENTS.md).

## Verification results

| Gate | Result | Evidence |
|---|---|---|
| Full Pytest suite | Passed. 186 passed in 13.00 s, zero failed or skipped. Includes parser, conversation, HTTP, work-order intake and transaction integration. | [Pytest output](test-results/pytest.txt) |
| PostgreSQL transaction tests | Passed. Separate rerun of all 22 cases in 8.15 s, zero failed or skipped. Includes rollback after a late failure, same-plan concurrent confirmation, competing plans, version checks and reversal. These cases are also in the full suite. | [Named transaction cases](test-results/postgresql-transactions.txt) |
| Django system and migration checks | Passed. Zero system-check issues, no model changes pending and all existing migrations applied. | [System check](test-results/django-checks.txt) · [Migration drift](test-results/migration-drift.txt) · [Applied migrations](test-results/docker-verification.txt) |
| Lint and syntax | Passed. Ruff 0.17.6 linted the package and found all 42 checked Python files formatted. Node 24.13.0 parsed the three browser modules and browser smoke script. | [Ruff output](test-results/lint.txt) · [Node checks](test-results/javascript-syntax.txt) |
| Dependency integrity | Passed. `pip check` found no broken requirements in the review runtime image. A vulnerability scanner was unexecuted in this review. | [Check and installed versions](test-results/dependencies.txt) |
| Clean Docker Compose startup | Passed. Engine 29.9.3 and Compose v5.7.0 built the runtime and test stages. The source ran without an `.env` file or external application API credentials using its own generated credential and PostgreSQL volumes. Python 3.13.18 and PostgreSQL 16.16 were observed. Both services became healthy and `/health/` returned `{"status": "ok"}`. The only run override was an unused loopback port. | [Startup log](test-results/docker-startup.txt) · [Test image build](test-results/docker-test-build.txt) · [Runtime checks](test-results/docker-verification.txt) · [Disposable teardown](test-results/docker-cleanup.txt) |
| Existing Playwright smoke suite | Passed. All seven scenario groups printed `PASS` in sandboxed Chrome, including desktop, tablet and mobile checks, keyboard focus, draft PDF, the PostgreSQL-backed workflow, corrections, replay and simulated speech. | [Browser suite output](test-results/browser-smoke.txt) |
| Live views and work-order forms | Passed. Playwright used fresh fictional browser contexts against port 3000. All 278 captured GET responses returned 200. Zero captured console errors, warnings or failed requests. No form or workflow submissions were sent to the original app for this run. | [View diagnostics](test-results/browser-live-network.json) · [Form diagnostics](test-results/browser-order-forms-network.json) |
| Disposable workflow captures | Passed. Playwright recorded 153 HTTP 200 responses and one expected 409 for correcting production below the five existing rejected units. Zero unexpected HTTP errors, browser console errors, warnings or failed requests. The sequence committed 80 produced, 5 rejected, 75 accepted and reserved, and a ₹18,750 draft after explicit simulated confirmation. | [Capture output](test-results/browser-evidence.txt) · [Network diagnostics](test-results/browser-evidence-network.json) · [Screenshot index](evidence/README.md) |
| Sanitized voice replay | Passed as a text replay. 24 primary cases and two follow-ups used the current interpreter against disposable PostgreSQL. The five historical failures are included. Replay committed zero production batches and invoices. | [Voice audit](VOICE_INTELLIGENCE_AUDIT.md) · [Replay output](test-results/voice-replay.json) |
| Genuine microphone recognition and audible synthesis | Unexecuted on the reviewed build. The only evidence from a human microphone session is the five historical rejected transcripts. Recognition, playback and permission cases in the new captures are simulated. | [Incident and replay notes](VOICE_INTELLIGENCE_AUDIT.md) |
| Pitch deck | Passed text extraction. All 12 pages contain extractable text. No embedded files. | [Pitch PDF](../docs/PITCH_DECK.pdf) · [Editable pitch content](../docs/PITCH_DECK_CONTENT.md) |

The confirmation screenshot holds the explicit confirmation request in flight. It still displays the preceding validation reply until the server responds. The success screenshot shows the subsequent committed receipt. The dated screenshots linked in the implementation handoff are earlier project evidence and remain under `docs/evidence/`.

The ZIP preserves the application source as tested. The review sweep checked allowlisted entry names, text and PDF content for credential or personal-data indicators, image metadata and ZIP integrity. The screenshots and voice replay use fictional business records. [Package verification](test-results/package-verification.txt)

## Repository tree

This tree lists every file in the ZIP. The workspace's empty `frontend/` directory, local caches, and the ZIP itself are omitted.

```text
.
??? apps/
?   ??? operations/
?   ?   ??? management/
?   ?   ?   ??? commands/
?   ?   ?   ?   ??? __init__.py
?   ?   ?   ?   ??? seed_demo.py
?   ?   ?   ??? __init__.py
?   ?   ??? migrations/
?   ?   ?   ??? 0001_initial.py
?   ?   ?   ??? __init__.py
?   ?   ??? __init__.py
?   ?   ??? demo.py
?   ?   ??? forms.py
?   ?   ??? invoice_pdf.py
?   ?   ??? models.py
?   ?   ??? queries.py
?   ??? voice/
?   ?   ??? __init__.py
?   ?   ??? normalization.py
?   ?   ??? parser.py
?   ?   ??? service.py
?   ??? workflows/
?   ?   ??? __init__.py
?   ?   ??? engine.py
?   ??? __init__.py
??? config/
?   ??? __init__.py
?   ??? settings.py
?   ??? urls.py
?   ??? views.py
?   ??? wsgi.py
??? docker/
?   ??? init.py
?   ??? start.sh
??? docs/
?   ??? evidence/
?   ?   ??? desktop-committed.png
?   ?   ??? desktop-preview.png
?   ?   ??? desktop.png
?   ?   ??? microphone-denied.png
?   ?   ??? mobile.png
?   ?   ??? tablet.png
?   ??? ARCHITECTURE.md
?   ??? BUSINESS_RULES.md
?   ??? COMMANDS.md
?   ??? DEMO_SCRIPT.md
?   ??? DESIGN_SYSTEM.md
?   ??? GSTACK_ENGINEERING_PROTOCOL.md
?   ??? HACKATHON_REQUIREMENTS.md
?   ??? HANDOFF.md
?   ??? IMPLEMENTATION_PLAN.md
?   ??? PITCH_DECK.pdf
?   ??? PITCH_DECK_CONTENT.md
?   ??? PROJECT_SPEC.md
??? review/
?   ??? evidence/
?   ?   ??? desktop/
?   ?   ?   ??? audit-history.png
?   ?   ?   ??? billing.png
?   ?   ?   ??? business-intelligence.png
?   ?   ?   ??? command-centre.png
?   ?   ?   ??? customers.png
?   ?   ?   ??? dispatch.png
?   ?   ?   ??? inventory.png
?   ?   ?   ??? production.png
?   ?   ?   ??? quality-control.png
?   ?   ?   ??? voice-workspace.png
?   ?   ?   ??? work-order-create.png
?   ?   ?   ??? work-order-edit.png
?   ?   ?   ??? work-orders.png
?   ?   ??? desktop-populated/
?   ?   ?   ??? audit-history.png
?   ?   ?   ??? billing.png
?   ?   ?   ??? business-intelligence.png
?   ?   ?   ??? command-centre.png
?   ?   ?   ??? customers.png
?   ?   ?   ??? dispatch.png
?   ?   ?   ??? inventory.png
?   ?   ?   ??? production.png
?   ?   ?   ??? quality-control.png
?   ?   ?   ??? work-orders.png
?   ?   ??? mobile/
?   ?   ?   ??? audit-history.png
?   ?   ?   ??? billing.png
?   ?   ?   ??? command-centre.png
?   ?   ?   ??? inventory.png
?   ?   ?   ??? voice-workspace.png
?   ?   ?   ??? work-orders.png
?   ?   ??? tablet/
?   ?   ?   ??? audit-history.png
?   ?   ?   ??? billing.png
?   ?   ?   ??? command-centre.png
?   ?   ?   ??? inventory.png
?   ?   ?   ??? voice-workspace.png
?   ?   ?   ??? work-orders.png
?   ?   ??? voice/
?   ?   ?   ??? 01-idle.png
?   ?   ?   ??? 02-listening.png
?   ?   ?   ??? 03-transcript-received.png
?   ?   ?   ??? 04-workflow-preview.png
?   ?   ?   ??? 05-clarification.png
?   ?   ?   ??? 06-confirmation.png
?   ?   ?   ??? 07-successful-execution.png
?   ?   ?   ??? 08-validation-failure.png
?   ?   ?   ??? 09-microphone-permission-denied.png
?   ?   ??? README.md
?   ??? test-results/
?   ?   ??? browser-evidence-network.json
?   ?   ??? browser-evidence.txt
?   ?   ??? browser-live-network.json
?   ?   ??? browser-order-forms-network.json
?   ?   ??? browser-smoke.txt
?   ?   ??? dependencies.txt
?   ?   ??? django-checks.txt
?   ?   ??? docker-cleanup.txt
?   ?   ??? docker-startup.txt
?   ?   ??? docker-test-build.txt
?   ?   ??? docker-verification.txt
?   ?   ??? javascript-syntax.txt
?   ?   ??? lint.txt
?   ?   ??? migration-drift.txt
?   ?   ??? package-verification.txt
?   ?   ??? postgresql-transactions.txt
?   ?   ??? pytest.txt
?   ?   ??? voice-replay.json
?   ??? README.md
?   ??? TECHNICAL_REPORT.md
?   ??? VOICE_INTELLIGENCE_AUDIT.md
??? static/
?   ??? css/
?   ?   ??? order-manage.css
?   ?   ??? workspace.css
?   ??? fonts/
?   ?   ??? inter-LICENSE.txt
?   ?   ??? inter.woff2
?   ?   ??? jetbrains-mono-LICENSE.txt
?   ?   ??? jetbrains-mono.woff2
?   ?   ??? space-grotesk-LICENSE.txt
?   ?   ??? space-grotesk.woff2
?   ??? icons/
?   ?   ??? brand.svg
?   ?   ??? instruments.svg
?   ??? js/
?       ??? instrument.js
?       ??? speech.js
?       ??? workspace.js
??? templates/
?   ??? icon.html
?   ??? order_manage.html
?   ??? workspace.html
??? tests/
?   ??? browser/
?   ?   ??? smoke.cjs
?   ??? integration/
?   ?   ??? test_execution.py
?   ?   ??? test_http.py
?   ?   ??? test_order_intake.py
?   ?   ??? test_voice_conversation.py
?   ??? unit/
?       ??? test_voice_parser.py
??? .dockerignore
??? .env.example
??? .gitattributes
??? .gitignore
??? AGENTS.md
??? docker-compose.yml
??? Dockerfile
??? KaryaFlow-Codex-Handoff.md
??? manage.py
??? pyproject.toml
??? pytest.ini
??? README.md
??? requirements-dev.txt
??? requirements.txt
```

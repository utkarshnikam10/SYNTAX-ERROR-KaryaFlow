# KaryaFlow independent audit remediation

30 November 2026 · SYNTAX ERROR

## Voice interpretation

The original review archive reproduces all three P0 defects. With the same Job 104 production and rejection counts, the text after the counts produced these results. The comparison runs the actual Python parser from the archive and from the remediated source. All inputs in this comparison are text replays. [Machine-readable inputs, normalization and outputs](evidence/remediation/results/parser-replay.json)

| Final clause | Original parser | Repaired parser |
|---|---|---|
| no prepare dispatch | Proposed a dispatch reservation | Asked for the intended scope. Both optional actions clear. |
| no make invoice draft | Proposed an invoice draft | Asked for the intended scope. Both optional actions clear. |
| no prepare dispatch and no make invoice draft | Proposed both actions | Asked for the intended scope. Both optional actions clear. |

`No.` can introduce a number after a job or order label. In an action clause, negation requires clarification. Explicit phrases such as “no pieces were rejected” can give a zero rejection count. A withdrawal invalidates the outstanding proposal on the server and clears incomplete conversation fields. A user can still correct one count, read back the proposed batch, and explicitly confirm the version they reviewed.

The Hindi number table covers 0–99 in both scripts, with explicit spelling variants and bounded rules for hundreds and thousands. The tests use an independent list of expected values and vary the job identifier and the rejected quantity. Misheard or unsupported numbers can require another turn. A valid but misrecognized number still needs the operator’s attention at readback. [Number regressions](../tests/unit/test_hindi_numbers.py) · [Supported commands, examples and limits](COMMANDS.md)

The local deterministic interpreter was retained. A model provider would add another interpretation path and would still need the same quantity validation, scope selection and authorization. No new application dependency or developer key was needed for these fixes.

## What changed on screen

The original voice orb now shares the console with the recognized transcript and spoken feedback. Microphone and confirmation controls stay within reach as the operator reviews a plan. A bounded history opens separately. Each workflow node exposes its quantities and dependencies. The preview shows the work order’s produced quantity before and after the proposed batch.

The Command Centre shows work against ordered capacity, actual yield, stock disposition, pending dispatches, draft billing and recent events. Operational registers use workshop-scoped data. Billing places the draft PDF action on the invoice row. Audit history groups events by the full workflow ID and displays the original instruction. These are demo records belonging to a disposable workshop. [Design decisions](DESIGN_SYSTEM.md)

| Screen or viewport | Before | After |
|---|---|---|
| Voice, 1440 × 1000 | [Desktop before](evidence/remediation/before/voice-desktop.png) | [Desktop after](evidence/remediation/after/voice-desktop.png) |
| Voice, 768 × 1024 | [Tablet before](evidence/remediation/before/voice-tablet.png) | [Tablet after](evidence/remediation/after/voice-tablet.png) |
| Voice, 390 × 844 | [Phone before](evidence/remediation/before/voice-mobile.png) | [Phone after](evidence/remediation/after/voice-mobile.png) |
| Workflow preview | [Preview before](evidence/remediation/before/voice-preview.png) | [Preview after](evidence/remediation/after/voice-preview.png) |
| Command Centre, desktop | [Centre before](evidence/remediation/before/command-centre.png) | [Centre after](evidence/remediation/after/command-centre.png) |
| Command Centre, tablet | [Centre before](evidence/remediation/before/command-centre-tablet.png) | [Centre after](evidence/remediation/after/command-centre-tablet.png) |
| Command Centre, mobile | [Centre before](evidence/remediation/before/command-centre-mobile.png) | [Centre after](evidence/remediation/after/command-centre-mobile.png) |
| Work orders | [Orders before](evidence/remediation/before/work-orders.png) | [Orders after](evidence/remediation/after/work-orders.png) |
| Quality control | [Quality before](evidence/remediation/before/quality.png) | [Quality after](evidence/remediation/after/quality.png) |
| Inventory | [Inventory before](evidence/remediation/before/inventory.png) | [Inventory after](evidence/remediation/after/inventory.png) |
| Billing | [Billing before](evidence/remediation/before/billing.png) | [Billing after](evidence/remediation/after/billing.png) |
| Audit history | [Audit before](evidence/remediation/before/audit.png) | [Audit after](evidence/remediation/after/audit.png) |

## Transaction and security review

A transcript reaches an authenticated, CSRF-protected Django endpoint. The service resolves the voice session and work order within the member’s organization. A proposal stores the intended actions and order snapshot. Confirmation locks the relevant records, checks the version, permissions, order capacity, rate and action dependencies, then writes production, quality, inventory, dispatch, draft billing and audit records in PostgreSQL. A failed business write rolls back the entire batch. A successful retry returns the original receipt. The operational summaries and invoice downloads retain tenant scoping. Original transcripts are rendered as text in the audit view. [Workflow engine](../apps/workflows/engine.py) · [Transaction tests](../tests/integration/test_execution.py) · [HTTP tests](../tests/integration/test_http.py)

## Verification

The pre-release review reproduced additional edge cases against the interim implementation, including an outdated affirmative scope surviving a negative instruction containing a fractional quantity. Thirteen selected regression cases failed on that build and one passed. These failures are retained alongside the integrated results. [Reproduction log](evidence/remediation/results/review-reproductions.txt)

A narrower scope spoken during review now revises the same workflow and invalidates its previous version. A past-tense activity report or a tentative dispatch question cannot add that action. Switching between Hindi and English preserves the displayed preview. Failed requests keep the server diagnostic and provide a recovery message in the selected speech language. A button press on an incomplete instruction also uses the current language. [Conversation regressions](../tests/integration/test_voice_conversation.py) · [Browser regression](../tests/browser/smoke.cjs)

Two follow-up findings affected which goods or actions a speaker meant. “Dispatch only for 2 rejected pieces” and the equivalent invoice request now ask for clarification. While a rejection count is pending, “draft an invoice” preserves a previously requested dispatch reservation. An explicit “invoice draft only” replaces it. [Regression reproductions](evidence/remediation/results/final-review-red.txt) · [Action-target tests](../tests/unit/test_voice_safety.py)

| Final verification against the integrated source | Observed result |
|---|---|
| Complete Pytest suite | 374 passed in 14.19 seconds. Zero failed or skipped. [Output](evidence/remediation/results/pytest.txt) |
| Focused voice safety and Hindi numbers | 173 passed in a separate invocation. These cases are included in the full count. [Output](evidence/remediation/results/negation-numbers.txt) |
| PostgreSQL transaction tests | 22 passed, including late invoice failure and rollback, duplicate concurrent confirmations, competing plans, tenant/role restrictions, stale versions and eligible reversals. [Output](evidence/remediation/results/transactions.txt) |
| Different order and rate through HTTP | Job 315, 85 produced, 2 rejected, 83 available, zero reserved, draft ₹18,040.05 at ₹217.35. Job 104 was untouched. [Output](evidence/remediation/results/varied-job.txt) |
| Clean Docker Compose | PostgreSQL 16.16 and web healthy on fresh volumes using the final source, with no API keys or `.env`. Only the loopback port was overridden to allow side-by-side testing. The database-backed health endpoint returned 200 and the initial operations migration was applied. [Build](evidence/remediation/results/clean-final-startup.txt) · [Health](evidence/remediation/results/clean-health.txt) |
| Application checks | Django reported zero issues, migration drift check found no changes, and dependency checks passed. Ruff lint/format and JavaScript syntax checks passed. [Django](evidence/remediation/results/runtime-check.txt) · [Ruff and dependencies](evidence/remediation/results/final-lint.txt) · [JavaScript](evidence/remediation/results/javascript.txt) |
| Chromium | All eight browser smoke scenarios passed, including the Hindi preview/error regression and transcript correction. Workflow, PDF, navigation and responsive paths reported no unexpected console or network errors. Permission denial and a stale request were exercised deliberately. [Output](evidence/remediation/results/browser-smoke.txt) |
| Keyboard, scrolling and previews | At each of three viewport sizes, ten stock queries filled the bounded conversation history. The microphone and confirmation remained reachable, keyboard activation expanded dependencies and history, and each denial withdrew the preview with business totals intact. Twelve entries occupied 310 CSS pixels on desktop/tablet and 304 on mobile. [Output and viewport measurements](evidence/remediation/results/browser-workspace.txt) |
| Local website | The existing web service runs the verified image at http://localhost:3000. Row counts and content digests across eleven operational tables matched immediately before and after refresh. [Local verification](evidence/remediation/results/local-update.txt) |

## Changed files

The comparison baseline is the preserved `KaryaFlow_REVIEW.zip`. The inventory compares source content with line endings normalized.

| Area | Files |
|---|---|
| Parsing and conversation | `apps/voice/normalization.py`, `apps/voice/parser.py`, `apps/voice/service.py`, new `apps/voice/hindi_numbers.py` |
| Domain and HTTP | `apps/workflows/engine.py`, `apps/operations/queries.py`, `config/views.py` |
| Voice and operations UI | `templates/workspace.html`, `static/js/workspace.js`, new `static/js/operations.js`, `static/css/voice-workspace.css` and `static/css/operations.css` |
| Tests | `tests/browser/smoke.cjs`, `tests/integration/test_http.py`, `tests/integration/test_voice_conversation.py`, new `tests/unit/test_hindi_numbers.py` and `tests/unit/test_voice_safety.py` |
| Documentation and evidence | `docs/COMMANDS.md`, `docs/DESIGN_SYSTEM.md`, `docs/HANDOFF.md`, this report, and `docs/evidence/remediation/` |

## Remaining limitations

The repaired build still needs a human to speak into a physical microphone, compare the actual transcript with what they said, listen to the readback and give spoken confirmation. The original field test established the recognition failures. Replaying that text and simulating browser speech events test the application after recognition; they cannot measure the speech provider’s accuracy, background-noise handling or audible output on the operator’s device. [Physical check procedure](COMMANDS.md#live-microphone-check)

English, Hindi and mixed Hinglish use the documented command grammar. Marathi, arbitrary conversation, shipping an existing reservation and issuing a final invoice are outside this build. A local demo session provides workshop isolation. Production identity management and public deployment were outside this audit.

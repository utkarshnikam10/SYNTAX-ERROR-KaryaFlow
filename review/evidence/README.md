# Browser evidence index

Playwright captured 44 full-page PNGs in sandboxed Chrome 158.0.8127.37 with fresh browser contexts. The labelled dimensions are viewport sizes in CSS pixels. Full-page captures may be taller than the viewport. The fixture used fictional manufacturing data seeded by the application.

## Running application

The `desktop`, `tablet`, and `mobile` folders show the live Compose application at `http://localhost:3000`. A fresh isolated browser session loaded the app's fictional demo workspace and navigated using GET requests. Tables that require completed workflows show empty states. No existing workspace was opened and no business action was submitted against the running site.

| Screen | Desktop 1440 × 1000 | Tablet 768 × 1024 | Mobile 390 × 844 | Desktop with a completed workflow |
|---|---|---|---|---|
| Command Centre | [Desktop](desktop/command-centre.png) | [Tablet](tablet/command-centre.png) | [Mobile](mobile/command-centre.png) | [Populated](desktop-populated/command-centre.png) |
| Voice Workspace | [Desktop](desktop/voice-workspace.png) | [Tablet](tablet/voice-workspace.png) | [Mobile](mobile/voice-workspace.png) | [Receipt](voice/07-successful-execution.png) |
| Work Orders | [Desktop](desktop/work-orders.png) | [Tablet](tablet/work-orders.png) | [Mobile](mobile/work-orders.png) | [Populated](desktop-populated/work-orders.png) |
| Production | [Desktop](desktop/production.png) | | | [Populated](desktop-populated/production.png) |
| Quality Control | [Desktop](desktop/quality-control.png) | | | [Populated](desktop-populated/quality-control.png) |
| Inventory | [Desktop](desktop/inventory.png) | [Tablet](tablet/inventory.png) | [Mobile](mobile/inventory.png) | [Populated](desktop-populated/inventory.png) |
| Dispatch | [Desktop](desktop/dispatch.png) | | | [Populated](desktop-populated/dispatch.png) |
| Billing | [Desktop](desktop/billing.png) | [Tablet](tablet/billing.png) | [Mobile](mobile/billing.png) | [Populated](desktop-populated/billing.png) |
| Customers | [Desktop](desktop/customers.png) | | | [Populated](desktop-populated/customers.png) |
| Business Intelligence | [Desktop](desktop/business-intelligence.png) | | | [Populated](desktop-populated/business-intelligence.png) |
| Audit History | [Desktop](desktop/audit-history.png) | [Tablet](tablet/audit-history.png) | [Mobile](mobile/audit-history.png) | [Populated](desktop-populated/audit-history.png) |

The running workspace also supplied the desktop [create work order](desktop/work-order-create.png) and [edit Job 104](desktop/work-order-edit.png) forms. [Form navigation diagnostics](../test-results/browser-order-forms-network.json)

The populated desktop views came from a second loopback Compose project with disposable PostgreSQL. They show the records that the application created after explicit simulated voice confirmation of Job 104. The review browser checked the resulting totals of 80 produced, 75 accepted, 5 rejected, 75 reserved and a ₹18,750 draft.

## Voice Workspace at 1440 × 1000

The voice flow used the same disposable Compose project. Playwright supplied deterministic recognition events to KaryaFlow’s browser adapter and substituted microphone access and synthesis. The application handled preview, validation, confirmation and writes through its regular Django and PostgreSQL paths. Human microphone input and audible playback were outside this capture run.

| State | Evidence and trigger |
|---|---|
| Idle | [Standby in a fresh workspace](voice/01-idle.png) |
| Listening | [Recognition start event](voice/02-listening.png) |
| Transcript received | [Final recognition event with request briefly held](voice/03-transcript-received.png) |
| Workflow preview | [Server-validated plan showing 80 produced, 5 rejected, 75 reserved and ₹18,750](voice/04-workflow-preview.png) |
| Clarification | [Server asks for the count after a short Hindi job reference](voice/05-clarification.png) |
| Confirmation | [Explicit Hindi confirmation tied to the current preview version, before the request is released](voice/06-confirmation.png) |
| Successful execution | [Receipt after committed business records](voice/07-successful-execution.png) |
| Validation failure | [Server rejects a correction below the existing reject count with HTTP 409](voice/08-validation-failure.png) |
| Microphone permission denied | [Fixture triggers a browser NotAllowedError](voice/09-microphone-permission-denied.png) |

The prior human microphone attempt is documented as sanitized text in the voice audit. Browser diagnostics contain aggregate status counts and route paths, with no session headers or browser storage. [Live diagnostics](../test-results/browser-live-network.json) · [Disposable diagnostics](../test-results/browser-evidence-network.json) · [Existing browser suite](../test-results/browser-smoke.txt)

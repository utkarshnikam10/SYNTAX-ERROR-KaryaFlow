# KaryaFlow

## 1. Voice-to-action for Bharat's small factories

**Speak. Execute. Transform.** KaryaFlow turns a production-floor instruction into reviewed, auditable operations. Scaler × Wispr Flow Build for Bharat · SYNTAX ERROR · Livelihoods and small business.

## 2. The problem

Small manufacturers often receive updates in a regional language on the shop floor, then enter them separately for production, quality, inventory and invoicing. Re-entering the same quantities costs time and can leave different records out of sync.

## 3. Who it is for

Start with owner-led machine shops and job-work manufacturers that use a supervisor to report batch completion. The Ministry of MSME reported more than 6.30 crore enterprises in its 2024 year-end review. That figure covers the overall sector. It does not estimate the reachable market for KaryaFlow. A proposed pilot would recruit 10 shops in one manufacturing cluster, aiming for two active operators per shop. This is a planning assumption. [Ministry of MSME year-end review](https://www.pib.gov.in/Pressreleaseshare.aspx?PRID=2089308&lang=2&reg=48)

## 4. The solution

The supervisor speaks in English, Hindi or supported Hinglish. KaryaFlow shows the captured transcript and a reviewable plan, reads the quantities back, and asks for explicit confirmation before committing.

## 5. The demonstration

Job 104 makes 80 pieces and rejects 5. KaryaFlow posts 75 to finished stock, reserves 75 for dispatch preparation, and creates a draft for ₹18,750 at the agreed ₹250 rate. The app updates the real ledger and reads back the result.

## 6. How it works

Browser speech adapter → transcript normalization → bounded intent parser → versioned action plan → human confirmation → atomic Django and PostgreSQL execution → audit and voice feedback.

## 7. Execution integrity

Contracted prices come from the work order. Row locks and a version check protect concurrent operations. A retried confirmation returns the original receipt. A failed write rolls back every business change. Rejected units never become sellable inventory.

## 8. Why it differs

Operators can see what each action will write, and a single confirmation authorizes the complete plan. Workflow history connects the original instruction to downstream records, helping supervisors trace and correct a mistake.

## 9. Dependencies and contingency

Django, PostgreSQL and browser speech APIs form the baseline. Startup needs no developer API keys. Speech recognition can depend on the browser's internet service. If it fails, a labelled manual transcript runs through the same review and transaction. A local speech adapter is a future option if privacy, availability or cost becomes material.

## 10. Business model

Test a subscription priced per workshop with optional onboarding and integration help. Validate willingness to pay against manual reconciliation time and error rates during the pilot. These are hypotheses, with no pricing or revenue evidence yet.

## 11. Launch and growth

Recruit shop owners in one machining cluster for workflow observation and pilots. Measure time to record a batch, correction rate, and weekly use. Grow to adjacent clusters and inventory or billing integrations only if the pilot confirms repeated use.

## 12. Limits and roadmap

The prototype handles a bounded manufacturing vocabulary. Browser and language coverage vary. Dispatch records prepare stock, and the invoice is a draft for review. Next steps include additional regional-language testing, operator provisioning, and handoffs to the shop's compliant invoicing system.

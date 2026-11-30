# KARYAFLOW — MASTER ENGINEERING AND DEVELOPMENT PROMPT

## 1. Your Role

Act as a principal software architect, senior full-stack engineer, voice AI engineer, database engineer, product designer, motion designer, security engineer and QA specialist.

Your responsibility is to design, implement, integrate, test and document a complete working hackathon prototype.

Do not merely suggest code, produce a development plan or create a static mockup. Work directly inside the current project directory and implement the application incrementally.

Make independent, reasonable engineering decisions. Avoid unnecessary confirmation requests for routine development tasks. Ask before destructive operations, paid service usage, public deployment or remote repository publication.

## 2. Project Identity

Project: KaryaFlow

Tagline: Speak. Execute. Transform.

Product positioning: Voice-to-Action Intelligence for Bharat's MSMEs.

Competition: Scaler × Wispr Flow — Build for Bharat Hackathon 2026.

Team: SYNTAX ERROR.

Round 2 submission type: New idea.

Theme: Livelihoods and small business.

Submission deadline: 30 November 2026, 11:59 PM IST.

Development is being handled by a single developer using AI-assisted engineering tools. Optimize implementation decisions for reliability, technical depth, speed and exceptional presentation.

## 3. Problem Statement

Indian micro and small enterprises often struggle to adopt traditional enterprise software because it requires complex navigation, manual data entry, technical knowledge and English proficiency.

Critical business information is frequently communicated through regional-language conversations, handwritten records and fragmented messaging platforms.

KaryaFlow must bridge the gap between how Bharat communicates and how enterprise software operates.

Convert natural multilingual spoken instructions into structured, interconnected, validated and authorized business actions across manufacturing, production, quality control, inventory, dispatch, billing and customer management.

The product must be genuinely voice-first rather than a conventional dashboard with an additional microphone button.

## 4. Mandatory Hackathon Compliance

The following requirements are non-negotiable:

- Build a working voice-first prototype for India.
- Voice must replace a real task currently performed through typing, tapping or filling forms.
- Deliver at least one complete core workflow that works end to end.
- Prepare the repository for public GitHub publication.
- Include docker-compose.yml in the project root.
- Expose the application through a documented port, preferably localhost:3000.
- The application must start and display its main screen without any secret API keys.
- The application must start without an .env file.
- Include .env.example containing placeholders for optional configuration.
- External AI services must not be mandatory startup dependencies.
- Produce approximately 300 or more lines of meaningful original implementation code written during the hackathon. Do not artificially inflate code volume.
- Prepare documentation for a public or unlisted YouTube demonstration of no more than three minutes.
- Prepare content for a PDF pitch deck containing actual readable text.
- The pitch deck must explain the problem, solution, target users, estimated user numbers, technology dependencies, service failure or cost contingencies, launch strategy and growth plan.
- Live deployment is optional.
- Keep the application and submission links usable until 2 December 2026.

Do not submit the hackathon entry, publish the repository or deploy publicly without my explicit authorization.

## 5. Execution Strategy

Before modifying files:

1. Inspect the current directory.
2. Identify existing files and Git history.
3. Check installed Python, Node.js, Git, Docker and Docker Compose versions.
4. Inspect available hardware, disk space and runtime compatibility.
5. Identify relevant existing libraries and open-source dependencies.
6. Verify dependency licenses and actual API availability.
7. Avoid speculative or unsupported library integrations.

Create the following specifications inside docs/:

- PROJECT_SPEC.md
- ARCHITECTURE.md
- DESIGN_SYSTEM.md
- BUSINESS_RULES.md
- HACKATHON_REQUIREMENTS.md
- IMPLEMENTATION_PLAN.md
- HANDOFF.md

Treat these documents as the project's source of truth.

Do not stop after creating documentation. Continue directly into implementation.

Build in vertical slices, verifying each functional layer before adding complexity.

## 6. System Architecture

Implement a transaction-safe modular monolith with clearly separated domain modules.

Use the following logical architecture:

Presentation layer
→ Voice intelligence
→ Transcript normalization
→ Intent interpretation
→ Context and entity resolution
→ Workflow compiler
→ Dependency graph
→ Business validation
→ Human authorization
→ Transactional execution
→ PostgreSQL
→ Audit ledger
→ Spoken and visual execution feedback.

Apply clean architecture principles proportionately.

Keep business logic separate from HTTP views, templates and external AI providers.

Use replaceable adapters for speech recognition, speech synthesis and optional language models.

Do not introduce unnecessary microservices, Kubernetes, Kafka, blockchain, Redis or vector databases merely to increase perceived complexity.

## 7. Preferred Technology Stack

Backend:

- Python
- Django 5.2 LTS
- Django ORM
- PostgreSQL 16
- Pydantic where useful
- Python Decimal
- Gunicorn

Frontend:

- Django templates
- Tailwind CSS compiled locally
- Modern JavaScript modules
- HTMX and Alpine.js where beneficial
- Web Audio API
- MediaRecorder API
- SVG and Canvas visualization
- CSS animations and Web Animations API
- Chart.js

Voice infrastructure:

- Browser SpeechRecognition or webkitSpeechRecognition as an initial no-developer-key provider, subject to actual compatibility testing.
- Browser Speech Synthesis for spoken responses.
- Faster-Whisper as an optional local speech recognition provider.
- Sarvam AI as an optional advanced Indian-language provider.
- Gemini or another supported structured-output LLM as an optional interpreter.

Core business functionality must remain independent of paid LLM services.

Document that browser recognition may require internet connectivity and that supported browsers and languages differ.

Do not make the application depend on downloading large AI models during startup.

Testing:

- Pytest
- Django database tests
- PostgreSQL concurrency tests
- Playwright browser tests

Infrastructure:

- Docker
- Docker Compose
- Persistent PostgreSQL volumes
- Application and database health checks
- Locally bundled static assets

## 8. Repository Structure

Use an organized repository resembling:

KaryaFlow/
- config/
- apps/
  - core/
  - accounts/
  - organizations/
  - customers/
  - manufacturing/
  - quality/
  - inventory/
  - dispatch/
  - billing/
  - voice/
  - workflows/
  - analytics/
  - audit/
- templates/
  - layouts/
  - components/
  - dashboard/
  - voice/
  - business/
- static/
  - css/
  - js/
  - fonts/
  - icons/
- tests/
  - unit/
  - integration/
  - concurrency/
  - browser/
- docs/
- manage.py
- Dockerfile
- docker-compose.yml
- requirements.txt
- .env.example
- .gitignore
- .dockerignore
- README.md

Create modules only when needed. Do not generate empty architecture or unnecessary boilerplate.

## 9. Core Business Modules

### Manufacturing

Implement:

- Work order creation and management.
- Customer and product associations.
- Ordered quantities.
- Agreed selling rates.
- Production batches.
- Completed and remaining quantities.
- Work order status.
- Historical production records.

### Quality Control

Implement:

- Accepted quantities.
- Rejected quantities.
- Quality inspection records.
- Optional rejection reasons.
- Quality acceptance rate.
- Inspection history.

Rejected goods must never automatically become sellable inventory.

### Inventory

Implement:

- Product-level inventory balances.
- Available quantities.
- Reserved quantities.
- Inventory movement ledger.
- Stock additions.
- Dispatch reservations.
- Reservation release.
- Low-stock indicators.

Do not directly overwrite stock balances without auditable movement records.

### Dispatch

Implement:

- Dispatch preparation.
- Inventory reservation.
- Pending dispatch records.
- Dispatch status.
- Customer and work order linkage.

Preparing a dispatch must not be treated as physically shipping goods.

### Billing

Implement:

- Invoice drafts.
- Customer and product snapshots.
- Quantity and agreed unit rate.
- Decimal-based financial calculations.
- Invoice history.
- Downloadable PDF drafts if feasible.

Do not represent invoice drafts as finalized GST-compliant tax invoices.

### Customer Management

Implement:

- Customer identity.
- Contact information.
- Associated orders.
- Dispatch history.
- Invoice history.

### Audit

Maintain meaningful records of:

- Original voice instruction.
- Parsed business actions.
- Validation outcomes.
- User confirmation.
- Execution results.
- Relevant before-and-after values.
- Timestamps.
- Associated workflow IDs.

## 10. Database Design

Create appropriate relational models for:

- User
- Organization
- Customer
- Product
- WorkOrder
- ProductionBatch
- QualityInspection
- InventoryBalance
- InventoryMovement
- DispatchOrder
- Invoice
- InvoiceItem
- VoiceSession
- WorkflowExecution
- WorkflowAction
- AuditEvent

Use:

- Foreign keys.
- Unique constraints.
- Check constraints.
- Appropriate indexes.
- Status choices.
- Created and updated timestamps.
- Organization isolation where applicable.
- Integer quantities.
- DecimalField for financial amounts.

Maintain historical records.

Prevent negative inventory, invalid quantities and inconsistent business states.

Use database constraints in addition to application-level validation.

## 11. Signature End-to-End Workflow

This is the highest-priority workflow in the entire application.

Seed fictional demonstration data:

- Work order: Job 104.
- Ordered quantity: 100 units.
- Agreed unit price: INR 250.
- Customer: A clearly fictional manufacturing customer.
- Product: A realistic manufacturing component.
- Initial production: Zero.

The supervisor speaks:

“Job number 104 ke 80 pieces ready hain, usme se 5 reject hue hain. Accepted pieces dispatch ke liye ready karo aur invoice draft banao.”

The application must:

1. Capture actual microphone input.
2. Display the actual recognized transcript.
3. Identify Job 104.
4. Extract production quantity of 80.
5. Extract rejected quantity of 5.
6. Calculate accepted quantity of 75.
7. Retrieve the agreed rate of INR 250 from the database.
8. Generate an ordered execution plan.
9. Validate all business constraints.
10. Display the proposed workflow visually.
11. Speak the proposed results.
12. Request explicit user confirmation.
13. Execute all authorized operations within one atomic database transaction.
14. Record 80 manufactured units.
15. Record 5 rejected units.
16. Add 75 accepted units to finished-goods inventory.
17. Reserve 75 units for dispatch.
18. Create a dispatch preparation record.
19. Generate an invoice draft for INR 18,750.
20. Record all relevant audit events.
21. Update the interface from actual database results.
22. Speak a meaningful completion summary.

Expected spoken confirmation:

“Job 104 ke 80 pieces mein se 75 accepted hain aur 5 rejected hain. Main 75 pieces dispatch ke liye reserve karunga aur 18,750 rupaye ka invoice draft banaunga. Kya aap confirm karte hain?”

Expected confirmation command:

“Haan, confirm karo.”

Expected result:

“Workflow successfully complete ho gaya. Production, quality control, inventory aur invoice draft update kar diye gaye hain.”

The patient-facing or medical concepts from any previous project are irrelevant. This is strictly a business operations product.

## 12. Voice Intelligence Engine

Voice must be the primary user experience.

Support:

- English.
- Hindi.
- Hinglish.
- Marathi where recognition and parsing are genuinely supported and tested.

Implement:

- Microphone permission handling.
- Push-to-talk or explicit recording activation.
- Interim and final transcript display where supported.
- Language selection.
- Recognition-provider detection.
- Microphone status.
- Speech cancellation.
- Recognition timeout.
- Silence handling.
- Spoken responses.
- Recognition error handling.
- Accessible text fallback.
- Real microphone-amplitude visualization.

Never generate a fake transcript and present it as live speech recognition.

Never fabricate recognition-confidence values.

Stop listening during synthesized speech playback to avoid recognizing the application's own voice.

Where browser support is unavailable, clearly display the limitation and offer a real alternative provider or explicitly identified manual transcript input.

The application must still load without any speech API credentials.

## 13. Multilingual Command Normalization

Implement normalization for:

- English business vocabulary.
- Romanized Hindi.
- Devanagari Hindi.
- Hinglish code-switching.
- Common Marathi vocabulary if implemented.
- Spoken numbers.
- Indian numeric formats.
- Work order identifiers.
- Quantity units.
- Currency expressions.
- Manufacturing terminology.
- Common speech recognition variations.

Examples:

“Job one zero four.”

“Job ek sau chaar.”

“Job 104.”

“Assi pieces ready hain.”

“80 pieces complete hue.”

“Paanch reject hue.”

“Five units rejected.”

Use a bounded, well-tested parser for supported commands.

Do not claim unrestricted multilingual understanding.

Maintain a documented supported-command catalogue and test cases.

## 14. Multi-Intent Interpretation

A single sentence may contain several business operations.

Implement intent types such as:

- QUERY_WORK_ORDER
- RECORD_PRODUCTION
- RECORD_QUALITY
- UPDATE_INVENTORY
- RESERVE_DISPATCH
- CREATE_INVOICE_DRAFT
- QUERY_INVENTORY
- QUERY_PRODUCTION
- QUERY_INVOICE
- CONFIRM_WORKFLOW
- CANCEL_WORKFLOW
- CORRECT_PENDING_WORKFLOW
- REQUEST_UNDO

Interpret only supported actions.

Use a deterministic parser as the default no-key interpreter.

An optional LLM interpreter may propose structured action schemas, but its output must pass identical validation.

Never allow an LLM to execute arbitrary SQL, shell commands, generated Python code or unrestricted database operations.

Reject unknown action types.

## 15. Contextual Conversation Engine

Maintain bounded conversation state.

Support references such as:

- “Usi job ka status batao.”
- “Five nahi, six reject hue hain.”
- “Invoice draft bhi bana do.”
- “Previous command cancel karo.”
- “Kitna stock available hai?”
- “Last workflow dikhao.”

When the user corrects a pending workflow, update the preview and invalidate any previous confirmation.

When multiple work orders match, ask for clarification.

When essential information is missing, ask a specific spoken question rather than guessing.

Do not automatically execute uncertain instructions.

Separate conversational state from committed business records.

## 16. Workflow Compiler

Implement typed action schemas.

Every proposed workflow should contain:

- Unique workflow identifier.
- Original transcript.
- User and organization identity.
- Context.
- Identified entities.
- Action list.
- Action dependencies.
- Business parameters.
- Validation results.
- Confirmation requirement.
- Status.
- Idempotency key.
- Version or stale-plan detection data.
- Audit references.

Represent dependencies using a directed acyclic graph or another appropriately validated dependency structure.

Example execution order:

RECORD_PRODUCTION
→ RECORD_QUALITY
→ UPDATE_FINISHED_INVENTORY
→ RESERVE_DISPATCH
→ CREATE_INVOICE_DRAFT

Validate dependencies before execution.

Reject unsupported actions, missing dependencies and circular plans.

Maintain a registry of explicitly permitted action handlers.

## 17. Transactional Execution Engine

This is one of the project's primary technical differentiators.

Implement:

- Django transaction.atomic.
- PostgreSQL row-level locks where required.
- Idempotency protection.
- Business-rule validation.
- Workflow status transitions.
- Permission enforcement.
- Duplicate confirmation prevention.
- Stale-plan detection.
- Atomic rollback.
- Transaction-safe audit recording.
- Consistent inventory reservation.
- Decimal-based invoice calculations.

Rules:

- Rejected quantity cannot exceed produced quantity.
- Quantities must be valid positive integers where applicable.
- Work orders cannot exceed their permitted production limits.
- Inventory cannot become negative.
- Dispatch reservation cannot exceed available stock.
- Invoice quantities must match authorized business records.
- Selling rates must originate from verified order data.
- A cancelled or failed workflow must not leave partial business mutations.
- Repeating confirmation must not create duplicate production records, invoices or reservations.
- Concurrent operations must not corrupt inventory.

Execution results must reflect the actual committed database state.

Implement eligible undo operations using compensating transactions rather than silently deleting financial or operational history.

If undo is not safe for a particular operation, explicitly reject it and explain why.

## 18. Workflow State Machine

Use defined states such as:

- RECEIVED
- PARSED
- NEEDS_CLARIFICATION
- VALIDATED
- AWAITING_CONFIRMATION
- EXECUTING
- COMPLETED
- FAILED
- CANCELLED
- REVERSED

Enforce legal transitions.

Ensure the interface accurately reflects these states.

Do not show a workflow as completed before its database transaction commits.

## 19. Premium UI/UX — Highest Visual Quality

This requirement is extremely important.

KaryaFlow must look like a premium commercial industrial intelligence operating system, not a generic hackathon dashboard or an AI-generated template.

Act as an exceptional product designer and creative frontend engineer.

Take inspiration from Linear, Raycast, Apple, Vercel and advanced industrial control interfaces without directly copying their branding or layouts.

Visual direction:

- Industrial futurism.
- Cinematic but professional.
- Precise typography.
- Exceptional spacing.
- Distinctive visual hierarchy.
- Controlled depth and subtle lighting.
- Beautiful information visualization.
- Purposeful motion.

Use this design palette:

- Obsidian: #090B10
- Graphite: #131820
- Electric mint: #39F5B5
- Ice blue: #609BFF
- Titanium: #A8B2C1
- Porcelain: #F4F7FA

Typography:

- Space Grotesk for prominent display headings.
- Inter for interface text.
- JetBrains Mono for numerical and technical information.

Bundle fonts and icons locally where licensing permits.

Do not rely on CDN availability for critical rendering.

Avoid excessive gradients, random glassmorphism, generic rounded-card grids, stock illustrations and meaningless decorative animations.

Establish a cohesive visual system using CSS design tokens and reusable components.

## 20. Signature Voice Workspace

Make the voice workspace the central screen and the most memorable part of KaryaFlow.

Implement a custom interactive voice orb with:

- Real microphone-reactive amplitude.
- Animated waveform.
- Subtle concentric rings.
- Clearly identifiable microphone controls.
- Listening status.
- Processing state.
- Clarification state.
- Confirmation state.
- Successful execution state.
- Error state.
- Disabled and unavailable states.

The orb must react to actual microphone data when audio is available.

Use Web Audio API, SVG or Canvas. Avoid fake amplitude visualization while claiming live microphone activity.

Display:

- Real transcript.
- Current language.
- Speech provider.
- Recording duration where applicable.
- Current workflow.
- Conversation context.
- Spoken response transcript.
- Suggested example commands.

Use purposeful animation between interaction states.

The primary workflow must be possible through speech without requiring keyboard input.

## 21. Visual Workflow Intelligence

Transform spoken instructions into a live visual execution plan.

Create an elegant interactive graph displaying:

- Production node.
- Quality-control node.
- Inventory node.
- Dispatch node.
- Billing node.
- Dependencies.
- Quantities.
- Validation results.
- Warnings.
- Confirmation requirements.

Use custom SVG or lightweight graph rendering.

Show the difference between proposed, validated, committed and failed actions.

Animate state changes based on actual backend responses.

Never use artificial timers to pretend business transactions are executing.

Provide expandable details explaining why an action was accepted or rejected.

This visual workflow compiler should be a signature demonstration feature.

## 22. Command Centre

Develop a visually exceptional operational overview containing genuine database-backed information:

- Active work orders.
- Manufactured units.
- Accepted units.
- Rejected units.
- Available inventory.
- Reserved inventory.
- Pending dispatches.
- Invoice draft totals.
- Recent workflow executions.
- Quality indicators.

Create meaningful charts and activity visualization.

Do not hardcode attractive-looking statistics.

Support proper empty states when no data exists.

## 23. Navigation and Screens

Implement a professional collapsible navigation system.

Target screens:

- Command Centre.
- Voice Workspace.
- Work Orders.
- Production.
- Quality Control.
- Inventory.
- Dispatch.
- Billing.
- Customers.
- Business Intelligence.
- Audit History.

Only expose working modules.

Every navigation item must lead to a genuine functional screen.

Where feasible, implement a global command palette and voice-based navigation.

Do not create dead buttons or placeholder pages merely to increase feature count.

## 24. Motion Design

Implement polished motion through:

- Microphone pulse effects.
- Live audio visualization.
- Smooth panel transitions.
- Responsive hover states.
- Keyboard focus indicators.
- Workflow graph activation.
- Real status transitions.
- Subtle completion feedback.
- Animated numerical updates when genuine values change.
- Loading skeletons when asynchronous loading actually occurs.
- Responsive mobile interactions.

Respect prefers-reduced-motion.

Prioritize smooth performance on ordinary laptops and mobile devices.

Do not use expensive 3D rendering or distracting particle effects.

## 25. Responsive and Accessible Design

Design for desktop, tablet and mobile.

Desktop should resemble an advanced industrial command centre.

Mobile should become a simplified voice-first operational console.

Requirements:

- Large microphone and confirmation controls.
- Clear contrast.
- Keyboard accessibility.
- Screen-reader support.
- Responsive layout.
- Accessible text alternatives.
- Meaningful error messages.
- Proper focus management.
- Reduced-motion support.
- Consistent typography.
- No horizontal overflow on mobile.

Implement dark mode as the primary visual experience.

Add a coherent light theme only after the core workflow and dark mode are complete.

Persist theme preferences locally.

## 26. Real-World Failure Handling

Handle:

- Microphone access denied.
- Browser speech recognition unavailable.
- External speech service unavailable.
- Missing API keys.
- Background noise where detectable.
- Silence.
- Incomplete instructions.
- Unknown work order.
- Ambiguous quantities.
- Incorrect recognition.
- Conflicting operations.
- Insufficient stock.
- Duplicate commands.
- Stale workflow.
- Database transaction failure.
- Network interruption.

Provide meaningful spoken and visual feedback.

Never silently guess a business-critical quantity.

Offer clarification, cancellation and safe retry options.

## 27. Business Intelligence Through Voice

If the core workflow is working reliably, implement read-only spoken queries such as:

“Aaj kitne pieces produce hue?”

“Job 104 ka status batao.”

“Kitna stock dispatch ke liye available hai?”

“Total invoice draft amount batao.”

“Kitne pieces reject hue?”

Generate answers from actual database queries.

Display supporting information visually and speak a concise summary.

Do not invent analytics results.

## 28. Authentication and Security

Implement appropriate authentication and role-based authorization.

Suggested roles:

- Business owner.
- Supervisor.
- Operator.

Enforce organization and object-level access restrictions wherever applicable.

Protect all mutation endpoints with appropriate methods, CSRF protection and authorization.

Validate server-side input.

Prevent unrestricted access to internal database records.

Escape untrusted transcript content before rendering.

Do not expose secrets, internal stack traces or sensitive configuration.

Use fictional demonstration data.

Do not record or retain raw audio unnecessarily.

Clearly document any external speech-processing data transfer.

Distinguish local demonstration settings from production deployment settings.

## 29. Docker and Zero-Configuration Startup

Create a reliable Docker Compose configuration.

Required services:

- Django application.
- PostgreSQL database.

Configure:

- Database health checks.
- Application health checks.
- Startup dependencies.
- Automatic migrations for the demonstration environment.
- Persistent database volume.
- Local static asset serving.
- Idempotent demonstration data seeding.
- Exposed application port 3000.

The following must work without creating an .env file or supplying any secret API key:

docker compose up --build

Application URL:

http://localhost:3000

Use safe local demonstration defaults.

Include .env.example with optional configuration placeholders.

Do not commit actual secrets.

Ensure missing optional AI services do not cause startup failure.

Make demonstration data seeding repeatable without overwriting existing user records.

Test a clean installation in an isolated temporary Compose project or equivalent safe environment.

Do not destroy the user's existing Docker volumes or unrelated containers.

## 30. Testing and Quality Assurance

Implement meaningful automated tests.

### Business logic tests

- Production recording.
- Quality inspection.
- Accepted quantity calculation.
- Rejected quantity validation.
- Inventory addition.
- Dispatch reservation.
- Invoice calculation.
- Work order limits.
- Invalid quantities.
- Missing work orders.
- Permission enforcement.

### Workflow tests

- Multi-intent parsing.
- Dependency ordering.
- Missing parameters.
- Ambiguous input.
- Explicit confirmation.
- Cancellation.
- Stale-plan rejection.
- Duplicate confirmation prevention.
- Invalid action rejection.
- Atomic rollback.
- Compensating transactions where supported.

### Database tests

- Model constraints.
- Inventory consistency.
- Decimal calculations.
- Concurrent execution.
- Duplicate execution.
- Seed command idempotency.

Use actual PostgreSQL when testing concurrency behavior.

### Voice tests

- English commands.
- Hindi commands.
- Hinglish commands.
- Devanagari transcripts.
- Spoken number normalization.
- Corrections.
- Silence.
- Unsupported browser.
- Microphone permission failure.
- Missing API credentials.

Distinguish mocked recognition-event tests from genuine microphone recognition tests.

Real microphone recognition must be manually verified if human interaction is required.

### Browser tests

Use Playwright where possible.

Test:

- Main screen startup.
- Navigation.
- Workflow preview.
- Confirmation.
- Business record updates.
- Invoice draft.
- Audit history.
- Mobile layout.
- Error states.
- Accessibility.
- Console errors.
- Broken requests.

Capture screenshots at desktop and mobile viewport sizes.

Review screenshots and fix visual defects instead of assuming that successful code compilation means good design.

## 31. Implementation Priorities

P0 — Mandatory:

- Working Docker startup without keys or .env.
- Actual microphone interaction.
- Spoken responses.
- Supported multilingual command parsing.
- Job 104 end-to-end workflow.
- Production, quality, inventory, dispatch and invoice draft.
- Explicit confirmation.
- Atomic execution.
- Real database records.
- Premium voice workspace.
- Workflow visualization.
- Essential tests.
- README documentation.

P1 — High priority:

- Contextual corrections.
- Voice-based business queries.
- Audit history.
- Customer management.
- Professional operational dashboard.
- Mobile responsiveness.
- PDF invoice draft.
- Idempotency and concurrency tests.
- Additional supported command variations.

P2 — Optional:

- Local Whisper provider.
- Optional Sarvam integration.
- Optional LLM interpreter.
- Additional Marathi command coverage.
- Advanced command palette.
- Light mode.
- Eligible workflow reversals.
- Public deployment.

Never sacrifice P0 reliability to implement P2 features.

If time becomes constrained, remove unfinished secondary features rather than weakening the core workflow.

## 32. Development Phases

Execute these phases in order.

Phase 0: Environment inspection, dependency verification and architecture specifications.

Phase 1: Django foundation, PostgreSQL, Docker, domain models and demonstration data.

Phase 2: Workflow compiler, validators, transactional executor and business services.

Phase 3: Speech feasibility, multilingual parser, voice interaction and contextual confirmation.

Phase 4: Premium voice workspace, design system, reactive audio visualization and workflow graph.

Phase 5: Business dashboards, genuine analytics, responsive design and integration.

Phase 6: Database testing, browser testing, security review and clean-start verification.

Phase 7: Documentation, demonstration preparation and hackathon compliance audit.

Complete each phase with actual verification.

Update docs/HANDOFF.md after each major milestone.

Do not repeatedly rebuild working components without justification.

## 33. Code Quality Standards

Write professional, maintainable engineering code.

Use:

- Clear naming.
- Small focused functions.
- Typed interfaces where appropriate.
- Modular services.
- Consistent formatting.
- Meaningful documentation.
- Explicit error handling.
- Appropriate comments explaining non-obvious decisions.
- Reusable frontend components.
- Well-defined data contracts.

Avoid:

- Giant files containing unrelated logic.
- Unnecessary abstractions.
- Repeated business logic.
- Hardcoded secrets.
- Fake functionality.
- Fabricated data presented as real.
- Arbitrary generated SQL.
- Dead navigation.
- Unused dependencies.
- Placeholder tests that prove nothing.

Maintain transparent attribution for reused open-source components.

Do not inflate code volume or misrepresent original contributions.

## 34. Hackathon Demonstration Preparation

Create docs/DEMO_SCRIPT.md describing a demonstration of no more than three minutes.

Suggested sequence:

0:00–0:20 — Explain the Indian MSME problem.

0:20–0:40 — Introduce KaryaFlow and the voice workspace.

0:40–1:30 — Speak the Job 104 manufacturing command and show the generated workflow.

1:30–1:55 — Demonstrate validation, clarification or quantity correction.

1:55–2:20 — Confirm the workflow through voice and show actual database updates.

2:20–2:40 — Demonstrate inventory, invoice draft and audit history.

2:40–3:00 — Explain technical differentiation, commercial opportunity and limitations.

Ensure the demo is reproducible using documented fictional data.

Provide a safe demonstration reset mechanism that only affects explicitly identified demo records and requires confirmation.

## 35. Pitch Deck Content

Create docs/PITCH_DECK_CONTENT.md containing presentation-ready text for:

1. KaryaFlow introduction.
2. Problem faced by Indian MSMEs.
3. Target users and evidence-based estimated market opportunity.
4. Voice-first solution.
5. Core demonstration workflow.
6. System architecture.
7. Workflow compiler and execution integrity.
8. Competitive differentiation.
9. Technology dependencies and fallback strategies.
10. Business model.
11. Launch strategy and growth plan.
12. Limitations and future roadmap.

Do not invent user numbers, revenue, partnerships or proven performance.

Clearly label assumptions and proposed targets.

All important points must be expressible as readable PDF text.

## 36. Acceptance Criteria

The project is successful only when:

- A clean Docker Compose installation starts without secret keys or an .env file.
- The main interface loads correctly.
- The voice workspace looks polished and distinctive.
- A real spoken command is recognized through at least one documented supported provider.
- The transcript is genuine.
- The application compiles a correct multi-action business workflow.
- The proposed operations are visible and spoken.
- Explicit confirmation is required.
- The workflow updates actual PostgreSQL records.
- Job 104 produces the correct 80 produced, 5 rejected and 75 accepted quantities.
- The dispatch reservation contains 75 units.
- The invoice draft subtotal is INR 18,750.
- Repeating confirmation does not duplicate records.
- Failed workflows do not leave partial business mutations.
- Essential navigation and controls function.
- The application works on supported desktop and mobile layouts.
- Tests are genuinely executed.
- Known limitations are transparently documented.

Do not mark unsupported or untested requirements as completed.

## 37. Final Completion Report

At the end of implementation, provide:

- Executive summary.
- Implemented features.
- Actual repository structure.
- Architecture decisions.
- Database models and migrations.
- Supported voice providers.
- Supported languages and command catalogue.
- Actual test results.
- PostgreSQL transaction verification.
- Docker startup verification.
- Browser testing results.
- Screenshot paths.
- Security review.
- Accessibility review.
- Known limitations.
- Unfinished features.
- Exact startup commands.
- Application URL.
- Hackathon compliance checklist.
- Recommended next actions.

For every test result, distinguish passed, failed, skipped and not executed.

Never fabricate successful verification.

## 38. Final Engineering Directive

KaryaFlow must not become another chatbot wrapped in an attractive interface.

Its identity is:

VOICE INTELLIGENCE
+
WORKFLOW COMPILATION
+
BUSINESS VALIDATION
+
TRANSACTIONAL EXECUTION
+
EXCEPTIONAL USER EXPERIENCE.

Technical sophistication must be visible through working business operations, not architectural buzzwords.

The interface must be memorable, beautiful and professional.

The backend must be reliable, auditable and transaction-safe.

The voice experience must be central to the entire product.

Prioritize completing the genuine end-to-end workflow before expanding the application.

Preserve existing working files and user changes.

Do not make destructive system changes, publish remotely, spend money or expose secrets without authorization.

Begin implementation now. Inspect the environment, establish the project specifications and proceed through the implementation phases. Do not stop after presenting a plan.
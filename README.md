# KaryaFlow

**Speak. Execute. Transform.** A voice-first manufacturing workspace for Indian small businesses, built by SYNTAX ERROR for Scaler × Wispr Flow's Build for Bharat hackathon.

A supervisor reports completed and rejected units by speaking. KaryaFlow shows and reads back the proposed operations. Once authorized, a versioned transaction updates production, quality, stock, dispatch preparation and the invoice draft together.

**[Open the live demo](https://karyaflow-three.vercel.app)** · [Cloud deployment details](docs/DEPLOYMENT.md)

![KaryaFlow voice workspace](docs/evidence/voice-orders/voice-order-intake-desktop.png)

Built with **Django 5.2, PostgreSQL 16, native JavaScript and browser speech APIs**. [Architecture diagram and module map](docs/ARCHITECTURE.md) · [Voice commands](docs/COMMANDS.md) · [Pitch deck](docs/PITCH_DECK.pdf)

Latest verification: **450 Python tests passed**, including cloud configuration regressions, and **14 Chrome scenarios passed against the live deployment**. Speech events were simulated; physical recognition and audible playback still need a device check. [Verification handoff](docs/HANDOFF.md)

## Start locally

Prerequisite: Docker Desktop or Docker Engine with the Compose plugin.

```bash
docker compose up --build
```

Open **http://localhost:3000**. No `.env` file, developer API key, Node installation or paid service is needed. The first build downloads base images and Python dependencies. Compose creates installation-local credentials and preserves PostgreSQL records in volumes. Use `docker compose down` to stop services while preserving data. Browser speech recognition can require internet independently of the app.

## Use your own work order

Open the voice workspace and select **Listen to guide** for a short introduction in English or Hindi. **Skip** dismisses it immediately, including during playback. **Voice guide** reopens it later. The same steps are available as text. You can also ask “How do I use KaryaFlow?” or “यह कैसे काम करता है?”

The demo starts with Jobs **104**, **218** and **307**. To create a different work order as a supervisor or owner, choose your speech language, select **Start speaking** in Chrome and allow the microphone. Wait for each prompt before giving the next answer.

1. Say **“Create one work order”**, then **“Job 109”** when asked for a number. Use another unused number if 109 already exists.
2. Listen to the customer choices and say a name or **“one”** for the first. Do the same for the product. Both come from your workshop’s catalogue.
3. Give the ordered quantity and agreed price separately, for example **“forty”** and **“125 rupees”**. Listen for all five order details. To correct one, say **“Change the quantity to sixty.”** Say **“Yes, confirm”** to save the reviewed order, or **“Cancel”** to discard the draft.
4. After the order receipt, say **“Job 109, twelve ready, two rejected, production only.”** Check that the production preview shows ten accepted. A second **“Yes, confirm”** records that batch.

For an existing order, say **“Edit job 218”** to change its quantity or rate, or **“Show the status of Job 218”** to hear its progress. Say **“Open Inventory”** to navigate, and **“Stop listening”** to pause. If the browser stops listening or requests a new activation, use the microphone button to resume. **Work order context** and the **Create or edit a work order** form remain available. [English, Hindi and Hinglish examples](docs/COMMANDS.md#create-and-edit-work-orders)

## Try Job 104

1. Open the voice workspace in Chrome. Select Hindi / Hinglish or English (India), and allow microphone access when prompted.
2. Select **Start speaking** and say: “Job number 104 ke 80 pieces ready hain, usme se 5 reject hue hain. Accepted pieces dispatch ke liye ready karo aur invoice draft banao.”
3. Review 80 produced, 5 rejected, 75 accepted and reserved, and the ₹18,750 draft at the agreed ₹250 unit rate. Expand any step to see its inputs and dependencies.
4. After the readback, say “Haan, confirm karo” when listening resumes. If your browser needs a new activation, select **Speak a response** first. You can also use the explicit **Confirm workflow** button. Check the committed plan and the Inventory, Billing and Audit History pages.

**Edit transcript** copies a recognized utterance into the manual field for correction without submitting it. **Type command** and the examples also open that field. Manual entries use the same parser and authorization. **Fresh demo** requires confirmation and creates a new isolated fictional workshop while preserving the earlier records. [Supported commands](docs/COMMANDS.md) · [Demo script](docs/DEMO_SCRIPT.md)

Spoken shortcuts also include **“List my work orders”**, **“Open job 218”**, **“Switch to Hindi”**, and **“Switch to English”**. Voice replies finish before the microphone resumes. Order creation and production each need their own reviewed confirmation.

## Tests

```bash
docker compose run --rm --build test
docker compose run --rm test ruff check .
docker compose run --rm test python manage.py check
docker compose run --rm test python manage.py makemigrations --check --dry-run
```

Pytest creates its own PostgreSQL test database. The suite covers workflow confirmation, rollback, concurrent plans and replay, corrections, scoped HTTP access, database constraints, seeding and PDF delivery. A Chrome smoke test is available with developer-only Playwright. If Playwright is already available, supply its module path through `KARYAFLOW_PLAYWRIGHT`. Otherwise install Playwright in a directory outside the repository and point that variable to the installed package. Run `node tests/browser/smoke.cjs` while Compose is serving the application. Set `KARYAFLOW_URL` for a different port and `KARYAFLOW_BROWSER_EVIDENCE` for the screenshot folder.

The browser script distinguishes manual end-to-end testing from simulated recognition and synthesis events. A live microphone and audible spoken output require hands-on testing in the target browser. Monitor the browser permission, selected audio input and voice availability.

## Architecture and boundaries

Django templates and local CSS/JavaScript render the workspace. The browser provides speech recognition, synthesis and audio metering. The server receives the transcript, resolves the authenticated demo session, compiles the actions and writes to PostgreSQL through an allowlisted transactional executor. No language model generates or executes code.

The local setup binds to loopback and uses isolated fictional demo accounts. It is a prototype without a production account provisioning or transport-security setup. Work-order changes require a supervisor or owner. A prepared dispatch reserves stock and does not represent physical shipment. Invoices are review drafts. The application stores submitted command text in its audit trail and does not archive audio. The browser's speech service may process audio remotely.

[Architecture](docs/ARCHITECTURE.md) · [Business rules](docs/BUSINESS_RULES.md) · [Design system](docs/DESIGN_SYSTEM.md) · [Engineering protocol](docs/GSTACK_ENGINEERING_PROTOCOL.md) · [Handoff](docs/HANDOFF.md) · [Hackathon checklist](docs/HACKATHON_REQUIREMENTS.md) · [Pitch PDF](docs/PITCH_DECK.pdf)

## Attribution

Django is BSD-3-Clause, Gunicorn and WhiteNoise are MIT, and Psycopg is LGPL-3.0-only. PostgreSQL uses the PostgreSQL License. The locally bundled Inter, Space Grotesk and JetBrains Mono fonts include their SIL Open Font License notices in `static/fonts/`. Playwright is Apache-2.0 and is developer tooling. Engineering practices were adapted from gstack. The workspace implementation and domain logic were created for KaryaFlow with AI assistance.

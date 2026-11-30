# KaryaFlow review package

Start with the [technical report](TECHNICAL_REPORT.md) for the repository tree, architecture, API contracts, limitations and verification results. The [visual evidence index](evidence/README.md) links to the full-page desktop, tablet, mobile and voice-state captures. The [voice audit](VOICE_INTELLIGENCE_AUDIT.md) records the five historical microphone failures, the current text replay and the limits of command interpretation.

## Run the source

Extract the ZIP, open a terminal in the extracted directory, then run `docker compose up --build`. Open `http://localhost:3000` in Chrome. Startup uses no `.env` file or developer API key. Set `KARYAFLOW_PORT` to a free local port if another app already uses 3000. The [project README](../README.md) has the test and microphone instructions. The Compose logs name the disposable project used for verification.

The main desktop, tablet and mobile captures show the real site in a fresh fictional workspace. The populated views and the nine voice-state captures used an isolated database. Browser recognition and synthesis events were simulated. The historical human microphone evidence consists of sanitized transcript text only. A fresh human voice check on the reviewed build is still pending.

## Competition material

- [Pitch deck PDF](../docs/PITCH_DECK.pdf) and [editable pitch content](../docs/PITCH_DECK_CONTENT.md)
- [Demo script](../docs/DEMO_SCRIPT.md) and [competition checklist](../docs/HACKATHON_REQUIREMENTS.md)
- [Master specification](../docs/PROJECT_SPEC.md), [architecture](../docs/ARCHITECTURE.md), [design system](../docs/DESIGN_SYSTEM.md), [engineering protocol](../docs/GSTACK_ENGINEERING_PROTOCOL.md) and [implementation handoff](../docs/HANDOFF.md)

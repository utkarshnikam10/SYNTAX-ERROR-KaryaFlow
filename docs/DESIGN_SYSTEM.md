# KaryaFlow design system

## Visual direction

The voice console is the primary instrument on a supervisor's workbench. Its luminous, contoured signal sphere draws the eye to speech input. A compact work-order dossier places the database facts needed for authorization within the same glance. The review area below the console explains how a spoken instruction becomes a sequence of business changes.

We considered a full-screen conversation with floating transcripts and a conventional operations dashboard. The conversation obscured order limits and rates at confirmation. The dashboard made speech secondary. The selected split console keeps the spoken action and its operating context together. On a narrow phone the console, response and authorization controls precede operational context.

## Tokens and components

| Role | Token |
|---|---|
| Page background | Obsidian `#090B10` |
| Raised surface | Graphite `#131820` |
| Action, listening, committed | Electric mint `#39F5B5` |
| Information, pending | Ice blue `#609BFF` |
| Secondary text | Titanium `#A8B2C1` |
| Primary text | Porcelain `#F4F7FA` |
| Warning and error | Amber `#F6BF73`, rose `#FF999D` |
| Typography | Space Grotesk for display, Inter for controls and prose, JetBrains Mono for quantities and identifiers |
| Spacing | 4, 8, 12, 16, 24, 32, 48 CSS px |

The navigation rail groups work by operational function. A single filled mint button indicates the primary action. Outlined surfaces contain the console, order dossier and workflow; hairlines align their content. Status indicators include a text label. Draft invoices are labelled throughout and rupee values use Indian grouping.

The first-visit voice guide sits below the microphone controls. A modal tour would interrupt a returning operator’s first command. An inline introduction keeps the orb and microphone in view and uses the existing information blue for its reading link. The operator can listen, read the same steps, or skip. After completion or dismissal, a replay control stays beside the language selector.

## Interaction states

The Command Centre compares an order book with actual production. Its full-width graduated strip shows ordered capacity and the completed fraction. Below it, the linked production stages use their actual units or record counts. The alternatives were a grid of equally sized totals and a trend chart. The first hid relationships and the second required time-series data the screen does not collect. The selected layout uses the existing type and spacing tokens, a steel-blue order book, a mint quality split, and a warm amber draft-invoice ledger. Ledger rows keep document actions next to the record. An audit timeline groups real events by workflow identity and displays the original instruction.

For the audit revision we compared an orb-centred full-screen conversation with a horizontal voice console. A full-screen orb would hide the order and authorization just when the supervisor needs them. The horizontal console puts the signal and speech status in one wide field. The microphone, manual input and plan confirmation share a control bar that stays within reach during review. On small screens the orb and title share a compact row above the controls.

The plan uses the backend's ordered action list. Each node opens its inputs, quantities and dependencies. The confirmed and proposed values use JetBrains Mono. Mint denotes the active microphone or a completed action, blue the proposal and amber a pending decision. Long conversation history is a collapsed, independently scrollable log.

Idle shows the static contours of the instrument. A click or keyboard activation starts an explicit microphone session. Web Audio amplitude drives the level display when a live stream is available. Interim and final recognition are labelled separately. Keyboard entry is available with its own transcript source. Recognition and playback never run together. The browser may send audio to its speech provider; KaryaFlow stores the submitted transcript.

A returned preview exposes action dependencies, quantities and an explicit confirmation. Corrections replace the preview. Committed, cancelled, stale, failed and clarification responses use the server's actual state. A microphone permission or provider error keeps manual entry available. Destructive operations require explicit authorization.

Desktop keeps a persistent operations rail. Tablet reduces or collapses the rail; mobile uses a dismissible navigation drawer with keyboard support. Reduced-motion preferences stop decorative transitions. Layout QA covers 1440, 768 and 390 CSS pixels, keyboard focus, denied microphone access, manual fallback, correction, confirmation and committed records. Physical recognition and audible playback require an operator and appropriate hardware.

The first-visit voice guide sits below the primary microphone controls so an experienced operator can start working immediately. Listen, read or skip are available in the selected language. The workspace remembers dismissal in that browser and offers replay. A job-number field in the order dossier provides suggestions and an exact lookup. Its examples use the displayed order’s number and remaining capacity. During confirmation, the dossier stays with the job on the proposal.

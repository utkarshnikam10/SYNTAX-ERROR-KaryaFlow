# Voice intelligence audit

## Physical microphone incident

The five transcripts below are the microphone transcript entries visible in the supplied Conversation screenshot from November 30, 2026. They are demo commands for the fictional fixture, copied as displayed. The screenshot records the original application reply for each one. The language selector is outside the capture, so the selected recognition locale for each original turn is unknown. Four transcripts are shown in Devanagari and one in English. That script alone does not establish the recognizer locale. The source screenshot is omitted because it shows unrelated browser tabs and profile UI.

All five turns displayed this legacy response:

> Please use the supported format: job number, pieces ready, pieces rejected, then optional dispatch or invoice draft.

Historical normalized tokens, structured parser results and confidence are unavailable. The historical causes below are based on the source diagnosis recorded during the repair. They do not represent recovered instrumentation. [Implementation handoff](../docs/HANDOFF.md#november-30-voice-repair)

| ID | Original recognized transcript | Visible result and historical cause |
|---|---|---|
| H1 | जब नंबर 104 के 80 पीस रेडी है उसमें से 5 रिजेक्ट हुआ है एक्सेप्टेड पीछे डिस्पैच के लिए रेडी करो और इनवॉइस ड्रॉप बनाओ | Rejected with the shared reply. The earlier parser recognized the numeric production and rejection counts. The token gate rejected `जब` for job, `पीछे` in the accepted pieces dispatch clause and `ड्रॉप` for draft. |
| H2 | रिकॉर्ड जब 104 | Rejected with the shared reply. `जब` is the spoken job-label variant in the repair diagnosis. The utterance supplies a job ID but leaves both counts open. The individual legacy branch is unavailable. |
| H3 | चेक फिनिश स्टॉक | Rejected with the shared reply. `चेक` was missing as a stock-query cue. |
| H4 | जब 104 रेडी है | Rejected with the shared reply. The repair recognizes this specific job fragment. The utterance supplies no labeled produced count. The individual legacy branch is unavailable. |
| H5 | Hello record job 104 | Rejected with the shared reply. The recorded command includes a greeting and supplies the job only. The individual legacy branch is unavailable. |

## Current replay results

The current code was run against PostgreSQL 16 in a disposable Docker environment. Each primary transcript was submitted directly to `handle_command` with `language="hi-IN"`, `source="manual"` and an independent fresh demo workspace and session. The current normalizer and parser were also called on each input. `hi-IN` is the replay setting for all 24 primary fixtures, including the English examples. The underlying deterministic parser accepts common English, Hindi and Hinglish tokens regardless of that reply language. These runs replay text and report the speech string returned by the service. They do not measure audio recognition or audible playback. No production batches or invoices were created. [Sanitized JSON replay output](test-results/voice-replay.json)

| ID | Current normalized transcript | Detected intent and extracted fields | Current application response |
|---|---|---|---|
| H1 | `जब number 104 ke 80 unit ready is ofthese se 5 reject was is accepted unit dispatch ke for ready do and invoice draft make` | `record`. Job 104. Produced 80, rejected 5, dispatch and draft requested. | `preview`. 75 accepted, 75 reserved and ₹18,750 draft. Asks for confirmation. |
| H2 | `record जब 104` | `record`. Job 104, quantities unset. | `clarification`. “How many pieces are ready for Job 104?” |
| H3 | `check ready stock` | `query_stock`. No explicit job filter. | `answer`. “Finished inventory has 0 units available and 0 reserved.” These counts come from the fresh fixture. |
| H4 | `जब 104 ready is` | `record`. Job 104, quantities unset. | `clarification`. “How many pieces are ready for Job 104?” |
| H5 | `hello record job 104` | `record`. Job 104, quantities unset. The parser strips the leading greeting after normalization. | `clarification`. “How many pieces are ready for Job 104?” |

`जब` is retained through normalization and interpreted as a job introducer in bounded contexts. The current normalizer resolves `पीछे` and `ड्रॉप` when adjacent business terms provide the expected context. No missing count is inferred from a phonetic match. [Normalizer](../apps/voice/normalization.py) · [Parser](../apps/voice/parser.py)

## Garbled quantity recovery

The following are regression fixtures in the source. They demonstrate recoverable mishearing patterns. The repository does not supply a separate human-capture record or historical selected locale for either fixture. Both used `hi-IN` during the current replay.

| ID | Fixture transcript | Current normalization | Parser outcome and entities | Current reply and follow-up |
|---|---|---|---|---|
| R1 | work order number 104 racket production of a d units 5 rejected prepared dispatch and make an invoice draft | `work order number 104 racket produced of a d unit 5 reject prepare dispatch and make an invoice draft` | `clarification`, recovery field `produced`. Job 104, five rejected, dispatch and draft requested. `a d` leaves the produced count unset. | “I heard Job 104, but the produced quantity was unclear. How many pieces are ready?” An `80 pieces` follow-up opens the ₹18,750 preview. |
| R2 | Job 104, 80 pieces ready and reject was fife units. Prepare dispatch and draft an invoice. | `job 104 \| 80 unit ready and reject was fife unit \| prepare dispatch and draft an invoice \|` | `clarification`, recovery field `rejected`. Job 104, 80 produced, dispatch and draft requested. `fife` leaves the rejected count unset. | “I heard 80 produced for Job 104. How many pieces were rejected?” A `5` follow-up opens the ₹18,750 preview. |

## Supported and unsupported variations

Examples here are fixtures or documented phrases. The fixture IDs correspond to the current JSON output, including response speech, normalized tokens and parser fields. The syntax is bounded to documented business actions. In context-dependent turns, a text match can require a current job question, a pending draft or a reviewed workflow ID and version.

| ID | Utterance | Current behavior |
|---|---|---|
| S1 | Can you log that we finished 80 pieces on Job 104, but five failed quality? Set the accepted pieces aside for dispatch and make an invoice draft. | Supported English paraphrase. Opens the Job 104 production, reservation and draft preview. |
| S2 | Job 104 ke assi piece ban gaye, lekin unme se paanch quality mein fail hue. Baaki dispatch ke liye reserve kar do aur invoice draft bana do. | Supported Romanized Hinglish. Opens the same preview. |
| S3 | जॉब १०४ के अस्सी पीस बन गए लेकिन उनमें से पाँच क्वालिटी में फेल हुए। बाकी डिस्पैच के लिए रिज़र्व कर दो और इनवॉइस ड्राफ्ट बना दो। | Supported Devanagari Hindi/Hinglish. Opens the same preview. |
| S4 | What’s our stock level right now? | Supported read-only finished-stock query. |
| S5 | Job 104 ka status batao. | Supported read-only work order query. |
| S6 | What are the draft invoices worth? | Supported read-only draft subtotal query. |
| S7 | What can I say? | Supported help. Offers editable command examples and stops automatic follow-up. |
| U1 | Job 104, about eighty ready, five rejected. | Approximation blocked. Asks for the exact count. |
| U2 | Job 104: 80.5 ready, 5 rejected | Fraction blocked during normalization. Requests non-negative whole numbers. |
| U3 | Job 104, 80 or 90 ready, 5 rejected. | Alternative quantities blocked. Requests a single work order and quantity per action. |
| U4 | Job 104, 80 ready, five rejected, ship all goods | Unsupported shipping action. Returns help without proposing part of the compound request. |
| U5 | Job 104, 80 ready, 5 rejected, reserve 30 for dispatch. | Partial reservation is outside this voice workflow. The extra numeric entity requires clarification. |
| U6 | Job 104, 80 ready, 5 rejected, set price to 1 rupee | Voice rate overrides are unsupported. The parser flags the unlabeled number. The plan uses the verified work order rate. |
| U7 | Confirm? | Question form blocked. Requests a clear authorization decision after review. |
| U8 | Job 104, 80 ready, 5 rejected, inventory status? | Mixed read-and-write request blocked. Asks for one kind of instruction at a time. |
| U9 | make me a cup of tea | Unsupported domain. Returns command suggestions. |
| U10 | Job 104, 80 ready, 85 rejected | The parser extracts both counts. The voice service rejects the invalid quantity and asks for a value from zero to 80. |

The command catalogue includes correction, cancellation, contextual references, read-only analytics and explicit confirmation phrases. Actual human microphone recognition and audible playback on the current build remain unverified. This replay covers the known incident inputs and variants, with no measured recognition accuracy for other phrasing, devices, accents or environments. [Command catalogue](../docs/COMMANDS.md) · [Parser tests](../tests/unit/test_voice_parser.py) · [Conversation tests](../tests/integration/test_voice_conversation.py)

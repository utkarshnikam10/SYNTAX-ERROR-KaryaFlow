# Supported voice commands

Speak one work order instruction at a time. Choose English (India) or Hindi (India) for the browser recognizer. Hinglish transcripts can contain words from both languages. Recognition availability and the spoken voice depend on the browser, installed voices, microphone permissions and, for some browsers, a network speech service. Manual transcript input uses the same parser, preview, authorization and transaction.

## Create and edit work orders

An owner or supervisor can start a new work order by saying **“Create one work order,” “एक नया वर्क ऑर्डर बनाओ,”** or **“Naya work order banao.”** Select **Start speaking** once and grant microphone permission when prompted. Wait until each readback finishes and the workspace shows it is listening again. In a fresh demo, try these turns.

| When KaryaFlow asks for | Example reply | What to check |
|---|---|---|
| Job number | “Job 109” | Use an unused number from 1 to 9999. “Create Job 109” can also start the conversation with a number. |
| Customer | “One” | Listen to the numbered customer choices. You can also say an existing customer’s name. |
| Product | “Two” | Use the current product choices, product name or SKU. Say “next” or “previous” when there are more choices. |
| Ordered units | “Forty” | This is the total order quantity. Production is reported separately. |
| Agreed INR rate per unit | “125 rupees” | For a fractional amount, say e.g. “217 rupees and thirty five paise” or “दो सौ पचास रुपये और पाँच पैसे.” |
| Decision after full readback | “Yes, confirm” / “Haan, confirm karo” / “हाँ, कन्फर्म करो” | Review job, customer, product, quantity and rate first. “Change the quantity to sixty” revises the preview. “Cancel” discards it. |

The customer and product must already be in this workshop’s catalogue. If the recognizer misses a name, use a numbered option. If a correction was unclear, say **“Review order”** or **“दोबारा सुनाओ”** to hear the draft again. To edit an existing order, say **“Edit job 218,”** then **“Change the rate to 148 rupees and 75 paise.”** You can change the agreed rate and the ordered quantity. The quantity must cover all units already produced. Confirm the revised readback to save it.

After creating the order, the workspace listens for the next instruction. Say **“Job 109, twelve ready, two rejected, production only.”** This creates a new preview showing ten accepted units. Confirm that production preview separately. If you started by speaking a missing job number, answer the recovery prompt with **“Create job 109”** to start order intake.

Say **“Open Work Orders,” “Open Inventory,”** or **“बिलिंग खोलो”** to open a screen. Say **“Stop listening,” “सुनना बंद करो,”** or **“Sunna band karo”** to pause, or select **Pause voice** during a conversation. Resume with the microphone button. Browser permission prompts may require a click or tap. Physical recognition and audible playback depend on the device and browser. The automated browser tests feed simulated speech events.

Say **“List my work orders”** / **“मेरे वर्क ऑर्डर दिखाओ”** to hear up to five job numbers, then **“Open job 218”** / **“जॉब 218 खोलो”** for its context. Read-only stock questions can interrupt order intake without answering its current field. Say **“Switch to Hindi”**, **“हिंदी में बोलो”**, or **“Switch to English”** to change speech language. After a successful readback, the microphone resumes while the voice session is active; **“Stop listening”** ends it. A recognition or playback failure may require microphone activation again.

## Job 104

Job 104 is one example. Use the number of any work order in your workshop. In the demo, try “Show the status of Job 307” or “Job 218, 14 ready, 2 rejected, production only.” To start with an incomplete command, say “Record production,” then answer the questions about the order and quantities. To hear how the website works, say “What can you do?”, “यह कैसे काम करता है?” or “Ye kaise kaam karta hai?” The on-screen guide can also be skipped and replayed. Browsing an order and editing a suggested transcript leave its business records unchanged.

> Job number 104 ke 80 pieces ready hain, usme se 5 reject hue hain. Accepted pieces dispatch ke liye ready karo aur invoice draft banao.

English example

> Job one zero four. Eighty pieces ready, five rejected. Reserve accepted pieces for dispatch and make an invoice draft.

> Can you log that we finished 80 pieces on Job 104, but five failed quality? Set the accepted pieces aside for dispatch and make an invoice draft.

Hindi example

> जॉब नंबर १०४ के अस्सी पीस तैयार हैं, पाँच रिजेक्ट हुए हैं। स्वीकृत पीस डिस्पैच के लिए तैयार करो और इनवॉइस ड्राफ्ट बनाओ।

Chrome transcript from the first human microphone test

> जब नंबर 104 के 80 पीस रेडी है उसमें से 5 रिजेक्ट हुआ है एक्सेप्टेड पीछे डिस्पैच के लिए रेडी करो और इनवॉइस ड्रॉप बनाओ

This transcript now produces the same preview. The parser reads `जब नंबर` as the job label, `पीछे` as pieces only between the accepted and dispatch cues, and `ड्रॉप` as draft only in the invoice creation phrase. It preserves the original transcript and the numbers it contains.

The parser expects the job number, units produced and units rejected. Say **zero rejected** when everything passes. An incomplete instruction asks for the missing value. A number on its own answers the open question. The optional dispatch and invoice phrases apply to all accepted units. Job 104 starts with an agreed unit rate of ₹250. A preview for 80 produced and 5 rejected proposes 75 accepted, a 75-unit reservation and a ₹18,750 draft. The preview contains no committed production or financial result.

## Conversation

Start with **रिकॉर्ड जब 104**, **जब 104 रेडी है**, or **Hello record job 104**. When asked, reply **80**, then **5**. KaryaFlow can ask whether to prepare dispatch and invoice. Say **हाँ, दोनों बना दो**, **dispatch only**, **invoice draft only**, or **production only**. These choices build a preview. Review it, then say **हाँ, कन्फर्म कर दो** to authorize it. When Hindi / Hinglish is selected, clarification and readback are available in Hindi.

| Task | Example utterance | Effect |
|---|---|---|
| Confirm reviewed plan | Haan, confirm karo. / Yes, confirm. / हाँ कन्फर्म करो। | Executes the visible plan at the reviewed version. |
| Correct rejected quantity | Five nahi, six reject hue hain. / Change rejects to six. | Shows a revised preview and invalidates the older confirmation. |
| Correct produced quantity | Change production to 75. | Recalculates accepted units, the dispatch reservation and the draft total. Review the revised preview before confirming. |
| Add invoice to a proposal | Invoice draft bhi bana do. | Adds a draft based on the order rate and accepted units. |
| Cancel | Previous command cancel karo. | Cancels the incomplete instruction or reviewed proposal. |
| Job status | Job 104 ka status batao. / Usi job ka status batao. | Reads the order quantities or reuses the current job context. |
| Production today | Aaj kitne pieces ready hue? | Counts unreversed production in the organization's current Indian business day. |
| Rejections | Kitne pieces reject hue? | Reads quality inspections of unreversed batches. |
| Inventory | What’s our stock level right now? / Kitna stock available hai? / चेक फिनिश स्टॉक। | Reads available and reserved stock. |
| Draft value | Pending invoice dikhao. / Total invoice draft amount batao. | Sums active invoice drafts in the current organization. |
| Last workflow | Last workflow dikhao. | Displays the latest workflow in this voice session. |
| Reverse an eligible workflow | Undo the last workflow. | Uses the displayed workflow and version. The executor checks eligibility and records compensating entries. |
| Command help | What can I say? / मदद | Shows examples that you can edit and review. |

If the browser garbles one count in an otherwise clear instruction, KaryaFlow asks for that count and keeps the job, the other count and the actions it recognized. For example, if the browser transcribes *eighty units* as *a d units* in a Job 104 production instruction, answer the question with **80** or **80 pieces**. If that reply is unclear, the current question repeats. If the whole request is unclear, select **Try speaking again**, **Edit transcript**, or a suggested command. Selecting a suggestion fills the manual transcript field for review.

## Choosing the scope of a batch

These examples use Job 62 and assume the work order has at least 29 units remaining. Each affirmative batch command produces a preview for review.

| Say | What the preview should contain |
|---|---|
| Job No. 62, 29 ready, 2 rejected, production only. | Record 29 produced, inspect 29 and add 27 accepted units to stock. |
| Job 62, 29 ready, 2 rejected, dispatch only. | Record the batch and reserve its 27 accepted units for dispatch. |
| Job 62, 29 ready, 2 rejected, invoice draft only. | Record the batch and draft an invoice for 27 at this order’s agreed rate. |
| Job 62, 29 ready, 2 rejected, prepare dispatch and make an invoice draft. | Record the batch, reserve 27 and draft an invoice for 27. |
| Job 62, 29 ready, no pieces were rejected. | Record 29 accepted and zero rejected. |
| Job 62, 29 ready, 2 rejected, no prepare dispatch. | Ask for explicit scope. Restate the job, both counts and the actions you do want. |
| Job 62, 29 ready. Dispatch only for 2 rejected pieces. | Ask for clarification. Rejected goods cannot be reserved or billed. |
| Job 62, 29 ready, 2 rejected, prepare dispatch if accepted. | Ask for an unconditional instruction before creating a proposal. |
| Check finished stock for Job No. 62. | Read available and reserved stock for the order’s product. |

“Dispatch only” and “invoice draft only” select the optional operations for **this production batch**. While reviewing a proposal that includes both, say **production only**, **dispatch only**, or **invoice draft only** to change its scope. A change produces a revised preview and invalidates its old confirmation version. If a previous instruction was withdrawn, repeat the job, both counts and the intended actions. Standalone shipment of existing stock and issuing a final invoice are outside this workflow.

## Recognition boundaries

The interpreter recognizes digits, Devanagari digits, English number words, and Hindi cardinals from 0 to 99 in Devanagari and a bounded set of Romanized spellings. Examples include **इक्यासी / ikyaasi** (81), **तिरासी / tiraasi** (83) and **पचासी / pachaasi** (85). A bare number answers a pending job or quantity question. Spell a job identifier digit by digit after “job”, or separate the identifier from a following spoken quantity. For example, say “Job one zero four, eighty pieces ready.”

Supported compositions include **दो सौ पाँच** (205), **तीन हज़ार चार सौ पचासी** (3,485) and **ninety-nine thousand two hundred and one** (99,201). The interpreter also accepts valid Indian or international comma grouping in written digits. For an ambiguous spelling such as *saath*, a fractional count, or an unclear group of spoken numbers, repeat the value in digits. Rates come from the work order. Recognition can still substitute one valid number for another. Check every count in the readback before confirming. [Hindi vocabulary and spellings](../apps/voice/hindi_numbers.py)

The interpreter runs locally and uses no LLM or API key. The browser’s speech provider may need network access. Hindi, English and mixed Hinglish are the supported command languages. Marathi and open-ended natural-language requests remain outside the command catalogue.

## Live microphone check

1. Open the repaired build in Chrome and select **Hindi / Hinglish**. Use a fresh demo so Job 104 has room for the 80-unit batch. Allow microphone access and enable voice replies.
2. Say **चेक फिनिश स्टॉक** first. Review the two counts and listen for the readback.
3. Speak the full Job 104 instruction, or start with **रिकॉर्ड जब 104** and answer its questions. Check the actual recognized text and the five preview figures.
4. Check that the stock query still shows the original counts before confirmation. Say **हाँ, कन्फर्म कर दो** only when the preview is correct. Listen for the completion and check the dispatch reservation and invoice in the workspace.
5. Repeat the confirmation for the same preview. The receipt and record counts should stay the same.

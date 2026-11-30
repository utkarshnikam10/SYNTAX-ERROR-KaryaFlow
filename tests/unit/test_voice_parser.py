import pytest

from apps.voice.parser import parse_command

SIGNATURE = (
    "Job number 104 ke 80 pieces ready hain, usme se 5 reject hue hain. "
    "Accepted pieces dispatch ke liye ready karo aur invoice draft banao."
)


@pytest.mark.parametrize(
    "text",
    [
        SIGNATURE,
        "Job one zero four: eighty pieces ready, five rejected. Reserve accepted pieces for dispatch and make an invoice draft.",
        "Job ek sau chaar ke assi pieces ready hain, paanch reject hue. Dispatch ke liye reserve karo aur invoice draft banao.",
        "जॉब नंबर १०४ के अस्सी पीस तैयार हैं, पाँच रिजेक्ट हुए हैं। स्वीकृत पीस डिस्पैच के लिए तैयार करो और इनवॉइस ड्राफ्ट बनाओ।",
        "For work order 104 record production of 80 units, rejected 5. Prepare dispatch and draft an invoice.",
    ],
)
def test_signature(text):
    cmd = parse_command(text)
    assert (
        cmd.intent,
        cmd.job,
        cmd.produced,
        cmd.rejected,
        cmd.dispatch,
        cmd.invoice,
    ) == ("record", 104, 80, 5, True, True)


@pytest.mark.parametrize(
    "text,expected",
    [
        ("Haan, confirm karo.", "confirm"),
        ("हाँ कन्फर्म करो", "confirm"),
        ("Yes, confirm.", "confirm"),
        ("Previous command cancel karo.", "cancel"),
        ("पिछला कमांड रद्द करो", "cancel"),
        ("Undo the last workflow", "undo"),
        ("Usi job ka status batao.", "query_job"),
        ("Job 104 ka status batao.", "query_job"),
        ("Aaj kitne pieces produce hue?", "query_produced"),
        ("Kitne pieces reject hue?", "query_rejected"),
        ("Kitna stock dispatch ke liye available hai?", "query_stock"),
        ("Total invoice draft amount batao.", "query_invoice"),
        ("Last workflow dikhao.", "query_last"),
        ("Invoice draft bhi bana do.", "correct"),
        ("Five nahi, six reject hue hain.", "correct"),
        ("पाँच नहीं छह रिजेक्ट हुए हैं", "correct"),
    ],
)
def test_supported_controls_and_queries(text, expected):
    assert parse_command(text).intent == expected


def test_job_and_rejected_correction():
    assert parse_command("Job one zero four status").job == 104
    assert parse_command("Five nahi, six reject hue hain.").rejected == 6
    assert parse_command("Aaj kitne pieces produce hue?").today


@pytest.mark.parametrize(
    "text",
    [
        "",
        "maybe confirm",
        "Do not confirm",
        "Confirm and change invoice total",
        "Job 104 or job 105, 80 ready 5 rejected",
        "Job 104: 80 or 90 ready, 5 rejected",
        "Job 104: 80.5 ready, 5 rejected",
        "Job 104: -80 ready, 5 rejected",
        "Job 104: eighty five six pieces ready, five rejected",
        "Job 104: 80 ready, five rejected, ship all goods",
        "Job 104: 80 ready, 5 rejected. Don't make an invoice.",
        "Job 104: 80 ready 5 rejected, set price to 1 rupee",
        "Job 104: 80 ready 5 rejected pay vendor",
        "Job 104: 80 ready 5 rejected 12 damaged",
        "Job 104: 80 ready, 2 rejected and 5 rejected",
        "Job 104: 80 ready 5 rejected, reserve 30 for dispatch",
        "Hello there",
    ],
)
def test_uncertain_or_out_of_scope_is_never_actionable(text):
    assert parse_command(text).intent == "clarification"


def test_omitted_quantities_and_optional_actions_are_never_invented():
    partial = parse_command("Job 104: 80 units ready")
    assert partial.intent == "record" and partial.produced == 80
    assert partial.rejected is None and not partial.dispatch and not partial.invoice
    assert parse_command("Job 104: 80 ready, zero rejected").rejected == 0


def test_can_collect_partial_slots_without_fabricating_job():
    assert parse_command("5 pieces rejected").rejected == 5
    assert parse_command("5 pieces rejected").job is None
    assert parse_command("Job 104").job == 104


def test_correction_in_devanagari_accepts_imperative_do():
    assert parse_command("इनवॉइस ड्राफ्ट भी बना दो").intent == "correct"


def test_unsupported_combination_of_question_and_proposal_requires_clarification():
    assert (
        parse_command("Job 104, 80 ready, 5 rejected, total invoice amount?").intent
        == "clarification"
    )


@pytest.mark.parametrize(
    "text",
    [
        "जब नंबर १०४ के ऐटी पीसेस कंप्लीट हो गए हैं जिनमें पाँच रिजेक्टेड हैं। एक्सेप्टेड यूनिट डिस्पेच के लिए रेडी कर दो और इन्वॉइस ड्राफ्ट बना दो।",
        "डिस्पैच के लिए स्वीकृत पीस आरक्षित करिए और इनवॉइस ड्राफ्ट बनाएँ। वर्क ऑर्डर नंबर एक सौ चार में खराब हुए पाँच पीस और अस्सी यूनिट तैयार हैं।",
        "For Job No. 104, draft an invoice and prepare dispatch. Rejected quantity is five and produced quantity is eighty units.",
        "जब १०४ के ८० पीस रेडी हैं, उनमें ५ रिजेक्ट हैं, डिसपैच के लिए रेडी करो और इनवॉयस ड्राफ्ट बनाओ।",
        "Job-１０４: assi units tayyar hain. Isme se paanch reject hue. Dispatch ke liye ready kar do aur invoice draft bana do.",
    ],
)
def test_asr_vocabulary_and_entity_order(text):
    cmd = parse_command(text)
    assert (
        cmd.intent,
        cmd.job,
        cmd.produced,
        cmd.rejected,
        cmd.dispatch,
        cmd.invoice,
    ) == ("record", 104, 80, 5, True, True)


@pytest.mark.parametrize(
    ("text", "intent"),
    [
        ("Check finished stock.", "query_stock"),
        ("चेक फिनिश स्टॉक।", "query_stock"),
        ("Pending invoice dikhao.", "query_invoice"),
        ("पेंडिंग इनवॉइस दिखाओ", "query_invoice"),
        ("Aaj kitne pieces ready hue?", "query_produced"),
        ("वर्क ऑर्डर १०४ का स्टेटस बताइए", "query_job"),
        ("पिछला कमांड रद्द कर दो", "cancel"),
        ("हाँ, कंफ़र्म कर दो।", "confirm"),
    ],
)
def test_natural_queries_and_controls(text, intent):
    assert parse_command(text).intent == intent


@pytest.mark.parametrize(
    ("text", "dispatch", "invoice"),
    [
        ("Haan, dono bana do.", True, True),
        ("हाँ, दोनों बना दो।", True, True),
        ("Yes, do both.", True, True),
        ("सिर्फ प्रोडक्शन दर्ज करो।", False, False),
        ("Prepare dispatch only.", True, False),
        ("Invoice draft only.", False, True),
    ],
)
def test_actions_are_choices_and_never_final_confirmation(text, dispatch, invoice):
    cmd = parse_command(text)
    assert (cmd.intent, cmd.dispatch, cmd.invoice) == ("options", dispatch, invoice)


def test_native_misheard_quantity_stays_uncertain():
    cmd = parse_command(
        "work order number 104 racket production of a d units 5 rejected "
        "prepared dispatch and make an invoice draft"
    )
    assert cmd.intent == "clarification"
    assert cmd.produced is None
    assert "104" in cmd.message and "produced" in cmd.message


def test_reported_speech_homophones_are_resolved_only_inside_business_phrases():
    text = (
        "जब नंबर 104 के 80 पीस रेडी है उसमें से 5 रिजेक्ट हुआ है "
        "एक्सेप्टेड पीछे डिस्पैच के लिए रेडी करो और इनवॉइस ड्रॉप बनाओ"
    )
    command = parse_command(text)
    assert (
        command.intent,
        command.job,
        command.produced,
        command.rejected,
        command.dispatch,
        command.invoice,
    ) == ("record", 104, 80, 5, True, True)
    assert parse_command("जब 80 पीस रेडी हों तब बताओ").intent == "clarification"
    assert (
        parse_command("Job 104, 80 ready, 5 rejected, drop the invoice").intent
        == "clarification"
    )
    assert (
        parse_command("Job 104, 80 ready, 5 rejected, इनवॉइस ड्रॉप करो").intent
        == "clarification"
    )


@pytest.mark.parametrize(
    "text",
    [
        "जब 80 पीस तैयार हों तब पाँच रिजेक्ट बताओ।",
        "Job 104, maybe confirm it.",
        "Job 104 produced about 80, 5 rejected.",
        "Job 104, 80 ready, 5 rejected, ship the pieces and draft an invoice.",
        "Job 104, 80 ready, 5 rejected, reserve 30 for dispatch.",
        "Job 104, 80 ready, 5 rejected, don't draft an invoice.",
        "Job 104 or 105, 80 ready, 5 rejected.",
        "Job 104, 80-90 ready and 5 rejected.",
        "Check stock and invoice balance.",
    ],
)
def test_unknown_job_and_uncertain_scope_are_not_inferred(text):
    assert parse_command(text).intent == "clarification"


@pytest.mark.parametrize(
    "text",
    [
        "जब नंबर १०४ में ८० पीसेस कंप्लीट हो गए हैं, उनमें से ५ रिजेक्टेड हैं, एक्सेप्टेड पीस डिस्पेच के लिए तैयार करो और इनवॉइस ड्राफ्ट बना दो।",
        "इन्वॉइस ड्राफ्ट बनाओ और एक्सेप्टेड यूनिट डिस्पैच के लिए रिज़र्व करो। जॉब नं. १०४ के पाँच पीस खराब हैं और अस्सी पीस रेडी हो गए।",
        "For #104, get the good units ready for dispatch and draft an invoice. Production was eighty units, of which five were rejected.",
        "Job No. 104 — rejection count 5 units, 80 units have been produced. Prepare dispatch and draft an invoice.",
        "j ob 104, 80 pieces ready, 5 reject hue hain, dispatch ready karo aur invoice draft banao.",
    ],
)
def test_voice_variations_still_extract_signature_business_values(text):
    command = parse_command(text)
    assert (
        command.intent,
        command.job,
        command.produced,
        command.rejected,
        command.dispatch,
        command.invoice,
    ) == ("record", 104, 80, 5, True, True)


@pytest.mark.parametrize(
    ("text", "intent"),
    [
        ("Check finished stock.", "query_stock"),
        ("चेक फिनिश स्टॉक।", "query_stock"),
        ("Aaj kitne pieces ready hue?", "query_produced"),
        ("Pending invoice dikhao.", "query_invoice"),
        ("जॉब नंबर 104 का स्टेटस बताइए", "query_job"),
    ],
)
def test_voice_reads_do_not_require_manufacturing_syntax(text, intent):
    assert parse_command(text).intent == intent


@pytest.mark.parametrize(
    ("text", "dispatch", "invoice"),
    [
        ("Haan, dono bana do.", True, True),
        ("हाँ, दोनों बना दो।", True, True),
        ("Yes, both.", True, True),
        ("सिर्फ डिस्पैच करो।", True, False),
        ("सिर्फ इनवॉइस ड्राफ्ट बनाओ।", False, True),
        ("Production only.", False, False),
    ],
)
def test_optional_actions_are_a_choice_and_never_a_confirmation(
    text, dispatch, invoice
):
    command = parse_command(text)
    assert (command.intent, command.dispatch, command.invoice) == (
        "options",
        dispatch,
        invoice,
    )


@pytest.mark.parametrize(
    "text",
    [
        "जब काम पूरा हो तब बताओ।",
        "Job 104, about eighty ready, five rejected.",
        "Job 104, ready 80 90, five rejected.",
        "Job 104: 80 units ready, maybe 5 rejects.",
        "Job 104, 80 ready, 5 rejected, add tax and draft an invoice.",
        "Please confirm if the invoice looks right.",
        "Confirm?",
        "Job 104, 80 ready, 5 rejected, inventory status?",
        "Job -104, 80 ready, 5 rejected.",
        "Job 104 80 ready 5 rejected dispatch and invoice draft.",
        "Job 104, 80 ready, 5 rejected. Do it. Dispatch is pending.",
        "Job 104, 80 ready, 5 rejected. Invoice draft exists.",
        "Job 104, 80 ready, 5 rejected. Invoice draft. Record production.",
        "Job one zero four three pieces ready, five rejected.",
        "Job 1 0 4 3 pieces ready, five rejected.",
    ],
)
def test_phonetics_and_flexible_phrasing_do_not_weaken_validation(text):
    assert parse_command(text).intent == "clarification"


@pytest.mark.parametrize(
    "text",
    [
        "Job 104, 80 pieces made, 5 rejected. Reserve the accepted pieces for dispatch and draft an invoice.",
        "Job 104, 80 pieces ready, 5 rejected. Prepare the accepted pieces for dispatch. Invoice draft bana do.",
        "Job 104, 80 ready 5 rejected, dispatch and invoice draft banao.",
    ],
)
def test_explicit_dispatch_and_invoice_can_be_one_or_two_directives(text):
    command = parse_command(text)
    assert (command.intent, command.dispatch, command.invoice) == ("record", True, True)


def test_spoken_job_number_before_labeled_quantity_stays_separate():
    command = parse_command("Work order one hundred four produced 80, rejected 5.")
    assert (command.intent, command.job, command.produced, command.rejected) == (
        "record",
        104,
        80,
        5,
    )


@pytest.mark.parametrize(
    "text",
    [
        "Change the rejection count to six.",
        "रिजेक्ट पाँच नहीं, छह हुए हैं।",
        "रिजेक्ट की संख्या छह कर दो।",
    ],
)
def test_rejection_correction_recognizes_quantity_in_both_locales(text):
    command = parse_command(text)
    assert (command.intent, command.rejected) == ("correct", 6)


@pytest.mark.parametrize(
    "text",
    [
        "Can you log that we finished 80 pieces on Job 104, but five failed quality? Set the accepted pieces aside for dispatch and make an invoice draft.",
        "For job 104, put down 80 completed pieces and mark five as rejects. Queue the good pieces for dispatch and write up a draft invoice.",
        "Job 104 ke assi piece ban gaye, lekin unme se paanch quality mein fail hue. Baaki dispatch ke liye reserve kar do aur invoice draft bana do.",
        "जॉब १०४ के अस्सी पीस बन गए लेकिन उनमें से पाँच क्वालिटी में फेल हुए। बाकी डिस्पैच के लिए रिज़र्व कर दो और इनवॉइस ड्राफ्ट बना दो।",
    ],
)
def test_paraphrased_production_retains_each_requested_action(text):
    command = parse_command(text)
    assert (
        command.intent,
        command.job,
        command.produced,
        command.rejected,
        command.dispatch,
        command.invoice,
    ) == ("record", 104, 80, 5, True, True)


@pytest.mark.parametrize(
    ("text", "intent"),
    [
        ("What's our stock level right now?", "query_stock"),
        ("How many finished pieces do we have on hand?", "query_stock"),
        ("How's Job 104 coming along?", "query_job"),
        ("What are the draft invoices worth?", "query_invoice"),
    ],
)
def test_casual_status_queries(text, intent):
    assert parse_command(text).intent == intent


@pytest.mark.parametrize(
    ("text", "field", "made", "rejected"),
    [
        (
            "work order number 104 racket production of a d units 5 rejected prepared dispatch and make an invoice draft",
            "produced",
            None,
            5,
        ),
        (
            "Job 104, 80 pieces ready and reject was fife units. Prepare dispatch and draft an invoice.",
            "rejected",
            80,
            None,
        ),
        (
            "जॉब 104, ए द पीस तैयार, पाँच रिजेक्ट। डिस्पैच रेडी करो और इनवॉइस ड्राफ्ट बनाओ।",
            "produced",
            None,
            5,
        ),
    ],
)
def test_unheard_quantity_returns_the_other_facts_without_guessing(
    text, field, made, rejected
):
    command = parse_command(text)
    assert (
        command.intent,
        command.recover,
        command.job,
        command.produced,
        command.rejected,
    ) == (
        "clarification",
        field,
        104,
        made,
        rejected,
    )
    assert command.dispatch and command.invoice


@pytest.mark.parametrize(
    "text",
    [
        "Job 104, made about 80 and rejected five. Invoice it.",
        "Job 104, produced 80, rejected fife units. Ship everything and make an invoice draft.",
        "Job 104, produced 80, rejected fife units. Reserve 20 for dispatch and draft an invoice.",
        "Job 104, produced 80, rejected fife units. Please do not make an invoice draft.",
        "Job 104, produced 80, rejected fife units. Delete the order and prepare dispatch.",
        "Can you confirm the workflow yet?",
    ],
)
def test_ambiguous_quantities_unsupported_actions_and_tentative_confirmation_are_not_recovered(
    text,
):
    command = parse_command(text)
    assert command.intent == "clarification"
    assert not command.recover

import pytest

from apps.voice.normalization import tokens
from apps.voice.parser import parse_command


@pytest.mark.parametrize(
    "transcript",
    [
        "Job 104 80 ready 5 rejected no prepare dispatch",
        "Job 104 80 ready 5 rejected no make invoice draft",
        "Job 104 80 ready 5 rejected no prepare dispatch and no make invoice draft",
        "Work order 372, 24 ready, zero rejected, prepare dispatch but no invoice draft",
        "Job 84, 12 ready, 1 rejected, dispatch na karo aur invoice draft banao",
        "जॉब 77 के 12 पीस तैयार, दो रिजेक्ट। डिस्पैच ना करो और इनवॉइस ड्राफ्ट बनाओ।",
        "Job 11, 9 ready, zero rejects, prepare dispatch without making an invoice",
        "No, don't confirm.",
        "Six not five rejected",
        "Job 84, 24 ready, zero rejected, डिस्पैच न करो",
        "Job 84, 24 ready, zero rejected, hold dispatch and prepare an invoice draft",
    ],
)
def test_negative_instruction_requires_explicit_scope(transcript):
    command = parse_command(transcript)
    assert command.intent == "clarification"
    assert command.problem == "negation"
    assert not (command.dispatch or command.invoice or command.recover)


@pytest.mark.parametrize(
    "reference",
    ["Job No. 372", "Work order no 372", "जॉब नं. ३७२", "Job no. three seven two"],
)
def test_number_abbreviation_is_limited_to_work_order_identifiers(reference):
    command = parse_command(reference + ", 19 pieces ready, zero rejected.")
    assert (command.intent, command.job, command.produced, command.rejected) == (
        "record",
        372,
        19,
        0,
    )
    assert tokens("no prepare dispatch")[0] == "not"


@pytest.mark.parametrize(
    "transcript",
    [
        "Job 711 39 ready 4 rejected prepare dispatch if accepted",
        "Job 711 39 ready 4 rejected, only make an invoice draft when ready",
        "जॉब 711 के 39 पीस तैयार, 4 रिजेक्ट। अगर सब तैयार हैं तो डिस्पैच करो।",
    ],
)
def test_condition_is_never_treated_as_an_immediate_action(transcript):
    command = parse_command(transcript)
    assert (command.intent, command.problem) == ("clarification", "negation")
    assert not (command.dispatch or command.invoice)


@pytest.mark.parametrize(
    "transcript",
    ["Confirmed.", "Confirm?!", "Yes? Confirm.", "हाँ, कन्फर्म करो?।", "वापस"],
)
def test_non_imperative_or_tentative_control_cannot_execute(transcript):
    assert parse_command(transcript).intent == "clarification"


@pytest.mark.parametrize(
    ("suffix", "dispatch", "invoice"),
    [
        ("production only", False, False),
        ("dispatch only", True, False),
        ("prepare dispatch only", True, False),
        ("invoice draft only", False, True),
        ("only make an invoice draft", False, True),
    ],
)
def test_exact_scope_in_complete_instruction(suffix, dispatch, invoice):
    command = parse_command("Job 708, 39 ready, 0 rejected. " + suffix)
    assert (command.intent, command.job, command.produced, command.rejected) == (
        "record",
        708,
        39,
        0,
    )
    assert (command.dispatch, command.invoice, command.exclusive) == (
        dispatch,
        invoice,
        True,
    )


@pytest.mark.parametrize(
    "text",
    [
        "Job 38, 26 made, zero rejected, dispatch only and draft an invoice",
        "Job 38, 26 made, zero rejected, production only but prepare dispatch",
        "Job 38, 26 made, zero rejected, only dispatch 4 units",
        "Job 38, 26 made, zero rejected, dispatch only?",
        "Change production to 26?",
        "Job 38, 26 ready, zero rejected, prepare dispatch? Make an invoice draft.",
    ],
)
def test_exclusive_or_tentative_requests_require_a_clear_choice(text):
    assert parse_command(text).intent == "clarification"


@pytest.mark.parametrize(
    "quality", ["no rejects", "no pieces were rejected", "none were rejected"]
)
def test_exact_zero_rejection_report(quality):
    command = parse_command(f"Job 62, produced 29 pieces, {quality}.")
    assert (command.intent, command.job, command.produced, command.rejected) == (
        "record",
        62,
        29,
        0,
    )
    assert not (command.dispatch or command.invoice)


def test_multi_metric_question_asks_for_scope_and_plain_stock_stays_read_only():
    assert (
        parse_command("How many units were produced and rejected today?").intent
        == "clarification"
    )
    stock = parse_command("Check finished stock for Job No. 738")
    assert (stock.intent, stock.job, stock.dispatch, stock.invoice) == (
        "query_stock",
        738,
        False,
        False,
    )


@pytest.mark.parametrize(
    "text",
    [
        "Can you log Job 104, 80 ready, 5 rejected. Prepare dispatch?",
        "Can you log Job 409, 26 ready, zero rejected; make an invoice draft?",
        "जब 104 के 80 पीस तैयार हो, 5 रिजेक्ट, डिस्पैच करो",
        "जब 409 के 26 पीस तैयार हों, 2 रिजेक्ट, इनवॉइस ड्राफ्ट बनाओ",
        "Job 104, 80 ready, 5 rejected. We prepared dispatch.",
        "Job 418, 26 ready, 2 rejected. We reserved the accepted pieces for dispatch.",
    ],
)
def test_question_condition_or_past_activity_cannot_request_a_new_action(text):
    cmd = parse_command(text)
    assert cmd.intent == "clarification"
    assert not (cmd.dispatch or cmd.invoice or cmd.recover)


def test_full_restatement_can_explicitly_request_both_actions():
    cmd = parse_command(
        "Job 418, 26 ready, 2 rejected, prepare dispatch and draft an invoice"
    )
    assert (cmd.intent, cmd.dispatch, cmd.invoice) == ("record", True, True)


@pytest.mark.parametrize(
    "clause",
    [
        "dispatch only for rejected pieces",
        "invoice draft only for rejected pieces",
        "prepare dispatch for the rejected pieces",
    ],
)
def test_rejected_goods_cannot_be_reinterpreted_as_an_accepted_goods_action(clause):
    cmd = parse_command(f"Job 315, 24 ready, 2 rejected. {clause}")
    assert cmd.intent == "clarification" and not (cmd.dispatch or cmd.invoice)


@pytest.mark.parametrize(
    "clause",
    [
        "dispatch only for 2 rejected pieces",
        "invoice draft only for two rejected pieces",
        "reserve the 2 rejected pieces for dispatch",
        "for 2 rejected pieces prepare dispatch",
        "2 rejected pieces dispatch only",
    ],
)
def test_quantity_inside_action_target_is_not_a_batch_rejection_report(clause):
    cmd = parse_command(f"Job 315, 24 ready. {clause}")
    assert cmd.intent == "clarification" and not (cmd.dispatch or cmd.invoice)

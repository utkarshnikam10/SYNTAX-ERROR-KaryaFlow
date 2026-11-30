import pytest

from apps.operations.demo import create_demo_membership
from apps.operations.models import Invoice, ProductionBatch, WorkflowExecution
from apps.voice.service import activate, handle_command, voice_session
from apps.workflows.engine import WorkflowProblem

pytestmark = pytest.mark.django_db
MICROPHONE_JOB_104 = (
    "जब नंबर 104 के 80 पीस रेडी है उसमें से 5 रिजेक्ट हुआ है "
    "एक्सेप्टेड पीछे डिस्पैच के लिए रेडी करो और इनवॉइस ड्रॉप बनाओ"
)


@pytest.fixture
def say():
    member, session = create_demo_membership(), {}

    def send(text, workflow=None):
        return handle_command(
            member,
            session,
            text,
            "hi-IN",
            "manual",
            workflow["id"] if workflow else None,
            workflow["version"] if workflow else None,
        )

    return send


def test_clarification_fills_missing_job_then_rejected_quantity(say):
    assert (
        say("80 pieces ready, prepare dispatch and draft an invoice.")["kind"]
        == "clarification"
    )
    assert say("Job 104")["kind"] == "clarification"
    result = say("five")
    assert result["kind"] == "preview"
    assert result["workflow"]["invoice_total"] == "18750.00"
    assert "कन्फर्म" in result["speech"]
    assert not ProductionBatch.objects.exists()
    assert say("Haan confirm karo")["kind"] == "clarification"
    receipt = say("Haan confirm karo", result["workflow"])
    assert receipt["workflow"]["reserved"] == 75
    assert Invoice.objects.get().subtotal == 18750


def test_correction_replaces_version_and_queries_read_committed_records(say):
    first = say("Job 104, 80 ready, 5 rejected, reserve for dispatch.")
    old = first["workflow"]
    fixed = say("Five nahi six reject hue hain", old)["workflow"]
    assert fixed["version"] > old["version"] and fixed["accepted"] == 74
    billed = say("Invoice draft bhi bana do", fixed)["workflow"]
    assert billed["invoice_total"] == "18500.00"
    with pytest.raises(WorkflowProblem, match="outdated"):
        say("Yes confirm", old)
    assert say("Total invoice draft amount batao")["message"].endswith("₹0.")
    say("Yes confirm", billed)
    assert "18,500" in say("Total invoice draft amount batao")["message"]
    assert "74 reserved" in say("Kitna stock available hai")["message"]
    assert "80 units produced today" in say("Aaj kitne pieces produce hue?")["message"]
    assert "6 units rejected" in say("Kitne pieces reject hue?")["message"]
    assert "20 remain" in say("Usi job ka status batao")["message"]
    assert say("Last workflow dikhao")["workflow"]["status"] == "completed"
    assert say("Undo the last workflow")["kind"] == "clarification"
    assert say("Undo the last workflow", billed)["workflow"]["status"] == "reversed"
    assert "₹0" in say("Total invoice draft amount batao")["message"]


def test_cancel_partial_and_full_instruction(say):
    assert say("Job 104, 80 ready")["kind"] == "clarification"
    assert say("Previous command cancel karo")["kind"] == "result"
    assert not WorkflowExecution.objects.exists()
    full = say("Job 104, 80 ready, zero rejected")["workflow"]
    assert say("Cancel", full)["workflow"]["status"] == "cancelled"
    assert not ProductionBatch.objects.exists()


def test_bare_number_and_unsupported_control_cannot_reverse_or_confirm(say):
    flow = say("Job 104, 80 ready, zero rejected")["workflow"]
    assert say("5", flow)["kind"] == "clarification"
    assert say("maybe confirm", flow)["kind"] == "clarification"
    assert WorkflowExecution.objects.get().status == "awaiting_confirmation"
    assert not ProductionBatch.objects.exists()


def test_work_order_query_asks_for_job_and_resumes_read_only_request(say):
    assert say("Usi job ka status batao")["kind"] == "clarification"
    assert (
        say("one hundred four")["message"]
        == "Job 104 has made 0 of 100 units. 100 remain."
    )
    assert not WorkflowExecution.objects.exists()


def test_partial_conversation_offers_actions_before_explicit_confirmation(say):
    first = say("Job 104 record karo")
    assert first["kind"] == "clarification"
    assert "Job 104" in first["message"] and "104" in first["speech"]
    assert first["speech_language"] == "hi-IN"
    assert "were rejected" in say("80")["message"]
    offer = say("5")
    assert offer["kind"] == "clarification"
    assert "75 accepted" in offer["message"] and "invoice draft" in offer["message"]
    assert "workflow" not in offer
    assert not WorkflowExecution.objects.exists()
    assert say("Haan confirm karo")["kind"] == "clarification"
    plan = say("Haan dono bana do")
    assert plan["kind"] == "preview"
    workflow = plan["workflow"]
    assert workflow["invoice_total"] == "18750.00" and workflow["reserved"] == 75
    assert not ProductionBatch.objects.exists()
    assert say("Haan dono bana do", workflow)["kind"] == "clarification"
    committed = say("Haan confirm karo", workflow)
    assert committed["workflow"]["status"] == "completed"
    assert say("Haan confirm karo", workflow)["workflow"]["status"] == "completed"
    assert ProductionBatch.objects.count() == Invoice.objects.count() == 1


def test_read_only_query_does_not_consume_production_answer(say):
    assert say("Job 104 record karo")["kind"] == "clarification"
    stock = say("चेक फिनिश स्टॉक।")
    assert "0 units available" in stock["message"]
    assert stock["speech_language"] == "hi-IN"
    assert "were rejected" in say("80")["message"]
    assert not WorkflowExecution.objects.exists()


def test_job_status_question_does_not_redirect_an_unfinished_quantity(say):
    assert say("Job 104 record karo")["kind"] == "clarification"
    assert say("Job status batao")["kind"] == "clarification"
    assert "were rejected" in say("80")["message"]
    assert not WorkflowExecution.objects.exists()


def test_all_rejected_requests_ask_before_omitting_dispatch_and_invoice(say):
    reply = say(
        "Job 104, five ready, five rejected. Prepare dispatch and draft an invoice."
    )
    assert reply["kind"] == "clarification"
    assert "No pieces were accepted" in reply["message"]
    assert not WorkflowExecution.objects.exists()
    flow = say("Production only")["workflow"]
    assert flow["accepted"] == flow["reserved"] == 0
    assert flow["invoice_total"] == "0.00"
    assert say("Yes confirm", flow)["workflow"]["status"] == "completed"
    assert not Invoice.objects.exists()


def test_unknown_order_is_reported_before_requesting_quantities(say):
    response = say("Job 999 record karo")
    assert "Job 999 was not found" in response["message"]
    assert response["kind"] == "clarification"
    follow_up = say("104")
    assert "How many pieces are ready for Job 104?" in follow_up["message"]
    assert not WorkflowExecution.objects.exists()


def test_pending_draft_is_scoped_to_its_voice_session_and_tenant():
    owner, other = create_demo_membership(), create_demo_membership()
    session = {}
    handle_command(owner, session, "Job 104", "en-IN", "manual")
    borrowed = dict(session)
    reply = handle_command(other, borrowed, "80", "en-IN", "manual")
    assert "Which job or quantity" in reply["message"]
    assert not WorkflowExecution.objects.exists()


def test_new_incomplete_command_blocks_confirmation_of_older_preview(say):
    prior = say("Job 104, 40 ready, 5 rejected")["workflow"]
    assert say("Job 104 record karo", prior)["kind"] == "clarification"
    assert say("Yes confirm", prior)["kind"] == "clarification"
    assert not ProductionBatch.objects.exists()
    assert say("Cancel", prior)["kind"] == "result"
    assert (
        WorkflowExecution.objects.get(pk=prior["id"]).status == "awaiting_confirmation"
    )
    assert say("Yes confirm", prior)["workflow"]["status"] == "completed"


def test_button_confirmation_cannot_bypass_an_unfinished_command():
    owner = create_demo_membership()
    session = {}
    prior = handle_command(
        owner, session, "Job 104, 40 ready, 5 rejected", "en-IN", "manual"
    )["workflow"]
    handle_command(owner, session, "Job 104", "en-IN", "manual")
    response = activate(
        owner,
        voice_session(owner, session),
        session,
        "confirm",
        prior["id"],
        prior["version"],
    )
    assert response["kind"] == "clarification"
    assert not ProductionBatch.objects.exists()


@pytest.mark.parametrize(
    "transcript", ["रिकॉर्ड जब 104", "जब 104 रेडी है", "Hello record job 104"]
)
def test_reported_microphone_fragments_ask_for_quantity(say, transcript):
    response = say(transcript)
    assert response["kind"] == "clarification"
    assert "How many pieces are ready for Job 104?" in response["message"]
    assert response["speech_language"] == "hi-IN"
    assert not WorkflowExecution.objects.exists()


def test_reported_microphone_transcript_previews_and_commits_once(say):
    preview = say(MICROPHONE_JOB_104)
    assert preview["kind"] == "preview"
    workflow = preview["workflow"]
    assert workflow["transcript"] == MICROPHONE_JOB_104
    assert [
        workflow[name]
        for name in ("produced", "rejected", "accepted", "reserved", "invoice_total")
    ] == [80, 5, 75, 75, "18750.00"]
    assert not ProductionBatch.objects.exists()
    assert say("चेक फिनिश स्टॉक")["message"].endswith("0 reserved.")
    assert say("हाँ", workflow)["kind"] == "clarification"
    assert say("हाँ कन्फर्म कर दो", workflow)["workflow"]["status"] == "completed"
    assert say("हाँ कन्फर्म कर दो", workflow)["workflow"]["status"] == "completed"
    assert say("चेक फिनिश स्टॉक")["message"].endswith("75 reserved.")
    assert Invoice.objects.count() == ProductionBatch.objects.count() == 1


@pytest.mark.parametrize("count", ["80", "80 pieces"])
def test_misheard_production_count_recovers_with_only_the_missing_number(say, count):
    assert say("Show job status")["kind"] == "clarification"
    prompt = say(
        "work order number 104 racket production of a d units 5 rejected "
        "prepared dispatch and make an invoice draft"
    )
    assert prompt["kind"] == "clarification"
    assert "Job 104" in prompt["message"] and "produced" in prompt["message"]
    assert not WorkflowExecution.objects.exists()
    plan = say(count)["workflow"]
    assert (
        plan["produced"],
        plan["rejected"],
        plan["reserved"],
        plan["invoice_total"],
    ) == (80, 5, 75, "18750.00")
    assert not ProductionBatch.objects.exists()
    assert say("Yes confirm", plan)["workflow"]["status"] == "completed"
    assert say("Yes confirm", plan)["workflow"]["status"] == "completed"
    assert ProductionBatch.objects.count() == Invoice.objects.count() == 1


def test_recovery_keeps_production_only_choice(say):
    reply = say("Job 104, only record production of a d units, five rejected")
    assert "produced quantity was unclear" in reply["message"]
    plan = say("eighty pieces")["workflow"]
    assert (plan["produced"], plan["rejected"], plan["reserved"]) == (80, 5, 0)
    assert plan["invoice_total"] == "0.00"
    assert not ProductionBatch.objects.exists()


def test_unrecognized_follow_up_repeats_the_current_question(say):
    say("Job 104, 80 ready")
    response = say("the microphone misheard me")
    assert "were rejected" in response["message"]
    assert response["continue_listening"] is True
    options = say("Sorry, I meant five")
    assert options["kind"] == "clarification"
    assert options["continue_listening"] is True
    assert say("production only")["workflow"]["accepted"] == 75
    assert not ProductionBatch.objects.exists()


def test_unmatched_request_points_to_supported_actions(say):
    reply = say("make me a cup of tea")
    assert reply["kind"] == "clarification"
    assert reply["suggestions"]
    assert reply["continue_listening"] is False
    assert all(
        "confirm" not in example["transcript"].lower()
        for example in reply["suggestions"]
    )
    assert not WorkflowExecution.objects.exists()


def test_production_correction_changes_the_preview_and_invalidates_version(say):
    initial = say(MICROPHONE_JOB_104)["workflow"]
    result = say("Change production to 75.", initial)["workflow"]
    assert (
        result["id"],
        result["version"],
        result["produced"],
        result["accepted"],
    ) == (initial["id"], initial["version"] + 1, 75, 70)
    assert result["invoice_total"] == "17500.00"
    assert not ProductionBatch.objects.exists()
    with pytest.raises(WorkflowProblem, match="outdated"):
        say("Yes confirm", initial)
    assert say("Yes confirm", result)["workflow"]["status"] == "completed"
    assert Invoice.objects.get().subtotal == 17500


def test_negative_instruction_withdraws_visible_draft_and_blocks_old_confirm(say):
    old = say(MICROPHONE_JOB_104)["workflow"]
    response = say("No, do not prepare dispatch", old)
    assert response["kind"] == "clarification"
    assert response["workflow"]["status"] == "cancelled"
    assert "डिस्पैच" in response["speech"]
    with pytest.raises(WorkflowProblem):
        say("Yes confirm", old)
    assert not Invoice.objects.exists() and not ProductionBatch.objects.exists()


def test_declined_actions_are_not_inherited_by_later_quantity(say):
    say("Job 104, 34 ready, prepare dispatch and draft an invoice")
    assert say("No, do not prepare dispatch")["kind"] == "clarification"
    assert "workflow" not in say("2 rejected")
    assert not WorkflowExecution.objects.exists()


def test_readback_uses_the_language_of_the_current_turn():
    member, session = create_demo_membership(), {}
    old = handle_command(member, session, MICROPHONE_JOB_104, "hi-IN", "manual")[
        "workflow"
    ]
    reply = handle_command(
        member, session, "Yes confirm", "en-IN", "manual", old["id"], old["version"]
    )
    assert reply["speech_language"] == "en-IN" and reply["speech"] == reply["message"]


def test_blocked_confirm_button_reads_the_warning_in_the_selected_language():
    member, session = create_demo_membership(), {}
    flow = handle_command(member, session, MICROPHONE_JOB_104, "en-IN", "manual")[
        "workflow"
    ]
    handle_command(member, session, "Job 104, 32 ready", "en-IN", "manual")
    reply = activate(
        member,
        voice_session(member, session),
        session,
        "confirm",
        flow["id"],
        flow["version"],
        language="hi-IN",
    )
    assert reply["kind"] == "clarification" and reply["speech_language"] == "hi-IN"
    assert "अधूरा" in reply["speech"]
    assert not ProductionBatch.objects.exists()


@pytest.mark.parametrize(
    ("choice", "reserved", "subtotal"),
    [
        ("production only", 0, "0.00"),
        ("dispatch only", 75, "0.00"),
        ("invoice draft only", 0, "18750.00"),
    ],
)
def test_reviewed_scope_can_be_replaced_before_confirmation(
    say, choice, reserved, subtotal
):
    old = say(MICROPHONE_JOB_104)["workflow"]
    reply = say(choice, old)
    assert reply["kind"] == "preview"
    new = reply["workflow"]
    assert new["id"] == old["id"] and new["version"] == old["version"] + 1
    assert (new["reserved"], new["invoice_total"]) == (reserved, subtotal)
    with pytest.raises(WorkflowProblem, match="outdated"):
        say("Confirm", old)
    assert not ProductionBatch.objects.exists()
    assert say("Confirm", new)["workflow"]["status"] == "completed"
    assert bool(Invoice.objects.count()) == (subtotal != "0.00")


@pytest.mark.parametrize(
    "text",
    [
        "No prepare dispatch and 8.5 rejected",
        "Can you log Job 104, 80 ready, 5 rejected. Prepare dispatch?",
        "जब 104 के 80 पीस तैयार हो, 5 रिजेक्ट, डिस्पैच करो",
        "Job 104, 80 ready, 5 rejected. We prepared dispatch.",
    ],
)
def test_unclear_action_cannot_leave_older_scope_confirmable(say, text):
    old = say(MICROPHONE_JOB_104)["workflow"]
    reply = say(text, old)
    assert reply["kind"] == "clarification"
    assert reply["workflow"]["status"] == "cancelled"
    with pytest.raises(WorkflowProblem):
        say("Confirm", old)
    assert not ProductionBatch.objects.exists()


def test_malformed_negative_quantity_clears_partial_actions(say):
    say("Job 104, 34 ready, prepare dispatch and draft an invoice")
    assert say("No prepare dispatch and 8.5 rejected")["kind"] == "clarification"
    assert "workflow" not in say("2 rejected")
    assert not WorkflowExecution.objects.exists()


def test_additive_option_preserves_requested_dispatch_while_waiting_for_count(say):
    assert say("Job 104, 24 ready, prepare dispatch")["kind"] == "clarification"
    assert say("draft an invoice")["kind"] == "clarification"
    plan = say("2 rejected")["workflow"]
    assert (plan["reserved"], plan["invoice_total"]) == (22, "5500.00")
    assert not ProductionBatch.objects.exists()


@pytest.mark.parametrize(
    "question",
    [
        "What can you do?",
        "How do I use KaryaFlow?",
        "यह कैसे काम करता है?",
        "Ye kaise kaam karta hai?",
    ],
)
def test_spoken_guide_explains_the_workflow_without_consuming_a_pending_count(
    say, question
):
    say("Job 218, 14 ready, production only")
    help_reply = say(question)
    assert help_reply["kind"] == "answer"
    assert "job number" in help_reply["message"].lower()
    assert "कन्फर्म" in help_reply["speech"]
    assert not help_reply["continue_listening"]
    assert "workflow" not in help_reply
    preview = say("2 rejected")["workflow"]
    assert (preview["job"], preview["accepted"]) == (218, 12)
    assert not ProductionBatch.objects.exists()


def test_generic_recording_suggestion_accepts_a_spoken_job_number(say):
    prompt = say("प्रोडक्शन रिकॉर्ड करो")
    assert prompt["kind"] == "clarification" and prompt["continue_listening"]
    next_turn = say("218")
    assert "ready" in next_turn["message"].lower()
    assert not WorkflowExecution.objects.exists()

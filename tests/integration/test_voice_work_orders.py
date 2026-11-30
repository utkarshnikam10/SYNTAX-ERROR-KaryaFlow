from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

import pytest
from django.db import close_old_connections
from django.test import Client

from apps.operations.models import Membership, ProductionBatch, WorkOrder

pytestmark = pytest.mark.django_db


def workshop():
    client = Client(enforce_csrf_checks=True)
    assert client.get("/").status_code == 200
    return client


def say(client, text, draft=None, **extra):
    payload = {"transcript": text, "source": "microphone", "language": "en-IN", **extra}
    if draft:
        payload.update(order_draft_id=draft["id"], order_draft_version=draft["version"])
    return client.post(
        "/api/voice/",
        payload,
        content_type="application/json",
        headers={"X-CSRFToken": client.cookies["csrftoken"].value},
    )


def intake(client):
    first = say(client, "Create one work order").json()
    assert first["kind"] == "clarification" and first["continue_listening"]
    draft = first["order_draft"]
    for turn in ("Job 109", "one", "one", "40", "145.50"):
        reply = say(client, turn, draft)
        assert reply.status_code == 200
        draft = reply.json()["order_draft"]
    assert reply.json()["kind"] == "order_preview" and draft["status"] == "review"
    assert (draft["number"], draft["ordered"], Decimal(draft["rate"])) == (
        109,
        40,
        Decimal("145.50"),
    )
    return draft


def test_screenshot_intake_creates_no_order_until_reviewed_confirmation_and_replays_once():
    client = workshop()
    draft = intake(client)
    assert not WorkOrder.objects.filter(number=109).exists()
    response = say(client, "Yes confirm").json()
    assert response["kind"] != "result"
    assert not WorkOrder.objects.filter(number=109).exists()
    for _ in range(2):
        receipt = say(client, "Yes confirm", draft)
        assert receipt.status_code == 200
        assert receipt.json()["order_draft"]["status"] == "completed"
    assert WorkOrder.objects.filter(number=109).count() == 1
    assert not ProductionBatch.objects.exists()
    assert (
        say(client, "Job 109, 12 ready, 2 rejected, production only").json()[
            "workflow"
        ]["accepted"]
        == 10
    )


def test_declining_or_cancelling_a_new_order_never_posts_it():
    client = workshop()
    draft = intake(client)
    unclear = say(client, "do not confirm", draft)
    assert unclear.status_code == 200
    assert not WorkOrder.objects.filter(number=109).exists()
    draft = unclear.json()["order_draft"]
    assert say(client, "cancel", draft).json()["order_draft"]["status"] == "cancelled"
    assert say(client, "yes confirm", draft).status_code == 409
    assert not WorkOrder.objects.filter(number=109).exists()


def test_order_preview_is_bound_to_member_session_role_and_version():
    client, other = workshop(), workshop()
    draft = intake(client)
    assert say(other, "yes confirm", draft).status_code == 409
    assert (
        say(
            client, "yes confirm", draft | {"version": draft["version"] - 1}
        ).status_code
        == 409
    )
    Membership.objects.filter(user_id=client.session["_auth_user_id"]).update(
        role=Membership.Role.OPERATOR
    )
    assert say(client, "yes confirm", draft).status_code == 409
    assert not WorkOrder.objects.filter(number=109).exists()


def test_new_order_intake_withdraws_previous_production_confirmation():
    client = workshop()
    proposal = say(client, "Job 104, 12 ready, 2 rejected, production only").json()[
        "workflow"
    ]
    first = say(
        client,
        "Create one work order",
        workflow_id=proposal["id"],
        version=proposal["version"],
    ).json()
    assert first["order_draft"]["status"] == "collecting"
    assert (
        say(
            client, "confirm", workflow_id=proposal["id"], version=proposal["version"]
        ).json()["kind"]
        != "result"
    )
    result = client.post(
        f"/api/workflows/{proposal['id']}/confirm/",
        {"version": proposal["version"]},
        content_type="application/json",
        headers={"X-CSRFToken": client.cookies["csrftoken"].value},
    )
    assert result.status_code == 409
    assert not ProductionBatch.objects.exists()


def test_spoken_edit_requires_its_latest_readback_and_detects_changed_order():
    client = workshop()
    start = say(client, "Edit job 218").json()["order_draft"]
    reviewed = say(client, "change rate to 148 rupees and 75 paise", start).json()[
        "order_draft"
    ]
    newer = say(client, "change quantity to 180", reviewed).json()["order_draft"]
    assert newer["version"] > reviewed["version"]
    assert say(client, "Yes confirm", reviewed).status_code == 409
    order = WorkOrder.objects.get(number=218)
    assert order.rate == Decimal("145.50") and order.ordered == 160
    assert (
        say(client, "Yes confirm", newer).json()["order_draft"]["status"] == "completed"
    )
    order.refresh_from_db()
    assert (order.ordered, order.rate, order.revision) == (180, Decimal("148.75"), 2)
    new_edit = say(client, "Edit job 218").json()["order_draft"]
    new_preview = say(client, "change quantity to 170", new_edit).json()["order_draft"]
    WorkOrder.objects.filter(pk=order.pk).update(ordered=181, revision=3)
    refused = say(client, "Yes confirm", new_preview).json()
    assert refused["order_draft"]["status"] == "cancelled"
    order.refresh_from_db()
    assert order.ordered == 181 and order.revision == 3


def test_missing_order_allows_voice_recovery_without_posting():
    client = workshop()
    missing = say(client, "Job 109").json()
    assert missing["continue_listening"] and "Create job 109" in missing["message"]
    assert not WorkOrder.objects.filter(number=109).exists()
    collecting = say(client, "Create job 109").json()
    assert collecting["order_draft"]["number"] == 109
    assert "customer" in collecting["message"].lower()
    assert not WorkOrder.objects.filter(number=109).exists()


@pytest.mark.parametrize(
    ("text", "language"),
    [("List my work orders", "en-IN"), ("मेरे वर्क ऑर्डर दिखाओ", "hi-IN")],
)
def test_list_and_open_work_orders_by_voice(text, language):
    client = workshop()
    listing = say(client, text, language=language).json()
    assert listing["kind"] == "answer"
    for number in (104, 218, 307):
        assert str(number) in listing["speech"]
    opened = say(
        client, "जॉब 218 खोलो" if language == "hi-IN" else "Open job 218"
    ).json()
    assert opened["kind"] == "answer"
    assert opened["order_context"]["number"] == 218
    assert not ProductionBatch.objects.exists()


def test_stock_question_does_not_consume_the_current_order_field():
    client = workshop()
    draft = say(client, "Create job 109").json()["order_draft"]
    stock = say(client, "Check finished stock", draft).json()
    assert stock["kind"] == "answer" and "reserved" in stock["message"]
    product = say(client, "option one", draft).json()
    assert product["order_draft"]["customer"] and "product" in product["message"]


@pytest.mark.django_db(transaction=True)
def test_concurrent_spoken_order_confirmations_return_the_same_receipt():
    client = workshop()
    draft = intake(client)

    def confirm_once(_):
        close_old_connections()
        try:
            tab = Client(enforce_csrf_checks=True)
            tab.cookies.update(client.cookies)
            response = say(tab, "Yes confirm", draft)
            return response.status_code, response.json()["order_draft"]
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as pool:
        first, second = pool.map(confirm_once, range(2))
    assert first == second
    assert first[0] == 200 and first[1]["status"] == "completed"
    assert WorkOrder.objects.filter(number=109).count() == 1


@pytest.mark.parametrize(
    "text",
    [
        "Create Job 104 with 20 ready and 0 rejected, production only",
        "Create the work order 104 with 20 ready and 0 rejected, production only",
        "Edit Job 104 with 20 ready and 0 rejected, production only",
        "Do not create Job 104 with 20 ready and 0 rejected",
        "If needed, create Job 104 with 20 ready and 0 rejected",
    ],
)
def test_mixed_order_directive_requires_new_explicit_instruction(text):
    from apps.operations.models import VoiceOrderDraft, WorkflowExecution

    client = workshop()
    answer = say(client, text).json()
    assert answer["kind"] == "clarification"
    assert "separat" in answer["message"].lower()
    assert not VoiceOrderDraft.objects.exists()
    assert not WorkflowExecution.objects.exists()


@pytest.mark.parametrize("wait_for_readback", [True, False])
def test_changing_draft_job_number_preserves_other_spoken_fields(wait_for_readback):
    client = workshop()
    if wait_for_readback:
        draft = intake(client)
    else:
        draft = say(client, "Create job 109").json()["order_draft"]
        draft = say(client, "one", draft).json()["order_draft"]
    answer = say(client, "change job number 110", draft).json()
    newer = answer["order_draft"]
    assert newer["id"] == draft["id"]
    assert newer["number"] == 110 and newer["mode"] == "create"
    assert newer["customer"] == draft["customer"]
    if wait_for_readback:
        assert answer["kind"] == "order_preview"
        assert newer["rate"] == draft["rate"]
    else:
        assert "product" in answer["message"].lower()
    assert not WorkOrder.objects.filter(number__in=[109, 110]).exists()


def test_stale_tab_can_speak_review_order_to_refresh_before_confirmation():
    client = workshop()
    reviewed = intake(client)
    corrected = say(client, "change rate to 121", reviewed).json()["order_draft"]
    stale = say(client, "yes confirm", reviewed)
    assert stale.status_code == 409
    assert "review order" in stale.json()["message"].lower()
    assert not WorkOrder.objects.filter(number=109).exists()
    answer = say(client, "review order", reviewed).json()
    assert answer["kind"] == "order_preview"
    assert answer["order_draft"]["version"] >= corrected["version"]
    assert "121.00" in answer["message"]
    assert not WorkOrder.objects.filter(number=109).exists()
    assert say(client, "yes confirm", answer["order_draft"]).json()["kind"] == "result"
    assert WorkOrder.objects.get(number=109).rate == Decimal("121.00")


def test_review_of_replaced_draft_requires_readback_of_the_current_draft():
    client = workshop()
    closed = intake(client)
    active = say(client, "Create job 110", closed).json()["order_draft"]
    assert say(client, "yes confirm", closed).status_code == 409
    recovered = say(client, "review order", closed).json()
    assert recovered["order_draft"]["id"] == active["id"]
    assert "customer" in recovered["message"].lower()
    assert not WorkOrder.objects.filter(number__in=[109, 110]).exists()


def test_review_command_cannot_recover_another_sessions_order_draft():
    client, other = workshop(), workshop()
    reviewed = intake(client)
    response = say(other, "review order", reviewed)
    assert response.status_code == 409
    assert "order_draft" not in response.json()
    assert "145.50" not in response.json()["message"]

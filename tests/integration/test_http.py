from decimal import Decimal

import pytest
from django.test import Client

from apps.operations.models import Invoice, Membership, WorkflowExecution, WorkOrder

PHRASE = (
    "Job number 104 ke 80 pieces ready hain, usme se 5 reject hue hain. "
    "Accepted pieces dispatch ke liye ready karo aur invoice draft banao."
)
pytestmark = pytest.mark.django_db


def started():
    client = Client(enforce_csrf_checks=True)
    assert client.get("/").status_code == 200
    return client


def post(client, url, **data):
    return client.post(
        url,
        data,
        content_type="application/json",
        headers={"X-CSRFToken": client.cookies["csrftoken"].value},
    )


def voice(client, text, **extra):
    return post(
        client,
        "/api/voice/",
        transcript=text,
        language="hi-IN",
        source="manual",
        **extra,
    )


def test_workspace_can_discover_and_speak_different_work_orders():
    client = started()
    for number in (104, 218, 307):
        response = client.get(f"/api/work-orders/{number}/")
        assert response.status_code == 200
        job = response.json()["job"]
        assert (job["number"], job["remaining"]) == (number, job["ordered"])
    assert (
        client.get("/api/work-orders/218/").json()["job"]["product"]
        != client.get("/api/work-orders/307/").json()["job"]["product"]
    )
    answer = voice(client, "Show the status of Job 218").json()
    assert answer["kind"] == "answer"
    assert answer["order_context"] == client.get("/api/work-orders/218/").json()["job"]
    assert not WorkflowExecution.objects.exists()


def test_order_lookup_requires_membership_and_checks_the_workshop():
    assert Client().get("/api/work-orders/104/").status_code == 401
    owner, other = started(), started()
    order = WorkOrder.objects.get(
        number=104, organization__membership__user_id=owner.session["_auth_user_id"]
    )
    WorkOrder.objects.create(
        organization=order.organization,
        number=419,
        customer=order.customer,
        product=order.product,
        ordered=33,
        rate="24.00",
    )
    assert owner.get("/api/work-orders/419/").json()["job"]["ordered"] == 33
    for number in (419, 9999):
        assert other.get(f"/api/work-orders/{number}/").status_code == 404
    assert not WorkflowExecution.objects.exists()


def test_returning_demo_gets_missing_examples_without_replacing_a_custom_order():
    client = started()
    base = WorkOrder.objects.get(number=104)
    WorkOrder.objects.exclude(pk=base.pk).delete()
    custom = WorkOrder.objects.create(
        organization=base.organization,
        number=218,
        customer=base.customer,
        product=base.product,
        ordered=11,
        rate="89.99",
    )
    session = client.session
    session.pop("demo_order_examples_v2", None)
    session.save()
    for _ in range(2):
        assert client.get("/").status_code == 200
    custom.refresh_from_db()
    assert (custom.rate, custom.ordered, custom.product_id) == (
        Decimal("89.99"),
        11,
        base.product_id,
    )
    assert set(WorkOrder.objects.values_list("number", flat=True)) == {104, 218, 307}
    assert not WorkflowExecution.objects.exists()


def test_voice_review_confirm_pdf_and_tenant_scope():
    a, b = started(), started()
    assert a.post("/api/voice/", {}, content_type="application/json").status_code == 403
    preview = voice(a, PHRASE).json()
    assert preview["kind"] == "preview"
    flow = preview["workflow"]
    assert [n["type"] for n in flow["actions"]] == [
        "RECORD_PRODUCTION",
        "RECORD_QUALITY",
        "UPDATE_INVENTORY",
        "RESERVE_DISPATCH",
        "CREATE_INVOICE_DRAFT",
    ]
    assert not Invoice.objects.exists()
    confirmation = f"/api/workflows/{flow['id']}/confirm/"
    assert post(b, confirmation, version=1).status_code == 409
    committed = voice(
        a, "Haan, confirm karo.", workflow_id=flow["id"], version=1
    ).json()
    assert committed["kind"] == "result"
    assert committed["workflow"]["invoice_total"] == "18750.00"
    assert post(a, confirmation, version=1).status_code == 200
    bill = Invoice.objects.get()
    pdf_path = f"/billing/drafts/{bill.pk}/pdf/"
    assert b.get(pdf_path).status_code == 404
    response = a.get(pdf_path)
    assert response.status_code == 200
    assert response.content.startswith(b"%PDF-")
    assert a.get("/api/state/").json()["summary"]["reserved"] == 75
    assert b.get("/api/state/").json()["summary"]["reserved"] == 0


def test_correction_and_query():
    a = started()
    proposed = voice(a, PHRASE).json()["workflow"]
    identifier = proposed["id"]
    edit = voice(
        a, "Five nahi, six reject hue hain.", workflow_id=identifier, version=1
    ).json()
    assert edit["workflow"]["version"] == 2
    assert edit["workflow"]["accepted"] == 74
    assert (
        voice(a, "Haan confirm karo", workflow_id=identifier, version=1).status_code
        == 409
    )
    assert (
        voice(a, "Haan confirm karo", workflow_id=identifier, version=2).status_code
        == 200
    )
    assert (
        "74 reserved"
        in voice(a, "Kitna stock dispatch ke liye available hai?").json()["message"]
    )


def test_operational_metrics_and_audit_grouping_are_scoped_to_workshop():
    workshop, separate = started(), started()
    initial = workshop.get("/api/state/").json()["summary"]
    plan = voice(workshop, PHRASE).json()["workflow"]
    assert (
        post(workshop, f"/api/workflows/{plan['id']}/confirm/", version=1).status_code
        == 200
    )
    state = workshop.get("/api/state/").json()
    assert [state["summary"][k] for k in ("ordered", "open_units", "draft_count")] == [
        initial["ordered"],
        initial["open_units"] - 80,
        1,
    ]
    audit = state["sections"]["audit"]
    assert set(audit["group_ids"]) == {plan["id"]}
    assert audit["instructions"][plan["id"]] == PHRASE
    other = separate.get("/api/state/").json()
    assert (
        other["summary"]["draft_count"] == 0
        and other["summary"]["open_units"] == initial["open_units"]
    )
    assert not other["sections"]["audit"]["instructions"]


def test_hindi_batch_uses_selected_order_and_its_rate_through_http():
    client = started()
    first = WorkOrder.objects.get(number=104)
    response = client.post(
        "/orders/manage/",
        {
            "number": 315,
            "customer": first.customer_id,
            "product": first.product_id,
            "ordered": 125,
            "rate": "217.35",
        },
        headers={"X-CSRFToken": client.cookies["csrftoken"].value},
    )
    assert response.status_code == 302
    preview = voice(
        client, "Job 315, पचासी pieces ready, दो rejected, invoice draft only"
    ).json()
    assert preview["kind"] == "preview"
    flow = preview["workflow"]
    assert (flow["job"], flow["produced"], flow["accepted"], flow["reserved"]) == (
        315,
        85,
        83,
        0,
    )
    assert Decimal(flow["invoice_total"]) == Decimal("18040.05")
    assert not Invoice.objects.exists()
    assert WorkOrder.objects.get(number=315).produced == 0

    receipt = voice(
        client, "हाँ कन्फर्म करो", workflow_id=flow["id"], version=flow["version"]
    ).json()
    assert receipt["workflow"]["status"] == "completed"
    assert Invoice.objects.get().order.number == 315
    assert WorkOrder.objects.get(number=104).produced == 0
    stock = client.get("/api/state/").json()["summary"]
    assert (stock["available"], stock["reserved"], stock["pending_dispatches"]) == (
        83,
        0,
        0,
    )


def test_reset_requires_confirmation_and_preserves_history():
    a = started()
    flow = voice(a, PHRASE).json()["workflow"]
    assert (
        post(a, f"/api/workflows/{flow['id']}/confirm/", version=1).status_code == 200
    )

    def csrf():
        return {"X-CSRFToken": a.cookies["csrftoken"].value}

    assert a.post("/demo/reset/", headers=csrf()).status_code == 400
    assert (
        a.post(
            "/demo/reset/", {"confirmation": "reset-demo"}, headers=csrf()
        ).status_code
        == 302
    )
    assert a.get("/api/state/").json()["job"]["produced"] == 0
    assert Invoice.objects.get().subtotal == Decimal("18750.00")


def test_manage_order_versions_and_least_privilege():
    a = started()
    order = WorkOrder.objects.get(number=104)
    path = "/orders/manage/"
    values = {
        "number": 105,
        "customer": order.customer_id,
        "product": order.product_id,
        "ordered": 120,
        "rate": "278.50",
    }
    headers = {"X-CSRFToken": a.cookies["csrftoken"].value}
    assert a.post(path, values, headers=headers).status_code == 302
    assert WorkOrder.objects.get(number=105).rate == Decimal("278.50")
    assert a.post(path + "104/", values, headers=headers).status_code == 302
    order.refresh_from_db()
    assert (order.number, order.ordered, order.revision) == (104, 120, 2)
    Membership.objects.update(role=Membership.Role.OPERATOR)
    assert a.post(path, values, headers=headers).status_code == 403

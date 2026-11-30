from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from unittest.mock import patch
from uuid import uuid4

import pytest
from django.db import IntegrityError, close_old_connections, transaction

from apps.operations.demo import create_demo_membership, seed_orders
from apps.operations.models import (
    AuditEvent,
    DispatchOrder,
    InventoryBalance,
    InventoryMovement,
    Invoice,
    Membership,
    ProductionBatch,
    QualityInspection,
    VoiceSession,
    WorkflowExecution,
    WorkOrder,
)
from apps.workflows.engine import (
    WorkflowProblem,
    amend,
    cancel,
    confirm,
    propose,
    reverse,
)

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def scope():
    member = create_demo_membership()
    voice = VoiceSession.objects.create(
        user=member.user, organization=member.organization
    )
    return member, voice


def plan(scope, **changes):
    member, voice = scope
    opts = dict(
        job=104,
        produced=80,
        rejected=5,
        dispatch=True,
        invoice=True,
        transcript="Job 104, 80 ready, 5 rejected",
        language="en-IN",
        source="manual",
    )
    return propose(member, voice, **(opts | changes))


def test_job_104_and_repeat(scope):
    member, voice = scope
    workflow = plan(scope)
    assert ProductionBatch.objects.count() == 0
    assert Invoice.objects.count() == 0
    assert InventoryBalance.objects.get(product=workflow.order.product).reserved == 0
    receipt = confirm(member, voice, workflow.pk, 1)
    assert receipt.status == WorkflowExecution.Status.COMPLETED
    assert ProductionBatch.objects.get().quantity == 80
    quality = QualityInspection.objects.get()
    assert (quality.accepted, quality.rejected) == (75, 5)
    stock = InventoryBalance.objects.get(product=workflow.order.product)
    assert (stock.available, stock.reserved) == (0, 75)
    assert DispatchOrder.objects.get().quantity == 75
    assert Invoice.objects.get().subtotal == Decimal("18750.00")
    assert confirm(member, voice, workflow.pk, 1).result == receipt.result
    assert Invoice.objects.count() == 1
    assert InventoryMovement.objects.count() == 2
    assert AuditEvent.objects.filter(workflow=workflow, kind="completed").count() == 1


def test_late_failure_rolls_back_entire_workflow(scope):
    member, voice = scope
    workflow = plan(scope)
    with patch(
        "apps.workflows.engine.InvoiceItem.objects.create",
        side_effect=IntegrityError("simulated failure"),
    ):
        with pytest.raises(WorkflowProblem, match="rolled back"):
            confirm(member, voice, workflow.pk, 1)
    assert WorkOrder.objects.get(number=104).produced == 0
    assert InventoryBalance.objects.get(product__workorder__number=104).reserved == 0
    for model in (
        ProductionBatch,
        QualityInspection,
        InventoryMovement,
        DispatchOrder,
        Invoice,
    ):
        assert not model.objects.exists()
    workflow.refresh_from_db()
    assert workflow.status == WorkflowExecution.Status.FAILED
    assert set(workflow.events.values_list("kind", flat=True)) == {
        "received",
        "parsed",
        "validated",
        "awaiting_confirmation",
        "failed",
    }


def test_stale_revision_and_correction(scope):
    member, voice = scope
    workflow = plan(scope)
    workflow = amend(
        member, voice, workflow.pk, 1, rejected=6, transcript="Six rejected"
    )
    assert workflow.version == 2
    with pytest.raises(WorkflowProblem, match="version"):
        confirm(member, voice, workflow.pk, 1)
    WorkOrder.objects.filter(pk=workflow.order_id).update(rate=Decimal("255.00"))
    with pytest.raises(WorkflowProblem, match="changed"):
        confirm(member, voice, workflow.pk, 2)
    assert Invoice.objects.count() == 0


def test_tenant_session_role_and_cancellation(scope):
    member, voice = scope
    flow = plan(scope)
    other = create_demo_membership()
    other_voice = VoiceSession.objects.create(
        user=other.user, organization=other.organization
    )
    with pytest.raises(WorkflowProblem, match="not found"):
        confirm(other, other_voice, flow.pk, 1)
    member.role = Membership.Role.OPERATOR
    member.save(update_fields=["role"])
    with pytest.raises(WorkflowProblem, match="supervisor"):
        confirm(member, voice, flow.pk, 1)
    member.role = Membership.Role.SUPERVISOR
    member.save(update_fields=["role"])
    cancel(member, voice, flow.pk, 1)
    with pytest.raises(WorkflowProblem, match="cancelled"):
        confirm(member, voice, flow.pk, 1)
    assert not ProductionBatch.objects.exists()


@pytest.mark.parametrize(
    "changes",
    [
        {"produced": 101},
        {"rejected": 90},
        {"produced": 0},
        {"produced": True},
        {"job": 999},
        {"rejected": 80},
    ],
)
def test_invalid_proposal(scope, changes):
    with pytest.raises(WorkflowProblem):
        plan(scope, **changes)
    assert not ProductionBatch.objects.exists()


def test_db_constraints_and_seed_idempotency(scope):
    member, _ = scope
    order = WorkOrder.objects.get(number=104)
    with pytest.raises(IntegrityError), transaction.atomic():
        WorkOrder.objects.filter(pk=order.pk).update(produced=101)
    with pytest.raises(IntegrityError), transaction.atomic():
        InventoryBalance.objects.update(available=-1)
    WorkOrder.objects.filter(pk=order.pk).update(produced=4)
    seed_orders(member.organization)
    assert WorkOrder.objects.get(number=104).produced == 4


def test_reversal_preserves_history(scope):
    member, voice = scope
    workflow = plan(scope)
    confirm(member, voice, workflow.pk, 1)
    reverse(member, voice, workflow.pk, 1)
    assert WorkOrder.objects.get(number=104).produced == 0
    assert ProductionBatch.objects.get().reversed_at is not None
    assert Invoice.objects.get().status == "void"
    assert DispatchOrder.objects.get().status == "cancelled"
    assert InventoryBalance.objects.get(product__workorder__number=104).reserved == 0
    assert InventoryMovement.objects.count() == 4


def test_same_plan_concurrent_confirmation(scope):
    member, voice = scope
    workflow = plan(scope)

    def worker():
        close_old_connections()
        try:
            return confirm(member, voice, workflow.pk, 1).status
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as workers:
        results = list(workers.map(lambda _: worker(), range(2)))
    assert results == [WorkflowExecution.Status.COMPLETED] * 2
    assert ProductionBatch.objects.count() == Invoice.objects.count() == 1


def test_competing_plans_for_same_order(scope):
    member, other_voice = scope
    other_plan = plan(scope)
    own_voice = VoiceSession.objects.create(
        id=uuid4(), user=member.user, organization=member.organization
    )
    own_plan = plan((member, own_voice))

    def worker(pair):
        close_old_connections()
        try:
            voice, workflow = pair
            return confirm(member, voice, workflow.pk, 1).status
        except WorkflowProblem as exc:
            return str(exc)
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as workers:
        results = list(
            workers.map(worker, [(other_voice, other_plan), (own_voice, own_plan)])
        )
    assert results.count(WorkflowExecution.Status.COMPLETED) == 1
    assert any("changed" in r for r in results)
    assert WorkOrder.objects.get(number=104).produced == 80
    assert InventoryBalance.objects.get(product__workorder__number=104).reserved == 75
    assert Invoice.objects.count() == 1


@pytest.mark.parametrize(
    "changes",
    [
        {"kind": "UNSUPPORTED"},
        {"depends_on": []},
        {"depends_on": ["CREATE_INVOICE_DRAFT"]},
        {"parameters": {"quantity": 30, "rate": "250.00", "total": "7500.00"}},
    ],
)
def test_modified_dependency_or_parameters_abort_before_business_writes(scope, changes):
    member, voice = scope
    workflow = plan(scope)
    workflow.actions.filter(kind="CREATE_INVOICE_DRAFT").update(**changes)
    with pytest.raises(WorkflowProblem, match="invalid actions or dependencies"):
        confirm(member, voice, workflow.pk, 1)
    assert not ProductionBatch.objects.exists()
    assert not InventoryMovement.objects.exists()
    assert workflow.events.filter(kind="failed").exists()


@pytest.mark.parametrize("changes", [{"invoice": "false"}, {"dispatch": 1}])
def test_compiler_requires_explicit_boolean_actions(scope, changes):
    with pytest.raises(WorkflowProblem, match="true or false"):
        plan(scope, **changes)
    assert not WorkflowExecution.objects.exists()


def test_full_rejection_can_record_zero_sellable_units(scope):
    member, voice = scope
    workflow = plan(scope, produced=5, rejected=5, dispatch=False, invoice=False)
    confirm(member, voice, workflow.pk, 1)
    assert QualityInspection.objects.get().accepted == 0
    assert WorkOrder.objects.get(number=104).produced == 5
    assert not InventoryMovement.objects.exists()
    assert not Invoice.objects.exists()


def test_later_operation_blocks_undo_without_rewriting_history(scope):
    member, voice = scope
    first = plan(scope)
    confirm(member, voice, first.pk, 1)
    later = plan(scope, produced=10, rejected=0)
    confirm(member, voice, later.pk, 1)
    with pytest.raises(WorkflowProblem, match="unsafe"):
        reverse(member, voice, first.pk, 1)
    assert WorkOrder.objects.get(number=104).produced == 90
    assert InventoryBalance.objects.get(product__workorder__number=104).reserved == 85
    assert Invoice.objects.filter(status="draft").count() == 2

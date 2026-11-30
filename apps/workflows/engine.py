import logging
from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum

from django.db import DatabaseError, transaction
from django.utils import timezone

from apps.operations.models import (
    AuditEvent,
    DispatchOrder,
    InventoryBalance,
    InventoryMovement,
    Invoice,
    InvoiceItem,
    Membership,
    ProductionBatch,
    QualityInspection,
    VoiceOrderDraft,
    VoiceSession,
    WorkflowAction,
    WorkflowExecution,
    WorkOrder,
)
from apps.operations.queries import job_details

logger = logging.getLogger(__name__)
Status = WorkflowExecution.Status


class WorkflowProblem(ValueError):
    pass


class Kind(StrEnum):
    PRODUCTION = "RECORD_PRODUCTION"
    QUALITY = "RECORD_QUALITY"
    INVENTORY = "UPDATE_INVENTORY"
    DISPATCH = "RESERVE_DISPATCH"
    INVOICE = "CREATE_INVOICE_DRAFT"


LABELS = {
    Kind.PRODUCTION: "Production",
    Kind.QUALITY: "Quality control",
    Kind.INVENTORY: "Finished inventory",
    Kind.DISPATCH: "Dispatch reservation",
    Kind.INVOICE: "Invoice draft",
}

TRANSITIONS = {
    Status.RECEIVED: {Status.PARSED},
    Status.PARSED: {Status.VALIDATED},
    Status.VALIDATED: {Status.AWAITING},
    Status.AWAITING: {Status.EXECUTING, Status.CANCELLED, Status.FAILED},
    Status.EXECUTING: {Status.COMPLETED},
    Status.COMPLETED: {Status.REVERSED},
}


@dataclass(frozen=True)
class Plan:
    produced: int
    rejected: int
    dispatch: bool
    invoice: bool
    rate: Decimal

    @property
    def accepted(self):
        return self.produced - self.rejected

    @property
    def total(self):
        return self.rate * self.accepted if self.invoice else Decimal("0.00")

    def actions(self):
        nodes = [
            (Kind.PRODUCTION, [], {"quantity": self.produced}),
            (
                Kind.QUALITY,
                [Kind.PRODUCTION],
                {"accepted": self.accepted, "rejected": self.rejected},
            ),
        ]
        if self.accepted:
            nodes.append((Kind.INVENTORY, [Kind.QUALITY], {"quantity": self.accepted}))
        if self.dispatch:
            nodes.append((Kind.DISPATCH, [Kind.INVENTORY], {"quantity": self.accepted}))
        if self.invoice:
            nodes.append(
                (
                    Kind.INVOICE,
                    [Kind.DISPATCH if self.dispatch else Kind.INVENTORY],
                    {
                        "quantity": self.accepted,
                        "rate": str(self.rate),
                        "total": str(self.total),
                    },
                )
            )
        return nodes


def event(flow, kind, **details):
    AuditEvent.objects.create(workflow=flow, kind=kind, details=details)


def transition(flow, status, **details):
    if status not in TRANSITIONS.get(flow.status, ()):
        raise WorkflowProblem(f"The workflow is {flow.status.replace('_', ' ')}.")
    flow.status = status
    flow.save(update_fields=["status", "updated_at"])
    event(flow, status, **details)


def permit(member, session):
    current = (
        Membership.objects.select_for_update()
        .filter(
            pk=member.pk,
            user_id=session.user_id,
            organization_id=session.organization_id,
        )
        .first()
    )
    if current is None or current.role not in {
        Membership.Role.OWNER,
        Membership.Role.SUPERVISOR,
    }:
        raise WorkflowProblem("A supervisor or owner must authorize this change.")


def owned(member, session, identifier):
    return WorkflowExecution.objects.filter(
        id=identifier,
        organization_id=member.organization_id,
        user_id=member.user_id,
        session_id=session.pk,
    )


def lock_flow(member, session, identifier, version):
    permit(member, session)
    flow = owned(member, session, identifier).select_for_update().first()
    if flow is None:
        raise WorkflowProblem("Workflow not found in this session.")
    if type(version) is not int or version != flow.version:
        raise WorkflowProblem(
            "That confirmation version is outdated. Review the latest plan."
        )
    return flow


def checked_order(order):
    if (
        order.customer.organization_id != order.organization_id
        or order.product.organization_id != order.organization_id
    ):
        raise WorkflowProblem(
            "The order's customer or product belongs to another organization."
        )
    return order


def make_plan(order, produced, rejected, dispatch, invoice):
    if type(dispatch) is not bool or type(invoice) is not bool:
        raise WorkflowProblem("Dispatch and invoice actions must be true or false.")
    if type(produced) is not int or produced <= 0:
        raise WorkflowProblem("Production must be a positive whole number.")
    if produced > order.remaining:
        raise WorkflowProblem(
            f"Job {order.number} has only {order.remaining} units remaining."
        )
    if type(rejected) is not int or not 0 <= rejected <= produced:
        raise WorkflowProblem(
            "Rejected units must be between zero and the produced quantity."
        )
    if rejected == produced and (dispatch or invoice):
        raise WorkflowProblem(
            "Dispatch and billing require at least one accepted unit."
        )
    return Plan(produced, rejected, dispatch, invoice, order.rate)


def order_snapshot(order):
    return {
        "revision": order.revision,
        "produced_before": order.produced,
        "ordered": order.ordered,
        "customer": order.customer_id,
        "product": order.product_id,
        "rate": str(order.rate),
    }


def set_plan(flow, order, plan):
    flow.snapshot = order_snapshot(order) | {
        "produced": plan.produced,
        "rejected": plan.rejected,
        "dispatch": plan.dispatch,
        "invoice": plan.invoice,
    }
    flow.save(update_fields=["snapshot", "version", "updated_at"])
    flow.actions.all().delete()
    WorkflowAction.objects.bulk_create(
        [
            WorkflowAction(
                workflow=flow,
                sequence=index,
                kind=kind,
                depends_on=deps,
                parameters=params,
            )
            for index, (kind, deps, params) in enumerate(plan.actions(), 1)
        ]
    )


@transaction.atomic
def propose(
    member,
    session,
    *,
    job,
    produced,
    rejected,
    dispatch,
    invoice,
    transcript,
    language,
    source,
):
    permit(member, session)
    VoiceSession.objects.select_for_update().get(pk=session.pk)
    if VoiceOrderDraft.objects.filter(
        session=session, status__in=["collecting", "review"]
    ).exists():
        raise WorkflowProblem(
            "Finish or cancel the current work-order draft before preparing a production plan."
        )
    order = WorkOrder.objects.filter(
        organization_id=member.organization_id, number=job
    ).first()
    if order is None:
        raise WorkflowProblem(f"Job {job} was not found.")
    checked_order(order)
    plan = make_plan(order, produced, rejected, dispatch, invoice)
    for prior in WorkflowExecution.objects.select_for_update().filter(
        session=session, status=Status.AWAITING
    ):
        transition(prior, Status.CANCELLED, reason="Superseded by a new proposal")
    flow = WorkflowExecution.objects.create(
        organization_id=member.organization_id,
        user_id=member.user_id,
        session=session,
        order=order,
        transcript=transcript,
        language=language,
        source=source,
    )
    event(
        flow, Status.RECEIVED, transcript=transcript, source=source, language=language
    )
    transition(flow, Status.PARSED, job=job, produced=produced, rejected=rejected)
    set_plan(flow, order, plan)
    transition(
        flow,
        Status.VALIDATED,
        actions=[kind for kind, _, _ in plan.actions()],
        rate=str(plan.rate),
    )
    transition(flow, Status.AWAITING, version=flow.version)
    return flow


@transaction.atomic
def amend(
    member,
    session,
    identifier,
    version,
    *,
    transcript,
    produced=None,
    rejected=None,
    previous_rejected=None,
    dispatch=None,
    invoice=None,
):
    flow = lock_flow(member, session, identifier, version)
    if flow.status != Status.AWAITING:
        raise WorkflowProblem("There is no awaiting proposal to revise.")
    order = checked_order(flow.order)
    check_snapshot(flow, order)
    snap = flow.snapshot
    if previous_rejected is not None and snap["rejected"] != previous_rejected:
        raise WorkflowProblem(
            f"The preview has {snap['rejected']} rejects. Name that quantity or say 'change rejects to six'."
        )
    plan = make_plan(
        order,
        snap["produced"] if produced is None else produced,
        snap["rejected"] if rejected is None else rejected,
        snap["dispatch"] if dispatch is None else dispatch,
        snap["invoice"] if invoice is None else invoice,
    )
    if (
        produced is None
        and rejected is None
        and (dispatch is not None or invoice is not None)
        and (plan.dispatch, plan.invoice) == (snap["dispatch"], snap["invoice"])
    ):
        return flow
    flow.version += 1
    set_plan(flow, order, plan)
    event(
        flow,
        "corrected",
        transcript=transcript,
        version=flow.version,
        produced=plan.produced,
        rejected=plan.rejected,
        dispatch=plan.dispatch,
        invoice=plan.invoice,
    )
    return flow


@transaction.atomic
def cancel(member, session, identifier, version, *, transcript=""):
    flow = lock_flow(member, session, identifier, version)
    if flow.status != Status.CANCELLED:
        transition(flow, Status.CANCELLED, transcript=transcript, version=version)
    return flow


@transaction.atomic
def withdraw_awaiting(member, session, identifier, version, transcript):
    """Invalidate the proposal whose optional actions the speaker just questioned."""
    pending = WorkflowExecution.objects.filter(
        organization_id=member.organization_id,
        user_id=member.user_id,
        session=session,
        status=Status.AWAITING,
    )
    if identifier is not None:
        pending = pending.filter(pk=identifier)
    if not pending.exists():
        return None
    permit(member, session)
    flow = pending.select_for_update().first()
    if flow is None:
        return None
    if identifier is not None and version != flow.version:
        raise WorkflowProblem(
            "That confirmation version is outdated. Review the latest plan."
        )
    transition(
        flow,
        Status.CANCELLED,
        transcript=transcript,
        reason="Action scope requires clarification",
    )
    return flow


def check_snapshot(flow, order):
    for field, value in order_snapshot(order).items():
        if flow.snapshot.get(field) != value:
            raise WorkflowProblem(
                "The work order changed after preview. Ask for a fresh plan."
            )


def validate_actions(flow, plan):
    stored = [(row.kind, row.depends_on, row.parameters) for row in flow.actions.all()]
    # Exact typed chain validation rejects unknown handlers, cycles, missing steps and tampered inputs.
    permitted = plan.actions()
    if stored != permitted or any(kind not in HANDLERS for kind, _, _ in stored):
        raise WorkflowProblem(
            "This plan has invalid actions or dependencies. Ask for a fresh plan."
        )
    return stored


@dataclass
class Execution:
    flow: WorkflowExecution
    order: WorkOrder
    balance: InventoryBalance
    batch: ProductionBatch | None = None
    invoice: Invoice | None = None


def record_production(ctx, params):
    quantity = params["quantity"]
    ctx.batch = ProductionBatch.objects.create(
        order=ctx.order, workflow=ctx.flow, quantity=quantity
    )
    ctx.order.produced += quantity
    ctx.order.revision += 1
    ctx.order.save(update_fields=["produced", "revision"])


def record_quality(ctx, params):
    QualityInspection.objects.create(
        batch=ctx.batch, inspected=ctx.batch.quantity, **params
    )


def movement(ctx, kind, quantity, *, available, reserved):
    result_available = ctx.balance.available + available
    result_reserved = ctx.balance.reserved + reserved
    if min(result_available, result_reserved) < 0:
        raise WorkflowProblem(
            "There is insufficient finished stock for this operation."
        )
    before = {"available": ctx.balance.available, "reserved": ctx.balance.reserved}
    ctx.balance.available = result_available
    ctx.balance.reserved = result_reserved
    ctx.balance.save(update_fields=["available", "reserved", "updated_at"])
    InventoryMovement.objects.create(
        balance=ctx.balance, workflow=ctx.flow, kind=kind, quantity=quantity
    )
    event(
        ctx.flow,
        "stock_movement",
        movement=kind,
        quantity=quantity,
        before=before,
        after={"available": result_available, "reserved": result_reserved},
    )


def receive_inventory(ctx, params):
    qty = params["quantity"]
    movement(ctx, InventoryMovement.Kind.RECEIVE, qty, available=qty, reserved=0)


def reserve_dispatch(ctx, params):
    qty = params["quantity"]
    movement(ctx, InventoryMovement.Kind.RESERVE, qty, available=-qty, reserved=qty)
    DispatchOrder.objects.create(workflow=ctx.flow, order=ctx.order, quantity=qty)


def draft_invoice(ctx, params):
    ctx.invoice = Invoice.objects.create(
        workflow=ctx.flow,
        order=ctx.order,
        customer_name=ctx.order.customer.name,
        subtotal=Decimal(params["total"]),
    )
    InvoiceItem.objects.create(
        invoice=ctx.invoice,
        product_name=ctx.order.product.name,
        quantity=params["quantity"],
        unit_rate=Decimal(params["rate"]),
    )


HANDLERS = {
    Kind.PRODUCTION: record_production,
    Kind.QUALITY: record_quality,
    Kind.INVENTORY: receive_inventory,
    Kind.DISPATCH: reserve_dispatch,
    Kind.INVOICE: draft_invoice,
}


def order_and_balance(flow):
    order = checked_order(
        WorkOrder.objects.select_for_update().get(
            pk=flow.order_id, organization_id=flow.organization_id
        )
    )
    balance = (
        InventoryBalance.objects.select_for_update()
        .filter(product_id=order.product_id)
        .first()
    )
    if balance is None:
        raise WorkflowProblem("Finished stock is not configured for this product.")
    return order, balance


def commit(flow, version, transcript):
    order, balance = order_and_balance(flow)
    check_snapshot(flow, order)
    snap = flow.snapshot
    plan = make_plan(
        order, snap["produced"], snap["rejected"], snap["dispatch"], snap["invoice"]
    )
    actions = validate_actions(flow, plan)
    transition(
        flow,
        Status.EXECUTING,
        version=version,
        confirmation=transcript or "Confirmed with button",
    )
    ctx = Execution(flow, order, balance)
    for kind, _, params in actions:
        HANDLERS[kind](ctx, params)
        event(flow, "action_completed", action=kind, parameters=params)
    flow.result = {
        "job": order.number,
        "produced": ctx.batch.quantity,
        "rejected": plan.rejected,
        "accepted": plan.accepted,
        "reserved": plan.accepted if plan.dispatch else 0,
        "available_stock": balance.available,
        "reserved_stock": balance.reserved,
        "invoice_total": str(ctx.invoice.subtotal if ctx.invoice else Decimal("0.00")),
        "invoice_id": str(ctx.invoice.pk) if ctx.invoice else None,
        "order_produced": order.produced,
        "order_revision": order.revision,
    }
    flow.save(update_fields=["result", "updated_at"])
    transition(
        flow, Status.COMPLETED, before=snap["produced_before"], result=flow.result
    )


def confirm(member, session, identifier, version, *, transcript=""):
    error = None
    with transaction.atomic():
        flow = lock_flow(member, session, identifier, version)
        if flow.status == Status.COMPLETED:
            return flow
        if flow.status != Status.AWAITING:
            raise WorkflowProblem(f"This workflow is {flow.status.replace('_', ' ')}.")
        try:
            with transaction.atomic():
                commit(flow, version, transcript)
        except WorkflowProblem as exc:
            error = exc
        except DatabaseError as exc:
            logger.warning(
                "Workflow transaction failed for %s (%s)",
                identifier,
                type(exc).__name__,
            )
            error = WorkflowProblem(
                "The transaction failed and was rolled back. Submit a fresh preview to retry."
            )
        if error is not None:
            flow.refresh_from_db()
            transition(flow, Status.FAILED, reason=str(error), version=version)
    if error is not None:
        raise error
    return flow


@transaction.atomic
def reverse(member, session, identifier, version, *, transcript=""):
    flow = lock_flow(member, session, identifier, version)
    if flow.status == Status.REVERSED:
        return flow
    if flow.status != Status.COMPLETED:
        raise WorkflowProblem("Only a completed workflow can be reversed.")
    order, balance = order_and_balance(flow)
    result = flow.result
    own_moves = InventoryMovement.objects.filter(balance=balance, workflow=flow)
    final_movement = own_moves.order_by("-pk").first()
    later_movements = (
        final_movement
        and InventoryMovement.objects.filter(
            balance=balance, pk__gt=final_movement.pk
        ).exists()
    )
    if order.revision != result["order_revision"] or later_movements:
        raise WorkflowProblem(
            "Later operations use this order or stock. Reversal is unsafe."
        )
    batch = ProductionBatch.objects.get(workflow=flow)
    dispatch = DispatchOrder.objects.filter(workflow=flow).first()
    invoice = Invoice.objects.filter(workflow=flow).first()
    if (dispatch and dispatch.status != "prepared") or (
        invoice and invoice.status != "draft"
    ):
        raise WorkflowProblem(
            "The associated dispatch or invoice is no longer eligible for reversal."
        )
    event(
        flow,
        "reversal_authorized",
        confirmation=transcript or "Confirmed with button",
        version=version,
    )
    ctx = Execution(flow, order, balance)
    if dispatch:
        movement(
            ctx,
            InventoryMovement.Kind.RELEASE,
            dispatch.quantity,
            available=dispatch.quantity,
            reserved=-dispatch.quantity,
        )
        dispatch.status = "cancelled"
        dispatch.save(update_fields=["status"])
    if result["accepted"]:
        movement(
            ctx,
            InventoryMovement.Kind.REVERSE,
            result["accepted"],
            available=-result["accepted"],
            reserved=0,
        )
    if invoice:
        invoice.status = "void"
        invoice.save(update_fields=["status"])
    batch.reversed_at = timezone.now()
    batch.save(update_fields=["reversed_at"])
    old_produced = order.produced
    order.produced -= batch.quantity
    order.revision += 1
    order.save(update_fields=["produced", "revision"])
    transition(flow, Status.REVERSED, before=old_produced, after=order.produced)
    return flow


def serialize(flow):
    snap = flow.snapshot
    plan = Plan(
        snap["produced"],
        snap["rejected"],
        snap["dispatch"],
        snap["invoice"],
        Decimal(snap["rate"]),
    )
    summary = {
        "job": flow.order.number,
        "produced": plan.produced,
        "rejected": plan.rejected,
        "accepted": plan.accepted,
        "reserved": plan.accepted if plan.dispatch else 0,
        "invoice_total": str(plan.total),
        "rate": snap["rate"],
    }
    if flow.status in {Status.COMPLETED, Status.REVERSED}:
        summary.update(flow.result)
    return summary | {
        "id": str(flow.pk),
        "version": flow.version,
        "status": flow.status,
        "transcript": flow.transcript,
        "order_context": job_details(flow.order),
        "actions": [
            {
                "type": row.kind,
                "label": LABELS.get(row.kind, row.kind),
                "depends_on": row.depends_on,
                "parameters": row.parameters,
            }
            for row in flow.actions.all()
        ],
    }

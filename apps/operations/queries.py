from decimal import Decimal

from django.db.models import Count, F, Q, Sum
from django.utils import timezone

from .models import (
    AuditEvent,
    Customer,
    DispatchOrder,
    InventoryBalance,
    Invoice,
    ProductionBatch,
    QualityInspection,
    WorkflowExecution,
    WorkOrder,
)


def scoped(organization):
    return {
        "orders": WorkOrder.objects.filter(organization=organization),
        "production": ProductionBatch.objects.filter(order__organization=organization),
        "quality": QualityInspection.objects.filter(
            batch__order__organization=organization
        ),
        "inventory": InventoryBalance.objects.filter(
            product__organization=organization
        ),
        "dispatch": DispatchOrder.objects.filter(order__organization=organization),
        "billing": Invoice.objects.filter(order__organization=organization),
        "customers": Customer.objects.filter(organization=organization),
        "audit": AuditEvent.objects.filter(workflow__organization=organization),
    }


def total(queryset, field, default=0):
    return queryset.aggregate(total=Sum(field, default=default))["total"]


def money(value):
    whole, fractional = f"{Decimal(value):.2f}".split(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        pairs = []
        while head:
            pairs.append(head[-2:])
            head = head[:-2]
        whole = ",".join([*reversed(pairs), tail])
    return f"₹{whole}" + (f".{fractional}" if fractional != "00" else "")


def stamp(obj):
    return timezone.localtime(obj.created_at).strftime("%d %b %Y, %H:%M")


def job_details(order):
    return {
        "number": order.number,
        "customer": order.customer.name,
        "product": order.product.name,
        "ordered": order.ordered,
        "produced": order.produced,
        "remaining": order.remaining,
        "rate": str(order.rate),
        "status": order.status,
    }


def snapshot(member):
    org = member.organization
    q = scoped(org)
    job = q["orders"].select_related("customer", "product").order_by("number").first()
    current = q["production"].filter(reversed_at__isnull=True)
    quality = q["quality"].filter(batch__reversed_at__isnull=True)
    orders = q["orders"].aggregate(
        active_orders=Count("pk", filter=Q(produced__lt=F("ordered"))),
        ordered_total=Sum("ordered", default=0),
        open_units=Sum(F("ordered") - F("produced"), default=0),
    )
    drafts = (
        q["billing"]
        .filter(status="draft")
        .aggregate(count=Count("pk"), subtotal=Sum("subtotal", default=Decimal("0.00")))
    )
    summaries = {
        "active_orders": orders["active_orders"],
        "ordered": orders["ordered_total"],
        "open_units": orders["open_units"],
        "produced": total(current, "quantity"),
        "accepted": total(quality, "accepted"),
        "rejected": total(quality, "rejected"),
        "available": total(q["inventory"], "available"),
        "reserved": total(q["inventory"], "reserved"),
        "pending_dispatches": q["dispatch"].filter(status="prepared").count(),
        "invoice_total": str(drafts["subtotal"]),
        "draft_count": drafts["count"],
    }
    return {
        "organization": org.name,
        "role": member.get_role_display(),
        "job": job_details(job) if job else None,
        "summary": summaries,
        "recent": recent_flows(org),
        "sections": sections(q, summaries),
    }


def recent_flows(org):
    return [
        {
            "id": str(w.pk),
            "job": w.order.number,
            "status": w.get_status_display(),
            "created_at": stamp(w),
        }
        for w in WorkflowExecution.objects.filter(organization=org)
        .select_related("order")
        .order_by("-created_at")[:8]
    ]


def table(title, description, columns, rows, links=None):
    result = {
        "title": title,
        "description": description,
        "columns": columns,
        "rows": list(rows),
    }
    if links:
        result["links"] = links
    return result


def sections(q, summary):
    invoices = list(q["billing"].select_related("order").order_by("-created_at")[:30])
    accepted, rejected = summary["accepted"], summary["rejected"]
    inspections = accepted + rejected
    audit = list(
        q["audit"].select_related("workflow__order").order_by("-created_at", "-pk")[:50]
    )
    customers = q["customers"].order_by("name")[:30]
    return {
        "orders": table(
            "Work orders",
            "Ordered quantities and contracted rates.",
            ["Job", "Customer", "Product", "Ordered", "Made", "Rate", "Status"],
            (
                [
                    f"Job {w.number}",
                    w.customer.name,
                    w.product.name,
                    w.ordered,
                    w.produced,
                    money(w.rate),
                    w.status,
                ]
                for w in q["orders"]
                .select_related("customer", "product")
                .order_by("number")[:30]
            ),
        ),
        "production": table(
            "Production",
            "Manufacturing batches posted by confirmed workflows.",
            ["Job", "Units", "Status", "Recorded"],
            (
                [
                    f"Job {b.order.number}",
                    b.quantity,
                    "Reversed" if b.reversed_at else "Recorded",
                    stamp(b),
                ]
                for b in q["production"]
                .select_related("order")
                .order_by("-created_at")[:30]
            ),
        ),
        "quality": table(
            "Quality control",
            "Inspection results remain linked to their production batches.",
            ["Job", "Inspected", "Accepted", "Rejected", "Acceptance", "Outcome"],
            (
                [
                    f"Job {i.batch.order.number}",
                    i.inspected,
                    i.accepted,
                    i.rejected,
                    f"{100 * i.accepted / i.inspected:.1f}%",
                    "Reversed" if i.batch.reversed_at else "Recorded",
                ]
                for i in q["quality"]
                .select_related("batch__order")
                .order_by("-created_at")[:30]
            ),
        ),
        "inventory": table(
            "Inventory",
            "Finished goods balances. Reserved units are allocated to prepared dispatches.",
            ["Product", "SKU", "Available", "Reserved", "Availability"],
            (
                [
                    b.product.name,
                    b.product.sku,
                    b.available,
                    b.reserved,
                    "Low stock" if b.available < 10 else "Available",
                ]
                for b in q["inventory"]
                .select_related("product")
                .order_by("product__name")[:30]
            ),
        ),
        "dispatch": table(
            "Dispatch",
            "Prepared records reserve stock for fulfillment.",
            ["Job", "Customer", "Units", "Status", "Recorded"],
            (
                [
                    f"Job {d.order.number}",
                    d.order.customer.name,
                    d.quantity,
                    d.get_status_display(),
                    stamp(d),
                ]
                for d in q["dispatch"]
                .select_related("order__customer")
                .order_by("-created_at")[:30]
            ),
        ),
        "billing": table(
            "Billing",
            "Drafts use the agreed rate and accepted quantity. They are for review.",
            ["Job", "Customer", "Subtotal", "Status", "Recorded"],
            (
                [
                    f"Job {i.order.number}",
                    i.customer_name,
                    money(i.subtotal),
                    i.get_status_display(),
                    stamp(i),
                ]
                for i in invoices
            ),
            [
                {
                    "label": f"Download Job {i.order.number} {i.status} PDF",
                    "url": f"/billing/drafts/{i.pk}/pdf/",
                }
                for i in invoices
            ],
        ),
        "customers": table(
            "Customers",
            "Fictional customer accounts and their operational activity.",
            ["Customer", "Contact", "Work orders", "Dispatches", "Draft invoices"],
            (
                [
                    c.name,
                    c.contact,
                    q["orders"].filter(customer=c).count(),
                    q["dispatch"].filter(order__customer=c, status="prepared").count(),
                    q["billing"].filter(order__customer=c, status="draft").count(),
                ]
                for c in customers
            ),
        ),
        "analytics": table(
            "Business intelligence",
            "Indicators calculated from active records.",
            ["Indicator", "Value"],
            [
                ["Inspected units", inspections],
                [
                    "Acceptance rate",
                    f"{100 * accepted / inspections:.1f}%"
                    if inspections
                    else "No inspections",
                ],
                ["Available finished units", summary["available"]],
                ["Reserved finished units", summary["reserved"]],
                ["Draft invoice subtotal", money(summary["invoice_total"])],
            ],
        ),
        "audit": table(
            "Audit history",
            "Most recent workflow and execution events.",
            ["Time", "Job", "Workflow", "Event", "Details"],
            (
                [
                    stamp(a),
                    f"Job {a.workflow.order.number}",
                    str(a.workflow_id).split("-")[0],
                    a.kind.replace("_", " ").title(),
                    audit_excerpt(a.details),
                ]
                for a in audit
            ),
        )
        | {
            "group_ids": [str(a.workflow_id) for a in audit],
            "instructions": {str(a.workflow_id): a.workflow.transcript for a in audit},
        },
    }


def audit_excerpt(details):
    for key in ("transcript", "confirmation", "reason", "action", "movement"):
        if key in details:
            return str(details[key])
    if "result" in details:
        result = details["result"]
        return f"{result['produced']} made · {result['accepted']} accepted · {result['reserved']} reserved"
    return ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in details.items())

import uuid

from django.conf import settings
from django.db import models
from django.db.models import F, Q


class Created(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        abstract = True


class Organization(Created):
    name = models.CharField(max_length=120)
    slug = models.SlugField(unique=True)
    demo = models.BooleanField(default=False)


class Membership(models.Model):
    class Role(models.TextChoices):
        OWNER = "owner", "Owner"
        SUPERVISOR = "supervisor", "Supervisor"
        OPERATOR = "operator", "Operator"

    organization = models.ForeignKey(Organization, on_delete=models.CASCADE)
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    role = models.CharField(max_length=16, choices=Role, default=Role.OPERATOR)


class Customer(Created):
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE)
    name = models.CharField(max_length=120)
    contact = models.EmailField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "name"], name="customer_unique_org_name"
            )
        ]


class Product(Created):
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE)
    name = models.CharField(max_length=120)
    sku = models.CharField(max_length=32)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "sku"], name="product_unique_org_sku"
            )
        ]


class WorkOrder(Created):
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE)
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT)
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    number = models.PositiveIntegerField()
    ordered = models.PositiveIntegerField()
    produced = models.PositiveIntegerField(default=0)
    rate = models.DecimalField(max_digits=12, decimal_places=2)
    revision = models.PositiveIntegerField(default=1)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "number"], name="workorder_unique_org_number"
            ),
            models.CheckConstraint(
                condition=Q(ordered__gt=0, produced__lte=F("ordered"), rate__gte=0),
                name="workorder_valid_amounts",
            ),
        ]

    @property
    def remaining(self):
        return self.ordered - self.produced

    @property
    def status(self):
        return (
            "Complete"
            if not self.remaining
            else ("In production" if self.produced else "Open")
        )


class VoiceSession(Created):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)


class VoiceOrderDraft(Created):
    class Status(models.TextChoices):
        COLLECTING = "collecting"
        REVIEW = "review"
        COMPLETED = "completed"
        CANCELLED = "cancelled"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(VoiceSession, on_delete=models.PROTECT)
    status = models.CharField(max_length=12, choices=Status, default=Status.COLLECTING)
    version = models.PositiveIntegerField(default=1)
    values = models.JSONField(default=dict)
    instruction = models.CharField(max_length=2000)
    confirmation = models.CharField(max_length=2000, blank=True)
    order = models.ForeignKey(WorkOrder, null=True, on_delete=models.PROTECT)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["session"],
                condition=Q(status__in=["collecting", "review"]),
                name="one_open_voice_order_per_session",
            )
        ]


class WorkflowExecution(Created):
    class Status(models.TextChoices):
        RECEIVED = "received"
        PARSED = "parsed"
        VALIDATED = "validated"
        AWAITING = "awaiting_confirmation"
        EXECUTING = "executing"
        COMPLETED = "completed"
        FAILED = "failed"
        CANCELLED = "cancelled"
        REVERSED = "reversed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE)
    session = models.ForeignKey(VoiceSession, on_delete=models.PROTECT)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    order = models.ForeignKey(WorkOrder, on_delete=models.PROTECT)
    transcript = models.TextField()
    language = models.CharField(max_length=12)
    source = models.CharField(max_length=12)
    status = models.CharField(max_length=24, choices=Status, default=Status.RECEIVED)
    version = models.PositiveIntegerField(default=1)
    snapshot = models.JSONField(default=dict)
    result = models.JSONField(default=dict)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [models.Index(fields=["organization", "-created_at"])]
        constraints = [
            models.UniqueConstraint(
                fields=["session"],
                condition=Q(status="awaiting_confirmation"),
                name="one_waiting_plan_per_session",
            ),
        ]


class WorkflowAction(models.Model):
    workflow = models.ForeignKey(
        WorkflowExecution, related_name="actions", on_delete=models.CASCADE
    )
    sequence = models.PositiveSmallIntegerField()
    kind = models.CharField(max_length=24)
    depends_on = models.JSONField(default=list)
    parameters = models.JSONField(default=dict)

    class Meta:
        ordering = ["sequence"]
        constraints = [
            models.UniqueConstraint(
                fields=["workflow", "kind"], name="workflow_unique_action_kind"
            ),
            models.UniqueConstraint(
                fields=["workflow", "sequence"], name="workflow_unique_sequence"
            ),
        ]


class ProductionBatch(Created):
    order = models.ForeignKey(WorkOrder, on_delete=models.PROTECT)
    workflow = models.OneToOneField(WorkflowExecution, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField()
    reversed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(quantity__gt=0), name="production_positive_quantity"
            )
        ]


class QualityInspection(Created):
    batch = models.OneToOneField(
        ProductionBatch, related_name="inspection", on_delete=models.PROTECT
    )
    inspected = models.PositiveIntegerField()
    accepted = models.PositiveIntegerField()
    rejected = models.PositiveIntegerField()
    reason = models.CharField(max_length=240, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(inspected__gt=0, inspected=F("accepted") + F("rejected")),
                name="quality_balanced_quantities",
            )
        ]


class InventoryBalance(models.Model):
    product = models.OneToOneField(Product, on_delete=models.PROTECT)
    available = models.PositiveIntegerField(default=0)
    reserved = models.PositiveIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)


class InventoryMovement(Created):
    class Kind(models.TextChoices):
        RECEIVE = "receive"
        RESERVE = "reserve"
        RELEASE = "release"
        REVERSE = "reverse"

    balance = models.ForeignKey(InventoryBalance, on_delete=models.PROTECT)
    workflow = models.ForeignKey(WorkflowExecution, on_delete=models.PROTECT)
    kind = models.CharField(max_length=12, choices=Kind)
    quantity = models.PositiveIntegerField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["workflow", "kind"], name="inventory_one_movement_per_action"
            ),
            models.CheckConstraint(
                condition=Q(quantity__gt=0), name="movement_positive_quantity"
            ),
        ]


class DispatchOrder(Created):
    workflow = models.OneToOneField(WorkflowExecution, on_delete=models.PROTECT)
    order = models.ForeignKey(WorkOrder, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField()
    status = models.CharField(
        max_length=12,
        choices=[("prepared", "Prepared"), ("cancelled", "Cancelled")],
        default="prepared",
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(quantity__gt=0), name="dispatch_positive_quantity"
            )
        ]


class Invoice(Created):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workflow = models.OneToOneField(WorkflowExecution, on_delete=models.PROTECT)
    order = models.ForeignKey(WorkOrder, on_delete=models.PROTECT)
    customer_name = models.CharField(max_length=120)
    subtotal = models.DecimalField(max_digits=18, decimal_places=2)
    status = models.CharField(
        max_length=12, choices=[("draft", "Draft"), ("void", "Void")], default="draft"
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(subtotal__gte=0), name="invoice_nonnegative_subtotal"
            )
        ]


class InvoiceItem(models.Model):
    invoice = models.ForeignKey(Invoice, on_delete=models.PROTECT, related_name="items")
    product_name = models.CharField(max_length=120)
    quantity = models.PositiveIntegerField()
    unit_rate = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(quantity__gt=0, unit_rate__gte=0),
                name="invoice_item_valid_values",
            )
        ]


class AuditEvent(Created):
    workflow = models.ForeignKey(
        WorkflowExecution, related_name="events", on_delete=models.PROTECT
    )
    kind = models.CharField(max_length=32)
    details = models.JSONField(default=dict)

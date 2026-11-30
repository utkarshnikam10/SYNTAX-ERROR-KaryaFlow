import uuid
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import transaction

from .models import (
    Customer,
    InventoryBalance,
    Membership,
    Organization,
    Product,
    WorkOrder,
)


@transaction.atomic
def seed_orders(organization):
    examples = (
        (
            104,
            "NayaForge Equipments",
            "orders@nayaforge.example",
            "FB-42",
            "Flanged bearing housing",
            100,
            "250.00",
        ),
        (
            218,
            "Meera Pump Works",
            "orders@meerapump.example",
            "PS-18",
            "Pump shaft sleeve",
            160,
            "145.50",
        ),
        (
            307,
            "Deccan Machine Tools",
            "orders@deccan.example",
            "MB-07",
            "Motor mounting bracket",
            60,
            "325.00",
        ),
    )
    existing = set(
        WorkOrder.objects.filter(
            organization=organization, number__in=[row[0] for row in examples]
        ).values_list("number", flat=True)
    )
    for number, name, email, sku, part, quantity, rate in examples:
        if number in existing:
            continue
        customer, _ = Customer.objects.get_or_create(
            organization=organization, name=name, defaults={"contact": email}
        )
        product, _ = Product.objects.get_or_create(
            organization=organization, sku=sku, defaults={"name": part}
        )
        InventoryBalance.objects.get_or_create(product=product)
        WorkOrder.objects.get_or_create(
            organization=organization,
            number=number,
            defaults={
                "customer": customer,
                "product": product,
                "ordered": quantity,
                "rate": Decimal(rate),
            },
        )


@transaction.atomic
def create_demo_membership():
    token = uuid.uuid4().hex
    organization = Organization.objects.create(
        name="Rivaan Works", slug=f"demo-{token}", demo=True
    )
    user = get_user_model().objects.create_user(username=f"demo-{token}")
    membership = Membership.objects.create(
        organization=organization, user=user, role=Membership.Role.SUPERVISOR
    )
    seed_orders(organization)
    return membership

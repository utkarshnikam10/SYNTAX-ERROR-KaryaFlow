from decimal import Decimal

import pytest

from apps.operations.demo import create_demo_membership
from apps.operations.forms import OrderForm
from apps.operations.models import (
    InventoryBalance,
    Membership,
    Product,
    WorkOrder,
)

pytestmark = pytest.mark.django_db


@pytest.fixture
def member():
    return create_demo_membership()


def payload(member):
    base = WorkOrder.objects.get(organization=member.organization, number=104)
    return {
        "number": "105",
        "customer": str(base.customer_id),
        "product": str(base.product_id),
        "ordered": "120",
        "rate": "217.35",
    }


def test_new_order_uses_scoped_catalogue_and_agreed_rate(member):
    values = payload(member)
    # A newly catalogued product must be usable through the execution engine.
    product = Product.objects.create(
        organization=member.organization, name="Bearing ring", sku="BR-88"
    )
    form = OrderForm(member.organization, values | {"product": str(product.pk)})
    assert form.is_valid(), form.errors
    order = form.persist(member)
    assert order.organization_id == member.organization_id
    assert order.number == 105
    assert order.remaining == 120
    assert order.rate == Decimal("217.35")
    assert InventoryBalance.objects.get(product=product).available == 0


def test_foreign_catalogue_is_rejected(member):
    other = create_demo_membership()
    form = OrderForm(member.organization, payload(other))
    assert not form.is_valid()
    assert set(form.errors) == {"customer", "product"}


@pytest.mark.parametrize(
    "changes",
    [
        {"rate": "-1"},
        {"rate": "30.777"},
        {"number": "0"},
        {"ordered": "0"},
        {"ordered": "3.5"},
        {"ordered": "2147483648"},
    ],
)
def test_invalid_order_data_does_not_create_records(member, changes):
    orders = WorkOrder.objects.filter(organization=member.organization)
    before = orders.count()
    form = OrderForm(member.organization, payload(member) | changes)
    assert not form.is_valid()
    assert set(changes) <= set(form.errors)
    assert orders.count() == before


def test_operator_cannot_create_a_work_order(member):
    member.role = Membership.Role.OPERATOR
    member.save(update_fields=["role"])
    form = OrderForm(member.organization, payload(member))
    assert form.is_valid()
    with pytest.raises(ValueError, match="supervisor"):
        form.persist(member)

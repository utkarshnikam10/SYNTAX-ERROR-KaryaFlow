from django import forms
from django.db import transaction

from .models import Customer, InventoryBalance, Membership, Product, WorkOrder


class OrderForm(forms.Form):
    number = forms.IntegerField(min_value=1, max_value=9999, label="Job number")
    customer = forms.ModelChoiceField(queryset=Customer.objects.none())
    product = forms.ModelChoiceField(queryset=Product.objects.none())
    ordered = forms.IntegerField(
        min_value=1, max_value=1_000_000, label="Ordered units"
    )
    rate = forms.DecimalField(
        min_value=0, max_digits=12, decimal_places=2, label="Agreed rate (INR)"
    )

    def __init__(self, organization, *args, order=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.organization = organization
        self.order = order
        self.fields["customer"].queryset = Customer.objects.filter(
            organization=organization
        )
        self.fields["product"].queryset = Product.objects.filter(
            organization=organization
        )
        self.fields["customer"].label_from_instance = lambda item: item.name
        self.fields["product"].label_from_instance = lambda item: (
            f"{item.sku} · {item.name}"
        )
        if order:
            self.initial.update(
                number=order.number,
                customer=order.customer_id,
                product=order.product_id,
                ordered=order.ordered,
                rate=order.rate,
            )
            for field in ("number", "customer", "product"):
                self.fields[field].disabled = True

    @transaction.atomic
    def persist(self, member):
        authorized = (
            Membership.objects.select_for_update()
            .filter(
                pk=member.pk,
                organization=self.organization,
                user_id=member.user_id,
                role__in=(Membership.Role.OWNER, Membership.Role.SUPERVISOR),
            )
            .first()
        )
        if not authorized:
            raise ValueError("A supervisor or owner must manage work orders.")
        values = self.cleaned_data
        if self.order is None:
            order = WorkOrder.objects.create(organization=self.organization, **values)
            InventoryBalance.objects.get_or_create(product=order.product)
            return order
        order = WorkOrder.objects.select_for_update().get(
            pk=self.order.pk, organization=self.organization
        )
        if values["ordered"] < order.produced:
            raise ValueError(f"The job already has {order.produced} produced units.")
        if (values["ordered"], values["rate"]) != (order.ordered, order.rate):
            order.ordered, order.rate = values["ordered"], values["rate"]
            order.revision += 1
            order.save(update_fields=["ordered", "rate", "revision"])
        return order

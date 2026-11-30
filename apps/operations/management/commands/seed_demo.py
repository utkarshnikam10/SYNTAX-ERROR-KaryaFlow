from django.core.management.base import BaseCommand
from django.db import transaction

from apps.operations.demo import seed_orders
from apps.operations.models import Organization


class Command(BaseCommand):
    help = "Seed the local demonstration catalogue without changing existing records."

    @transaction.atomic
    def handle(self, *args, **options):
        demo, _ = Organization.objects.get_or_create(
            slug="demo-catalogue", defaults={"name": "Rivaan Works", "demo": True}
        )
        seed_orders(demo)
        self.stdout.write(self.style.SUCCESS("Demo catalogue ready."))

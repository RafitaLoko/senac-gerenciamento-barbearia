from decimal import Decimal

from django.db import migrations


DEFAULT_SERVICES = (
    ("Corte", Decimal("30.00"), "Corte de cabelo."),
    ("Barba", Decimal("20.00"), "Aparar e modelar a barba."),
    ("Sobrancelha", Decimal("10.00"), "Design de sobrancelha."),
    (
        "Conjunto (corte, barba e sobrancelha)",
        Decimal("60.00"),
        "Corte, barba e sobrancelha.",
    ),
    ("Limpeza de pele", Decimal("25.00"), "Limpeza de pele."),
    ("Platinado/Luzes", Decimal("150.00"), "Platinado ou luzes."),
)


def add_default_services(apps, schema_editor):
    Service = apps.get_model("app", "Service")
    database = schema_editor.connection.alias

    for name, price, description in DEFAULT_SERVICES:
        service, created = Service.objects.using(database).get_or_create(
            name=name,
            defaults={
                "price": price,
                "description": description,
                "duration_minutes": 30,
                "active": True,
            },
        )
        if not created and service.price != price:
            service.price = price
            service.save(using=database, update_fields=["price"])


class Migration(migrations.Migration):
    dependencies = [
        ("app", "0002_service_alter_visitor_id_appointment"),
    ]

    operations = [
        migrations.RunPython(add_default_services, migrations.RunPython.noop),
    ]

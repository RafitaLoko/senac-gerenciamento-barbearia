from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("app", "0004_service_professionals_appointment_professional"),
    ]

    operations = [
        migrations.RemoveField(
            model_name="service",
            name="professionals",
        ),
        migrations.RemoveField(
            model_name="appointment",
            name="professional",
        ),
    ]

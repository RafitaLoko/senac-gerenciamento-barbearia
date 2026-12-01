from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("app", "0003_default_services"),
    ]

    operations = [
        migrations.AddField(
            model_name="service",
            name="professionals",
            field=models.ManyToManyField(
                blank=True,
                related_name="services",
                to=settings.AUTH_USER_MODEL,
                verbose_name="Profissionais",
            ),
        ),
        migrations.AddField(
            model_name="appointment",
            name="professional",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="professional_appointments",
                to=settings.AUTH_USER_MODEL,
                verbose_name="Profissional",
            ),
        ),
    ]

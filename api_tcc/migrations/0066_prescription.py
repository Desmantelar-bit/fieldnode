from django.db import migrations, models
import django.db.models.deletion
import uuid


class Migration(migrations.Migration):
    dependencies = [("api_tcc", "0065_linksample")]

    operations = [
        migrations.CreateModel(
            name="Prescription",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("schema_version", models.CharField(default="prescription.v2", max_length=40)),
                ("status", models.CharField(max_length=40)),
                ("payload", models.JSONField(default=dict)),
                ("payload_hash", models.CharField(max_length=64, unique=True)),
                ("composition_version", models.CharField(max_length=80)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("decision", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name="prescription", to="api_tcc.decision")),
                ("machine", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="prescriptions", to="api_tcc.machine")),
                ("organization", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="prescriptions", to="api_tcc.organization")),
            ],
            options={"ordering": ["-created_at"], "indexes": [models.Index(fields=["organization", "machine", "-created_at"], name="api_tcc_pre_organiz_6ca5a1_idx")]},
        ),
    ]

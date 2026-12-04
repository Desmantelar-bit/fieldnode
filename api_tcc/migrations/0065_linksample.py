from django.db import migrations, models
import django.db.models.deletion
import uuid


class Migration(migrations.Migration):
    dependencies = [("api_tcc", "0064_alter_decision_status")]

    operations = [
        migrations.CreateModel(
            name="LinkSample",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("device_id", models.CharField(db_index=True, max_length=100)),
                ("link_type", models.CharField(max_length=32)),
                ("link_id", models.CharField(max_length=100)),
                ("observed_status", models.CharField(choices=[("ACTIVE", "Ativo"), ("DEGRADED", "Degradado"), ("INACTIVE", "Inativo"), ("UNKNOWN", "Desconhecido")], default="UNKNOWN", max_length=12)),
                ("observed_at", models.DateTimeField(db_index=True)),
                ("last_contact_at", models.DateTimeField(blank=True, null=True)),
                ("latency_ms", models.FloatField(blank=True, null=True)),
                ("backlog_count", models.PositiveIntegerField(blank=True, null=True)),
                ("rssi_dbm", models.FloatField(blank=True, null=True)),
                ("snr_db", models.FloatField(blank=True, null=True)),
                ("per_percent", models.FloatField(blank=True, null=True)),
                ("latitude", models.FloatField(blank=True, null=True)),
                ("longitude", models.FloatField(blank=True, null=True)),
                ("measurement_source", models.CharField(max_length=50)),
                ("measurement_status", models.CharField(choices=[("MEASURED", "Medido"), ("CALCULATED", "Calculado"), ("SIMULATED", "Simulado"), ("UNAVAILABLE", "Indisponível")], default="UNAVAILABLE", max_length=16)),
                ("sample_id", models.CharField(max_length=100, unique=True)),
                ("metadata", models.JSONField(blank=True, default=dict)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("machine", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="link_samples", to="api_tcc.machine")),
                ("organization", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="link_samples", to="api_tcc.organization")),
            ],
            options={"ordering": ["-observed_at", "-created_at"], "indexes": [models.Index(fields=["organization", "machine", "link_type", "link_id", "-observed_at"], name="api_tcc_lin_organiz_d668f7_idx"), models.Index(fields=["organization", "observed_at"], name="api_tcc_lin_organiz_1ac8b4_idx")]},
        ),
    ]

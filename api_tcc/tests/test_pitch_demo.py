from io import StringIO

from django.core.management import call_command
from django.test import TestCase

from api_tcc.models import (
    LeituraTelemetria,
    Machine,
    MachineSpec,
    MaintenanceRecord,
    Modelo,
    Marca,
    Organization,
)


class PreparePitchDemoTest(TestCase):
    def setUp(self):
        self.organization = Organization.objects.create(nome="Demo")
        brand = Marca.objects.create(nome="CASE")
        model = Modelo.objects.create(nome="TC5000", marca=brand)
        self.machines = [
            Machine.objects.create(
                external_code=f"COLH-{index:02d}",
                organization=self.organization,
                modelo=model,
                is_demo=True,
            )
            for index in range(1, 11)
        ]

    def test_prepares_marked_profiles_maintenance_and_ingested_readings(self):
        call_command("prepare_pitch_demo", stdout=StringIO())
        call_command("prepare_pitch_demo", stdout=StringIO())

        self.assertEqual(MachineSpec.objects.filter(machine__in=self.machines).count(), 10)
        self.assertEqual(
            MachineSpec.objects.filter(machine__in=self.machines, origem="simulado").count(),
            10,
        )
        self.assertEqual(MaintenanceRecord.objects.filter(machine__in=self.machines).count(), 10)
        self.assertEqual(
            MaintenanceRecord.objects.filter(machine__in=self.machines, origem="simulado").count(),
            10,
        )
        self.assertEqual(LeituraTelemetria.objects.filter(machine__in=self.machines).count(), 20)
        self.assertEqual(
            LeituraTelemetria.objects.filter(
                machine__in=self.machines,
                data_origin="simulado",
                source="simulador",
            ).count(),
            20,
        )

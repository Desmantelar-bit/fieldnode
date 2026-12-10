import time
import uuid
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from api_tcc.models import Machine, MachineSpec, MaintenanceRecord
from api_tcc.services.telemetria import registrar_leitura


DEMO_CODES = tuple(f"COLH-{number:02d}" for number in range(1, 11))


class Command(BaseCommand):
    help = "Prepara dados explicitamente simulados para a frota COLH de demonstração."

    def add_arguments(self, parser):
        parser.add_argument(
            "--stream",
            action="store_true",
            help="Continua publicando leituras simuladas até o processo ser interrompido.",
        )
        parser.add_argument(
            "--interval",
            type=float,
            default=5,
            help="Intervalo entre ciclos em segundos no modo --stream (1 a 60).",
        )

    def handle(self, *args, **options):
        interval = options["interval"]
        if options["stream"] and not 1 <= interval <= 60:
            raise CommandError("--interval deve ficar entre 1 e 60 segundos.")

        machines = list(
            Machine.objects.filter(
                organization__nome="Demo",
                is_demo=True,
                ativo=True,
                external_code__in=DEMO_CODES,
            )
            .select_related("modelo", "colheitadeira__modelo")
            .order_by("external_code")
        )
        found = {machine.external_code for machine in machines}
        missing = sorted(set(DEMO_CODES) - found)
        if missing:
            raise CommandError(
                "A frota demo esperada não está completa; faltam: " + ", ".join(missing)
            )

        profiles_created, maintenance_created = self._prepare_context(machines)
        self.stdout.write(
            f"Contexto simulado: {profiles_created} perfis e "
            f"{maintenance_created} manutenções criados."
        )
        self.stdout.write(
            self.style.WARNING(
                "As leituras deste comando são SIMULADAS e não representam sensores físicos."
            )
        )

        cycle = 0
        while True:
            self._publish_cycle(machines, cycle)
            cycle += 1
            if not options["stream"]:
                break
            time.sleep(interval)

    def _prepare_context(self, machines):
        profiles_created = 0
        maintenance_created = 0
        today = timezone.localdate()

        for index, machine in enumerate(machines):
            model_name = ""
            if machine.modelo_id:
                model_name = machine.modelo.nome
            elif machine.colheitadeira_id and machine.colheitadeira.modelo_id:
                model_name = machine.colheitadeira.modelo.nome

            spec, created = MachineSpec.objects.get_or_create(
                machine=machine,
                defaults={
                    "modelo": model_name,
                    "horas_motor": Decimal("1300.00") + Decimal(index * 175),
                    "origem": "simulado",
                },
            )
            profiles_created += int(created)

            registration_id = f"PITCH-DEMO-{machine.external_code}"
            if not machine.maintenance_records.exists():
                hours_at_service = (
                    spec.horas_motor - Decimal(55 + (index % 4) * 5)
                    if spec.horas_motor is not None
                    else None
                )
                record = MaintenanceRecord(
                    machine=machine,
                    registro_id=registration_id,
                    data=today - timedelta(days=20 + index * 2),
                    tipo="Revisão programada (demonstração)",
                    horas_motor=hours_at_service,
                    observacao="Registro sintético para demonstração; não representa serviço realizado.",
                    origem="simulado",
                )
                record.full_clean()
                record.save()
                maintenance_created += 1

        return profiles_created, maintenance_created

    def _publish_cycle(self, machines, cycle):
        for index, machine in enumerate(machines):
            payload = {
                "maquina_id": machine.external_code,
                "device_id": machine.external_code,
                "message_id": str(uuid.uuid4()),
                "temperatura": 72.0 + index * 0.75 + cycle % 3 * 0.2,
                "vibracao": 0.3 + index * 0.025 + cycle % 3 * 0.01,
                "vibracao_unit": "indice_0_10",
                "rpm": 1650 + index * 35 + cycle % 3 * 5,
                "timestamp": timezone.now().isoformat(),
                "time_source": "gateway",
                "source": "simulador",
                "transport": "http",
                "manufacturer": "fieldnode_simulator_v1",
                "schema_version": "1.0",
            }
            result, detail = registrar_leitura(payload)
            if result != "criado":
                raise CommandError(
                    f"Falha ao simular telemetria de {machine.external_code}: {result} {detail}"
                )

        self.stdout.write(
            f"Ciclo {cycle + 1}: {len(machines)} leituras identificadas como simuladas."
        )

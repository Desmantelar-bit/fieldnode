from pathlib import Path
from django.core.management.base import BaseCommand, CommandError
from ml.registry.lifecycle import LifecycleRegistry


class Command(BaseCommand):
    help = "Reverte o campeão para a versão anterior registrada."

    def add_arguments(self, parser):
        parser.add_argument("nome")
        parser.add_argument("--motivo", required=True)
        parser.add_argument("--registry", default="media/models/lifecycle.json")

    def handle(self, *args, **options):
        try:
            model = LifecycleRegistry(Path(options["registry"])).rollback(options["nome"], motivo=options["motivo"])
        except (KeyError, ValueError) as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(self.style.SUCCESS(f"rollback registrado: {model.key}; gateway=SINCRONIZACAO_PENDENTE"))

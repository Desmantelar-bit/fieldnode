from pathlib import Path
from django.core.management.base import BaseCommand, CommandError
from ml.registry.lifecycle import LifecycleRegistry, PromotionStatus


class Command(BaseCommand):
    help = "Executa o gate D-39 e promove uma versão registrada."

    def add_arguments(self, parser):
        parser.add_argument("key")
        parser.add_argument("--evaluation", required=True, help="JSON com evidência do conjunto de avaliação")
        parser.add_argument("--registry", default="media/models/lifecycle.json")
        parser.add_argument("--reason", default="gate D-39")

    def handle(self, *args, **options):
        import json
        registry = LifecycleRegistry(Path(options["registry"]))
        try:
            result = registry.promote(options["key"], dados_teste=json.loads(options["evaluation"]), reason=options["reason"])
        except (KeyError, ValueError, json.JSONDecodeError) as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(json.dumps({"status": result.status, "motivos": result.motivos}, ensure_ascii=False))
        if result.status != PromotionStatus.APROVADO:
            raise CommandError(f"gate não aprovado: {', '.join(result.motivos)}")

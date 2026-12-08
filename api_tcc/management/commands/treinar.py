"""Treino reproduzível de um detector simples, sem promoção automática."""
from pathlib import Path
import csv
import hashlib
import json
import joblib
from django.core.management.base import BaseCommand, CommandError
from sklearn.ensemble import IsolationForest
from ml.registry.lifecycle import LifecycleRegistry, ModelVersion, sha256_artifact


class Command(BaseCommand):
    help = "Treina e registra um modelo em estado treinado; não promove."

    def add_arguments(self, parser):
        parser.add_argument("nome")
        parser.add_argument("dataset", type=Path)
        parser.add_argument("--versao", required=True)
        parser.add_argument("--features", default="temperatura,vibracao,rpm")
        parser.add_argument("--seed", type=int, default=42)
        parser.add_argument("--registry", default="media/models/lifecycle.json")
        parser.add_argument("--artefatos", default="media/models")

    def handle(self, *args, **options):
        features = tuple(x.strip() for x in options["features"].split(",") if x.strip())
        try:
            with options["dataset"].open(newline="", encoding="utf-8") as stream:
                rows = list(csv.DictReader(stream))
            values = [[float(row[name]) for name in features] for row in rows]
        except (OSError, KeyError, ValueError) as exc:
            raise CommandError(f"dataset inválido: {exc}") from exc
        if len(values) < 2:
            raise CommandError("dataset precisa de ao menos duas linhas")
        model = IsolationForest(random_state=options["seed"], contamination="auto").fit(values)
        artifact_dir = Path(options["artefatos"]) / f"{options['nome']}-{options['versao']}"
        artifact_dir.mkdir(parents=True, exist_ok=True)
        artifact = artifact_dir / "model.joblib"
        joblib.dump(model, artifact)
        dataset_hash = hashlib.sha256(options["dataset"].read_bytes()).hexdigest()
        version = ModelVersion(
            nome=options["nome"], versao=options["versao"], dataset_hash=dataset_hash,
            feature_spec={"version": "runtime-v1", "features": list(features)}, metricas={"n_amostras": len(values)},
            assinatura=None, artifact_uri=str(artifact), artifact_hash=sha256_artifact(artifact),
            training_config={"seed": options["seed"], "algorithm": "IsolationForest"}, created_by="management command",
        )
        try:
            LifecycleRegistry(Path(options["registry"])).register(version, reason="treino reproduzível")
        except ValueError as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(json.dumps({"key": version.key, "estado": version.estado, "artifact_hash": version.artifact_hash}, ensure_ascii=False))

"""Persistência local dos artefatos de detecção de anomalias."""

from __future__ import annotations

import re
import hashlib
import base64
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
from django.conf import settings


class ModelNotFoundError(FileNotFoundError):
    """Não existe artefato persistido para a máquina informada."""


class ModelArtifactError(RuntimeError):
    """O artefato existe, mas não pôde ser carregado ou não é válido."""


class ModelMissing(ModelNotFoundError):
    """NÃ£o hÃ¡ um pacote ativo no gateway."""


class ModelInvalid(ModelArtifactError):
    """O pacote ativo falhou em validaÃ§Ã£o."""


class ModelRegistry:
    _filename_pattern = re.compile(r"^anomaly_(?P<machine>.+)_(?P<timestamp>\d{8}T\d{12}Z)\.pkl$")

    @property
    def models_dir(self) -> Path:
        directory = Path(settings.BASE_DIR) / "media" / "models"
        directory.mkdir(parents=True, exist_ok=True)
        return directory

    @property
    def active_manifest(self) -> Path:
        return self.models_dir / "active.json"

    @staticmethod
    def _signed_payload(meta: dict[str, Any], artifact_hash: str) -> bytes:
        protected = {key: value for key, value in meta.items() if key != "sig"}
        protected["artifact_hash"] = artifact_hash
        return json.dumps(protected, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")

    @classmethod
    def verify_signature(cls, artifact: Path, meta: dict[str, Any], public_key: str | None = None) -> None:
        """Valida Ed25519 antes de desserializar o artefato."""
        try:
            from cryptography.exceptions import InvalidSignature
            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        except ImportError as exc:
            raise ModelInvalid("verificador Ed25519 indisponÃ­vel") from exc
        key_text = str(public_key or os.environ.get("FIELDNODE_MODEL_PUBLIC_KEY", "")).strip()
        signature_text = str(meta.get("sig", "")).strip()
        if not key_text or not signature_text:
            raise ModelInvalid("assinatura ou chave pÃºblica ausente")
        artifact_hash = hashlib.sha256(artifact.read_bytes()).hexdigest()
        if str(meta.get("artifact_hash", "")) != artifact_hash:
            raise ModelInvalid("hash do artefato divergente")
        try:
            key = Ed25519PublicKey.from_public_bytes(base64.b64decode(key_text, validate=True))
            key.verify(base64.b64decode(signature_text, validate=True), cls._signed_payload(meta, artifact_hash))
        except (ValueError, TypeError, InvalidSignature) as exc:
            raise ModelInvalid("assinatura Ed25519 invÃ¡lida") from exc

    def activate(self, model_dir: str | Path, *, public_key: str | None = None) -> tuple[Any, dict[str, Any]]:
        """Valida e torna ativo um pacote local com troca atÃ´mica do manifesto."""
        package = Path(model_dir).resolve()
        root = self.models_dir.resolve()
        if root not in package.parents or package == root:
            raise ModelInvalid("pacote fora do diretÃ³rio de modelos")
        meta_path, artifact = package / "meta.json", package / "model.bin"
        if not meta_path.is_file() or not artifact.is_file():
            raise ModelMissing("pacote de modelo incompleto")
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ModelInvalid("meta.json invÃ¡lido") from exc
        if not isinstance(meta, dict) or not meta.get("model_id") or not meta.get("feature_spec"):
            raise ModelInvalid("metadados obrigatÃ³rios ausentes")
        from api_tcc.services.anomaly_detection import FEATURE_SPEC_VERSION
        if meta["feature_spec"] != FEATURE_SPEC_VERSION:
            raise ModelInvalid("feature_spec incompatÃ­vel")
        self.verify_signature(artifact, meta, public_key)
        try:
            payload = joblib.load(artifact)
        except Exception as exc:
            raise ModelInvalid("artefato nÃ£o pÃ´de ser carregado") from exc
        if not isinstance(payload, dict) or "model" not in payload:
            raise ModelInvalid("estrutura do artefato invÃ¡lida")
        manifest = {"model_dir": str(package), "model_id": meta["model_id"], "version": meta.get("model_version")}
        fd, temporary = tempfile.mkstemp(dir=self.models_dir, prefix="active-", suffix=".json")
        os.close(fd)
        try:
            Path(temporary).write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
            os.replace(temporary, self.active_manifest)
        finally:
            Path(temporary).unlink(missing_ok=True)
        return payload["model"], meta

    def active(self, *, public_key: str | None = None) -> tuple[Any, dict[str, Any]]:
        if not self.active_manifest.is_file():
            raise ModelMissing("nenhum modelo ativo")
        try:
            manifest = json.loads(self.active_manifest.read_text(encoding="utf-8"))
            package = Path(manifest["model_dir"])
        except (OSError, json.JSONDecodeError, KeyError, TypeError) as exc:
            raise ModelInvalid("manifesto ativo invÃ¡lido") from exc
        return self.activate(package, public_key=public_key)

    @staticmethod
    def _machine_token(machine_id: str) -> str:
        token = str(machine_id).strip()
        if not token or token in {".", ".."} or "/" in token or "\\" in token:
            raise ValueError("machine_id inválido para resolução do artefato")
        return re.sub(r"[^A-Za-z0-9_.-]", "_", token)

    def get_model_path(self, machine_id: str, regime: str | None = None) -> Path | None:
        token = self._machine_token(machine_id)
        if regime:
            token = self._machine_token(f"{token}__{regime}")
        candidates = []
        for path in self.models_dir.glob(f"anomaly_{token}_*.pkl"):
            match = self._filename_pattern.match(path.name)
            if match and (match.group("machine") == token or match.group("machine").startswith(token + "__")):
                candidates.append(path)
        return max(candidates, key=lambda path: path.name) if candidates else None

    def save_model(self, machine_id: str, model: Any, metadata: dict[str, Any]) -> Path:
        token = self._machine_token(machine_id)
        if metadata.get("regime"):
            token = self._machine_token(f"{token}__{metadata['regime']}")
        trained_at = str(metadata.get("treinado_em", ""))
        if not trained_at:
            raise ValueError("metadata.treinado_em é obrigatório")
        try:
            iso_value = trained_at[:-1] + "+00:00" if trained_at.endswith("Z") else trained_at
            timestamp = datetime.fromisoformat(iso_value).astimezone(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        except ValueError as exc:
            raise ValueError("metadata.treinado_em deve ser um timestamp ISO-8601") from exc
        path = self.models_dir / f"anomaly_{token}_{timestamp}.pkl"
        if path.exists():
            raise FileExistsError(f"artefato já existe: {path.name}")
        payload = {"model": model, "metadata": metadata}
        artifact_hash = self._model_hash(model)
        metadata["artifact_hash"] = artifact_hash
        metadata["artifact_path"] = str(path)
        joblib.dump(payload, path)
        return path

    def load_latest_model(self, machine_id: str, regime: str | None = None) -> tuple[Any, dict[str, Any]]:
        path = self.get_model_path(machine_id, regime=regime)
        if path is None:
            raise ModelNotFoundError(f"nenhum modelo encontrado para {machine_id}")
        try:
            payload = joblib.load(path)
        except Exception as exc:
            raise ModelArtifactError(f"não foi possível carregar {path.name}") from exc
        if not isinstance(payload, dict) or not isinstance(payload.get("metadata"), dict) or "model" not in payload:
            raise ModelArtifactError(f"estrutura inválida no artefato {path.name}")
        metadata = payload["metadata"]
        expected_hash = metadata.get("artifact_hash")
        actual_hash = self._model_hash(payload["model"])
        if expected_hash and expected_hash != actual_hash:
            raise ModelArtifactError(f"hash divergente no artefato {path.name}")
        return payload["model"], payload["metadata"]

    @staticmethod
    def _model_hash(model: Any) -> str:
        return hashlib.sha256(joblib.hash(model.get_params(deep=True)).encode("utf-8")).hexdigest()

    def load_model(self, machine_id: str, regime: str | None = None) -> tuple[Any, dict[str, Any]] | None:
        try:
            return self.load_latest_model(machine_id, regime=regime)
        except ModelNotFoundError:
            return None


registry = ModelRegistry()

"""Contrato e análise de medições de rádio.

O módulo trabalha somente com observações fornecidas pelo operador ou pelo
rádio. Não estima RSSI, SNR ou alcance a partir da distância.
"""

from __future__ import annotations

import csv
import io
import math
from collections import defaultdict
from dataclasses import dataclass, field
from statistics import mean
from typing import Any, Iterable


REQUIRED_COLUMNS = {
    "campaign_id", "measurement_id", "device_id", "origin_device_id",
    "destination_device_id", "observed_at", "origin_latitude",
    "origin_longitude", "destination_latitude", "destination_longitude",
    "distance_m", "distance_method", "environment_type", "weather",
    "sf", "bandwidth_hz", "antenna_height_m", "rssi_dbm", "snr_db",
    "packets_transmitted", "packets_received", "packets_lost",
    "reception_state", "data_origin", "schema_version", "operator_notes",
}
ENVIRONMENTS = {"campo_aberto", "canavial", "atras_construcao", "galpao"}
RECEPTION_STATES = {"recebido", "intermitente", "perdido", "invalido"}
ORIGINS = {"sintetico", "medido"}


@dataclass(frozen=True)
class RadioMeasurement:
    campaign_id: str
    measurement_id: str
    device_id: str
    origin_device_id: str
    destination_device_id: str
    observed_at: str
    origin_latitude: float | None
    origin_longitude: float | None
    destination_latitude: float | None
    destination_longitude: float | None
    distance_m: float | None
    distance_method: str
    environment_type: str
    weather: str
    sf: int
    bandwidth_hz: int
    antenna_height_m: float
    rssi_dbm: float | None
    snr_db: float | None
    packets_transmitted: int
    packets_received: int
    packets_lost: int
    reception_state: str
    data_origin: str
    schema_version: str
    operator_notes: str = ""
    duplicate_packets: int = 0
    invalid_packets: int = 0
    ack_lost: int = 0
    repeated_point_id: str = ""


@dataclass
class ImportReport:
    accepted: list[RadioMeasurement] = field(default_factory=list)
    rejected: list[dict[str, str]] = field(default_factory=list)


def _optional_float(value: str, field_name: str) -> float | None:
    if value.strip() == "":
        return None
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{field_name}: valor não finito")
    return result


def _number(row: dict[str, str], name: str, integer: bool = False) -> float | int:
    value = row[name].strip()
    if value == "":
        raise ValueError(f"{name}: obrigatório")
    return int(value) if integer else float(value)


def _parse(row: dict[str, str]) -> RadioMeasurement:
    origin_lat = _optional_float(row["origin_latitude"], "origin_latitude")
    origin_lon = _optional_float(row["origin_longitude"], "origin_longitude")
    dest_lat = _optional_float(row["destination_latitude"], "destination_latitude")
    dest_lon = _optional_float(row["destination_longitude"], "destination_longitude")
    for name, value, low, high in (
        ("origin_latitude", origin_lat, -90, 90), ("destination_latitude", dest_lat, -90, 90),
        ("origin_longitude", origin_lon, -180, 180), ("destination_longitude", dest_lon, -180, 180),
    ):
        if value is not None and not low <= value <= high:
            raise ValueError(f"{name}: fora do intervalo permitido")
    distance = _optional_float(row["distance_m"], "distance_m")
    if distance is not None and distance < 0:
        raise ValueError("distance_m: não pode ser negativa")
    sf = int(_number(row, "sf", True))
    if not 5 <= sf <= 12:
        raise ValueError("sf: esperado entre 5 e 12")
    bandwidth = int(_number(row, "bandwidth_hz", True))
    if bandwidth <= 0:
        raise ValueError("bandwidth_hz: deve ser positivo")
    height = float(_number(row, "antenna_height_m"))
    if height <= 0:
        raise ValueError("antenna_height_m: deve ser positiva")
    transmitted = int(_number(row, "packets_transmitted", True))
    received = int(_number(row, "packets_received", True))
    lost = int(_number(row, "packets_lost", True))
    if min(transmitted, received, lost) < 0 or received > transmitted or lost != transmitted - received:
        raise ValueError("contagem de pacotes inconsistente")
    if row["environment_type"] not in ENVIRONMENTS:
        raise ValueError("environment_type desconhecido")
    if row["reception_state"] not in RECEPTION_STATES:
        raise ValueError("reception_state desconhecido")
    if row["data_origin"] not in ORIGINS:
        raise ValueError("data_origin deve ser medido ou sintetico")
    rssi = _optional_float(row["rssi_dbm"], "rssi_dbm")
    snr = _optional_float(row["snr_db"], "snr_db")
    if rssi is not None and not -200 <= rssi <= 50:
        raise ValueError("rssi_dbm: fora do intervalo plausível")
    if snr is not None and not -50 <= snr <= 50:
        raise ValueError("snr_db: fora do intervalo plausível")
    return RadioMeasurement(
        campaign_id=row["campaign_id"].strip(), measurement_id=row["measurement_id"].strip(),
        device_id=row["device_id"].strip(), origin_device_id=row["origin_device_id"].strip(),
        destination_device_id=row["destination_device_id"].strip(), observed_at=row["observed_at"].strip(),
        origin_latitude=origin_lat, origin_longitude=origin_lon, destination_latitude=dest_lat,
        destination_longitude=dest_lon, distance_m=distance, distance_method=row["distance_method"].strip(),
        environment_type=row["environment_type"], weather=row["weather"].strip(), sf=sf,
        bandwidth_hz=bandwidth, antenna_height_m=height, rssi_dbm=rssi, snr_db=snr,
        packets_transmitted=transmitted, packets_received=received, packets_lost=lost,
        reception_state=row["reception_state"], data_origin=row["data_origin"],
        schema_version=row["schema_version"].strip(), operator_notes=row.get("operator_notes", "").strip(),
        duplicate_packets=int(row.get("duplicate_packets", 0) or 0),
        invalid_packets=int(row.get("invalid_packets", 0) or 0),
        ack_lost=int(row.get("ack_lost", 0) or 0), repeated_point_id=row.get("repeated_point_id", "").strip(),
    )


def import_csv(text: str) -> ImportReport:
    reader = csv.DictReader(io.StringIO(text))
    headers = set(reader.fieldnames or [])
    missing = sorted(REQUIRED_COLUMNS - headers)
    report = ImportReport()
    if missing:
        report.rejected.append({"row": "header", "reason": f"cabeçalhos ausentes: {', '.join(missing)}"})
        return report
    seen: set[tuple[str, str]] = set()
    for line, row in enumerate(reader, start=2):
        try:
            item = _parse({key: value or "" for key, value in row.items()})
            identity = (item.campaign_id, item.measurement_id)
            if not all((item.campaign_id, item.measurement_id, item.device_id, item.origin_device_id,
                        item.destination_device_id, item.observed_at)):
                raise ValueError("identificação obrigatória ausente")
            if identity in seen:
                raise ValueError("measurement_id duplicado na campanha")
            seen.add(identity)
            report.accepted.append(item)
        except (TypeError, ValueError, KeyError) as exc:
            report.rejected.append({"row": str(line), "reason": str(exc)})
    return report


def packet_error_rate(transmitted: int, received: int) -> float | None:
    """PER observado; retorna None quando não houve transmissões."""
    if transmitted < 0 or received < 0 or received > transmitted:
        raise ValueError("contagem de pacotes inválida")
    return None if transmitted == 0 else (transmitted - received) / transmitted * 100


def analyze(measurements: Iterable[RadioMeasurement]) -> dict[str, Any]:
    items = list(measurements)
    groups: dict[tuple[str, int, float], list[RadioMeasurement]] = defaultdict(list)
    for item in items:
        groups[(item.environment_type, item.sf, item.antenna_height_m)].append(item)
    grouped = []
    for key, rows in sorted(groups.items()):
        distances = [r.distance_m for r in rows if r.distance_m is not None]
        rssi = [r.rssi_dbm for r in rows if r.rssi_dbm is not None]
        snr = [r.snr_db for r in rows if r.snr_db is not None]
        grouped.append({
            "environment_type": key[0], "sf": key[1], "antenna_height_m": key[2],
            "observations": len(rows), "max_observed_distance_m": max(distances) if distances else None,
            "rssi_mean_dbm": mean(rssi) if rssi else None, "snr_mean_db": mean(snr) if snr else None,
            "per_by_distance": [
                {"distance_m": r.distance_m, "per_percent": packet_error_rate(r.packets_transmitted, r.packets_received)}
                for r in sorted(rows, key=lambda x: (x.distance_m is None, x.distance_m or 0))
            ],
            "usable_range_status": "PENDENTE_DE_LIMIAR_DE_QUALIDADE",
        })
    return {"observations": len(items), "synthetic": sum(r.data_origin == "sintetico" for r in items),
            "measured": sum(r.data_origin == "medido" for r in items), "groups": grouped,
            "physical_range_claim": "NÃO MEDIDO SEM DADOS DE CAMPO"}

from datetime import timedelta

from django.db import IntegrityError
from django.core.exceptions import ValidationError
from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from api_tcc.models import LinkSample
from api_tcc.permissions import get_machines_for_request, get_machine_for_request, user_can_access_machine


STALE_AFTER = timedelta(minutes=5)


def _state(sample, now):
    if sample is None:
        return LinkSample.Status.UNKNOWN
    if sample.observed_at < now - STALE_AFTER:
        return "STALE"
    return sample.observed_status


def _serialize(sample, now):
    return {
        "machine_id": sample.machine.external_code,
        "device_id": sample.device_id,
        "link_type": sample.link_type,
        "link_id": sample.link_id,
        "observed_status": _state(sample, now),
        "last_contact_at": sample.last_contact_at,
        "observed_at": sample.observed_at,
        "latency_ms": sample.latency_ms,
        "backlog_count": sample.backlog_count,
        "rssi_dbm": sample.rssi_dbm,
        "snr_db": sample.snr_db,
        "per_percent": sample.per_percent,
        "latitude": sample.latitude,
        "longitude": sample.longitude,
        "measurement_source": sample.measurement_source,
        "measurement_status": sample.measurement_status,
        "sample_id": sample.sample_id,
    }


class LinkSampleListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = LinkSample.objects.select_related("machine").filter(machine__in=get_machines_for_request(request))
        if machine_id := request.query_params.get("machine_id"):
            machine = get_machine_for_request(request, machine_id)
            qs = qs.filter(machine=machine) if machine else qs.none()
        if link_type := request.query_params.get("link_type"):
            qs = qs.filter(link_type=link_type)
        if source := request.query_params.get("source"):
            qs = qs.filter(measurement_source=source)
        limit = min(max(int(request.query_params.get("limit", 200)), 1), 500)
        now = timezone.now()
        return Response({"results": [_serialize(item, now) for item in qs[:limit]], "limit": limit})

    def post(self, request):
        data = request.data
        machine = get_machine_for_request(request, data.get("machine_id"))
        if machine is None:
            return Response({"detail": "Máquina inexistente ou sem acesso."}, status=404)
        if not user_can_access_machine(request.user, machine, write=True):
            return Response({"detail": "Sem permissão para registrar amostras nesta máquina."}, status=403)
        required = ("device_id", "link_type", "link_id", "observed_at", "measurement_source", "sample_id")
        missing = [name for name in required if data.get(name) in (None, "")]
        if missing:
            return Response({"detail": "Campos obrigatórios ausentes.", "fields": missing}, status=400)
        try:
            sample = LinkSample.objects.create(
                organization=machine.organization, machine=machine,
                device_id=str(data["device_id"]), link_type=str(data["link_type"]), link_id=str(data["link_id"]),
                observed_status=data.get("observed_status", LinkSample.Status.UNKNOWN), observed_at=data["observed_at"],
                last_contact_at=data.get("last_contact_at"), latency_ms=data.get("latency_ms"), backlog_count=data.get("backlog_count"),
                rssi_dbm=data.get("rssi_dbm"), snr_db=data.get("snr_db"), per_percent=data.get("per_percent"),
                latitude=data.get("latitude"), longitude=data.get("longitude"), measurement_source=str(data["measurement_source"]),
                measurement_status=data.get("measurement_status", LinkSample.MeasurementStatus.UNAVAILABLE), sample_id=str(data["sample_id"]),
                metadata=data.get("metadata") or {},
            )
        except (IntegrityError, ValidationError) as exc:
            if isinstance(exc, ValidationError) and "sample_id" not in exc.message_dict:
                return Response({"detail": "Amostra inválida.", "fields": exc.message_dict}, status=400)
            return Response({"detail": "sample_id já registrado."}, status=409)
        return Response(_serialize(sample, timezone.now()), status=201)

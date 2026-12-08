from rest_framework.response import Response
from rest_framework.views import APIView

from api_tcc.models import Decision, LeituraTelemetria
from api_tcc.permissions import IsAuthenticatedOrPublicDemo, request_can_access_machine
from api_tcc.services.consequence import avaliar
from api_tcc.services.whatif import cenarios


class WhatIfView(APIView):
    permission_classes = [IsAuthenticatedOrPublicDemo]

    def get(self, request, decision_id):
        decision = Decision.objects.select_related("machine", "machine__spec", "event").filter(pk=decision_id).first()
        if not decision or not request_can_access_machine(request, decision.machine):
            return Response({"detail": "decisao nao encontrada"}, status=404)
        limit = decision.machine.spec.limites_json.get("temperatura", {}).get("critico") if hasattr(decision.machine, "spec") else None
        if limit is None:
            return Response({"status": "sem_estimativa_confiavel", "motivo": "limite critico nao cadastrado", "cenarios": []})
        readings = LeituraTelemetria.objects.filter(machine=decision.machine, temperatura__isnull=False).exclude(timestamp__isnull=True).order_by("timestamp", "id")[:64]
        series = [(item.timestamp.timestamp(), item.temperatura) for item in readings]
        consequence = avaliar(decision.event).as_dict() if decision.event_id else {}
        result = cenarios(series, float(limit), consequence)
        result["decision_id"] = str(decision.pk)
        result["limite"] = float(limit)
        return Response(result)

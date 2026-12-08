from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from api_tcc.models import Decision, Prescription
from api_tcc.permissions import IsAuthenticatedOrPublicDemo, request_can_access_machine, user_can_access_machine
from api_tcc.services.prescricao_v2 import compor_prescricao_v2, persistir_prescricao_v2


class PrescriptionV2View(APIView):
    """GET compõe uma prévia; POST registra o snapshot histórico explicitamente."""

    permission_classes = [IsAuthenticatedOrPublicDemo]

    def get(self, request, decision_id):
        decision = Decision.objects.select_related("machine", "event").filter(pk=decision_id).first()
        if decision is None or not request_can_access_machine(request, decision.machine):
            return Response({"detail": "Decision não encontrada."}, status=status.HTTP_404_NOT_FOUND)
        saved = Prescription.objects.filter(decision=decision).first()
        return Response(saved.payload if saved else compor_prescricao_v2(decision))

    def post(self, request, decision_id):
        decision = Decision.objects.select_related("machine", "event").filter(pk=decision_id).first()
        if decision is None or not request_can_access_machine(request, decision.machine) or not user_can_access_machine(request.user, decision.machine, write=True):
            return Response({"detail": "Decision não encontrada."}, status=status.HTTP_404_NOT_FOUND)
        try:
            snapshot = persistir_prescricao_v2(decision)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)
        return Response(snapshot.payload, status=status.HTTP_201_CREATED)

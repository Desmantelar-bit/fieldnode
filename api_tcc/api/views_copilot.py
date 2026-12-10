from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from rest_framework.views import APIView

from api_tcc.copilot.agent import answer
from api_tcc.copilot.llm_local import ProviderManager
from api_tcc.models import Proposal, Membership, LabeledWindow
from api_tcc.permissions import get_machine_for_request, get_machines_for_user
from api_tcc.services.feedback_metrics import build_feedback_curve, queryset_rows


class CopilotView(APIView):
    permission_classes = [IsAuthenticated]

    provider_manager = ProviderManager()

    def post(self, request):
        question = request.data.get("question") if isinstance(request.data, dict) else None
        if not isinstance(question, str) or not question.strip() or len(question) > 2000:
            return Response({"detail": "pergunta inválida"}, status=status.HTTP_400_BAD_REQUEST)
        machine_id = request.data.get("machine_id") if isinstance(request.data, dict) else None
        machine = None
        if machine_id is not None:
            if not isinstance(machine_id, str) or not machine_id.strip() or len(machine_id) > 100:
                return Response({"detail": "máquina inválida"}, status=status.HTTP_400_BAD_REQUEST)
            machine = get_machine_for_request(request, machine_id)
            if machine is None:
                return Response({"detail": "máquina não disponível para este usuário"}, status=status.HTTP_404_NOT_FOUND)
        try:
            return Response(answer(request.user, question, machine=machine, provider_manager=self.provider_manager))
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)


class CopilotProposalApproveView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, proposal_id):
        proposal = Proposal.objects.filter(pk=proposal_id, entity__startswith="COPILOT_", status=Proposal.Status.PENDENTE).first()
        if proposal is None:
            return Response({"detail": "proposta não encontrada"}, status=status.HTTP_404_NOT_FOUND)
        if not Membership.objects.filter(user=request.user, organization_id=proposal.payload.get("organization_id"), role="admin").exists():
            return Response({"detail": "aprovação exige papel admin"}, status=status.HTTP_403_FORBIDDEN)
        payload = dict(proposal.payload); payload["approved_by"] = request.user.id
        proposal.payload = payload; proposal.status = Proposal.Status.ACEITA; proposal.save(update_fields=["payload", "status"])
        return Response({"proposal_id": str(proposal.id), "status": proposal.status})


class FeedbackCurveView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        rows = queryset_rows(LabeledWindow.objects.filter(machine__in=get_machines_for_user(request.user)).select_related("machine", "decision"))
        curve = build_feedback_curve(rows)
        return Response({"curve": curve, "rounds": len(curve), "criterion": "4 rodadas reais", "real_data": True, "operationally_complete": len(curve) >= 4})

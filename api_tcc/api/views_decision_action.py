from django.db import IntegrityError, transaction
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from api_tcc.api.serializers import DecisionActionSerializer, DecisionSerializer
from api_tcc.models import AuditLog, Decision, IdempotencyKey, Reevaluation, WorkOrder
from api_tcc.permissions import IsAuthenticatedOrPublicDemo, request_can_access_machine, user_can_access_machine
from api_tcc.services.decisions import aplicar_acao_decision
from api_tcc.services.audit import record as audit_record
from api_tcc.services.workorders import approve as approve_decision
from api_tcc.services.domain_changes import canonical_hash


def _work_order_payload(decision):
    try:
        order = decision.work_order
    except WorkOrder.DoesNotExist:
        order = None
    if order is None:
        return None
    try:
        reevaluation = order.reevaluation
    except Reevaluation.DoesNotExist:
        reevaluation = None
    return {
        "id": str(order.id), "status": order.status, "titulo": order.titulo,
        "descricao": order.descricao, "prioridade": order.prioridade,
        "prazo": order.prazo, "concluida_em": order.concluida_em,
        "reevaluation": None if reevaluation is None else {
            "resultado": reevaluation.resultado,
            "motivo_insuficiencia": reevaluation.motivo_insuficiencia,
            "leituras_antes": reevaluation.leituras_antes,
            "leituras_depois": reevaluation.leituras_depois,
            "metricas": reevaluation.metricas,
            "regra": reevaluation.regra,
            "executada_em": reevaluation.executada_em,
        },
    }





class DecisionActionView(APIView):
    """
    GET /api/decisions/<id>/   — consulta detalhes da Decision
    PATCH /api/decisions/<id>/ — registra acao humana sobre uma Decision
    """

    permission_classes = [IsAuthenticatedOrPublicDemo]

    def get(self, request, decision_id):
        try:
            decision = (
                Decision.objects
                .select_related(
                    "machine",
                    "machine__modelo",
                    "machine__colheitadeira__modelo",
                    "event",
                    "decidido_por",
                )
                .get(id=decision_id)
            )
        except Decision.DoesNotExist:
            return Response(
                {"status": "erro", "detalhe": "Decision nao encontrada"},
                status=status.HTTP_404_NOT_FOUND,
            )

        if not request_can_access_machine(request, decision.machine):
            return Response(
                {"status": "erro", "detalhe": "Decision nao disponivel para este usuario"},
                status=status.HTTP_404_NOT_FOUND,
            )

        payload = DecisionSerializer(decision, context={"request": request}).data
        payload["work_order"] = _work_order_payload(decision)
        payload["historico"] = list(
            AuditLog.objects.filter(
                object_type="api_tcc.decision", object_id=str(decision.id),
                action__startswith="decision.", result="allowed",
            ).select_related("actor").order_by("created_at").values(
                "action", "created_at", "actor__username", "metadata",
            )
        )
        for item in payload["historico"]:
            item["ator"] = item.pop("actor__username")
            item["quando"] = item.pop("created_at")
        return Response(payload, status=status.HTTP_200_OK)

    def patch(self, request, decision_id):
        serializer = DecisionActionSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        idempotency_key = request.headers.get("Idempotency-Key", "").strip()
        request_hash = canonical_hash({"decision_id": str(decision_id), "body": request.data})
        if idempotency_key:
            prior = IdempotencyKey.objects.filter(key=idempotency_key).first()
            if prior is not None:
                if prior.actor_id != request.user.id or prior.request_hash != request_hash:
                    return Response({"status": "erro", "detalhe": "Idempotency-Key ja usada para outra operacao."}, status=status.HTTP_409_CONFLICT)
                if prior.response_status == 102:
                    return Response({"status": "processando", "detalhe": "Operacao idempotente ainda esta sendo processada."}, status=status.HTTP_409_CONFLICT)
                return Response(prior.response_payload, status=prior.response_status)

        novo_status = serializer.validated_data["status"]
        outcome_fornecido = "outcome_texto" in serializer.validated_data
        outcome_texto = serializer.validated_data.get("outcome_texto")
        motivo_rejeicao = serializer.validated_data.get("motivo_rejeicao")

        try:
            with transaction.atomic():
                decision = Decision.objects.select_for_update().get(id=decision_id)
                if not request_can_access_machine(request, decision.machine):
                    return Response(
                        {"status": "erro", "detalhe": "Decision nao encontrada"},
                        status=status.HTTP_404_NOT_FOUND,
                    )
                if not user_can_access_machine(request.user, decision.machine, write=True):
                    return Response(
                        {"status": "erro", "detalhe": "sem permissao para esta machine"},
                        status=status.HTTP_403_FORBIDDEN,
                    )
                before_state = {
                    "status": decision.status,
                    "decidido_por_id": decision.decidido_por_id,
                    "decidido_em": decision.decidido_em,
                    "outcome_texto": decision.outcome_texto,
                }
                if novo_status == Decision.Status.APROVADA:
                    work_order = approve_decision(
                        decision,
                        request.user,
                        responsavel_tipo=serializer.validated_data.get("responsavel_tipo"),
                        responsavel_id=serializer.validated_data.get("responsavel_id"),
                        prazo=serializer.validated_data.get("prazo"),
                        request=request,
                    )
                    # Refresh decision to get updated decidido_por, decidido_em
                    decision.refresh_from_db()
                else:
                    aplicar_acao_decision(
                        decision,
                        usuario=request.user,
                        novo_status=novo_status,
                        outcome_texto_fornecido=outcome_fornecido,
                        outcome_texto=outcome_texto,
                        motivo_rejeicao=motivo_rejeicao,
                    )
                decision_action = {
                    Decision.Status.APROVADA: "decision.approve",
                    Decision.Status.REJEITADA: "decision.reject",
                    Decision.Status.EXECUTADA: "decision.execute",
                }.get(novo_status, f"decision.{novo_status.lower()}")
                if novo_status != Decision.Status.APROVADA:
                    audit_record(
                        decision_action, decision, request,
                        before=before_state,
                        after={"status": decision.status, "decidido_por_id": decision.decidido_por_id,
                               "decidido_em": decision.decidido_em, "outcome_texto": decision.outcome_texto,
                               "motivo_rejeicao": decision.motivo_rejeicao},
                    )
        except Decision.DoesNotExist:
            return Response(
                {"status": "erro", "detalhe": "Decision nao encontrada"},
                status=status.HTTP_404_NOT_FOUND,
            )
        except ValueError as exc:
            return Response(
                {"status": "erro", "detalhe": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except PermissionError as exc:
            return Response({"status": "erro", "detalhe": str(exc)}, status=status.HTTP_403_FORBIDDEN)

        payload = DecisionSerializer(decision, context={"request": request}).data
        if novo_status == Decision.Status.APROVADA:
            payload["work_order_id"] = str(work_order.id)
            payload["work_order"] = _work_order_payload(work_order.decision)
        else:
            payload["work_order"] = _work_order_payload(decision)
        if idempotency_key:
            try:
                IdempotencyKey.objects.create(
                    key=idempotency_key,
                    actor=request.user,
                    request_hash=request_hash,
                    response_status=status.HTTP_200_OK,
                    response_payload=payload,
                )
            except IntegrityError:
                prior = IdempotencyKey.objects.get(key=idempotency_key)
                return Response(prior.response_payload, status=prior.response_status)
        return Response(payload, status=status.HTTP_200_OK)

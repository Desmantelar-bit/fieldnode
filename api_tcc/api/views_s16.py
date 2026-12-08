import hashlib
from django.core.files.uploadedfile import UploadedFile
from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.parsers import JSONParser, MultiPartParser, FormParser
from rest_framework.response import Response
from rest_framework.views import APIView

from api_tcc.models import ChecklistRun, ChecklistStepExecution, Evidence, Part, StockItem, WorkOrder, Organization, Membership, Reevaluation
from api_tcc.permissions import IsAuthenticatedOrPublicDemo, request_can_access_machine, user_can_access_machine
from api_tcc.services.checklist import complete_step, get_or_create_run
from api_tcc.services.estoque import reserve_work_order
from api_tcc.services.reevaluation import reevaluate_work_order, report_human_result
from api_tcc.services.reincidence import detect_reincidence
from api_tcc.scheduler.optimizer import otimizar
from api_tcc.services.chain import append as append_chain


def _step_payload(step):
    return {"id": str(step.id), "step_id": step.step_id, "step_order": step.step_order, "definition": step.definition, "status": step.status, "observation": step.observation, "duration_seconds": step.duration_seconds, "measurements": [{"id": str(item.id), "field": item.field, "value": str(item.value), "unit": item.unit, "measured_at": item.measured_at, "expected_min": item.expected_min, "expected_max": item.expected_max, "result_status": item.result_status, "justification": item.justification} for item in step.measurements.all()], "evidence_count": step.evidences.count()}


def _run_payload(run):
    return {"id": str(run.id), "work_order_id": str(run.work_order_id), "status": run.status, "sync_status": run.sync_status, "playbook": {"id": run.playbook_id, "version": run.playbook_version, "hash": run.playbook_hash}, "steps": [_step_payload(step) for step in run.steps.prefetch_related("measurements", "evidences").all()]}


class ChecklistRunView(APIView):
    permission_classes = [IsAuthenticatedOrPublicDemo]

    def _order(self, request, work_order_id):
        order = WorkOrder.objects.select_related("machine", "decision").filter(pk=work_order_id).first()
        return order if order and request_can_access_machine(request, order.machine) else None

    def get(self, request, work_order_id):
        order = self._order(request, work_order_id)
        if not order:
            return Response({"detail": "OS não encontrada."}, status=status.HTTP_404_NOT_FOUND)
        try:
            run = order.checklist_run
        except ChecklistRun.DoesNotExist:
            run = None
        if not run:
            return Response({"detail": "Checklist ainda não iniciado."}, status=status.HTTP_404_NOT_FOUND)
        return Response(_run_payload(run))

    def post(self, request, work_order_id):
        order = self._order(request, work_order_id)
        if not order or not user_can_access_machine(request.user, order.machine, write=True):
            return Response({"detail": "OS não encontrada."}, status=status.HTTP_404_NOT_FOUND)
        run = get_or_create_run(order, request.user, str(request.data.get("device_id", "")))
        if run.status == ChecklistRun.Status.NAO_INICIADO:
            run.status, run.started_at = ChecklistRun.Status.EM_EXECUCAO, timezone.now()
            run.save(update_fields=["status", "started_at", "updated_at"])
        return Response(_run_payload(run), status=status.HTTP_201_CREATED)


class ChecklistStepView(APIView):
    permission_classes = [IsAuthenticatedOrPublicDemo]

    def patch(self, request, step_id):
        step = ChecklistStepExecution.objects.select_related("checklist_run__machine").filter(pk=step_id).first()
        if not step or not request_can_access_machine(request, step.checklist_run.machine) or not user_can_access_machine(request.user, step.checklist_run.machine, write=True):
            return Response({"detail": "Passo não encontrado."}, status=status.HTTP_404_NOT_FOUND)
        try:
            complete_step(step, request.data, request.user)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(_step_payload(step))


class EvidenceView(APIView):
    permission_classes = [IsAuthenticatedOrPublicDemo]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def post(self, request, step_id):
        step = ChecklistStepExecution.objects.select_related("checklist_run__machine").filter(pk=step_id).first()
        if not step or not request_can_access_machine(request, step.checklist_run.machine) or not user_can_access_machine(request.user, step.checklist_run.machine, write=True):
            return Response({"detail": "Passo não encontrado."}, status=status.HTTP_404_NOT_FOUND)
        uploaded = request.FILES.get("file")
        if not isinstance(uploaded, UploadedFile):
            return Response({"detail": "Arquivo de evidência é obrigatório."}, status=status.HTTP_400_BAD_REQUEST)
        digest = hashlib.sha256()
        for chunk in uploaded.chunks():
            digest.update(chunk)
        evidence, created = Evidence.objects.get_or_create(step_execution=step, file_hash=digest.hexdigest(), defaults={"checklist_run": step.checklist_run, "evidence_type": request.data.get("evidence_type", "FOTO"), "file": uploaded, "mime_type": uploaded.content_type or "application/octet-stream", "file_size": uploaded.size, "storage_reference": uploaded.name, "captured_at": request.data.get("captured_at") or timezone.now(), "captured_by": request.user, "device_id": request.data.get("device_id", ""), "sync_status": "SINCRONIZADO", "metadata": {"source": request.data.get("source", "camera")}})
        if created:
            append_chain("Evidence", evidence.pk, {"step_execution_id": str(step.pk), "file_hash": evidence.file_hash, "mime_type": evidence.mime_type, "file_size": evidence.file_size, "captured_at": evidence.captured_at})
        return Response({"id": str(evidence.id), "created": created, "file_hash": evidence.file_hash, "sync_status": evidence.sync_status}, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


class WorkOrderReserveView(APIView):
    permission_classes = [IsAuthenticatedOrPublicDemo]

    def post(self, request, work_order_id):
        order = WorkOrder.objects.select_related("machine", "decision").filter(pk=work_order_id).first()
        if not order or not request_can_access_machine(request, order.machine) or not user_can_access_machine(request.user, order.machine, write=True):
            return Response({"detail": "OS não encontrada."}, status=status.HTTP_404_NOT_FOUND)
        result = reserve_work_order(order, request.user)
        return Response(result, status=status.HTTP_200_OK)


class StockView(APIView):
    permission_classes = [IsAuthenticatedOrPublicDemo]

    def _organization(self, request):
        ident = request.query_params.get("organization_id") or request.data.get("organization_id")
        return Organization.objects.filter(pk=ident, membership__user=request.user).first() if ident else None

    def get(self, request):
        organization = self._organization(request)
        if not organization:
            return Response({"detail": "organization_id é obrigatório e deve pertencer ao usuário."}, status=status.HTTP_403_FORBIDDEN)
        parts = Part.objects.filter(organization=organization).prefetch_related("stock_items").order_by("sku")
        return Response({"results": [{"id": str(part.id), "sku": part.sku, "name": part.name, "unit": part.unit, "active": part.active, "stock": [{"id": str(item.id), "location": item.location, "quantity_on_hand": str(item.quantity_on_hand), "quantity_reserved": str(item.quantity_reserved), "quantity_available": str(item.available_quantity), "ultima_contagem": item.ultima_contagem} for item in part.stock_items.all()]} for part in parts]})

    def post(self, request):
        organization = self._organization(request)
        if not organization or not Membership.objects.filter(user=request.user, organization=organization, role__in={"admin", "member"}).exists():
            return Response({"detail": "sem permissão para este estoque."}, status=status.HTTP_403_FORBIDDEN)
        sku, name, unit = str(request.data.get("sku", "")).strip(), str(request.data.get("name", "")).strip(), str(request.data.get("unit", "")).strip()
        if not sku or not name or not unit:
            return Response({"detail": "sku, name e unit são obrigatórios."}, status=status.HTTP_400_BAD_REQUEST)
        part, _ = Part.objects.get_or_create(organization=organization, sku=sku, defaults={"name": name, "unit": unit, "description": str(request.data.get("description", ""))})
        item = StockItem.objects.create(organization=organization, part=part, location=str(request.data.get("location", "")).strip(), quantity_on_hand=request.data.get("quantity_on_hand", 0), ultima_contagem=request.data.get("ultima_contagem") or None)
        return Response({"part_id": str(part.id), "stock_item_id": str(item.id)}, status=status.HTTP_201_CREATED)


class WorkOrderReevaluationView(APIView):
    permission_classes = [IsAuthenticatedOrPublicDemo]

    def post(self, request, work_order_id):
        order = WorkOrder.objects.select_related("machine", "machine__organization", "decision").filter(pk=work_order_id).first()
        if not order or not request_can_access_machine(request, order.machine):
            return Response({"detail": "OS não encontrada."}, status=status.HTTP_404_NOT_FOUND)
        record = reevaluate_work_order(order)
        reincidence = detect_reincidence(order)
        if request.data.get("resultado_informado"):
            report_human_result(record, result=str(request.data["resultado_informado"]), user=request.user, observation=str(request.data.get("observacao", "")))
        return Response({"id": str(record.pk), "resultado_telemetria": record.resultado_telemetria, "resultado_informado": record.resultado_informado, "estado_consolidado": record.estado_consolidado, "telemetria": record.evidencia_telemetria, "reincidence_id": str(reincidence.pk) if reincidence else None})


class OptimizedScheduleView(APIView):
    permission_classes = [IsAuthenticatedOrPublicDemo]

    def post(self, request):
        organization_id = str(request.data.get("organization_id", ""))
        if not Organization.objects.filter(pk=organization_id, membership__user=request.user).exists():
            return Response({"detail": "organization_id é obrigatório e deve pertencer ao usuário."}, status=status.HTTP_403_FORBIDDEN)
        raw_jobs = request.data.get("jobs")
        if not isinstance(raw_jobs, list):
            return Response({"detail": "jobs deve ser uma lista do contrato canônico."}, status=status.HTTP_400_BAD_REQUEST)
        if any(str(item.get("organization_id", "")) != organization_id for item in raw_jobs if isinstance(item, dict)):
            return Response({"detail": "todos os jobs devem pertencer à organização solicitante."}, status=status.HTTP_403_FORBIDDEN)
        result = otimizar(raw_jobs, availability=request.data.get("availability", {}), stock=request.data.get("stock", {}), H=int(request.data.get("horizon", 7 * 48)))
        return Response({"status": result.status, "agenda": list(result.agenda), "excluded": list(result.excluded), "objective": result.objective, "input_hash": result.input_hash, "solver": result.solver, "approval_required": True, "proposal_state": "PROPOSTA_PENDENTE_APROVACAO"})

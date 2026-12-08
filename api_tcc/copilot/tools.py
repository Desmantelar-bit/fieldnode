"""Ferramentas do copiloto: leitura autorizada e propostas não executáveis."""
from __future__ import annotations

from uuid import UUID

from api_tcc.models import Decision, Event, Machine, MachineDataHealth, Proposal
from api_tcc.permissions import get_machines_for_user
from api_tcc.services.assistant_tools import execute_tool as execute_legacy_tool
from api_tcc.services.hlc import clock


READ_TOOLS = {"maquinas_criticas", "explicar_decisao", "saude_maquina", "eventos_recentes", "buscar_playbook"}
WRITE_TOOLS = {"propor_os", "propor_adiamento"}
TOOL_SCHEMAS = {name: {"limit"} if name in {"maquinas_criticas", "eventos_recentes"} else {"id"} if name in {"explicar_decisao", "saude_maquina"} else {"question"} if name == "buscar_playbook" else {"machine_id", "reason"} for name in READ_TOOLS | WRITE_TOOLS}


def _machine(user, machine_id):
    try:
        ident = UUID(str(machine_id))
    except (TypeError, ValueError):
        ident = None
    qs = get_machines_for_user(user)
    return qs.filter(id=ident).first() if ident else qs.filter(external_code=str(machine_id).strip().upper()).first()


def _proposal(user, kind, arguments, sources):
    machine = _machine(user, arguments.get("machine_id"))
    if machine is None:
        return {"mensagem": "Máquina não encontrada.", "citacoes": []}
    l, c, node = clock().now()
    item = Proposal.objects.create(entity=f"COPILOT_{kind.upper()}", entity_id=str(machine.id), source_node=node, change_hlc_l=l, change_hlc_c=c, payload={"organization_id": str(machine.organization_id), "requested_by": user.id, "machine_id": str(machine.id), "reason": str(arguments.get("reason", ""))[:2000], "sources": sources, "status": "PENDENTE"})
    return {"proposal_id": str(item.id), "status": "PENDENTE", "mensagem": "Proposta criada e aguardando aprovação humana.", "citacoes": sources}


def execute(user, name: str, arguments: dict, *, sources=None):
    if name not in READ_TOOLS | WRITE_TOOLS or not isinstance(arguments, dict) or set(arguments) - TOOL_SCHEMAS[name]:
        raise ValueError("ferramenta não autorizada ou argumentos extras")
    if name in {"maquinas_criticas", "explicar_decisao", "saude_maquina", "eventos_recentes"}:
        legacy = {"maquinas_criticas": "listar_maquinas_criticas", "saude_maquina": "saude_da_maquina"}.get(name, name)
        return execute_legacy_tool(user, legacy, arguments)
    if name == "buscar_playbook":
        from api_tcc.copilot.retriever import Retriever
        items = Retriever().search(str(arguments.get("question", "")), user=user, k=5)
        return {"resultados": [{"source_id": item.source_id, "title": item.title, "trecho": item.text[:1200], "citacoes": [item.source_id]} for item in items], "citacoes": [item.source_id for item in items]}
    if name in WRITE_TOOLS:
        return _proposal(user, name, arguments, sources or [])
    raise ValueError("ferramenta não autorizada")

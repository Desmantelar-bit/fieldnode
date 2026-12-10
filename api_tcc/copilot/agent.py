"""Orquestração determinística; um LLM externo pode ser injetado, não é obrigatório."""
from __future__ import annotations

from dataclasses import asdict

from api_tcc.copilot.retriever import Retriever, Source
from api_tcc.copilot.tools import execute


REFUSAL = "Não encontrei uma fonte cadastrada suficiente para responder com segurança."


def validate_citations(citations, sources, results=()):
    allowed = {source.source_id for source in sources}
    for result in results:
        allowed.update(result.get("citacoes", []) if isinstance(result, dict) else [])
    return bool(citations) and set(citations).issubset(allowed)


def answer(user, question: str, *, machine=None, retriever=None, planner=None, provider_manager=None):
    retriever = retriever or Retriever()
    context = retriever.search(question, user=user, machine=machine, k=5)
    if not context:
        return {"status": "REFUSED", "answer": REFUSAL, "provider": "deterministic", "sources": [], "tools": [], "proposals": []}
    calls = planner(question, context) if planner else []
    results = []
    for call in calls:
        if not isinstance(call, dict) or call.get("tool") not in {"maquinas_criticas", "explicar_decisao", "saude_maquina", "eventos_recentes", "buscar_playbook", "propor_os", "propor_adiamento"}:
            raise ValueError("plano contém ferramenta não permitida")
        results.append(execute(user, call["tool"], call.get("arguments", {}), sources=[source.source_id for source in context]))
    citations = [source.source_id for source in context]
    if not validate_citations(citations, context, results):
        return {"status": "REFUSED", "answer": REFUSAL, "provider": "deterministic", "sources": [], "tools": [], "proposals": []}
    text = "\n\n".join(f"[{source.source_id}] {source.text[:800]}" for source in context)
    provider = "deterministic"
    if provider_manager is not None:
        generated = provider_manager.generate(
            f"Pergunta: {question}\nResponda somente com base nas fontes abaixo e preserve seus identificadores.\n{text}"
        )
        if generated.provider == "template":
            provider = "template"
        elif all(source.source_id in generated.text for source in context):
            text, provider = generated.text, generated.provider
    return {"status": "ANSWERED", "answer": text, "provider": provider, "sources": [asdict(source) for source in context], "tools": results, "proposals": [item for item in results if item.get("status") == "PENDENTE"]}

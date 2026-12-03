# Registro de correções e ações da auditoria

Data: 2026-11-26.

## Resultado desta rodada

Foi aplicada uma correção pequena e localizada na matriz de isolamento: três rotas de S13 existiam em `api_tcc/urls.py`, mas não estavam classificadas no inventário de `api_tcc/tests/test_tenant_isolation.py`. O trabalho documental continua sendo o principal resultado; não houve alteração de contrato de produção.

| Item | Origem | Ação | Resultado | Limitação |
|---|---|---|---|---|
| Auditoria S0-S13 | roadmap e `docs/evidence/` | consolidada matriz por semana/tarefa agrupada | rastreabilidade para os 95 IDs do roadmap | alguns relatórios não têm a mesma profundidade |
| Pendências humanas | S8, S12, S14 e MQTT | criado painel operacional com IDs e ações | próxima ação sem exigir caça ao tesouro documental | execução depende da proprietária/terceiros |
| Dependências | S13/S14 e validação comercial | criado mapa de caminho crítico | separa software, hardware, ambiente e terceiro | não altera roadmap |
| MQTT real | worker, ACL, scripts e requisito externo | preparado roteiro de integração e evidência | define exatamente os dados necessários | sem broker/publisher reais, não há resultado |
| Verificação local | Compose, health, lint e check | executados comandos disponíveis | backend/Compose/health/lint verificados | pytest ausente; build bloqueado por certificado |
| Inventário de rotas S13 | teste de isolamento | adicionadas classificações para `replication-push`, `replication-pull` e `local-time` | falha correspondente removida | suíte completa ainda não fica verde sem `pytest` |
| Compatibilidade MQTT externa | arquivos ESP/CAN recebidos | criado adapter explícito e integrado ao worker; rejeita identidade/idempotência/vibração ausentes | testes focados passaram | topic raiz, credencial e hardware ainda dependem de alteração/ensaio externo |
| Ambiente Python | `requirements-dev.txt` | instalado o conjunto declarado no venv, incluindo pytest | `pytest -q` passou | avisos de desserialização de modelos scikit-learn permanecem |
| Build frontend | `next/font` e CA do sistema | repetido com `NODE_OPTIONS=--use-system-ca`, sem desabilitar TLS | build passou; 17 páginas geradas | depende da CA do ambiente para fontes remotas |
| Firmware receptor | `fieldnode_receptora_mqtt.cpp` | topics escopados, metadados de identidade, autenticação configurável e checagem de buffer | revisão estática concluída | compilação bloqueada por `HTTPClientError` ao instalar plataforma ESP32; placa não verificada |

## Evidência preservada

- Alteração local pré-existente em `docs/COBERTURA_E_ENLACES.md` foi preservada.
- Nenhum segredo foi copiado para os relatórios.
- Nenhum resultado físico, comercial ou de broker externo foi fabricado.

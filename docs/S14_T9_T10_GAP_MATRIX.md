# S14-T9 + S14-T10 | Matriz de lacunas

Data da inspeção: 2026-12-04. A matriz é deliberadamente separada entre
software, bancada e campo.

| Requisito | Estado atual | Evidência | Dependência | Próxima ação |
|---|---|---|---|---|
| identidade `device_id`, `message_id`, sequência e `boot_id` | IMPLEMENTADO EM SOFTWARE | `simulators/edge_client.py`, `docs/SYNC_PROTOCOL_V1.md` | firmware/gateway real | reconciliar exportações de uma campanha |
| outbox e retry | IMPLEMENTADO EM SOFTWARE/BANCADA | `simulators/edge_client.py`, testes existentes | flash ESP32 | ensaio de reinício na placa |
| ACK final distinto de custódia | IMPLEMENTADO EM SOFTWARE | `connectivity/custody.py`, `docs/SYNC_PROTOCOL_V1.md` | gateway real | registrar ACK ponta a ponta |
| política de conectividade | IMPLEMENTADO EM SOFTWARE | `connectivity/manager.py`, `connectivity/policy.py` | providers reais | medir enlace utilizado |
| relatório reproduzível | IMPLEMENTADO EM SOFTWARE | `scripts/soak_report.py` | exportação íntegra | executar em dados reais |
| energia e agregação | VALIDADO EM SOFTWARE | `scripts/energy.py` | amostras instrumentadas | medir estados e picos |
| interface de aquisição | IMPLEMENTADO | `firmware/lib/power/` | instrumento | integrar driver escolhido |
| INA219 | BLOQUEADO POR HARDWARE | inventário sem INA219 confirmado | aquisição e modelo | decidir/comprar instrumento |
| autonomia | NÃO MEDIDO | sem bateria/fonte caracterizada | perfil de consumo | ensaio de 24 h e projeção |
| deep sleep/wake-up | NÃO VALIDADO | sem evidência física | firmware, trigger e ensaio | especificar e testar em placa |
| soak físico de 14 dias | BLOQUEADO POR HARDWARE/LOCAL | nenhuma execução contínua comprovada | nó, gateway, energia, local e responsável | checklist de prontidão e campanha nova |
| falhas de software | VALIDADO EM SOFTWARE | testes de outbox/custódia e simuladores | nenhum hardware para injeção lógica | ampliar cenários no dataset da campanha |
| zero perda/duplicata | NÃO PROMOVIDO | contratos existem, campanha não | reconciliação origem-gateway-backend | executar campanha e classificar `UNRESOLVED` |

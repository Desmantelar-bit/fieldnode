# Matriz de status do roadmap

Data: 2026-11-26. Fonte de tarefas: `FIELDNODE_LEVIATA_ROADMAP_V5.md`. A coluna de evidência aponta o conjunto de relatórios; a classificação é conservadora e não promove simulação ou código não executado a validação.

| Tarefas | Semana | Status real | Evidência | Pendência | Prioridade | Bloqueio |
|---|---:|---|---|---|---:|---|
| S0-T1..T6 | 0 | CONCLUÍDA COM PENDÊNCIAS | README, claims e histórico Git | baseline/release precisam ser repetidos no ambiente final | P2 | ambiente |
| S1-T1..T8 | 1 | IMPLEMENTADA; parte não validada | `docs/evidence/s1/` | visual/build e execução de casos faltantes | P2 | dependência local |
| S2-T1..T8 | 2 | CONCLUÍDA E VERIFICADA no software | `docs/evidence/s2/`, segurança | ensaio externo de credencial/firmware | P2 | hardware |
| S3-T1..T11 | 3 | IMPLEMENTADA; E2E/captura parcial | `docs/evidence/s3/` | repetir visual e fluxo em ambiente final | P2 | frontend/dependências |
| S4-T1..T7 | 4 | CONCLUÍDA COM PENDÊNCIAS | `docs/evidence/s4/` | uso por responsável real e resultado de manutenção | P2 | terceiro |
| S5-T1..T4 | 5 | IMPLEMENTADA EM SOFTWARE | `docs/evidence/s5/` | dados reais e split por sessão | P1 | dados |
| S5-T5 | 5 | IMPLEMENTADA, MAS NÃO VALIDADA | `docs/AVALIACAO_ANOMALIA.md` | baixar/executar dataset e publicar resultado | P1 | dataset/execução |
| S5-T6..T10 | 5 | PARCIALMENTE IMPLEMENTADA | model card, guardrails, plano de dataset | validação independente e dados rotulados | P2 | dados/terceiro |
| S6-T1..T4 | 6 | IMPLEMENTADA EM SOFTWARE | `docs/evidence/s6/` | limites físicos e repetição em ambiente final | P2 | dispositivo |
| S6-T5 | 6 | PENDENTE | relatório registra ausência de rodada oficial | executar protocolo e registrar números | P1 | execução autorizada |
| S6-T6 | 6 | IMPLEMENTADA EM SOFTWARE | backlog/health e evidências S6 | confirmar operação em implantação | P2 | ambiente |
| S7-T1..T4 | 7 | IMPLEMENTADA EM SOFTWARE/BANCADA | `docs/evidence/s7/` | rede e gateway físico | P2 | hardware/rede |
| S7-T5..T6 | 7 | SIMULADA | codec, plano de rádio, `sat_sim` | rádio/satélite reais e conformidade | P1 | hardware/terceiro |
| S7-T7 | 7 | PARCIALMENTE IMPLEMENTADA | topologia e relatório S7 | dispositivo gateway real | P1 | hardware |
| S8-T1..T3 | 8 | IMPLEMENTADA EM HOST; física pendente | firmware e relatórios S8 | placa, sensor, RTC e logs seriais | P1 | hardware |
| S8-T4..T6 | 8 | PARCIAL / NÃO VALIDADA FISICAMENTE | outbox, ESP-NOW e checklist | flash, duas placas e apagão ao vivo | P1 | hardware |
| S8-T7..T8 | 8 | S7-T7 software; CAN/segurança física pendentes | J1939 e escopo de hardware | veículo, eFuses e aprovação | P1 | hardware/aprovação |
| S8-T9 | 8 | IMPLEMENTADA; execução local a repetir | CI/testes firmware | toolchain/PlatformIO | P2 | dependência local |
| S8-T10..T14 | 8 | PARCIAL / BLOQUEADA POR HARDWARE | BOM e relatórios S8 | compra, identificação e ensaio físico | P1 | hardware |
| S9-T1..T7 | 9 | IMPLEMENTADA EM SOFTWARE | `docs/evidence/s9/` | dados de operação e validação com usuário | P2 | terceiro/dados |
| S10-T1..T9 | 10 | IMPLEMENTADA COM EVIDÊNCIAS DE BANCADA | `docs/evidence/s10/` | repetir release, backup/restore e carga no ambiente alvo | P2 | ambiente |
| S11-T1..T7 | 11 | CONCLUÍDA NO ESCOPO DE SOFTWARE | `docs/evidence/s11/` | fontes reais e consumidores externos | P2 | terceiro |
| S12-T1..T4 | 12 | IMPLEMENTADA | README, roteiro e documentos | revisão final da proprietária | P2 | aprovação |
| S12-T5..T6 | 12 | PENDENTE / BLOQUEADA POR TERCEIRO | `docs/RESULTADOS_VALIDACAO_COMERCIAL.md` | síntese exploratória não conta como participante; faltam 8-10 conversas reais e rebalanceamento baseado em evidência | P1 | participantes |
| S12-T7..T10 | 12 | IMPLEMENTADA COM PENDÊNCIAS | pitch, pressure test, checklist | congelamento final e repetição de comandos | P2 | ambiente |
| S12-T11..T12 | 12 | BLOQUEADA POR TERCEIRO | roteiro e resultados | acesso a máquina, carta e entrevistas | P1 | autorização/terceiro |
| S13-T1..T4 | 13 | IMPLEMENTADA EM SOFTWARE/BANCADA | `docs/evidence/s13/` | gateway instalado e PWA em dispositivo real | P1 | hardware |
| S13-T5..T6 | 13 | IMPLEMENTADA E VERIFICADA EM SQLITE/BANCADA | `S13-T5_T6_REPORT.md` | rede, MySQL e gateway físico | P2 | ambiente/hardware |
| S13-T7 | 13 | IMPLEMENTADA EM SOFTWARE; operação local não validada | relatórios S13 e ML | modelo distribuído no gateway alvo | P2 | gateway |
| S13-T8 | 13 | TESTE DE SOFTWARE/BANCADA | evidência de apagão total | repetição física e critério de campo | P1 | hardware |
| S13-T9..T10 | 13 | PARCIAL / BLOQUEADA POR HARDWARE | docs gateway | gateway móvel e relógio confiável | P1 | hardware |
| S13-T11..T12 | 13 | IMPLEMENTADA EM BANCADA | `S13-T11_T12_REPORT.md` | backup/HTTPS no dispositivo real | P2 | gateway/certificado |
| S14-T9 | 14 | IMPLEMENTADA EM SOFTWARE; SOAK FÍSICO NÃO EXECUTADO | `docs/evidence/s14/S14-T9_T10_REPORT.md`, `scripts/soak_report.py` | campanha íntegra de 14 dias, gateway, local e reconciliação | P1 | hardware/execução |
| S14-T10 | 14 | IMPLEMENTADA EM SOFTWARE; ENERGIA NÃO MEDIDA | `docs/evidence/s14/S14-T9_T10_REPORT.md`, `docs/ENERGIA.md` | instrumento, bateria/fonte, picos, 24 h e deep sleep | P1 | hardware/ensaio |

## Resumo de classificação

As linhas agrupadas preservam todos os IDs do roadmap S0-S13 sem fingir uma precisão que os artefatos não suportam. Para defesa, usar os relatórios individuais em `docs/evidence/` como evidência primária e manter as palavras `host`, `bancada`, `simulado`, `físico` e `campo` junto do claim.

## Fora do fechamento executado

S14-T1 possui contrato documental em `docs/COBERTURA_E_ENLACES.md`; S14-T2 em diante depende de hardware, firmware de rádio e campanha real. Não foi promovida nenhuma tarefa S14 física nesta matriz.

| S15-T1..T2 | 15 | BLOQUEADA POR DADOS/HARDWARE | `docs/evidence/s15/S15_CAN_BENCH.md` | motor real ou rig de falha controlada; a bancada CAN simulada não conta como sessão real ou rótulo | P1 | hardware/dados |
| S15-T3 | 15 | PRÓXIMA TAREFA EXECUTÁVEL EM SOFTWARE | roadmap V5; firmware nativo e testes existentes | especificação única de features e vetores C++/Python | P1 | implementação |
| S15 MQTT/CAN de bancada | 15 | CAN VALIDADO; MQTT NÃO VALIDADO | `docs/evidence/s15/S15_CAN_BENCH.md`, `docs/evidence/s14/MQTT_EXTERNAL_COMPATIBILITY.md` | broker LAN, toolchain ESP32 e provisionamento | P1 | rede/ambiente |

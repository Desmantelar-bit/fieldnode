# S14-T9 + S14-T10 | Relatório de implementação e limites

Data: 2026-12-04  
Classificação geral: **IMPLEMENTADO EM SOFTWARE; VALIDAÇÃO FÍSICA PENDENTE**

## A. Estado inicial

Foram encontrados contratos de sequência, `boot_id`, outbox SQLite, retry,
ACK, custódia e política de conectividade. A documentação existente classifica
ESP32, sensores, autonomia, gateway físico e soak prolongado como pendentes ou
como evidência de software/bancada. Não foi encontrada prova de operação física
contínua por 14 dias, INA219 disponível ou fonte autônoma caracterizada.

## B. Energia

`scripts/energy.py` implementa amostras com estado, duração, tensão, corrente,
origem e qualidade; calcula potência, energia, média ponderada, agregação,
autonomia teórica e risco de pico. Dados ausentes permanecem ausentes.
`firmware/lib/power/` fornece interface independente de instrumento e validação
de amostra, sem fingir que existe um driver INA219.

As fórmulas, unidades e limites estão em `docs/ENERGIA.md`. Corrente, tensão,
picos, bateria, deep sleep e wake-up continuam **NÃO MEDIDOS**.

## C. Soak

`scripts/soak_report.py` lê CSV/JSONL, valida registros, calcula status de
mensagens, duplicatas, lacunas, latência e agregação energética. Gera relatório,
`summary.json` e CSVs consolidados de mensagens, enlaces, energia,
reinicializações e alarmes. Pendente, desconhecido e perda confirmada são
classes diferentes. O relatório força `physical_14d_validated=false`.

`scripts/soak_faults.py` prepara falhas reproduzíveis por software. O plano
marca eventos não executados como `NOT_EXECUTED`; não é evidência física.

## D. Testes

Comando executado:

```powershell
python -m pytest scripts/test_energy.py scripts/test_soak_report.py scripts/test_soak_faults.py connectivity/test_custody.py connectivity/test_policy.py connectivity/test_sat.py -q
```

Resultado: **15 passed**.

`python -m compileall -q scripts/energy.py scripts/soak_report.py` passou.
`git diff --check` passou. `pio run -d firmware -e native` não passou porque a
configuração atual termina com `Nothing to build` ao excluir as fontes nativas;
isso é uma limitação do ambiente/configuração existente e permanece registrado.
Com o ambiente oficial `venv`, `python -m pytest -q` terminou com código 0.
O Python global não conseguiu coletar parte da suíte por ausência de
`prometheus_client`; isso não altera o resultado do `venv` e não foi resolvido
instalando dependência nova.

## E. Arquivos

Criados: `scripts/energy.py`, `scripts/soak_report.py`,
`scripts/soak_faults.py` e seus testes; `firmware/lib/power/`;
`docs/ENERGIA.md`, `docs/RELATORIO_SOAK_14D.md`,
`docs/S14_T9_T10_GAP_MATRIX.md` e este relatório.

Nenhum arquivo externo foi alterado. Não houve commit nem push.

## F. Pendências físicas

- confirmar e adquirir instrumento de corrente/tensão, se necessário;
- identificar bateria/fonte e limites de descarga;
- medir estados, picos e tensão mínima;
- executar ensaio de 24 horas;
- validar deep sleep e wake-up em placa;
- preparar nó, gateway, armazenamento e responsável;
- executar Soak #1 e Soak #2 como campanhas independentes de 14 dias;
- reconciliar origem, gateway e backend antes de avaliar perda e duplicata.

## G. Estado do roadmap

| Tarefa | Estado |
|---|---|
| S14-T9 | IMPLEMENTADA EM SOFTWARE; soak físico de 14 dias NÃO EXECUTADO |
| S14-T10 | IMPLEMENTADA EM SOFTWARE; medição física e autonomia NÃO VALIDADA |

Código e testes não promovem nenhuma dessas tarefas físicas a concluída.

## H. Próxima execução

A próxima ação executável é preencher uma campanha de teste com `campaign.json`
e registros brutos reais, depois rodar `python scripts/soak_report.py
data/soak/<soak_id>`. Antes do relógio físico, o responsável precisa confirmar
hardware, energia, local, conectividade, retenção e plano de contingência. A
configuração PlatformIO nativa também deve ser corrigida ou validada com a
toolchain apropriada antes de declarar firmware compilado.

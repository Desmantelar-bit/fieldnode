# Evidencia de UI para gravacao

Data: 10/12/2026. Ambiente: `localhost:3000`, usuario local `admin`.

## Evidencia visual ja capturada

Dashboard, Mapa, Relatorios, Decisoes, Maquinas, Agenda, Frentes e Data Mule possuem PNGs autenticados em `../artifacts/`.

- [Dashboard](../artifacts/dashboard-authenticated.png)
- [Mapa](../artifacts/mapa-authenticated.png)
- [Relatorios](../artifacts/relatorios-authenticated.png)
- [Decisoes](../artifacts/decisoes-authenticated.png)
- [Maquinas](../artifacts/maquinas-authenticated.png)
- [Agenda](../artifacts/agenda-authenticated.png)
- [Frentes](../artifacts/frentes-authenticated.png)
- [Data Mule](../artifacts/mule-authenticated.png)

## Alteracoes desta rodada

- Detalhes agora abre paginas demonstrativas para Motor, Corte de base, Despejamento no transbordo e Picador/Extrator. Os tres novos subsistemas usam telemetria simulada e deixam isso explicito.
- A prescricao atual usa uma janela recente de 24 horas. Para `COLH-01`, a API autenticada retornou `NORMAL`, temperatura maxima 72,4 C e motivos vazios.
- Aprovar uma decisao sem responsavel alternativo atribui a OS ao usuario autenticado. O teste focado cobriu esse fluxo.
- Frentes e Data Mule sao modulos diferentes. Frentes trata associacao operacional de equipe; Data Mule trata custodia e sincronizacao local.

## Validacoes

- `npm run lint`: passou.
- `npm run type-check`: passou.
- `git diff --check`: passou.
- `api_tcc/tests/test_decisions.py`: passou.
- A suite completa de 628 testes havia passado antes desta rodada, mas nao foi repetida apos as alteracoes.
- Build Next: NAO VERIFICADO.

## Captura pendente

A captura final das novas telas ficou pendente porque havia dois processos Next ocupando a porta 3000 e o navegador recebeu chunks antigos como HTML. Os PNGs gerados nessa tentativa nao devem ser usados como evidencia visual. Antes da gravacao, reiniciar o frontend com apenas um processo Next e repetir as telas de Detalhes, CAN e Prescricao.

## Limites

Os dados sao locais e simulados. Isso nao prova sensor fisico, ESP32, J1939, radio, operacao de campo, sincronizacao cloud ou intervencao mecanica real.

# S14-T5 + S14-T6 | Data Mule e custódia

Estado desta execução: implementação de software em andamento, sem alegação de
bancada física. O inventário informado não confirma três ESP32 nem um celular
Android disponível, portanto esses resultados permanecem bloqueados por
dependência física.

## Núcleo compartilhado

- `connectivity/custody.py` define estados, transições permitidas, hash canônico
  compatível com a ingestão existente e os dois tipos de ACK.
- Custódia aceita é distinta de entrega final. A origem não pode saltar de
  `CUSTODY_ACCEPTED` para `DELIVERED`.
- A identidade continua sendo `(device_id, message_id)`; retransmissão não gera
  novo `message_id`.

## S14-T5

O PoC existente em `simulators/transbordo_mule_client.py` foi preservado: o
`MuleBuffer` usa SQLite, mantém `transport_id`, copia persistida, reprocessa
envio interrompido e só marca a cópia como sincronizada após ACK correspondente
do backend. A integração existente usa `DeliveryHop` e o contrato HTTP atual.

Classificação: IMPLEMENTADO e VALIDADO EM SOFTWARE para o PoC existente; o
transporte ESP-NOW entre três placas e o retorno físico do ACK são
BLOQUEADOS POR DEPENDÊNCIA FÍSICA.

## S14-T6

- `firmware/lib/ble_gatt/` implementa o serviço GATT UART com UUID NUS, anúncio,
  notify e escrita de retorno.
- `frontend-next/src/lib/ble/muleClient.ts` exige gesto explícito, HTTPS,
  Android/Chrome compatível, valida hash, persiste em IndexedDB antes do ACK de
  custódia e sincroniza pendências com o endpoint existente.
- `frontend-next/src/app/mule/page.tsx` expõe conexão, custódia, sincronização e
  ACK final sem fingir que o primeiro passo é entrega.

Classificação: IMPLEMENTADO em software; NÃO VERIFICADO em celular real, BLE,
MTU efetiva, janela rádio ou HTTPS do gateway.

## Verificação pendente

Executar no ambiente disponível:

```powershell
\.venv\Scripts\python.exe -m pytest connectivity/test_custody.py simulators/test_transbordo_mule_client.py api_tcc/tests/test_data_mule_integration.py -q
cd frontend-next
npm run type-check
npm run lint
```

Compilação PlatformIO e ensaio físico dependem da ferramenta, placas, gravação
de firmware, celular Android e vídeo contínuo. Nenhum resultado físico é
declarado aqui.

# S14-T11 + S14-T12 - implementação em software

## Estado honesto

Este checkout implementa a persistência e a leitura autenticada de amostras de
enlace, além do módulo Python do quadro seguro. Não há hardware LoRa/BLE nem
GPS/RSSI/PER físicos disponíveis para validar cobertura de campo.

## S14-T11

`LinkSample` preserva máquina, organização, enlace, contato, latência, backlog,
RSSI/SNR/PER, coordenadas, origem, classificação da medição e `sample_id`.
`GET /api/v1/links/` retorna somente máquinas do usuário e expira observações
com mais de cinco minutos como `STALE`; valores ausentes continuam `null`.
`POST` exige máquina acessível e `sample_id` único. O mapa deve desenhar apenas
amostras com coordenadas persistidas, sem interpolar uma área de cobertura.

## S14-T12

O módulo `connectivity.secure_frame` usa HKDF-SHA256 para separar chave AES-128
e HMAC-SHA256 por dispositivo/versão. O formato fixo é:

```text
version:u8 | key_version:u8 | device_idx:u16 | seq:u64 | nonce:12 | ciphertext | MAC[8]
```

O MAC é calculado sobre cabeçalho e ciphertext, antes da descriptografia. O
truncamento de 8 bytes deixa uma chance ideal de aproximadamente 1 em 2^64 por
tentativa independente; por isso a camada de transporte ainda precisa limitar
tentativas por dispositivo. `ReplayGuard` é um adapter de processo para testes;
produção precisa persistir `last_sequence` atomicamente.

`DeviceCredential` atual armazena hashes de credenciais HTTP/MQTT, não o segredo
de rádio. Portanto o provisionamento da chave de rádio, a persistência monotônica
em flash, a compilação do firmware e a rotação operacional permanecem pendentes.
Não foi inventado um segredo derivado de `device_id`.

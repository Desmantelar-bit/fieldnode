# S13-T8 · Protocolo de apagão total

Este protocolo valida o ciclo local com a WAN isolada e a reconciliação posterior. O script `scripts/apagao_total.py` é um orquestrador de evidências: ele não desliga firewall, energia ou sensores. Essas ações exigem bancada autorizada e supervisão.

Cada execução recebe um ID e gera JSON próprio em `docs/evidence/s13/apagao_total/`. Os estados são `PASS`, `FAIL`, `BLOCKED`, `NOT_RUN` e `SIMULATED`; o relatório não transforma etapa manual em verde por simpatia.

## Procedimento

1. registrar ambiente, horário e vídeo contínuo;
2. isolar a WAN por procedimento aprovado e verificar que a LAN continua disponível;
3. produzir leitura de sensor físico, registrando origem e integridade;
4. verificar Event, Trust Score, prescrição e aprovação pelo fluxo real;
5. criar e registrar a OS com checklist, medição e foto reais, quando exigidos;
6. reiniciar gateway e ESP32 de forma supervisionada no ponto definido;
7. confirmar persistência, retomada, reavaliação e ausência de regressão;
8. restaurar WAN e verificar replicação, ACK, cursor, idempotência e conflitos explicados;
9. repetir três vezes, sem reutilizar registros ou evidências.

Sem hardware físico, hotspot e vídeo, o resultado correto é `BLOCKED` ou `PARTIAL`, nunca OFFLINE-100 aprovado. Logs de software ajudam; não substituem a bancada.

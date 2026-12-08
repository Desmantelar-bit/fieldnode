# PRESCRIÇÃO-100 | roteiro do operador independente

Este roteiro deve ser executado por uma pessoa que não escreveu o código. Nome,
horário, ambiente e evidências são preenchidos durante a execução, nunca pelo
runner.

## Antes de começar

1. Confirmar autorização e condições de segurança da máquina.
2. Executar `venv\Scripts\python.exe scripts\prescricao_100.py --json`.
3. Conferir a classificação do ambiente.
4. Se aparecer `BLOCKED`, registrar o motivo e não chamar isso de aceite.
5. Separar três identificadores de execução, sem reutilizar evento, OS ou evidência.

## Três cenários

1. Fluxo completo no ambiente disponível.
2. Interrupção após um passo persistido do checklist, seguida de reinício autorizado do processo/gateway e retomada.
3. Troca de usuário, com validação de permissão, aprovador, executor e continuidade da auditoria.

Em cada cenário, registrar leitura, evento, prescrição, janela, aprovação, OS,
reserva, passos, foto/medição, verificação, cadeia e replicação. Fixture ou
medição simulada deve ser marcada como software, nunca como evidência física.

## Critério

Aceite software e aceite operacional são campos separados. `3/3 verdes` só pode
ser registrado quando as três execuções existirem, com log e vídeo contínuo
correspondentes. Sem mecânico parceiro, nuvem, gateway ou vídeo, registrar a
pendência específica.

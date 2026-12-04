# S14-T7 + S14-T8 - relatório de implementação

## Estado honesto

- S14-T7: `BLOQUEADA_POR_COMPRA`. Estudo e adaptador de software preparados;
  modem, cotação, foto, CSV e latência real não existem neste checkout.
- S14-T8: implementada em software para política, carregamento, geração de
  header e provider satelital desacoplado. Failover físico/HIL continua não
  validado.

## Evidência criada

- `contracts/connectivity.v1.json`: fonte única da política.
- `scripts/generate_connectivity_policy.py`: validação e geração determinística.
- `firmware/include/connectivity_policy.h`: artefato gerado para firmware.
- `connectivity/providers/sat.py`: adaptador UART/AT sem credenciais nem hardware.
- `scripts/analyze_satellite_latency.py`: cálculo de p50/p95 sem aceitar CSV vazio.
- `docs/ESTUDO_SATELITE.md`: checklist de compra, fontes e gate D-37.

## Próximo passo

Obter aprovação de D-37 e cotação atual. Depois, selecionar um módulo, registrar
homologação aplicável, implementar seu framing AT no adaptador injetado e executar
as 20 mensagens A em campo aberto. Isso é uma dependência física, não uma linha
faltando no Python.

## Roteiro HIL preparado

1. Registrar o enlace primário e transmitir uma mensagem A.
2. Tornar o enlace primário indisponível e confirmar que a mesma mensagem fica
   pendente até o próximo provider elegível.
3. Restaurar o enlace, executar uma nova mensagem e conferir o registro de
   decisão, ACK e identidade original.

Testes automatizados não são classificados como HIL. O vídeo, os logs e o CSV
continuam pendentes de placas, modem, antenas e cenário real.

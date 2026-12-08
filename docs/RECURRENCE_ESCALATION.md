# S16-T5 | Reincidência e escalonamento

`reincidence.py` exige uma resolução anterior verificada, mesma máquina e mesma regra técnica. A janela vem de `OrganizationPolicy.reevaluation_policy.reincidence_window_days`; sem política configurada, não há reincidência inferida.

Persistência não é reincidência. Ao encontrar retorno dentro da janela, o registro `Reincidence` preserva as duas decisões, OSs e evidências, marca a reavaliação atual como `REINCIDENTE` e eleva a prioridade da OS para `CRITICO`. A troca de playbook não é automática: `escalate_reincidence` registra uma proposta para revisão humana.

`MTBF-lite` mede intervalo entre decisões do mesmo tipo. Não é tempo de operação e não deve ser apresentado como MTBF industrial.

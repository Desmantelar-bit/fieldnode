# Relatório de Soak 14D

Status: **NÃO EXECUTADO FISICAMENTE**.

Não existe no repositório evidência de 14 dias corridos observados. Este arquivo
é o destino do relatório reproduzível gerado por `scripts/soak_report.py`; não é
um resultado de campanha. A ferramenta mantém pendências, perdas confirmadas,
duplicatas, lacunas e registros inválidos separados.

## Critério de aprovação

Uma campanha somente pode ser aprovada depois de 14 dias corridos com origem,
gateway, backend, energia e reconciliação identificados. Mensagem pendente não é
perda confirmada; mensagem sem destino comprovável é `UNRESOLVED` e impede
aprovação automática. Soak #1 e Soak #2 devem ter `soak_id` independentes.

## Execução

```powershell
python scripts/soak_report.py data/soak/<soak_id>
```

O comando gera `RELATORIO_SOAK_14D.md` e `summary.json` no diretório da
campanha. CSVs e JSONL brutos não são sobrescritos.

## Limite atual

Os testes acelerados e os exemplos sintéticos são somente **VALIDAÇÃO EM
SOFTWARE**. Eles não substituem a observação física, a medição com instrumento,
o ensaio de 24 horas ou as campanhas de 14 dias.

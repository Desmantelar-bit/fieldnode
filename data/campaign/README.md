# S15-T1 · campanha de dados

`manifest.json` é a fonte de verdade. O checkout não contém sessões próprias de
motor real: a lista vazia é intencional e impede que simulações sejam promovidas
por engano. Dados brutos são imutáveis; derivados devem apontar para a origem,
versão de processamento e hash.

Validação:

```powershell
python -m ml.campaign data/campaign/manifest.json --hash-check --quality
```

O suporte a `.parquet` é opcional e usa o engine instalado no ambiente. CSV e
JSONL são aceitos para fixtures e inspeção local, mas não mudam a classificação
da origem.

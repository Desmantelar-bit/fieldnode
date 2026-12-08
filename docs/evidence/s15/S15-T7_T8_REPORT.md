# S15-T7 + S15-T8

## Estado

S15-T7 está implementada no módulo `ml/calibration.py`: o limite usa split
conformal sobre resíduos absolutos do conjunto de calibração, com quantil
finito-sample e método `higher`. O modelo residual passou a usar esse limite em
`ResidualModel.calibrate`.

O gráfico publicado em `S15-T7_reliability.svg` foi gerado por fixture
sintética. Ele demonstra o protocolo e não comprova cobertura em máquina real.

A garantia depende de trocabilidade entre calibração e uso futuro. Deriva,
mudança de regime, dependência temporal e vazamento entre sessões podem reduzir
a cobertura. Por isso, o gráfico não é uma licença estatística para ignorar
monitoramento.

S15-T8 tem o gateway `ml/explain.py` e o componente `WhyAlert.tsx`. A função
calcula top-3 com `shap.TreeExplainer` apenas sob demanda e usa cache por
`event_id`; a UI renderiza barras quando `decision.v1.modelo.explicacao` está
persistida.

## Limites atuais

`shap` não está instalado neste checkout e não há artefato de modelo de árvore
ligado ao gateway residual. Portanto a execução SHAP real e a aceitação do rig
de desbalanceamento estão **NÃO VERIFICADAS**. O gateway falha explicitamente
nessa condição, sem chamar uma heurística de SHAP.

O caminho legado ainda grava o score de anomalia em `Decision.confianca`, com a
origem marcada como `score_heuristico_legacy`. A troca dessa exibição para uma
confiança calibrada exige um conjunto de calibração operacional e uma política
de deriva; não foi fabricada aqui.

"""Executa S15-T5 com sessões sintéticas separadas temporalmente."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from .compare import Session, evaluate

ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "docs" / "AVALIACAO_ANOMALIA.md"


def synthetic_sessions(seed=42):
    rng = np.random.default_rng(seed)
    sessions = []
    for index in range(6):
        n = 120
        times = np.datetime64("2026-01-01T00:00:00", "s") + np.arange(n, dtype="timedelta64[s]") + np.timedelta64(index, "D")
        X = np.column_stack((rng.normal(70, 1.0, n), rng.normal(1.0, .05, n), rng.normal(1700, 25, n)))
        y = np.zeros(n, dtype=int)
        if index >= 4:
            X[80:, 0] += 25
            y[80:] = 1
        sessions.append(Session(f"SYNTH-S15-{index:02d}", times[0], X, y, times))
    return sessions


def _cell(value):
    return "N/A" if value is None else f"{value:.4f}"


def main():
    result = evaluate(synthetic_sessions())
    lines = [
        "# Avaliação de detectores de anomalia", "",
        "> Estado: **TESTADO COM DADOS SINTÉTICOS**. O manifesto `data/campaign/manifest.json` não contém sessões reais; esta execução valida o protocolo, não o desempenho em máquina real.", "",
        "## S15-T5 | protocolo", "",
        "As sessões foram ordenadas por tempo e divididas inteiras em A (treino), B (threshold) e C (teste intocado). Nenhuma janela foi embaralhada entre conjuntos. O treino usa somente rótulos normais de A. ICs são bootstrap por sessão, semente 42, 1000 reamostragens.", "",
        f"- A: `{', '.join(result['split']['A'])}`", f"- B: `{', '.join(result['split']['B'])}`", f"- C: `{', '.join(result['split']['C'])}`", "- Métricas: PR-AUC, recall@FPR=5%, falsos alarmes/hora, TTD e taxa de sessões detectadas.", "",
        "| Detector | Estado | PR-AUC | Recall@FPR | FP/h | TTD (s) | IC por sessão |", "|---|---|---:|---:|---:|---:|---|",
    ]
    executed = []
    for name, item in result["results"].items():
        if item["status"] != "EXECUTADO":
            lines.append(f"| {name} | {item['status']} | N/A | N/A | N/A | N/A | {item['reason']} |")
            continue
        executed.append((name, item["metrics"]))
        metrics = item["metrics"]
        ci = item["bootstrap"]
        ci_text = f"n={ci['n_sessions']}; PR [{_cell(ci['pr_auc']['low'])}, {_cell(ci['pr_auc']['high'])}]" if ci.get("pr_auc") else "N/A"
        lines.append(f"| {name} | EXECUTADO | {_cell(metrics['pr_auc'])} | {_cell(metrics['recall_at_fpr'])} | {_cell(metrics['false_alarm_per_hour'])} | {_cell(metrics['ttd_seconds'])} | {ci_text} |")
    champion = max(executed, key=lambda pair: (-1 if pair[1]["pr_auc"] is None else pair[1]["pr_auc"], -pair[1]["false_alarm_per_hour"]))[0] if executed else "N/A"
    lines += ["", "## D-39 e decisão", "", f"No conjunto **sintético**, o maior PR-AUC entre os executados foi `{champion}`. D-39 exige PR-AUC pelo menos igual ao campeão, falsos alarmes não maiores e TTD até 10% maior; empate não autoriza trocar o baseline sem evidência adicional.", "", "O autoencoder é `BLOQUEADO` nesta execução porque PyTorch e ONNX Runtime não estão instalados. Portanto não há paridade ONNX, latência de gateway nem decisão de adoção neural. O baseline determinístico continua sendo o contrato de segurança.", "", "## S15-T6 | estado", "", "- Arquitetura 1D-conv e exportador: implementados em `ml/models/autoencoder.py` e `ml/export_onnx.py`.", "- Paridade PyTorch × ONNX: NÃO VERIFICADA, dependências ausentes.", "- Benchmark host: NÃO EXECUTADO sem runtime ONNX.", "- Benchmark gateway: BLOQUEADO_POR_HARDWARE; nenhum gateway físico foi identificado nesta execução.", "", "## Limitações", "", "Não há sessões reais no manifesto, nem horas reais acumuladas, nem gateway físico disponível. Os dados usados aqui são gerados pelo runner e permanecem explicitamente sintéticos. ICs com duas sessões de teste são largos e exploratórios; não sustentam conclusão sobre operação real.", "", "## Reprodução", "", "```text", "make eval", "```"]
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Relatório escrito em {REPORT}")


if __name__ == "__main__":
    main()

"""
Pipeline único de análise de telemetria.
Fluxo: leituras -> validação -> normalização -> features -> anomalia -> risco -> prescrição
Nenhum outro módulo de IA deve consultar o banco diretamente. Tudo passa por aqui.
"""
from dataclasses import dataclass
from typing import Optional
import logging
import math
from datetime import timedelta
import pandas as pd
from django.db.models import QuerySet
from django.utils import timezone
from api_tcc.services.anomaly_detection import detect_compatibility_artifact

logger = logging.getLogger(__name__)


@dataclass
class ResultadoAnalise:
    maquina_id: str
    status: str          # 'NORMAL' | 'ATENCAO' | 'CRITICO'
    motivos: list[str]
    metricas: dict
    recomendacao: Optional[str]
    metodologia: str = "hibrido_regras_thresholds_e_isolation_forest"


def carregar_janela(maquina_id: str, limite: int = 500, horas: int | None = None) -> pd.DataFrame:
    """Única função autorizada a consultar LeituraTelemetria para fins de IA."""
    from api_tcc.models import LeituraTelemetria
    filters = {'maquina_id': maquina_id, 'timestamp__isnull': False}
    if horas is not None:
        filters['timestamp__gte'] = timezone.now() - timedelta(hours=horas)
    qs: QuerySet = (
        LeituraTelemetria.objects
        .filter(**filters)
        .order_by('-timestamp')
        .values('timestamp', 'temperatura', 'vibracao', 'rpm')[:limite]
    )
    return pd.DataFrame.from_records(qs)


def calcular_features(df: pd.DataFrame) -> dict:
    """Média móvel, delta entre leituras, tempo contínuo acima de limiar — tudo centralizado aqui."""
    if df.empty:
        return {}
    return {
        'temp_media': df['temperatura'].mean(),
        'temp_max': df['temperatura'].max(),
        'temp_tendencia': df['temperatura'].diff().mean(),
        'vib_media': df['vibracao'].mean(),
        'rpm_std': df['rpm'].std(),
    }


def detectar_anomalia(
    features: dict, ultima_leitura: Optional[dict] = None
) -> tuple[bool, list[str]]:
    """Regras determinísticas documentadas — nada de threshold chutado sem justificativa."""
    motivos = []
    # LIMIARES DEFINIDOS PARA FINS DE PROTOTIPAÇÃO — documentar a origem
    # (dataset simulado de bancada, ver docs/limiares.md)
    if features.get('temp_max', 0) > 85:
        motivos.append('temperatura acima de 85°C')
    if features.get('temp_tendencia', 0) > 0.5:
        motivos.append('tendência de aumento sustentado de temperatura')
    if features.get('vib_media', 0) > 5:
        motivos.append('vibração média acima do padrão esperado')

    # Sinal adicional multivariado: complementa, sem substituir, os limiares acima.
    if ultima_leitura is not None:
        try:
            resultado_iso = detect_compatibility_artifact(
                ultima_leitura['temperatura'],
                ultima_leitura['vibracao'],
                ultima_leitura['rpm'],
            )
            if resultado_iso.is_anomaly and not motivos:
                motivos.append(
                    'padrão combinado de sensores fora do comportamento usual '
                    '(Isolation Forest)'
                )
        except FileNotFoundError:
            pass  # modelo ainda não treinado — sistema continua funcionando só com regras base

    return (len(motivos) > 0, motivos)


def classificar_risco(motivos: list[str]) -> str:
    if len(motivos) >= 2:
        return 'CRITICO'
    if len(motivos) == 1:
        return 'ATENCAO'
    return 'NORMAL'


def gerar_recomendacao(status: str, motivos: list[str]) -> Optional[str]:
    if status == 'NORMAL':
        return None
    if status == 'ATENCAO':
        return f"Recomenda-se inspeção preventiva. Motivo: {'; '.join(motivos)}."
    return f"Inspeção imediata recomendada antes da próxima operação. Motivos: {'; '.join(motivos)}."


def _valor_json_seguro(valor):
    """Converte escalares pandas/NumPy e NaN para valores aceitos pelo JSONField."""
    if hasattr(valor, 'item'):
        valor = valor.item()
    if isinstance(valor, float) and not math.isfinite(valor):
        return None
    if isinstance(valor, dict):
        return {chave: _valor_json_seguro(item) for chave, item in valor.items()}
    if isinstance(valor, list):
        return [_valor_json_seguro(item) for item in valor]
    return valor


def analisar_maquina(
    maquina_id: str, salvar_historico: bool = False
) -> ResultadoAnalise:
    """
    Ponto de entrada único para classificação de risco operacional.
    
    O QUE CALCULA: Classifica o estado da máquina como NORMAL, ATENCAO ou CRITICO com base em 
    limiares determinísticos de sensores e sinais de anomalia não supervisionada (Isolation Forest).
    
    O QUE NÃO CALCULA: Não prevê a data/hora de falha mecânica, nem a probabilidade calibrada 
    de quebra iminente, pois não utiliza dataset rotulado de falhas históricas.
    """
    logger.debug(
        "Classificando risco operacional por thresholds determinísticos e Isolation Forest; "
        "não representa probabilidade calibrada de falha. maquina_id=%s",
        maquina_id,
    )
    # A prescrição representa o estado atual. Picos antigos permanecem no
    # histórico, mas não devem contaminar uma leitura normal recente.
    df = carregar_janela(maquina_id, horas=24)
    if df.empty:
        df = carregar_janela(maquina_id)
    features = calcular_features(df)
    ultima_leitura = df.iloc[0].to_dict() if not df.empty else None
    tem_anomalia, motivos = detectar_anomalia(features, ultima_leitura)
    status = classificar_risco(motivos)
    recomendacao = gerar_recomendacao(status, motivos)
    resultado = ResultadoAnalise(
        maquina_id=maquina_id,
        status=status,
        motivos=motivos,
        metricas=features,
        recomendacao=recomendacao,
    )

    if salvar_historico:
        # Import local evita acoplamento/import circular no carregamento do pipeline.
        from api_tcc.models import RegistroAnalise

        RegistroAnalise.objects.create(
            maquina_id=resultado.maquina_id,
            status=resultado.status,
            motivos=_valor_json_seguro(resultado.motivos),
            metricas=_valor_json_seguro(resultado.metricas),
            recomendacao=resultado.recomendacao,
        )

    return resultado

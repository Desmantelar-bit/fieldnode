from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from decimal import Decimal
import uuid as uuid_lib


class UnidadedeMedida(models.Model):
    nome = models.CharField(max_length=100, verbose_name='Nome')

    class Meta:
        verbose_name = 'Unidade de Medida'
        verbose_name_plural = 'Unidades de Medida'

    def __str__(self):
        return self.nome


class Marca(models.Model):
    nome = models.CharField(max_length=100, verbose_name='Nome')

    class Meta:
        verbose_name = 'Marca'
        verbose_name_plural = 'Marcas'

    def __str__(self):
        return self.nome


class Modelo(models.Model):
    nome  = models.CharField(max_length=100, verbose_name='Nome')
    marca = models.ForeignKey(Marca, on_delete=models.PROTECT, verbose_name='Marca')

    class Meta:
        verbose_name = 'Modelo'
        verbose_name_plural = 'Modelos'

    def __str__(self):
        return f'{self.nome} - {self.marca.nome}'


class Combustivel(models.Model):
    tipo        = models.CharField(max_length=100, verbose_name='Tipo')
    porcentagem = models.FloatField(verbose_name='Porcentagem (%)')

    class Meta:
        verbose_name = 'Combustível'
        verbose_name_plural = 'Combustíveis'

    def __str__(self):
        return f'{self.tipo} - {self.porcentagem}%'


class Operario(models.Model):
    nome           = models.CharField(max_length=100, verbose_name='Nome')
    tempo_de_servico = models.IntegerField(verbose_name='Tempo de Serviço (anos)')
    no_banco        = models.BooleanField(default=True, verbose_name='No Banco')

    class Meta:
        verbose_name = 'Operário'
        verbose_name_plural = 'Operários'

    def __str__(self):
        return f'{self.nome} - {self.tempo_de_servico} anos - {"No banco" if self.no_banco else "Fora do banco"}'


class PressaoPneus(models.Model):
    pressao          = models.FloatField(verbose_name='Pressão')
    unidade_de_medida  = models.ForeignKey(UnidadedeMedida, on_delete=models.PROTECT, verbose_name='Unidade de Medida')

    class Meta:
        verbose_name = 'Pressão dos Pneus'
        verbose_name_plural = 'Pressões dos Pneus'

    def __str__(self):
        return f'Pressão: {self.pressao} - Unidade: {self.unidade_de_medida}'


class AlturadoCorte(models.Model):
    altura          = models.FloatField(verbose_name='Altura')
    unidade_de_medida = models.ForeignKey(UnidadedeMedida, on_delete=models.PROTECT, verbose_name='Unidade de Medida')

    class Meta:
        verbose_name = 'Altura de Corte'
        verbose_name_plural = 'Alturas de Corte'

    def __str__(self):
        return f'Altura: {self.altura} - Unidade: {self.unidade_de_medida}'


class PressaodoCorte(models.Model):
    pressao         = models.FloatField(verbose_name='Pressão')
    unidade_de_medida = models.ForeignKey(UnidadedeMedida, on_delete=models.PROTECT, verbose_name='Unidade de Medida')

    class Meta:
        verbose_name = 'Pressão de Corte'
        verbose_name_plural = 'Pressões de Corte'

    def __str__(self):
        return f'Pressão: {self.pressao} - Unidade: {self.unidade_de_medida}'


class TempUmiAmbiente(models.Model):
    temperatura = models.FloatField(verbose_name='Temperatura (°C)')
    umidade     = models.FloatField(verbose_name='Umidade (%)')

    class Meta:
        verbose_name = 'Temperatura e Umidade do Ambiente'
        verbose_name_plural = 'Temperaturas e Umidades do Ambiente'

    def __str__(self):
        return f'Temperatura: {self.temperatura} - Umidade: {self.umidade}'


# Mantém compatibilidade com imports legados enquanto a migração renomeia o modelo.
TempUmi_Ambiente = TempUmiAmbiente


class Transbordo(models.Model):
    modelo = models.ForeignKey(Modelo, on_delete=models.PROTECT, verbose_name="Modelo")
    capacidade = models.FloatField(verbose_name='Capacidade')

    class Meta:
        verbose_name = 'Transbordo'
        verbose_name_plural = 'Transbordos'

    def __str__(self):
        return f'Modelo: {self.modelo.nome} - Capacidade: {self.capacidade}'


class StatusdeOperacao(models.Model):
    em_operacao       = models.BooleanField(default=False, verbose_name='Em Operação')
    tempo_de_operacao = models.FloatField(verbose_name='Tempo de Operação (h)')

    class Meta:
        verbose_name = 'Status de Operação'
        verbose_name_plural = 'Status de Operação'

    def __str__(self):
        return f'Em Operação: {"Sim" if self.em_operacao else "Não"} - Tempo de Operação: {self.tempo_de_operacao} horas'


class EstadodeMovimento(models.Model):
    em_movimento = models.BooleanField(default=False, verbose_name='Em Movimento')
    velocidade   = models.FloatField(verbose_name='Velocidade (km/h)')

    class Meta:
        verbose_name = 'Estado de Movimento'
        verbose_name_plural = 'Estados de Movimento'

    def __str__(self):
        return f'Em Movimento: {"Sim" if self.em_movimento else "Não"} - Velocidade: {self.velocidade} km/h'


class TemperaturaMaquina(models.Model):
    temperatura = models.FloatField(verbose_name='Temperatura (°C)')
    maquina     = models.ForeignKey(Modelo, on_delete=models.PROTECT, verbose_name='Modelo da Máquina')

    class Meta:
        verbose_name = 'Temperatura da Máquina'
        verbose_name_plural = 'Temperaturas das Máquinas'

    def __str__(self):
        return f'Temperatura: {self.temperatura}'


class Colheitadeira(models.Model):
    # Relações de catálogo/configuração: não podem remover uma máquina nem seu
    # histórico operacional quando um cadastro de referência for excluído.
    modelo             = models.ForeignKey(Modelo,            on_delete=models.PROTECT, verbose_name='Modelo')
    maquina_id         = models.CharField(max_length=50, unique=True, null=True, blank=True, verbose_name='ID da Máquina (Telemetria)')
    ativo              = models.BooleanField(default=True, db_index=True, verbose_name='Ativa')
    combustivel        = models.ForeignKey(Combustivel,       on_delete=models.PROTECT, verbose_name='Combustível')
    pressao_pneus      = models.ForeignKey(PressaoPneus,      on_delete=models.PROTECT, verbose_name='Pressão dos Pneus')
    altura_do_corte    = models.ForeignKey(AlturadoCorte,     on_delete=models.PROTECT, verbose_name='Altura de Corte')
    pressao_do_corte   = models.ForeignKey(PressaodoCorte,    on_delete=models.PROTECT, verbose_name='Pressão de Corte')
    temp_umi_ambiente  = models.ForeignKey(TempUmi_Ambiente,  on_delete=models.PROTECT, verbose_name='Temp./Umidade Ambiente')
    temperatura_maquina = models.ForeignKey(TemperaturaMaquina,on_delete=models.PROTECT, verbose_name='Temperatura da Máquina')
    operario           = models.ForeignKey(Operario,          on_delete=models.PROTECT, verbose_name='Operário')
    # Embora representem estado operacional, estes registros são referenciados
    # pela máquina; PROTECT evita apagar a máquina por exclusão do snapshot.
    status_de_operacao  = models.ForeignKey(StatusdeOperacao,  on_delete=models.PROTECT, verbose_name='Status de Operação')
    estado_de_movimento = models.ForeignKey(EstadodeMovimento, on_delete=models.PROTECT, verbose_name='Estado de Movimento')

    class Meta:
        verbose_name = 'Colheitadeira'
        verbose_name_plural = 'Colheitadeiras'

    def __str__(self):
        return f'Máquina: {self.modelo.nome} - Operário: {self.operario.nome} - Em Operação: {"Sim" if self.status_de_operacao.em_operacao else "Não"} - Em Movimento: {"Sim" if self.estado_de_movimento.em_movimento else "Não"}'


class LeituraTelemetria(models.Model):
    """
    Registro de uma leitura de telemetria de campo.

    Identidade e sincronização (S1-T5):
    ─────────────────────────────────────────────────────────────
    • id            — UUID interno da linha (PK interna, NÃO é chave de idempotência)
    • device_id     — identidade do dispositivo/origem física
    • message_id    — identidade lógica da mensagem
    • (device_id, message_id) UNIQUE — chave de idempotência composta no banco
    • sequence_number — sequência para cursor de sincronização
    • timestamp     — momento do evento na origem (= event_time)
    • recebido_em   — momento em que o backend recebeu a leitura (= ingested_at)

    Compatibilidade legada:
    ─────────────────────────────────────────────────────────────
    • maquina_id  — campo legado; device_id é preenchido a partir dele quando ausente
    • machine     — FK canônica para Machine (S1-T2), nullable para dados históricos
    """

    id          = models.UUIDField(primary_key=True, default=uuid_lib.uuid4, editable=False)
    maquina_id  = models.CharField(max_length=50, verbose_name='ID da Máquina')

    # S1-T2 — FK canônica para Machine
    machine = models.ForeignKey(
        'Machine',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='leituras',
        verbose_name='Machine (FK)',
    )

    # ── S1-T5: Contrato de identidade ─────────────────────────────────────
    # device_id: identidade do dispositivo (fallback: maquina_id normalizado)
    device_id = models.CharField(
        max_length=100,
        db_index=True,
        verbose_name='Device ID',
        help_text='Identificador do hardware de origem. Fallback: maquina_id normalizado.',
    )
    # message_id: identidade lógica da mensagem — base da idempotência composta.
    # Fallback quando ausente: UUID por envio (NÃO idempotente — documentado em CONTRATO_TELEMETRIA_V1.md).
    message_id = models.CharField(
        max_length=255,
        verbose_name='Message ID',
        help_text='Identidade lógica da mensagem. Com device_id, forma a chave de idempotência.',
    )
    # sequence_number: ordenação e cursor de sincronização (responsabilidade distinta de message_id)
    sequence_number = models.BigIntegerField(
        default=0,
        verbose_name='Sequence Number',
        help_text='Número de sequência monotônico para cursor de sincronização.',
    )

    # ── S1-T5: Metadados de origem e transporte ────────────────────────────
    source = models.CharField(
        max_length=50,
        default='api',
        verbose_name='Fonte',
        help_text='Origem da telemetria: api, simulador, mqtt, gateway.',
    )
    data_origin = models.CharField(
        max_length=12,
        choices=[(value, value) for value in ("medido", "simulado", "calculado", "estimado")],
        null=True,
        blank=True,
        help_text="Proveniência conhecida pela API; nulo indica histórico ou origem ainda não comprovada.",
    )
    transport = models.CharField(
        max_length=50,
        default='http',
        verbose_name='Transporte',
        help_text='Protocolo de transporte: http, mqtt, esp-now.',
    )
    payload_hash = models.CharField(
        max_length=64,
        null=True,
        blank=True,
        verbose_name='Payload Hash',
        help_text='SHA-256 (hex, 64 chars) do payload original. Rastreabilidade — NÃO é chave de idempotência.',
    )
    sync_status = models.CharField(
        max_length=20,
        default='sincronizado',
        verbose_name='Status de Sincronização',
        help_text='Estado: sincronizado (ingestão direta), pendente (offline — Semana 8).',
    )
    priority_class = models.CharField(
        max_length=1,
        choices=[(value, value) for value in ("A", "B", "C")],
        default="C",
        db_index=True,
        verbose_name="Classe de prioridade",
        help_text="Classe de transmissão atribuída pelo contrato Sync v1.",
    )
    # ── Fim dos campos S1-T5 ───────────────────────────────────────────────

    temperatura = models.FloatField(verbose_name='Temperatura (°C)')
    vibracao    = models.FloatField(verbose_name='Vibração')
    vibracao_unit = models.CharField(max_length=20, default='indice_0_10', verbose_name='Unidade/escala da vibração')
    vibracao_rms_g = models.JSONField(null=True, blank=True, verbose_name='Vibração RMS por eixo (g)')
    vibracao_pico_g = models.JSONField(null=True, blank=True, verbose_name='Pico de vibração por eixo (g)')
    vibracao_curtose = models.JSONField(null=True, blank=True, verbose_name='Curtose de vibração por eixo')
    rpm         = models.IntegerField(
        verbose_name='RPM',
        null=True,
        blank=True,
        help_text='RPM medido; nulo quando o sensor não estiver disponível. Nulo não significa RPM zero.',
    )
    velocidade_kmh = models.FloatField(
        null=True,
        blank=True,
        verbose_name="Velocidade (km/h)",
        help_text="Velocidade GPS quando disponível; ausência não significa velocidade zero.",
    )
    regime = models.CharField(
        max_length=20,
        default="desconhecido",
        db_index=True,
        choices=[
            ("desligada", "Desligada"),
            ("marcha_lenta", "Marcha lenta"),
            ("trabalhando", "Trabalhando"),
            ("deslocamento", "Deslocamento"),
            ("desconhecido", "Desconhecido"),
        ],
    )
    evidence_quality = models.CharField(
        max_length=16,
        default="insuficiente",
        choices=[("boa", "Boa"), ("suspeita", "Suspeita"), ("insuficiente", "Insuficiente")],
        help_text="Qualidade da observação para fins de treinamento; não é confiança do modelo.",
    )
    latitude    = models.FloatField(verbose_name="Latitude", null=True, blank=True)
    longitude   = models.FloatField(verbose_name="Longitude", null=True, blank=True)
    # timestamp = event_time: momento em que o evento ocorreu na origem.
    # Mantido com este nome para compatibilidade com simuladores e dados históricos.
    timestamp   = models.DateTimeField(verbose_name='Timestamp do Sensor (event_time)', db_index=True, null=True, blank=True)
    # recebido_em = ingested_at: momento em que o backend recebeu/processou a leitura.
    recebido_em = models.DateTimeField(auto_now_add=True, verbose_name='Recebido em (ingested_at)', db_index=True)
    boot_id = models.UUIDField(null=True, blank=True, db_index=True)
    uptime_ms = models.BigIntegerField(null=True, blank=True)
    time_source = models.CharField(max_length=10, default='unsynced', choices=[(v, v) for v in ('rtc', 'gateway', 'ntp', 'unsynced')])
    clock_skew_ms = models.BigIntegerField(null=True, blank=True)
    event_time_confidence = models.FloatField(default=0.0)
    time_provenance = models.JSONField(default=dict, blank=True)
    atrasado = models.BooleanField(
        default=False,
        db_index=True,
        help_text="Indica recebimento posterior ao evento; nao e anomalia mecanica.",
    )
    agregada = models.BooleanField(
        default=False,
        db_index=True,
        help_text="Marca uma representacao agregada, nunca uma leitura original.",
    )
    trust_score = models.FloatField(
        null=True,
        blank=True,
        verbose_name='Trust Score',
        help_text='Score heuristico 0..1 calculado na ingestao; null indica dado historico nao pontuado.',
    )
    trust_factors = models.JSONField(default=list, blank=True,
        help_text="Fatores explicativos calculados para esta leitura.")
    via = models.JSONField(default=list, blank=True,
        help_text="Saltos de transporte informados pelo protocolo Data Mule.")

    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['maquina_id', '-timestamp']),
            models.Index(fields=['machine', '-timestamp']),
            models.Index(fields=['device_id', 'sequence_number']),
        ]
        # Chave de idempotência composta no banco — protege contra race conditions.
        # O serviço registrar_leitura() trata IntegrityError desta constraint como replay.
        unique_together = [('device_id', 'message_id')]
        verbose_name = 'Leitura de Telemetria'
        verbose_name_plural = 'Leituras de Telemetria'

    def __str__(self):
        return f'#{self.id} — {self.device_id}/{self.message_id} — {self.temperatura}°C — {self.timestamp}'


class DeliveryHop(models.Model):
    """Registro auditável de cada salto de transporte de uma mensagem."""

    leitura = models.ForeignKey(LeituraTelemetria, on_delete=models.CASCADE, related_name="delivery_hops")
    hop_index = models.PositiveIntegerField()
    node_id = models.CharField(max_length=100)
    recebido_em = models.DateTimeField()
    entregue_em = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["leitura", "hop_index"]
        constraints = [
            models.UniqueConstraint(fields=["leitura", "hop_index"], name="uniq_delivery_hop_per_message"),
        ]
        indexes = [models.Index(fields=["node_id", "recebido_em"])]


class TelemetryAggregate(models.Model):
    """Janela estatistica de classe C, separada de leituras instantaneas."""

    id = models.UUIDField(primary_key=True, default=uuid_lib.uuid4, editable=False)
    machine = models.ForeignKey("Machine", on_delete=models.PROTECT, related_name="telemetry_aggregates")
    device_id = models.CharField(max_length=100, db_index=True)
    boot_id = models.UUIDField(null=True, blank=True, db_index=True)
    window_start = models.DateTimeField(db_index=True)
    window_end = models.DateTimeField(db_index=True)
    priority_class = models.CharField(max_length=1, default="C")
    sample_count = models.PositiveIntegerField()
    valid_count = models.PositiveIntegerField()
    missing_count = models.PositiveIntegerField(default=0)
    statistics = models.JSONField(default=dict)
    source_message_ids = models.JSONField(default=list)
    aggregate_hash = models.CharField(max_length=64, unique=True)
    recebido_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-window_start"]
        indexes = [models.Index(fields=["machine", "-window_start"])]


class Event(models.Model):
    """Unidade persistida de algo relevante observado na telemetria."""

    class Tipo(models.TextChoices):
        TEMP_ALTA = "TEMP_ALTA", "Temperatura alta"
        VIBRACAO_ALTA = "VIBRACAO_ALTA", "Vibracao alta"
        ANOMALIA_ML = "ANOMALIA_ML", "Anomalia ML"
        ANOMALIA_ESTATISTICA = "ANOMALIA_ESTATISTICA", "Anomalia estatistica"
        TENDENCIA_RISCO = "TENDENCIA_RISCO", "Tendencia de risco"
        FALHA_DTC = "FALHA_DTC", "Falha DTC"

    class Severidade(models.TextChoices):
        NORMAL = "NORMAL", "Normal"
        ATENCAO = "ATENCAO", "Atencao"
        CRITICO = "CRITICO", "Critico"

    class Status(models.TextChoices):
        ABERTO = "ABERTO", "Aberto"
        FECHADO = "FECHADO", "Fechado"

    id = models.UUIDField(primary_key=True, default=uuid_lib.uuid4, editable=False)
    machine = models.ForeignKey(
        "Machine",
        on_delete=models.PROTECT,
        related_name="events",
        verbose_name="Machine",
    )
    leitura_origem = models.ForeignKey(
        "LeituraTelemetria",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="events",
        verbose_name="Leitura de origem",
    )
    tipo = models.CharField(max_length=40, choices=Tipo.choices, db_index=True)
    severidade = models.CharField(
        max_length=20,
        choices=Severidade.choices,
        default=Severidade.NORMAL,
        db_index=True,
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ABERTO,
        db_index=True,
    )
    trust_score_herdado = models.FloatField(
        null=True,
        blank=True,
        help_text="Trust Score copiado da leitura que originou o evento.",
    )
    evidence_quality = models.CharField(
        max_length=16,
        choices=[("boa", "Boa"), ("suspeita", "Suspeita"), ("insuficiente", "Insuficiente")],
        default="insuficiente",
        help_text="Qualidade heurística da evidência herdada da leitura de origem.",
    )
    needs_verification = models.BooleanField(
        default=True,
        help_text="Sinaliza evidência que requer verificação; não altera severidade/prioridade.",
    )
    priority_score = models.DecimalField(
        max_digits=5,
        decimal_places=4,
        null=True,
        blank=True,
        help_text=(
            "Prioridade heurística 0..1 calculada no momento da ocorrência; "
            "NULL indica evento histórico sem dados suficientes para reconstrução."
        ),
    )
    criado_em = models.DateTimeField(auto_now_add=True, db_index=True)
    atrasado = models.BooleanField(
        default=False,
        db_index=True,
        help_text="Evento descoberto por leitura recebida fora da janela esperada.",
    )
    dados_contexto = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-criado_em"]
        indexes = [
            models.Index(fields=["machine", "tipo", "status", "-criado_em"]),
            models.Index(fields=["machine", "severidade", "-criado_em"]),
        ]
        verbose_name = "Event"
        verbose_name_plural = "Events"

    def __str__(self):
        return f"{self.machine.external_code} {self.tipo} {self.severidade}"


class ThresholdOverride(models.Model):
    """Ajuste temporário de limiar por máquina, sempre limitado pelo contrato."""

    machine = models.ForeignKey("Machine", on_delete=models.PROTECT, related_name="threshold_overrides")
    metric = models.CharField(max_length=40)
    atencao = models.FloatField()
    critico = models.FloatField()
    motivo = models.TextField()
    criado_por = models.ForeignKey(User, on_delete=models.PROTECT, related_name="threshold_overrides_created")
    criado_em = models.DateTimeField(auto_now_add=True)
    expira_em = models.DateTimeField(db_index=True)

    class Meta:
        ordering = ["-criado_em"]
        indexes = [models.Index(fields=["machine", "metric", "expira_em"])]
        constraints = [
            models.CheckConstraint(condition=models.Q(atencao__lte=models.F("critico")), name="threshold_override_atencao_lte_critico"),
        ]


class Decision(models.Model):
    """Memoria persistente de uma recomendacao operacional gerada pelo sistema."""

    class Status(models.TextChoices):
        PENDENTE = "PENDENTE", "Pendente"
        ADIADA = "ADIADA", "Adiada"
        APROVADA = "APROVADA", "Aprovada"
        EM_EXECUCAO = "EM_EXECUCAO", "Em execução"
        REJEITADA = "REJEITADA", "Rejeitada"
        EXECUTADA = "EXECUTADA", "Executada"
        EXPIRADA = "EXPIRADA", "Expirada"

    id = models.UUIDField(primary_key=True, default=uuid_lib.uuid4, editable=False)
    machine = models.ForeignKey(
        "Machine",
        on_delete=models.PROTECT,
        related_name="decisions",
        verbose_name="Machine",
    )
    event = models.ForeignKey(
        "Event",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="decisions",
        verbose_name="Event",
    )
    texto = models.TextField(verbose_name="Texto da recomendacao")
    acao_recomendada = models.TextField(verbose_name="Acao recomendada")
    severidade = models.CharField(
        max_length=20,
        choices=Event.Severidade.choices,
        default=Event.Severidade.NORMAL,
        db_index=True,
    )
    confianca = models.FloatField(
        null=True,
        blank=True,
        verbose_name="Confianca",
        help_text="Confianca da recomendacao em 0..1; null quando o pipeline atual nao produz score.",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDENTE,
        db_index=True,
    )
    criado_em = models.DateTimeField(auto_now_add=True, db_index=True)
    decidido_por = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="decisions_decididas",
        verbose_name="Decidido por",
    )
    decidido_em = models.DateTimeField(null=True, blank=True)
    outcome_texto = models.TextField(null=True, blank=True)
    motivo_rejeicao = models.CharField(max_length=40, blank=True)
    detalhes = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-criado_em"]
        indexes = [
            models.Index(fields=["machine", "status", "-criado_em"]),
            models.Index(fields=["machine", "severidade", "-criado_em"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(confianca__isnull=True)
                    | (models.Q(confianca__gte=0.0) & models.Q(confianca__lte=1.0))
                ),
                name="decision_confianca_0_1_or_null",
            )
        ]
        verbose_name = "Decision"
        verbose_name_plural = "Decisions"

    def __str__(self):
        return f"{self.machine.external_code} {self.severidade} {self.status}"


class Prescription(models.Model):
    """Snapshot imutável da composição prescription.v2 ligada a uma Decision."""

    id = models.UUIDField(primary_key=True, default=uuid_lib.uuid4, editable=False)
    decision = models.OneToOneField("Decision", on_delete=models.PROTECT, related_name="prescription")
    machine = models.ForeignKey("Machine", on_delete=models.PROTECT, related_name="prescriptions")
    organization = models.ForeignKey("Organization", on_delete=models.PROTECT, null=True, blank=True, related_name="prescriptions")
    schema_version = models.CharField(max_length=40, default="prescription.v2")
    status = models.CharField(max_length=40)
    payload = models.JSONField(default=dict)
    payload_hash = models.CharField(max_length=64, unique=True)
    composition_version = models.CharField(max_length=80)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["organization", "machine", "-created_at"], name="api_tcc_pre_organiz_6ca5a1_idx")]

    def save(self, *args, **kwargs):
        if self.pk and type(self).objects.filter(pk=self.pk).exists():
            raise ValidationError("Prescription histórica é imutável; crie uma nova composição.")
        return super().save(*args, **kwargs)


class WorkOrder(models.Model):
    class Status(models.TextChoices):
        ABERTA = "ABERTA", "Aberta"
        AGENDADA = "AGENDADA", "Agendada"
        EM_EXECUCAO = "EM_EXECUCAO", "Em execucao"
        CONCLUIDA = "CONCLUIDA", "Concluida"
        CANCELADA = "CANCELADA", "Cancelada"

    id = models.UUIDField(primary_key=True, default=uuid_lib.uuid4, editable=False)
    decision = models.OneToOneField(Decision, on_delete=models.PROTECT, related_name="work_order")
    machine = models.ForeignKey("Machine", on_delete=models.PROTECT, related_name="work_orders")
    titulo = models.CharField(max_length=255)
    descricao = models.TextField()
    prioridade = models.CharField(max_length=20, choices=Event.Severidade.choices)
    responsavel_usuario = models.ForeignKey(User, null=True, blank=True, on_delete=models.PROTECT, related_name="assigned_work_orders")
    responsavel_contato = models.ForeignKey("MaintenanceContact", null=True, blank=True, on_delete=models.PROTECT, related_name="assigned_work_orders")
    prazo = models.DateTimeField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ABERTA, db_index=True)
    checklist = models.JSONField(default=list, blank=True)
    pecas_sugeridas = models.JSONField(null=True, blank=True)
    criado_por = models.ForeignKey(User, on_delete=models.PROTECT, related_name="created_work_orders")
    historico = models.JSONField(default=list, blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    concluida_em = models.DateTimeField(null=True, blank=True, db_index=True)

    class Meta:
        ordering = ["prazo", "-criado_em"]
        constraints = [models.CheckConstraint(condition=(models.Q(responsavel_usuario__isnull=False, responsavel_contato__isnull=True) | models.Q(responsavel_usuario__isnull=True, responsavel_contato__isnull=False)), name="workorder_exactly_one_responsavel")]


class Part(models.Model):
    """Peça cadastrada dentro de uma organização; desativar preserva histórico."""
    id = models.UUIDField(primary_key=True, default=uuid_lib.uuid4, editable=False)
    organization = models.ForeignKey("Organization", on_delete=models.PROTECT, related_name="parts")
    sku = models.CharField(max_length=80)
    name = models.CharField(max_length=180)
    description = models.TextField(blank=True)
    manufacturer = models.CharField(max_length=120, blank=True)
    compatible_machine_models = models.JSONField(default=list, blank=True)
    unit = models.CharField(max_length=30)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["organization", "sku"], name="uniq_part_org_sku")]
        indexes = [models.Index(fields=["organization", "active", "sku"])]


class StockItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid_lib.uuid4, editable=False)
    organization = models.ForeignKey("Organization", on_delete=models.PROTECT, related_name="stock_items")
    part = models.ForeignKey(Part, on_delete=models.PROTECT, related_name="stock_items")
    quantity_on_hand = models.DecimalField(max_digits=14, decimal_places=3, validators=[MinValueValidator(Decimal("0"))])
    quantity_reserved = models.DecimalField(max_digits=14, decimal_places=3, default=Decimal("0"), validators=[MinValueValidator(Decimal("0"))])
    location = models.CharField(max_length=120)
    ultima_contagem = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["organization", "part", "location"], name="uniq_stock_org_part_location")]

    @property
    def available_quantity(self):
        return self.quantity_on_hand - self.quantity_reserved


class StockMovement(models.Model):
    class Type(models.TextChoices):
        ENTRADA = "ENTRADA", "Entrada"
        RESERVA = "RESERVA", "Reserva"
        LIBERACAO_RESERVA = "LIBERACAO_RESERVA", "Liberação de reserva"
        CONSUMO = "CONSUMO", "Consumo"
        AJUSTE = "AJUSTE", "Ajuste"
        TRANSFERENCIA = "TRANSFERENCIA", "Transferência"

    id = models.UUIDField(primary_key=True, default=uuid_lib.uuid4, editable=False)
    organization = models.ForeignKey("Organization", on_delete=models.PROTECT, related_name="stock_movements")
    part = models.ForeignKey(Part, on_delete=models.PROTECT, related_name="stock_movements")
    stock_item = models.ForeignKey(StockItem, on_delete=models.PROTECT, related_name="movements")
    movement_type = models.CharField(max_length=24, choices=Type.choices)
    quantity = models.DecimalField(max_digits=14, decimal_places=3, validators=[MinValueValidator(Decimal("0.001"))])
    work_order = models.ForeignKey(WorkOrder, null=True, blank=True, on_delete=models.PROTECT, related_name="stock_movements")
    checklist_run = models.ForeignKey("ChecklistRun", null=True, blank=True, on_delete=models.PROTECT, related_name="stock_movements")
    reference_id = models.CharField(max_length=120, blank=True)
    performed_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.PROTECT, related_name="stock_movements")
    occurred_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    idempotency_key = models.CharField(max_length=120, unique=True)
    reason = models.TextField(blank=True)

    def save(self, *args, **kwargs):
        if self.pk and type(self).objects.filter(pk=self.pk).exists():
            raise ValidationError("Movimentação de estoque é imutável; registre um ajuste compensatório.")
        return super().save(*args, **kwargs)


class PurchaseRequest(models.Model):
    class Status(models.TextChoices):
        ABERTA = "ABERTA", "Aberta"
        EM_ANALISE = "EM_ANALISE", "Em análise"
        APROVADA = "APROVADA", "Aprovada"
        REJEITADA = "REJEITADA", "Rejeitada"
        ATENDIDA = "ATENDIDA", "Atendida"
        CANCELADA = "CANCELADA", "Cancelada"

    id = models.UUIDField(primary_key=True, default=uuid_lib.uuid4, editable=False)
    organization = models.ForeignKey("Organization", on_delete=models.PROTECT, related_name="purchase_requests")
    part = models.ForeignKey(Part, on_delete=models.PROTECT, related_name="purchase_requests")
    quantity_requested = models.DecimalField(max_digits=14, decimal_places=3, validators=[MinValueValidator(Decimal("0.001"))])
    work_order = models.ForeignKey(WorkOrder, null=True, blank=True, on_delete=models.PROTECT, related_name="purchase_requests")
    reason = models.TextField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ABERTA)
    requested_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name="purchase_requests")
    requested_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class ChecklistRun(models.Model):
    class Status(models.TextChoices):
        NAO_INICIADO = "NAO_INICIADO", "Não iniciado"
        EM_EXECUCAO = "EM_EXECUCAO", "Em execução"
        AGUARDANDO_VERIFICACAO = "AGUARDANDO_VERIFICACAO", "Aguardando verificação"
        VERIFICADO = "VERIFICADO", "Verificado"
        BLOQUEADO = "BLOQUEADO", "Bloqueado"
        CANCELADO = "CANCELADO", "Cancelado"

    id = models.UUIDField(primary_key=True, default=uuid_lib.uuid4, editable=False)
    organization = models.ForeignKey("Organization", on_delete=models.PROTECT, related_name="checklist_runs")
    work_order = models.OneToOneField(WorkOrder, on_delete=models.PROTECT, related_name="checklist_run")
    prescription = models.ForeignKey("Prescription", null=True, blank=True, on_delete=models.PROTECT, related_name="checklist_runs")
    playbook_id = models.CharField(max_length=120, blank=True)
    playbook_version = models.CharField(max_length=40, blank=True)
    playbook_hash = models.CharField(max_length=64, blank=True)
    machine = models.ForeignKey("Machine", on_delete=models.PROTECT, related_name="checklist_runs")
    executor = models.ForeignKey(User, on_delete=models.PROTECT, related_name="checklist_runs")
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=28, choices=Status.choices, default=Status.NAO_INICIADO)
    device_id = models.CharField(max_length=120, blank=True)
    sync_status = models.CharField(max_length=24, default="PENDENTE")
    executor_signature = models.TextField(blank=True)
    verifier = models.ForeignKey(User, null=True, blank=True, on_delete=models.PROTECT, related_name="verified_checklist_runs")
    verifier_signature = models.TextField(blank=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [models.Index(fields=["organization", "status", "updated_at"])]


class ChecklistStepExecution(models.Model):
    class Status(models.TextChoices):
        PENDENTE = "PENDENTE", "Pendente"
        EM_EXECUCAO = "EM_EXECUCAO", "Em execução"
        CONCLUIDA = "CONCLUIDA", "Concluída"
        BLOQUEADA = "BLOQUEADA", "Bloqueada"
        AGUARDANDO_EVIDENCIA = "AGUARDANDO_EVIDENCIA", "Aguardando evidência"
        AGUARDANDO_VERIFICACAO = "AGUARDANDO_VERIFICACAO", "Aguardando verificação"

    id = models.UUIDField(primary_key=True, default=uuid_lib.uuid4, editable=False)
    checklist_run = models.ForeignKey(ChecklistRun, on_delete=models.CASCADE, related_name="steps")
    step_id = models.CharField(max_length=120)
    step_order = models.PositiveIntegerField()
    definition = models.JSONField(default=dict)
    status = models.CharField(max_length=28, choices=Status.choices, default=Status.PENDENTE)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    executor = models.ForeignKey(User, on_delete=models.PROTECT, related_name="checklist_step_executions")
    observation = models.TextField(blank=True)
    duration_seconds = models.PositiveIntegerField(null=True, blank=True)
    blocked_reason = models.TextField(blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["checklist_run", "step_id"], name="uniq_checklist_run_step")]
        ordering = ["step_order", "id"]


class Evidence(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid_lib.uuid4, editable=False)
    checklist_run = models.ForeignKey(ChecklistRun, on_delete=models.PROTECT, related_name="evidences")
    step_execution = models.ForeignKey(ChecklistStepExecution, on_delete=models.PROTECT, related_name="evidences")
    evidence_type = models.CharField(max_length=24)
    file = models.FileField(upload_to="fieldnode/evidence/%Y/%m/%d/", null=True, blank=True)
    file_hash = models.CharField(max_length=64, blank=True)
    mime_type = models.CharField(max_length=120, blank=True)
    file_size = models.PositiveBigIntegerField(null=True, blank=True)
    storage_reference = models.CharField(max_length=255, blank=True)
    captured_at = models.DateTimeField(null=True, blank=True)
    captured_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name="evidences")
    device_id = models.CharField(max_length=120, blank=True)
    sync_status = models.CharField(max_length=24, default="PENDENTE")
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["step_execution", "file_hash"], name="uniq_step_evidence_hash")]


class Measurement(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid_lib.uuid4, editable=False)
    step_execution = models.ForeignKey(ChecklistStepExecution, on_delete=models.PROTECT, related_name="measurements")
    field = models.CharField(max_length=120)
    value = models.DecimalField(max_digits=18, decimal_places=6)
    unit = models.CharField(max_length=30)
    measured_at = models.DateTimeField()
    measured_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name="measurements")
    expected_min = models.DecimalField(max_digits=18, decimal_places=6, null=True, blank=True)
    expected_max = models.DecimalField(max_digits=18, decimal_places=6, null=True, blank=True)
    result_status = models.CharField(max_length=20)
    justification = models.TextField(blank=True)
    local_id = models.CharField(max_length=120, unique=True)


class Reevaluation(models.Model):
    class Resultado(models.TextChoices):
        SINTOMA_CESSOU = "SINTOMA_CESSOU", "Sintoma cessou"
        SINTOMA_PERSISTE = "SINTOMA_PERSISTE", "Sintoma persiste"
        DADOS_INSUFICIENTES = "DADOS_INSUFICIENTES", "Dados insuficientes"
        REINCIDENTE = "REINCIDENTE", "Reincidente"

    work_order = models.OneToOneField("WorkOrder", on_delete=models.PROTECT, related_name="reevaluation")
    decision = models.ForeignKey("Decision", on_delete=models.PROTECT, related_name="reevaluations")
    machine = models.ForeignKey("Machine", on_delete=models.PROTECT, related_name="reevaluations")
    regra = models.JSONField(default=dict)
    regra_versao = models.CharField(max_length=50)
    referencia_conclusao = models.DateTimeField(null=True, blank=True)
    janela_antes_inicio = models.DateTimeField(null=True, blank=True)
    janela_antes_fim = models.DateTimeField(null=True, blank=True)
    janela_depois_inicio = models.DateTimeField(null=True, blank=True)
    janela_depois_fim = models.DateTimeField(null=True, blank=True)
    leituras_antes = models.PositiveIntegerField(default=0)
    leituras_depois = models.PositiveIntegerField(default=0)
    leitura_ids_antes = models.JSONField(default=list, blank=True)
    leitura_ids_depois = models.JSONField(default=list, blank=True)
    metricas = models.JSONField(default=dict, blank=True)
    resultado = models.CharField(max_length=24, choices=Resultado.choices)
    motivo_insuficiencia = models.TextField(blank=True)
    origem_dados = models.CharField(max_length=30, blank=True)
    resultado_informado = models.CharField(max_length=24, blank=True, null=True, choices=Resultado.choices)
    informado_por = models.ForeignKey(User, null=True, blank=True, on_delete=models.PROTECT, related_name="reevaluation_reports")
    informado_em = models.DateTimeField(null=True, blank=True)
    observacao_informada = models.TextField(blank=True)
    resultado_telemetria = models.CharField(max_length=24, blank=True, null=True, choices=Resultado.choices)
    evidencia_telemetria = models.JSONField(default=dict, blank=True)
    estado_consolidado = models.CharField(max_length=32, default="AGUARDANDO_VERIFICACAO")
    algoritmo_versao = models.CharField(max_length=50, default="reevaluation-v1")
    executada_em = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["work_order", "regra_versao"], name="uniq_reeval_workorder_rule_version"),
        ]
        ordering = ["-executada_em"]


class Reincidence(models.Model):
    """Retorno de um sintoma previamente resolvido, nunca uma persistência."""

    class Status(models.TextChoices):
        ABERTA = "ABERTA", "Aberta"
        ANALISADA = "ANALISADA", "Analisada"
        ENCERRADA = "ENCERRADA", "Encerrada"

    id = models.UUIDField(primary_key=True, default=uuid_lib.uuid4, editable=False)
    organization = models.ForeignKey("Organization", on_delete=models.PROTECT, related_name="reincidences")
    machine = models.ForeignKey("Machine", on_delete=models.PROTECT, related_name="reincidences")
    rule_id = models.CharField(max_length=120)
    symptom_key = models.CharField(max_length=160)
    previous_decision = models.ForeignKey("Decision", on_delete=models.PROTECT, related_name="previous_reincidences")
    current_decision = models.ForeignKey("Decision", on_delete=models.PROTECT, related_name="current_reincidences")
    previous_work_order = models.ForeignKey("WorkOrder", on_delete=models.PROTECT, related_name="previous_reincidences")
    current_work_order = models.ForeignKey("WorkOrder", on_delete=models.PROTECT, related_name="current_reincidences")
    previous_resolution_at = models.DateTimeField()
    detected_at = models.DateTimeField()
    window_days = models.PositiveIntegerField()
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ABERTA)
    evidence_references = models.JSONField(default=dict, blank=True)
    escalation_status = models.CharField(max_length=32, default="PENDENTE")
    escalation_reason = models.TextField(blank=True)
    proposed_playbook_id = models.CharField(max_length=120, blank=True)
    proposed_playbook_version = models.CharField(max_length=40, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["previous_work_order", "current_work_order", "symptom_key"], name="uniq_reincidence_workorders_symptom")]
        indexes = [models.Index(fields=["organization", "machine", "rule_id", "detected_at"])]


class LabeledWindow(models.Model):
    """Janela rotulada com rastreabilidade da decisão e da regra aplicada."""

    class Label(models.TextChoices):
        ACAO_ASSOCIADA_RESOLUCAO = "acao_associada_resolucao", "Ação associada à resolução"
        NEGATIVO = "negativo", "Negativo"
        POSITIVO = "positivo", "Positivo"

    class LabelSource(models.TextChoices):
        HUMANO = "humano", "Humano"
        TELEMETRIA = "telemetria", "Telemetria"
        AMBOS = "ambos", "Ambos"

    id = models.UUIDField(primary_key=True, default=uuid_lib.uuid4, editable=False)
    machine = models.ForeignKey("Machine", on_delete=models.PROTECT, related_name="labeled_windows")
    organization = models.ForeignKey("Organization", on_delete=models.PROTECT, null=True, blank=True, related_name="labeled_windows")
    decision = models.ForeignKey("Decision", on_delete=models.PROTECT, related_name="labeled_windows")
    janela_inicio = models.DateTimeField()
    janela_fim = models.DateTimeField()
    features = models.JSONField(default=dict)
    label = models.CharField(max_length=40, choices=Label.choices)
    categoria = models.CharField(max_length=80)
    justificativa = models.TextField()
    fonte_rotulo = models.CharField(max_length=20, choices=LabelSource.choices)
    regra_versao = models.CharField(max_length=50)
    elegivel_exportacao = models.BooleanField(default=True, db_index=True)
    motivo_exclusao = models.TextField(blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["machine__external_code", "janela_inicio", "id"]
        constraints = [
            models.UniqueConstraint(fields=["decision", "regra_versao"], name="uniq_labeled_window_decision_rule"),
        ]
        indexes = [models.Index(fields=["organization", "elegivel_exportacao"])]


class MachineSpec(models.Model):
    """Contexto cadastral e limites experimentais de uma máquina específica."""

    machine = models.OneToOneField("Machine", on_delete=models.PROTECT, related_name="spec")
    modelo = models.CharField(max_length=150, blank=True)
    ano = models.PositiveIntegerField(null=True, blank=True, validators=[MinValueValidator(1900), MaxValueValidator(2100)])
    horas_motor = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0)])
    limites_json = models.JSONField(default=dict, blank=True)
    origem = models.CharField(max_length=80, blank=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    def clean(self):
        super().clean()
        if self.horas_motor is not None and self.pk:
            anterior = type(self).objects.filter(pk=self.pk).values_list("horas_motor", flat=True).first()
            if anterior is not None and self.horas_motor < anterior:
                raise ValidationError({"horas_motor": "horas_motor não pode diminuir silenciosamente."})

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)


class MaintenanceRecord(models.Model):
    """Registro histórico de manutenção, sem inferir diagnóstico."""

    machine = models.ForeignKey("Machine", on_delete=models.PROTECT, related_name="maintenance_records")
    registro_id = models.CharField(max_length=100, blank=True)
    data = models.DateField()
    tipo = models.CharField(max_length=100)
    pecas = models.JSONField(default=list, blank=True)
    horas_motor = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0)])
    observacao = models.TextField(blank=True)
    origem = models.CharField(max_length=80, blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-data", "-criado_em"]
        constraints = [
            models.UniqueConstraint(fields=["machine", "registro_id"], condition=~models.Q(registro_id=""), name="uniq_maintenance_machine_record_id"),
        ]
        indexes = [models.Index(fields=["machine", "-data"])]

    def clean(self):
        super().clean()
        if self.horas_motor is not None:
            previous = type(self).objects.filter(machine=self.machine, data__lt=self.data, horas_motor__isnull=False).order_by("-data").first()
            if previous and self.horas_motor < previous.horas_motor:
                raise ValidationError({"horas_motor": "horímetro inferior ao histórico anterior; revisar o registro."})


class RegistroAnalise(models.Model):
    """Snapshot auditável de uma decisão do pipeline de IA."""

    id = models.UUIDField(primary_key=True, default=uuid_lib.uuid4, editable=False)
    maquina_id = models.CharField(max_length=50)
    status = models.CharField(max_length=20)
    motivos = models.JSONField(default=list)
    metricas = models.JSONField(default=dict)
    recomendacao = models.TextField(null=True, blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-criado_em']
        indexes = [models.Index(fields=['maquina_id', 'criado_em'])]


class TelemetriaInvalida(models.Model):
    """
    Dead-letter para payloads rejeitados na ingestão.

    Payload é preservado para auditoria e diagnóstico de sensor.
    Não usamos tabela compartilhada com LeituraTelemetria porque
    dados inválidos frequentemente chegam sem os campos obrigatórios.
    """

    payload_raw = models.TextField(
        verbose_name="Payload Bruto", help_text="JSON original, truncado em 2000 chars"
    )
    motivo_rejeicao = models.CharField(
        max_length=500, verbose_name="Motivo da Rejeição"
    )
    maquina_id = models.CharField(
        max_length=50,
        verbose_name="ID da Máquina",
        default="desconhecida",
        db_index=True,
    )
    recebido_em = models.DateTimeField(
        auto_now_add=True, verbose_name="Recebido em", db_index=True
    )

    class Meta:
        ordering = ['-recebido_em']
        verbose_name = 'Telemetria Inválida'
        verbose_name_plural = 'Telemetrias Inválidas'

    def __str__(self):
        return f'{self.maquina_id} — {self.motivo_rejeicao[:60]} — {self.recebido_em}'


class DeadLetterEntry(models.Model):
    """Falha inesperada de processamento que precisa ser inspecionada.

    Diferente de ``TelemetriaInvalida``, esta tabela não representa rejeição de
    payload. Ela registra uma leitura elegível que falhou em uma etapa
    downstream, sem implementar retry ou reprocessamento.
    """

    class Contexto(models.TextChoices):
        VALIDACAO = "VALIDACAO", "Validação"
        EVENTO = "EVENTO", "Evento"
        DECISAO = "DECISAO", "Decisão"
        AGENTIC_LLM = "AGENTIC_LLM", "Agentic LLM"
        SYNC = "SYNC", "Sincronização"
        REPLICATION = "REPLICATION", "Replicação"
        MQTT_SPOOF = "MQTT_SPOOF", "Tentativa de spoof MQTT"
        WEBHOOK = "WEBHOOK", "Webhook"

    id = models.UUIDField(primary_key=True, default=uuid_lib.uuid4, editable=False)
    contexto = models.CharField(max_length=20, choices=Contexto.choices, db_index=True)
    payload_referencia = models.JSONField(default=dict)
    motivo = models.CharField(max_length=500)
    tentativas = models.PositiveIntegerField(default=1)
    criado_em = models.DateTimeField(auto_now_add=True, db_index=True)
    resolvido = models.BooleanField(default=False, db_index=True)

    class Meta:
        ordering = ["resolvido", "-criado_em"]
        indexes = [
            models.Index(fields=["resolvido", "-criado_em"]),
            models.Index(fields=["contexto", "-criado_em"]),
        ]
        verbose_name = "Entrada da Dead Letter Queue"
        verbose_name_plural = "Entradas da Dead Letter Queue"

    def __str__(self):
        return f"{self.contexto} — {self.motivo[:80]} — {self.criado_em}"


class DeviceCredential(models.Model):
    """Credential registry for a stable device identity (never stores plaintext)."""

    device_id = models.CharField(max_length=100, unique=True, db_index=True)
    username = models.CharField(max_length=100, unique=True)
    credential_hash = models.CharField(max_length=256)
    active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    revoked_at = models.DateTimeField(null=True, blank=True)
    rotated_at = models.DateTimeField(null=True, blank=True)
    provisioning_state = models.CharField(max_length=20, default="pending")
    http_key_hash = models.CharField(max_length=64, blank=True)
    http_created_at = models.DateTimeField(null=True, blank=True)
    http_revoked_at = models.DateTimeField(null=True, blank=True)
    http_last_seen_at = models.DateTimeField(null=True, blank=True)
    http_previous_key_hash = models.CharField(max_length=64, blank=True)
    http_rotation_deadline = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Credencial de dispositivo"
        verbose_name_plural = "Credenciais de dispositivos"

    def __str__(self):
        return f"{self.device_id} ({'ativa' if self.active else 'revogada'})"


class LinkSample(models.Model):
    """Observação persistida de um enlace; ausência nunca vira zero inventado."""

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Ativo"
        DEGRADED = "DEGRADED", "Degradado"
        INACTIVE = "INACTIVE", "Inativo"
        UNKNOWN = "UNKNOWN", "Desconhecido"

    class MeasurementStatus(models.TextChoices):
        MEASURED = "MEASURED", "Medido"
        CALCULATED = "CALCULATED", "Calculado"
        SIMULATED = "SIMULATED", "Simulado"
        UNAVAILABLE = "UNAVAILABLE", "Indisponível"

    id = models.UUIDField(primary_key=True, default=uuid_lib.uuid4, editable=False)
    organization = models.ForeignKey("Organization", on_delete=models.PROTECT, related_name="link_samples")
    machine = models.ForeignKey("Machine", on_delete=models.PROTECT, related_name="link_samples")
    device_id = models.CharField(max_length=100, db_index=True)
    link_type = models.CharField(max_length=32)
    link_id = models.CharField(max_length=100)
    observed_status = models.CharField(max_length=12, choices=Status.choices, default=Status.UNKNOWN)
    observed_at = models.DateTimeField(db_index=True)
    last_contact_at = models.DateTimeField(null=True, blank=True)
    latency_ms = models.FloatField(null=True, blank=True)
    backlog_count = models.PositiveIntegerField(null=True, blank=True)
    rssi_dbm = models.FloatField(null=True, blank=True)
    snr_db = models.FloatField(null=True, blank=True)
    per_percent = models.FloatField(null=True, blank=True)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    measurement_source = models.CharField(max_length=50)
    measurement_status = models.CharField(max_length=16, choices=MeasurementStatus.choices, default=MeasurementStatus.UNAVAILABLE)
    sample_id = models.CharField(max_length=100, unique=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-observed_at", "-created_at"]
        indexes = [
            models.Index(fields=["organization", "machine", "link_type", "link_id", "-observed_at"]),
            models.Index(fields=["organization", "observed_at"]),
        ]

    def clean(self):
        super().clean()
        if self.machine_id and self.organization_id and self.machine.organization_id != self.organization_id:
            raise ValidationError("A máquina e a amostra devem pertencer à mesma organização.")
        if self.latitude is not None and not -90 <= self.latitude <= 90:
            raise ValidationError({"latitude": "Latitude fora da faixa válida."})
        if self.longitude is not None and not -180 <= self.longitude <= 180:
            raise ValidationError({"longitude": "Longitude fora da faixa válida."})
        if (self.latitude is None) != (self.longitude is None):
            raise ValidationError("Latitude e longitude devem aparecer juntas.")
        for field in ("latency_ms", "rssi_dbm", "snr_db", "per_percent"):
            value = getattr(self, field)
            if value is not None and value < 0 and field in {"latency_ms", "per_percent"}:
                raise ValidationError({field: "Valor não pode ser negativo."})

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)


class WorkerHeartbeat(models.Model):
    """Estado compartilhado do worker MQTT, consultável pela API."""

    worker_name = models.CharField(max_length=80, unique=True)
    instance_id = models.CharField(max_length=80)
    last_heartbeat_at = models.DateTimeField(db_index=True)
    status = models.CharField(max_length=20, default="running")

    class Meta:
        verbose_name = "Heartbeat do worker"
        verbose_name_plural = "Heartbeats dos workers"

    def __str__(self):
        return f"{self.worker_name} ({self.status})"


class SecurityCounter(models.Model):
    """Shared, database-backed fixed-window counters used for auth abuse controls."""

    key = models.CharField(max_length=64, primary_key=True)
    count = models.PositiveIntegerField(default=0)
    window_started_at = models.DateTimeField()
    expires_at = models.DateTimeField(db_index=True)

    class Meta:
        indexes = [models.Index(fields=["expires_at"])]


class DomainChange(models.Model):
    """Append-only replication envelope ordered by a hybrid logical clock."""

    id = models.UUIDField(primary_key=True, default=uuid_lib.uuid4, editable=False)
    node_id = models.CharField(max_length=64, db_index=True)
    origin_node = models.CharField(max_length=64, db_index=True, blank=True, default="")
    hlc_l = models.BigIntegerField()
    hlc_c = models.PositiveBigIntegerField()
    entity = models.CharField(max_length=80)
    entity_id = models.CharField(max_length=100)
    op = models.CharField(max_length=20)
    payload_hash = models.CharField(max_length=64)
    payload = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["hlc_l", "hlc_c", "node_id"]
        constraints = [
            models.UniqueConstraint(
                fields=["node_id", "hlc_l", "hlc_c"],
                name="domainchange_node_hlc_unique",
            )
        ]


class ReplicationPeer(models.Model):
    """Credencial e ACK cumulativo do canal de domínio de um peer."""

    node_id = models.CharField(max_length=64, unique=True)
    endpoint_url = models.URLField(blank=True)
    credential_hash = models.CharField(max_length=64)
    active = models.BooleanField(default=True, db_index=True)
    ack_hlc_l = models.BigIntegerField(default=0)
    ack_hlc_c = models.PositiveBigIntegerField(default=0)
    received_ack_hlc_l = models.BigIntegerField(default=0)
    received_ack_hlc_c = models.PositiveBigIntegerField(default=0)
    sent_ack_hlc_l = models.BigIntegerField(default=0)
    sent_ack_hlc_c = models.PositiveBigIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["node_id"]


class Proposal(models.Model):
    """Alteração de domínio que exige decisão no nó que possui a entidade."""

    class Status(models.TextChoices):
        PENDENTE = "PENDENTE", "Pendente"
        ACEITA = "ACEITA", "Aceita"
        REJEITADA = "REJEITADA", "Rejeitada"

    id = models.UUIDField(primary_key=True, default=uuid_lib.uuid4, editable=False)
    entity = models.CharField(max_length=80)
    entity_id = models.CharField(max_length=100)
    source_node = models.CharField(max_length=64)
    change_hlc_l = models.BigIntegerField()
    change_hlc_c = models.PositiveBigIntegerField()
    payload = models.JSONField(default=dict)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDENTE, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        constraints = [models.UniqueConstraint(
            fields=["entity", "entity_id", "change_hlc_l", "change_hlc_c"],
            name="proposal_entity_hlc_unique",
        )]


class ConflictLog(models.Model):
    """Registro explicável das duas versões que disputaram uma entidade."""

    entity = models.CharField(max_length=80)
    entity_id = models.CharField(max_length=100)
    local_version = models.JSONField(default=dict)
    incoming_version = models.JSONField(default=dict)
    winner = models.CharField(max_length=16)
    reason = models.CharField(max_length=120)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]


class IdempotencyKey(models.Model):
    """Replay ledger for user mutations received after an offline retry."""

    id = models.UUIDField(primary_key=True, default=uuid_lib.uuid4, editable=False)
    key = models.CharField(max_length=128, unique=True)
    actor = models.ForeignKey(User, on_delete=models.PROTECT)
    request_hash = models.CharField(max_length=64)
    response_status = models.PositiveSmallIntegerField(default=102)
    response_payload = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]


class AuditLogQuerySet(models.QuerySet):
    def bulk_create(self, objs, **kwargs):
        if kwargs.get("update_conflicts"):
            raise TypeError("AuditLog é append-only.")
        return super().bulk_create(objs, **kwargs)

    def update(self, **kwargs):
        raise TypeError("AuditLog é append-only.")

    def delete(self):
        raise TypeError("AuditLog é append-only.")

    def bulk_update(self, objs, fields, **kwargs):
        raise TypeError("AuditLog é append-only.")

    def _raw_delete(self, using):
        raise TypeError("AuditLog é append-only.")


class AuditLogManager(models.Manager.from_queryset(AuditLogQuerySet)):
    pass


class AuditLog(models.Model):
    """Append-only audit trail. Legacy fields remain for S2-T2 events."""

    actor = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    actor_key = models.CharField(max_length=64, blank=True, db_index=True)
    action = models.CharField(max_length=64, db_index=True)
    result = models.CharField(max_length=24)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    object_type = models.CharField(max_length=100, blank=True)
    object_id = models.CharField(max_length=100, blank=True)
    ip = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=512, blank=True)
    correlation_id = models.CharField(max_length=100, blank=True, db_index=True)
    before_hash = models.CharField(max_length=64, blank=True)
    after_hash = models.CharField(max_length=64, blank=True)
    criado_em = models.DateTimeField(auto_now_add=True, db_index=True)

    objects = AuditLogManager()

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["action", "-created_at"])]

    def save(self, *args, **kwargs):
        if self.pk and type(self).objects.filter(pk=self.pk).exists():
            raise TypeError("AuditLog é append-only.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise TypeError("AuditLog é append-only.")


# ---------------------------------------------------------------------------
# S1-T1 — Fundação Multi-tenant + Machine Canônica
# ---------------------------------------------------------------------------

class AuditChain(models.Model):
    """Cadeia verificavel dos fatos de auditoria."""

    id = models.UUIDField(primary_key=True, default=uuid_lib.uuid4, editable=False)
    seq = models.PositiveBigIntegerField(unique=True)
    entity = models.CharField(max_length=120)
    entity_id = models.CharField(max_length=120)
    payload = models.JSONField(default=dict)
    payload_hash = models.CharField(max_length=64)
    prev_hash = models.CharField(max_length=64)
    hash = models.CharField(max_length=64, db_index=True)
    hlc_l = models.BigIntegerField(default=0)
    hlc_c = models.PositiveBigIntegerField(default=0)
    node_id = models.CharField(max_length=80, default="cloud")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["seq"]
        constraints = [
            models.UniqueConstraint(fields=["node_id", "hlc_l", "hlc_c"], name="audit_chain_node_hlc_unique"),
        ]


class AuditChainAnchor(models.Model):
    """Ancora exportavel para comparacao entre gateway e nuvem."""

    id = models.UUIDField(primary_key=True, default=uuid_lib.uuid4, editable=False)
    node_id = models.CharField(max_length=80)
    seq = models.PositiveBigIntegerField()
    chain_hash = models.CharField(max_length=64)
    external_reference = models.CharField(max_length=200, blank=True)
    anchored_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-anchored_at"]
        constraints = [
            models.UniqueConstraint(fields=["node_id", "seq", "chain_hash"], name="audit_anchor_identity_unique"),
        ]


class Organization(models.Model):
    """Tenant raiz: agrupa usuários e máquinas de uma mesma operação agrícola."""

    id        = models.UUIDField(primary_key=True, default=uuid_lib.uuid4, editable=False)
    nome      = models.CharField(max_length=255, verbose_name="Nome")
    criado_em = models.DateTimeField(auto_now_add=True, verbose_name="Criado em")

    class Meta:
        verbose_name = "Organização"
        verbose_name_plural = "Organizações"

    def __str__(self):
        return self.nome


class MaintenanceContact(models.Model):
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="maintenance_contacts")
    nome = models.CharField(max_length=255)
    funcao = models.CharField(max_length=120)
    email = models.EmailField()
    telefone_profissional = models.CharField(max_length=40, blank=True)
    ativo = models.BooleanField(default=True)


class OrganizationPolicy(models.Model):
    organization = models.OneToOneField(Organization, on_delete=models.CASCADE, related_name="policy")
    custo_hora_parada = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0.00"))],
        help_text="Premissa opcional informada pelo cliente, em BRL por hora.",
    )
    moeda = models.CharField(max_length=3, default="BRL")
    prazo_por_severidade = models.JSONField(default=dict, blank=True)
    webhook_url = models.URLField(blank=True)
    webhook_secret = models.CharField(max_length=255, blank=True)
    reevaluation_policy = models.JSONField(default=dict, blank=True)
    retention_policy = models.JSONField(
        default=dict,
        blank=True,
        help_text="Prazos aprovados por categoria, em dias; vazio nao autoriza exclusao automatica.",
    )
    retention_policy_version = models.CharField(max_length=40, blank=True)
    retention_policy_effective_at = models.DateTimeField(null=True, blank=True)

    def clean(self):
        super().clean()
        if self.moeda != "BRL":
            raise ValidationError({"moeda": "A política financeira atual suporta somente BRL."})
        if not isinstance(self.prazo_por_severidade, dict):
            raise ValidationError({"prazo_por_severidade": "Informe um objeto por severidade."})
        valid = set(Event.Severidade.values)
        unknown = set(self.prazo_por_severidade) - valid
        if unknown:
            raise ValidationError({"prazo_por_severidade": f"Severidade desconhecida: {sorted(unknown)}"})
        for severity, minutes in self.prazo_por_severidade.items():
            if isinstance(minutes, bool) or not isinstance(minutes, int) or minutes <= 0:
                raise ValidationError({"prazo_por_severidade": f"Prazo inválido para {severity}. Use inteiro positivo em minutos."})

    def save(self, *args, **kwargs):
        if not isinstance(self.retention_policy, dict):
            raise ValidationError({"retention_policy": "Informe um objeto por categoria."})
        allowed = {"telemetria_bruta", "telemetria_canonica", "telemetria_agregada", "eventos", "incidentes", "gps", "auxiliares"}
        unknown = set(self.retention_policy) - allowed
        if unknown:
            raise ValidationError({"retention_policy": f"Categoria desconhecida: {sorted(unknown)}"})
        for category, days in self.retention_policy.items():
            if isinstance(days, bool) or not isinstance(days, int) or not 1 <= days <= 36500:
                raise ValidationError({"retention_policy": f"Prazo invalido para {category}. Use inteiro entre 1 e 36500 dias."})
        self.full_clean()
        return super().save(*args, **kwargs)


class Incident(models.Model):
    """Agrupamento operacional de eventos; proximidade não prova causalidade."""

    class Status(models.TextChoices):
        ABERTO = "ABERTO", "Aberto"
        FECHADO = "FECHADO", "Fechado"

    id = models.UUIDField(primary_key=True, default=uuid_lib.uuid4, editable=False)
    organization = models.ForeignKey(Organization, on_delete=models.PROTECT, related_name="incidents")
    machine = models.ForeignKey("Machine", on_delete=models.PROTECT, null=True, blank=True, related_name="incidents")
    front = models.ForeignKey("Front", on_delete=models.PROTECT, null=True, blank=True, related_name="incidents")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ABERTO, db_index=True)
    aberto_em = models.DateTimeField()
    fechado_em = models.DateTimeField(null=True, blank=True)
    hipotese_causa = models.TextField(null=True, blank=True)
    rotulo = models.CharField(max_length=80, default="Sintomas simultâneos")
    criado_em = models.DateTimeField(auto_now_add=True)
    eventos = models.ManyToManyField(Event, through="IncidentEvent", related_name="incidents")

    class Meta:
        ordering = ["-aberto_em"]
        indexes = [
            models.Index(fields=["organization", "status", "aberto_em"]),
            models.Index(fields=["machine", "status", "aberto_em"]),
            models.Index(fields=["front", "status", "aberto_em"]),
        ]

    def clean(self):
        super().clean()
        if not self.machine_id and not self.front_id:
            raise ValidationError("Um incidente precisa de máquina ou frente.")
        if self.machine_id and self.machine.organization_id != self.organization_id:
            raise ValidationError({"machine": "A máquina deve pertencer à organização do incidente."})
        if self.front_id and self.front.organization_id != self.organization_id:
            raise ValidationError({"front": "A frente deve pertencer à organização do incidente."})

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)


class IncidentEvent(models.Model):
    incident = models.ForeignKey(Incident, on_delete=models.CASCADE, related_name="event_links")
    event = models.ForeignKey(Event, on_delete=models.PROTECT, related_name="incident_links")
    associado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["incident", "event"], name="uniq_incident_event"),
        ]


class RetentionPurgeRun(models.Model):
    """Registro independente da propria purga; a rotina nunca o remove."""

    id = models.UUIDField(primary_key=True, default=uuid_lib.uuid4, editable=False)
    started_at = models.DateTimeField(auto_now_add=True, db_index=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    executor = models.CharField(max_length=120)
    organization_id_text = models.CharField(max_length=36, blank=True)
    categories = models.JSONField(default=list)
    policy_version = models.CharField(max_length=40, blank=True)
    reference_at = models.DateTimeField()
    evaluated = models.PositiveIntegerField(default=0)
    deleted = models.PositiveIntegerField(default=0)
    preserved = models.PositiveIntegerField(default=0)
    preservation_reasons = models.JSONField(default=dict, blank=True)
    export_manifest = models.JSONField(default=dict, blank=True)
    result = models.CharField(max_length=20, default="running")
    errors = models.JSONField(default=list, blank=True)

    class Meta:
        ordering = ["-started_at"]
        indexes = [models.Index(fields=["organization_id_text", "-started_at"])]


class Membership(models.Model):
    """Associação de um usuário Django a uma Organization com papel (role)."""

    ROLE_CHOICES = [
        ("admin",  "Administrador"),
        ("member", "Membro"),
        ("viewer", "Visualizador"),
    ]

    user         = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Usuário")
    organization = models.ForeignKey(
        "Organization", on_delete=models.CASCADE, verbose_name="Organização"
    )
    role      = models.CharField(
        max_length=50, choices=ROLE_CHOICES, default="member", verbose_name="Papel"
    )
    criado_em = models.DateTimeField(auto_now_add=True, verbose_name="Criado em")

    class Meta:
        verbose_name = "Membership"
        verbose_name_plural = "Memberships"
        unique_together = [("user", "organization")]

    def __str__(self):
        return f"{self.user} → {self.organization} [{self.role}]"


class OrganizationToken(models.Model):
    """Credencial de integração limitada a uma organização e a escopos explícitos."""

    id = models.UUIDField(primary_key=True, default=uuid_lib.uuid4, editable=False)
    organization = models.ForeignKey("Organization", on_delete=models.CASCADE, related_name="integration_tokens")
    name = models.CharField(max_length=120)
    token_prefix = models.CharField(max_length=16, unique=True, db_index=True)
    token_hash = models.CharField(max_length=64, unique=True)
    scopes = models.JSONField(default=list)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name="created_integration_tokens")
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["organization", "revoked_at", "expires_at"])]

    @property
    def is_active(self):
        from django.utils import timezone
        return self.revoked_at is None and self.expires_at > timezone.now()


class Machine(models.Model):
    """
    Entidade canônica que representa um hardware físico (ex.: ESP32/colheitadeira).

    external_code: ID do dispositivo normalizado (.strip().upper()), único no sistema.
    Serve de âncora para LeituraTelemetria (FK adicionada em S1-T2) e de ponte
    opcional para Colheitadeira (especialização agrícola) e Organization (multi-tenant).
    """

    id            = models.UUIDField(primary_key=True, default=uuid_lib.uuid4, editable=False)
    external_code = models.CharField(
        max_length=100,
        unique=True,
        db_index=True,
        verbose_name="Código externo",
        help_text="ID do hardware/ESP32 normalizado (.strip().upper())",
    )
    tipo = models.CharField(
        max_length=20,
        choices=[
            ("colhedora", "Colhedora"),
            ("transbordo", "Transbordo"),
            ("caminhao", "Caminhão"),
            ("trator", "Trator"),
            ("outro", "Outro"),
        ],
        null=True,
        blank=True,
        db_index=True,
        verbose_name="Tipo operacional",
        help_text="Nulo significa classificação ainda não informada; não é conversão silenciosa para outro.",
    )

    # FKs opcionais — nullable para permitir backfill incremental
    organization  = models.ForeignKey(
        "Organization",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        verbose_name="Organização",
    )
    modelo        = models.ForeignKey(
        "Modelo",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        verbose_name="Modelo",
    )
    colheitadeira = models.ForeignKey(
        "Colheitadeira",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Colheitadeira vinculada",
    )
    site = models.ForeignKey(
        "Site",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="machines",
        verbose_name="Site operacional",
    )

    criado_em = models.DateTimeField(auto_now_add=True, verbose_name="Criado em")
    ativo     = models.BooleanField(default=True, db_index=True, verbose_name="Ativo")
    is_demo   = models.BooleanField(
        default=False,
        db_index=True,
        verbose_name="Machine de demonstração",
        help_text="Marca explicitamente dados criados para demonstração pública controlada.",
    )

    class Meta:
        verbose_name = "Machine"
        verbose_name_plural = "Machines"
        ordering = ["external_code"]

    def __str__(self):
        return self.external_code

    def capabilities(self, manufacturer=None, *, detailed=False, days=7):
        """Retorna capacidades conhecidas da maquina.

        O fabricante pode vir do payload de origem. Sem ele, usamos a marca
        cadastrada no modelo da Machine, quando existir.

        ``detailed=False`` preserva o contrato legado, que retornava somente
        os parametros possiveis do mapeamento. A matriz operacional usa
        ``detailed=True`` e considera apenas CanonicalTelemetry realmente
        recebida no periodo informado.
        """
        if detailed:
            return self.capability_matrix(manufacturer=manufacturer, days=days)
        fabricante = manufacturer
        if not fabricante and self.modelo_id:
            fabricante = self.modelo.marca.nome
        if not fabricante:
            return []
        return list(
            FabricanteMapping.objects.filter(
                manufacturer=fabricante,
                ativo=True,
            )
            .values_list("canonical_parameter", flat=True)
            .distinct()
            .order_by("canonical_parameter")
        )

    def capability_matrix(self, manufacturer=None, *, days=7):
        """Agrega o que esta maquina informou, sem inventar parametros ausentes."""
        from collections import defaultdict
        from datetime import timedelta

        from django.utils import timezone

        cutoff = timezone.now() - timedelta(days=max(1, int(days)))
        queryset = CanonicalTelemetry.objects.select_related("raw_telemetry").filter(
            raw_telemetry__machine=self,
            criado_em__gte=cutoff,
            quality__in=("mapped", "verified"),
        ).order_by("canonical_parameter", "-criado_em")

        groups = defaultdict(list)
        for item in queryset:
            raw = item.raw_telemetry
            if manufacturer and raw.manufacturer != manufacturer:
                continue
            groups[item.canonical_parameter].append(item)

        result = []
        for parameter, items in sorted(groups.items()):
            latest = items[0]
            first_at = items[-1].criado_em
            last_at = latest.criado_em
            elapsed_hours = (last_at - first_at).total_seconds() / 3600
            rate = len(items) / elapsed_hours if elapsed_hours > 0 else None
            raw = latest.raw_telemetry
            result.append({
                "canonical_parameter": parameter,
                "unidade": latest.unit or raw.unit or None,
                "fonte": {
                    "manufacturer": raw.manufacturer,
                    "protocol": raw.source_protocol_simulado,
                    "mapping_version": latest.mapping_version,
                },
                "taxa_media_por_hora": round(rate, 4) if rate is not None else None,
                "ultima_leitura": latest.criado_em,
                "qualidade": latest.quality,
                "origem": latest.origem,
                "amostras": len(items),
            })
        return result


class Site(models.Model):
    """Unidade operacional pertencente a uma organização."""

    id = models.UUIDField(primary_key=True, default=uuid_lib.uuid4, editable=False)
    organization = models.ForeignKey(
        "Organization", on_delete=models.PROTECT, related_name="sites"
    )
    nome = models.CharField(max_length=255)
    codigo = models.CharField(max_length=80, blank=True)
    ativo = models.BooleanField(default=True, db_index=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["nome", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "codigo"],
                condition=~models.Q(codigo=""),
                name="uniq_site_org_codigo",
            ),
        ]

    def __str__(self):
        return self.nome


class Front(models.Model):
    """Frente operacional dentro de um Site da mesma organização."""

    id = models.UUIDField(primary_key=True, default=uuid_lib.uuid4, editable=False)
    organization = models.ForeignKey(
        "Organization", on_delete=models.PROTECT, related_name="fronts"
    )
    site = models.ForeignKey(Site, on_delete=models.PROTECT, related_name="fronts")
    nome = models.CharField(max_length=255)
    codigo = models.CharField(max_length=80, blank=True)
    ativo = models.BooleanField(default=True, db_index=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["nome", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "codigo"],
                condition=~models.Q(codigo=""),
                name="uniq_front_org_codigo",
            ),
        ]

    def clean(self):
        super().clean()
        if self.site_id and self.organization_id and self.site.organization_id != self.organization_id:
            raise ValidationError({"site": "O Site deve pertencer à mesma organização da frente."})

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return self.nome


class MachineLink(models.Model):
    """Relação temporal e direcional entre duas Machines."""

    class Tipo(models.TextChoices):
        ALIMENTA = "ALIMENTA", "Alimenta"
        TRANSPORTA_PARA = "TRANSPORTA_PARA", "Transporta para"
        DEPENDE_DE = "DEPENDE_DE", "Depende de"

    id = models.UUIDField(primary_key=True, default=uuid_lib.uuid4, editable=False)
    organization = models.ForeignKey(
        "Organization", on_delete=models.PROTECT, related_name="machine_links"
    )
    origem = models.ForeignKey(
        Machine, on_delete=models.PROTECT, related_name="links_saida"
    )
    destino = models.ForeignKey(
        Machine, on_delete=models.PROTECT, related_name="links_entrada"
    )
    tipo = models.CharField(max_length=20, choices=Tipo.choices)
    front = models.ForeignKey(
        Front,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="machine_links",
    )
    valido_de = models.DateTimeField()
    valido_ate = models.DateTimeField(null=True, blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["valido_de", "id"]
        indexes = [
            models.Index(fields=["organization", "origem", "valido_de"]),
            models.Index(fields=["organization", "destino", "valido_de"]),
            models.Index(fields=["organization", "tipo", "valido_de"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(origem=models.F("destino")),
                name="machine_link_sem_autoreferencia",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(valido_ate__isnull=True)
                    | models.Q(valido_de__lt=models.F("valido_ate"))
                ),
                name="machine_link_inicio_antes_fim",
            ),
        ]

    def clean(self):
        super().clean()
        if not self.organization_id or not self.origem_id or not self.destino_id:
            return
        if self.origem.organization_id != self.organization_id or self.destino.organization_id != self.organization_id:
            raise ValidationError("Origem, destino e vínculo devem pertencer à mesma organização.")
        if self.origem_id == self.destino_id:
            raise ValidationError({"destino": "Origem e destino devem ser máquinas distintas."})
        if self.front_id:
            if self.front.organization_id != self.organization_id:
                raise ValidationError({"front": "A frente deve pertencer à organização do vínculo."})
            if self.origem.site_id and self.front.site_id != self.origem.site_id:
                raise ValidationError({"front": "A frente deve estar no Site da máquina de origem."})
            if self.destino.site_id and self.front.site_id != self.destino.site_id:
                raise ValidationError({"front": "A frente deve estar no Site da máquina de destino."})
        if self.valido_ate is not None and self.valido_de >= self.valido_ate:
            raise ValidationError({"valido_ate": "valido_de deve ser anterior a valido_ate."})

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)


class FabricanteMapping(models.Model):
    """Adaptador versionado de um nome bruto para o modelo canonico.

    Os nomes de fabricante desta v0.1 sao identificadores de adaptadores
    simulados. Eles nao representam integracao oficial com protocolos fisicos.
    """

    id = models.BigAutoField(primary_key=True)
    manufacturer = models.CharField(max_length=100, db_index=True)
    raw_parameter = models.CharField(max_length=100)
    canonical_parameter = models.CharField(max_length=100, db_index=True)
    unit_conversion_factor = models.FloatField(default=1.0)
    unit_conversion_offset = models.FloatField(default=0.0)
    mapping_version = models.CharField(max_length=50)
    confidence = models.FloatField(default=1.0)
    ativo = models.BooleanField(default=True, db_index=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["manufacturer", "raw_parameter", "mapping_version"],
                name="uniq_fabricante_raw_mapping_version",
            ),
        ]
        indexes = [
            models.Index(fields=["manufacturer", "raw_parameter", "ativo"]),
        ]
        ordering = ["manufacturer", "raw_parameter", "-mapping_version"]

    def __str__(self):
        return f"{self.manufacturer}:{self.raw_parameter} -> {self.canonical_parameter} ({self.mapping_version})"


class RawTelemetry(models.Model):
    """Registro bruto, imutavel do ponto de vista do adaptador."""

    id = models.UUIDField(primary_key=True, default=uuid_lib.uuid4, editable=False)
    machine = models.ForeignKey(
        Machine,
        on_delete=models.PROTECT,
        related_name="raw_telemetries",
    )
    manufacturer = models.CharField(max_length=100, db_index=True)
    raw_parameter = models.CharField(max_length=100, db_index=True)
    raw_value = models.FloatField()
    unit = models.CharField(max_length=30, blank=True, default="")
    source_protocol_simulado = models.CharField(max_length=80)
    recebido_em = models.DateTimeField(auto_now_add=True, db_index=True)
    payload_original = models.JSONField(default=dict)
    quality = models.CharField(max_length=40, default="raw")
    origem = models.CharField(
        max_length=12,
        choices=[(value, value) for value in ("medido", "calculado", "estimado", "simulado")],
        default="simulado",
    )

    class Meta:
        ordering = ["-recebido_em"]
        indexes = [
            models.Index(fields=["machine", "-recebido_em"]),
            models.Index(fields=["manufacturer", "raw_parameter"]),
        ]

    def __str__(self):
        return f"{self.machine} / {self.manufacturer}:{self.raw_parameter}={self.raw_value}"


class CanonicalTelemetry(models.Model):
    """Representacao canonica consumivel pelos proximos estagios do dominio."""

    id = models.UUIDField(primary_key=True, default=uuid_lib.uuid4, editable=False)
    raw_telemetry = models.ForeignKey(
        RawTelemetry,
        on_delete=models.PROTECT,
        related_name="canonical_telemetries",
    )
    canonical_parameter = models.CharField(max_length=100, db_index=True)
    value = models.FloatField()
    unit = models.CharField(max_length=30, blank=True, default="")
    quality = models.CharField(max_length=40, default="mapped")
    mapping_version = models.CharField(max_length=50)
    origem = models.CharField(
        max_length=12,
        choices=[(value, value) for value in ("medido", "calculado", "estimado", "simulado")],
    )
    fonte = models.CharField(max_length=200)
    unidade_original = models.CharField(max_length=30, blank=True, default="")
    fator_conversao = models.FloatField(null=True, blank=True)
    offset_conversao = models.FloatField(null=True, blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["raw_telemetry", "canonical_parameter"],
                name="uniq_canonical_per_raw_parameter",
            ),
        ]
        ordering = ["-criado_em"]

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.canonical_parameter}={self.value} ({self.mapping_version})"


class MachineDataHealth(models.Model):
    """
    Estado agregado atual da qualidade da telemetria de uma Machine.

    S3-T2: atualizado incrementalmente durante a ingestao, sem recalcular
    historico completo em requests de consulta.
    """

    machine = models.OneToOneField(
        Machine,
        on_delete=models.CASCADE,
        related_name="data_health",
        verbose_name="Machine",
    )
    trust_score_medio = models.FloatField(
        default=0.0,
        verbose_name="Trust Score medio",
        help_text="EMA normalizada 0..1 calculada a partir das leituras pontuadas.",
    )
    ultima_atualizacao = models.DateTimeField(
        verbose_name="Ultima atualizacao",
        help_text="Timestamp da ultima leitura considerada no MachineDataHealth.",
        db_index=True,
    )
    leituras_analisadas = models.PositiveIntegerField(
        default=0,
        verbose_name="Leituras analisadas",
        help_text="Quantidade de leituras com trust_score incorporadas ao agregado.",
    )
    sinais_de_alerta = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="Sinais de alerta",
        help_text="Sinais derivados dos motivos do trust_score individual.",
    )
    anomalias_detectadas = models.PositiveIntegerField(
        default=0,
        verbose_name="Anomalias detectadas",
    )

    class Meta:
        verbose_name = "Machine Data Health"
        verbose_name_plural = "Machine Data Health"

    def __str__(self):
        return f"{self.machine.external_code} health={self.trust_score_medio:.4f}"


# ---------------------------------------------------------------------------
# S1-T5 — Cursor de Sincronização
# ---------------------------------------------------------------------------

class SyncCursor(models.Model):
    """
    Cursor de progresso de sincronização por dispositivo.

    Registra a maior sequência contígua confirmada para cada device_id.
    O cursor nunca retrocede nem salta sequências ausentes.

    Uso futuro (Semana 8):
    - Sincronização offline baseada em cursor: o dispositivo envia
      eventos a partir de last_acked_sequence + 1.
    - Eventos com sequence_number <= last_acked_sequence são descartados
      como replay seguro.

    Invariantes:
    - device_id é UNIQUE: um dispositivo possui exatamente um cursor.
    - last_acked_sequence somente avança por sequências contíguas persistidas.
    - Um replay de mensagem antiga não pode fazer o cursor retroceder.
    """

    device_id = models.CharField(
        max_length=100,
        unique=True,
        db_index=True,
        verbose_name='Device ID',
        help_text='Identificador do dispositivo. UNIQUE: um dispositivo = um cursor.',
    )
    last_acked_sequence = models.BigIntegerField(
        default=0,
        verbose_name='Último Sequence Confirmado',
        help_text='Maior sequence_number já confirmado para este device_id. Nunca retrocede.',
    )
    atualizado_em = models.DateTimeField(
        auto_now=True,
        verbose_name='Atualizado em',
        db_index=True,
    )

    class Meta:
        verbose_name = 'Sync Cursor'
        verbose_name_plural = 'Sync Cursors'
        ordering = ['device_id']

    def __str__(self):
        return f'SyncCursor({self.device_id}) → seq={self.last_acked_sequence}'


class LeituraCANMotor(models.Model):
    """Leitura CAN de motor; valores simulados permanecem identificados na origem."""

    id = models.UUIDField(primary_key=True, default=uuid_lib.uuid4, editable=False)
    maquina_id = models.CharField(max_length=50, db_index=True)
    timestamp = models.DateTimeField(db_index=True)
    recebido_em = models.DateTimeField(auto_now_add=True)
    rpm = models.FloatField(null=True, blank=True)
    carga_pct = models.FloatField(null=True, blank=True)
    horimetro_h = models.FloatField(null=True, blank=True)
    oleo_pressao_kpa = models.FloatField(null=True, blank=True)
    oleo_temp_c = models.FloatField(null=True, blank=True)
    oleo_nivel_pct = models.FloatField(null=True, blank=True)
    liquido_temp_c = models.FloatField(null=True, blank=True)
    liquido_nivel_pct = models.FloatField(null=True, blank=True)
    rail_pressao_kpa = models.FloatField(null=True, blank=True)
    combustivel_temp_c = models.FloatField(null=True, blank=True)
    consumo_lh = models.FloatField(null=True, blank=True)
    turbo_pressao_kpa = models.FloatField(null=True, blank=True)
    escape_temp_c = models.FloatField(null=True, blank=True)
    bateria_v = models.FloatField(null=True, blank=True)
    simulado = models.BooleanField(default=True)

    class Meta:
        ordering = ["timestamp", "id"]
        indexes = [models.Index(fields=["maquina_id", "timestamp"], name="canm_maquina_time_idx")]
        constraints = [
            models.UniqueConstraint(fields=["maquina_id", "timestamp"], name="uniq_canm_timestamp_machine"),
        ]
        verbose_name = "Leitura CAN do motor"
        verbose_name_plural = "Leituras CAN do motor"


class DTCMotor(models.Model):
    """Código de diagnóstico observado no barramento, não um diagnóstico confirmado."""

    maquina_id = models.CharField(max_length=50, db_index=True)
    spn = models.PositiveIntegerField()
    fmi = models.PositiveSmallIntegerField(validators=[MaxValueValidator(31)])
    ocorrencias = models.PositiveIntegerField(default=1)
    ativo = models.BooleanField(default=True, db_index=True)
    simulado = models.BooleanField(default=True)
    primeira_vez = models.DateTimeField()
    ultima_vez = models.DateTimeField()

    class Meta:
        ordering = ["-ultima_vez"]
        constraints = [
            models.UniqueConstraint(fields=["maquina_id", "spn", "fmi"], name="uniq_dtc_motor_code_machine"),
            models.CheckConstraint(condition=models.Q(fmi__lte=31), name="dtc_fmi_lte_31"),
        ]
        verbose_name = "DTC do motor"
        verbose_name_plural = "DTCs do motor"

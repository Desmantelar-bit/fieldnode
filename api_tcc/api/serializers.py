from rest_framework import serializers
from api_tcc import models
from api_tcc.services.telemetria import calcular_status_risco


class CanonicalTelemetrySerializer(serializers.ModelSerializer):
    class Meta:
        model = models.CanonicalTelemetry
        fields = [
            "id", "raw_telemetry", "canonical_parameter", "value", "unit", "quality",
            "mapping_version", "origem", "fonte", "unidade_original",
            "fator_conversao", "offset_conversao", "criado_em",
        ]
        read_only_fields = fields

class UnidadedeMedidaSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.UnidadedeMedida
        fields = '__all__'
        extra_kwargs = {
            'id': {'read_only': True},
            'nome': {'required': True}
        }

class MarcaSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.Marca
        fields = '__all__'
        extra_kwargs = {
            'id': {'read_only': True},
            'nome': {'label': 'Nome da Marca', 'required': True}
        }


class ModeloSerializer(serializers.ModelSerializer):
    marca = MarcaSerializer(read_only=True)
    marca_id = serializers.PrimaryKeyRelatedField(
        queryset=models.Marca.objects.all(), source="marca", write_only=True
    )

    class Meta:
        model = models.Modelo
        fields = "__all__"
        extra_kwargs = {
            "id": {"read_only": True},
            "nome": {"label": "Nome do Modelo", "required": True},
        }


class CombustivelSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.Combustivel
        fields = "__all__"
        extra_kwargs = {
            "id": {"read_only": True},
            "tipo": {"label": "Tipo de Combustível", "required": True},
            "porcentagem": {"label": "Porcentagem de Combustível", "required": True},
        }


class OperarioSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.Operario
        fields = "__all__"
        extra_kwargs = {
            "id": {"read_only": True},
            "nome": {"label": "Nome do Operário", "required": True},
            "tempo_de_servico": {"label": "Tempo de Serviço", "required": True},
            "no_banco": {"label": "Operário no Banco", "required": True},
        }


class PressaoPneusSerializer(serializers.ModelSerializer):
    unidade_de_medida = UnidadedeMedidaSerializer(read_only=True)
    unidade_de_medida_id = serializers.PrimaryKeyRelatedField(
        queryset=models.UnidadedeMedida.objects.all(),
        source="unidade_de_medida",
        write_only=True,
    )

    class Meta:
        model = models.PressaoPneus
        fields = "__all__"
        extra_kwargs = {
            "id": {"read_only": True},
            "pressao": {"label": "Pressão dos Pneus", "required": True},
        }


class AlturadoCorteSerializer(serializers.ModelSerializer):
    unidade_de_medida = UnidadedeMedidaSerializer(read_only=True)
    unidade_de_medida_id = serializers.PrimaryKeyRelatedField(
        queryset=models.UnidadedeMedida.objects.all(),
        source="unidade_de_medida",
        write_only=True,
    )

    class Meta:
        model = models.AlturadoCorte
        fields = "__all__"
        extra_kwargs = {
            "id": {"read_only": True},
            "altura": {"label": "Altura de Corte", "required": True},
        }


class PressaodoCorteSerializer(serializers.ModelSerializer):
    unidade_de_medida = UnidadedeMedidaSerializer(read_only=True)
    unidade_de_medida_id = serializers.PrimaryKeyRelatedField(
        queryset=models.UnidadedeMedida.objects.all(),
        source="unidade_de_medida",
        write_only=True,
    )

    class Meta:
        model = models.PressaodoCorte
        fields = "__all__"
        extra_kwargs = {
            "id": {"read_only": True},
            "pressao": {"label": "Pressão de Corte", "required": True},
        }


class TempUmiAmbienteSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.TempUmiAmbiente
        fields = '__all__'
        extra_kwargs = {
            'id': {'read_only': True},
            'temperatura': {'label': 'Temperatura do Ambiente', 'required': True},
            'umidade': {'label': 'Umidade do Ambiente', 'required': True}
        }


class TemperaturaMaquinaSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.TemperaturaMaquina
        fields = "__all__"
        extra_kwargs = {
            'id': {'read_only': True},
            'temperatura': {'label': 'Temperatura da Máquina', 'required': True},
            'maquina': {'label': 'Máquina', 'required': True}
        }

class TransbordoSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.Transbordo
        fields = '__all__'
        extra_kwargs = {
            'id': {'read_only': True},
            'modelo': {'label': 'Modelo da Colheitadeira', 'required': True},
            'capacidade': {'label': 'Capacidade de Transbordo', 'required': True}
        }

class StatusdeOperacaoSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.StatusdeOperacao
        fields = '__all__'
        extra_kwargs = {
            'id': {'read_only': True},
            'em_operacao': {'label': 'A máquina está em operação?', 'required': True},
            'tempo_de_operacao': {'label': 'Tempo de Operação (horas)', 'required': True}
        }

class EstadodeMovimentoSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.EstadodeMovimento
        fields = '__all__'
        extra_kwargs = {
            'id': {'read_only': True},
            'em_movimento': {'label': 'Em Movimento', 'required': True},
            'velocidade': {'label': 'Velocidade', 'required': True}
        }

class ColheitadeiraSerializer(serializers.ModelSerializer):
    modelo = ModeloSerializer(read_only=True)
    modelo_id = serializers.PrimaryKeyRelatedField(
        queryset=models.Modelo.objects.all(), source="modelo", write_only=True
    )
    combustivel = CombustivelSerializer(read_only=True)
    combustivel_id = serializers.PrimaryKeyRelatedField(
        queryset=models.Combustivel.objects.all(), source="combustivel", write_only=True
    )
    pressao_pneus = PressaoPneusSerializer(read_only=True)
    pressao_pneus_id = serializers.PrimaryKeyRelatedField(
        queryset=models.PressaoPneus.objects.all(),
        source="pressao_pneus",
        write_only=True,
    )
    altura_do_corte = AlturadoCorteSerializer(read_only=True)
    altura_do_corte_id = serializers.PrimaryKeyRelatedField(
        queryset=models.AlturadoCorte.objects.all(),
        source="altura_do_corte",
        write_only=True,
    )
    pressao_do_corte = PressaodoCorteSerializer(read_only=True)
    pressao_do_corte_id = serializers.PrimaryKeyRelatedField(
        queryset=models.PressaodoCorte.objects.all(),
        source="pressao_do_corte",
        write_only=True,
    )
    temp_umi_ambiente = TempUmiAmbienteSerializer(read_only=True)
    temp_umi_ambiente_id = serializers.PrimaryKeyRelatedField(
        queryset=models.TempUmiAmbiente.objects.all(),
        source="temp_umi_ambiente",
        write_only=True,
    )
    temperatura_maquina = TemperaturaMaquinaSerializer(read_only=True)
    temperatura_maquina_id = serializers.PrimaryKeyRelatedField(
        queryset=models.TemperaturaMaquina.objects.all(),
        source="temperatura_maquina",
        write_only=True,
    )
    operario = OperarioSerializer(read_only=True)
    operario_id = serializers.PrimaryKeyRelatedField(
        queryset=models.Operario.objects.all(), source="operario", write_only=True
    )
    status_de_operacao = StatusdeOperacaoSerializer(read_only=True)
    status_de_operacao_id = serializers.PrimaryKeyRelatedField(
        queryset=models.StatusdeOperacao.objects.all(),
        source="status_de_operacao",
        write_only=True,
    )
    estado_de_movimento = EstadodeMovimentoSerializer(read_only=True)
    estado_de_movimento_id = serializers.PrimaryKeyRelatedField(
        queryset=models.EstadodeMovimento.objects.all(),
        source="estado_de_movimento",
        write_only=True,
    )

    class Meta:
        model = models.Colheitadeira
        fields = [
            "id",
            "ativo",
            "maquina_id",
            "modelo",
            "modelo_id",
            "combustivel",
            "combustivel_id",
            "pressao_pneus",
            "pressao_pneus_id",
            "altura_do_corte",
            "altura_do_corte_id",
            "pressao_do_corte",
            "pressao_do_corte_id",
            "temp_umi_ambiente",
            "temp_umi_ambiente_id",
            "temperatura_maquina",
            "temperatura_maquina_id",
            "operario",
            "operario_id",
            "status_de_operacao",
            "status_de_operacao_id",
            "estado_de_movimento",
            "estado_de_movimento_id",
        ]
        extra_kwargs = {
            'id': {'read_only': True},
            'modelo': {'label': 'Modelo da Colheitadeira', 'required': True},
            'combustivel': {'label': 'Combustível', 'required': True},
            'pressao_pneus': {'label': 'Pressão dos Pneus', 'required': True},
            'altura_do_corte': {'label': 'Altura de Corte', 'required': True},
            'pressao_do_corte': {'label': 'Pressão de Corte', 'required': True},
            'temp_umi_ambiente': {'label': 'Temperatura e Umidade do Ambiente', 'required': True},
            'temperatura_maquina': {'label': 'Temperatura da Máquina', 'required': True},
            'operario': {'label': 'Operário', 'required': True},
            'status_de_operacao': {'label': 'Status de Operação', 'required': True},
            'estado_de_movimento': {'label': 'Estado de Movimento', 'required': True}
        }


from api_tcc.models import LeituraTelemetria

class LeituraTelemetriaSerializer(serializers.ModelSerializer):
    status_risco = serializers.SerializerMethodField()

    machine = serializers.PrimaryKeyRelatedField(read_only=True)
    # S1-T2 — UUID do objeto Machine canônico (read-only).
    machine_id = serializers.UUIDField(source="machine.id", read_only=True, allow_null=True)

    # S1-T5 — Aliases semânticos para event_time / ingested_at.
    # Os campos internos continuam sendo timestamp e recebido_em para compatibilidade.
    event_time  = serializers.DateTimeField(source='timestamp', read_only=True)
    ingested_at = serializers.DateTimeField(source='recebido_em', read_only=True)

    class Meta:
        model = LeituraTelemetria
        fields = [
            # Identidade interna
            "id",
            # Identidade de dispositivo e mensagem (S1-T5)
            "device_id",
            "message_id",
            "sequence_number",
            # Legado — mantido para compatibilidade com frontend e simuladores
            "maquina_id",
            # FK canônica (S1-T2)
            "machine",
            "machine_id",
            # Telemetria
            "temperatura",
            "vibracao",
            "vibracao_unit",
            "vibracao_rms_g",
            "vibracao_pico_g",
            "vibracao_curtose",
            "rpm",
            "velocidade_kmh",
            "regime",
            "evidence_quality",
            "latitude",
            "longitude",
            # Tempo: campos internos + aliases semânticos
            "timestamp",      # campo interno (= event_time)
            "event_time",     # alias read-only para timestamp
            "boot_id",
            "uptime_ms",
            "time_source",
            "clock_skew_ms",
            "event_time_confidence",
            "time_provenance",
            "recebido_em",    # campo interno (= ingested_at)
            "ingested_at",    # alias read-only para recebido_em
            # Qualidade do dado (S3-T1)
            "trust_score",
            "trust_factors",
            # Metadados de origem/transporte (S1-T5)
            "source",
            "data_origin",
            "transport",
            "sync_status",
            "priority_class",
            # Risco calculado
            "status_risco",
        ]
        extra_kwargs = {
            'id':             {'read_only': True},
            'device_id':      {'read_only': True},
            'message_id':     {'read_only': True},
            'sequence_number':{'read_only': True},
            'recebido_em':    {'read_only': True},
            'trust_score':    {'read_only': True},
            'trust_factors':  {'read_only': True},
            'velocidade_kmh': {'read_only': True},
            'regime':         {'read_only': True},
            'evidence_quality': {'read_only': True},
            'source':         {'read_only': True},
            'data_origin':    {'read_only': True},
            'transport':      {'read_only': True},
            'sync_status':    {'read_only': True},
            'priority_class': {'read_only': True},
        }

    def validate_maquina_id(self, value):
        if not value or str(value).strip() == "":
            raise serializers.ValidationError("O ID da máquina não pode ser vazio.")
        return str(value).strip().upper()

    def create(self, validated_data):
        machine, _ = models.Machine.objects.get_or_create(
            external_code=validated_data["maquina_id"]
        )
        validated_data["machine"] = machine
        return super().create(validated_data)

    def validate_temperatura(self, value):
        from api_tcc.contracts import metric_definition

        minimum, maximum = metric_definition("temperatura")["range"]
        if not minimum <= value <= maximum:
            raise serializers.ValidationError(f'Temperatura deve estar entre {minimum} e {maximum} °C.')
        return value

    def validate_vibracao(self, value):
        from api_tcc.contracts import metric_definition

        minimum, maximum = metric_definition("vibracao")["range"]
        if not minimum <= value <= maximum:
            raise serializers.ValidationError(f'Vibração deve estar entre {minimum} e {maximum} na escala indice_0_10.')
        return value

    def validate_rpm(self, value):
        if value < 0 or value > 5000:
            raise serializers.ValidationError('RPM deve estar entre 0 e 5000.')
        return value

    def get_status_risco(self, obj):
        """Retorna a classificação de risco processada pelo serviço de telemetria."""
        return calcular_status_risco(obj.temperatura, obj.vibracao, obj.rpm)


class StrictSerializer(serializers.Serializer):
    def to_internal_value(self, data):
        if not isinstance(data, dict):
            raise serializers.ValidationError("Payload precisa ser um objeto JSON.")
        unknown_fields = set(data) - set(self.fields)
        if unknown_fields:
            raise serializers.ValidationError(
                {field: ["Campo nao permitido."] for field in sorted(unknown_fields)}
            )
        return super().to_internal_value(data)


class DecisionActionSerializer(StrictSerializer):
    status = serializers.ChoiceField(choices=models.Decision.Status.choices)
    outcome_texto = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True,
    )
    responsavel_tipo = serializers.ChoiceField(choices=("user", "contact"), required=False)
    responsavel_id = serializers.CharField(required=False)
    prazo = serializers.DateTimeField(required=False)
    motivo_rejeicao = serializers.CharField(required=False, allow_blank=True, max_length=40)


class DecisionSerializer(serializers.ModelSerializer):
    metodologia = serializers.SerializerMethodField()
    transicoes_permitidas = serializers.SerializerMethodField()
    evidencia = serializers.SerializerMethodField()
    contexto_maquina = serializers.SerializerMethodField()
    machine = serializers.UUIDField(source="machine.id", read_only=True)
    machine_external_code = serializers.CharField(
        source="machine.external_code", read_only=True
    )
    motivo_rejeicao = serializers.CharField(read_only=True)
    event = serializers.UUIDField(source="event.id", read_only=True, allow_null=True)
    decidido_por = serializers.IntegerField(
        source="decidido_por.id", read_only=True, allow_null=True
    )
    decidido_por_username = serializers.CharField(
        source="decidido_por.username", read_only=True
    )

    class Meta:
        model = models.Decision
        fields = [
            "id",
            "machine",
            "machine_external_code",
            "event",
            "texto",
            "acao_recomendada",
            "severidade",
            "confianca",
            "status",
            "criado_em",
            "decidido_por",
            "decidido_por_username",
            "decidido_em",
            "outcome_texto",
            "motivo_rejeicao",
            "metodologia",
            "transicoes_permitidas",
            "evidencia",
            "contexto_maquina",
            "detalhes",
        ]
        read_only_fields = fields

    def get_metodologia(self, obj):
        return obj.detalhes.get("metodologia") if isinstance(obj.detalhes, dict) else None

    def get_transicoes_permitidas(self, obj):
        from api_tcc.services.decisions import DECISION_TRANSICOES_PERMITIDAS
        request = self.context.get("request")
        from api_tcc.permissions import user_can_access_machine
        if request is None or not user_can_access_machine(request.user, obj.machine, write=True):
            return []
        return sorted(DECISION_TRANSICOES_PERMITIDAS.get(obj.status, set()))

    def get_evidencia(self, obj):
        event = obj.event
        if event is None:
            return None
        reading = event.leitura_origem
        return {
            "evento": {
                "id": str(event.id), "tipo": event.tipo, "severidade": event.severidade,
                "criado_em": event.criado_em, "evidence_quality": event.evidence_quality,
                "needs_verification": event.needs_verification,
                "dados_contexto": event.dados_contexto,
            },
            "leitura": None if reading is None else {
                "id": str(reading.id), "event_time": reading.timestamp,
                "time_source": reading.time_source,
                "event_time_confidence": reading.event_time_confidence,
                "temperatura": reading.temperatura, "vibracao": reading.vibracao,
                "rpm": reading.rpm, "trust_score": reading.trust_score,
            },
        }

    def get_contexto_maquina(self, obj):
        spec = getattr(obj.machine, "spec", None)
        records = list(obj.machine.maintenance_records.order_by("-data", "-criado_em")[:20])
        current_hours = spec.horas_motor if spec else None
        latest = records[0] if records else None
        since_last = None
        if current_hours is not None and latest and latest.horas_motor is not None and current_hours >= latest.horas_motor:
            since_last = current_hours - latest.horas_motor
        model_name = spec.modelo if spec and spec.modelo else None
        if not model_name and obj.machine.modelo_id:
            model_name = obj.machine.modelo.nome
        if not model_name and obj.machine.colheitadeira_id and obj.machine.colheitadeira.modelo_id:
            model_name = obj.machine.colheitadeira.modelo.nome
        return {
            "modelo": model_name,
            "ano": spec.ano if spec else None,
            "horas_motor": current_hours,
            "horas_desde_ultima_manutencao": since_last,
            "origem": spec.origem or None if spec else None,
            "ultima_manutencao": None if latest is None else {
                "data": latest.data,
                "tipo": latest.tipo,
                "horas_motor": latest.horas_motor,
                "pecas": latest.pecas if latest.pecas else None,
                "origem": latest.origem or None,
            },
        }


class EventSerializer(serializers.ModelSerializer):
    machine = serializers.UUIDField(source="machine.id", read_only=True)
    machine_id = serializers.UUIDField(source="machine.id", read_only=True)
    machine_external_code = serializers.CharField(
        source="machine.external_code", read_only=True
    )
    leitura_origem_id = serializers.UUIDField(
        source="leitura_origem.id", read_only=True, allow_null=True
    )

    class Meta:
        model = models.Event
        fields = [
            "id",
            "machine",
            "machine_id",
            "machine_external_code",
            "leitura_origem",
            "leitura_origem_id",
            "tipo",
            "severidade",
            "status",
            "trust_score_herdado",
            "evidence_quality",
            "needs_verification",
            "priority_score",
            "criado_em",
            "dados_contexto",
        ]
        read_only_fields = fields


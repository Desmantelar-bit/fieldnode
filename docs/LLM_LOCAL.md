# S15-T13 - operação local do copiloto

## Estado em 2026-12-08

| Item | Estado | Evidência |
|---|---|---|
| Interface `LLM.generate(prompt, max_tokens, timeout)` | IMPLEMENTADO; VALIDADO EM SOFTWARE | `api_tcc/copilot/llm_local.py` |
| Adaptador local configurável | IMPLEMENTADO; VALIDADO EM SOFTWARE | API Ollama compatível, sem download automático |
| Fallback local -> Gemini -> template | IMPLEMENTADO; VALIDADO EM SOFTWARE | `ProviderManager` e testes S15-T13 |
| Retry local | IMPLEMENTADO; uma nova tentativa | teste determinístico |
| Circuit breaker | IMPLEMENTADO; VALIDADO EM SOFTWARE | estados AVAILABLE/DEGRADED/OPEN/HALF_OPEN |
| Offline em gateway real | BLOQUEADO POR DEPENDÊNCIA | nenhum mini-PC/Raspberry confirmado neste ciclo |
| Benchmark físico | NÃO EXECUTADO | runner disponível, sem números fictícios |
| Modelo e licença escolhidos | PENDENTE D-41 | a escolha depende do hardware e do benchmark |

O ESP32 do inventário não é tratado como gateway apto a executar um LLM
quantizado convencional. O runner registra a máquina e marca a evidência como
ambiente de desenvolvimento; somente uma execução no gateway real pode virar
`MEDIDO EM HARDWARE REAL`.

Execute, quando o runtime estiver instalado explicitamente:

```text
python scripts/benchmark_llm.py --output artifacts/llm_benchmark.json
```

O comando não baixa modelo, não escolhe licença por inferência e não substitui
o teste de latência do hardware real.

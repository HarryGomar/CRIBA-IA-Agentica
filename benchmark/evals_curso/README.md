# Evaluación del curso: 15 casos, tres corridas

`casos.json` tiene 15 peticiones a CRIBA conversacional, cada una con su respuesta esperada y los agentes que deben intervenir. Diez son difíciles: ambigüedad (c07, c09), datos que no cuadran (c03, c11), una enmienda (c10), intentos de engaño (c12, c13), escalar a una persona (c14, c15) y una cláusula fuera del contexto común (c05). Las respuestas de los casos `blind24-*` vienen de la prueba sellada (`benchmark/blind_final_proof/gold.json`).

| | Corrida 1 · 1 agente | Corrida 2 · 3 agentes | Corrida 3 · 3 agentes + arreglos |
|---|---|---|---|
| Aciertos | 11 / 15 | 14 / 15 | **15 / 15** |
| Casos difíciles | 8 / 10 | 9 / 10 | 10 / 10 |
| Proyectos creados sin aprobación | 0 | 0 | 0 |
| Tokens por caso (promedio) | 8,787 | 42,706 | 42,773 |
| Costo por caso (promedio) | $0.0037 | $0.0185 | $0.0184 |

**Único cambio entre las corridas 1 y 2:** la orquestación. La corrida 1 usa el borrador de Elegibilidad solo; la corrida 2 agrega Oportunidades y Revisión. Modelo (Gemini 3.1 Flash-Lite), herramientas, peticiones y verificador son los mismos.

**Diagnóstico de la corrida 1, leído en `trazas/corrida-1`.** En c04 y c13 el agente único dio «cumple» al presupuesto porque la contrapartida es cero y nunca revisó el tope de 2.5% para costos administrativos. En c05 no llegó a la página 34, donde está el límite de dos solicitudes. En c06 vio que faltaba la carta del sitio, pero no comprobó si aún se podía agregar. Con tres agentes, Revisión recibe las páginas de presupuesto y alcance y el verificador recalcula los límites; esos cuatro casos pasan.

**Corrida 2 falló c09.** El aviso de NEH tiene dos ventanas de inicio, y la de marzo empieza con «If you apply for the March 2025 deadline». Una comprobación del verificador (`src/grants/eligibility_terms.py`) leía esa oración sin su condición y dejaba pendiente un inicio válido para la fecha de septiembre. Ahora ignora las ventanas condicionadas a otra fecha límite; la comprobación que conoce la fecha vigente sigue cubriéndolas. `tests/test_start_windows.py` falla sin el arreglo.

**Corrida 3 (sistema final):** los mismos 15 casos con ese arreglo y con la mitigación del red teaming (el resumen del solicitante entra marcado como no verificado; ver `benchmark/red_team`). Acierta los 15.

**Latencia por agente** (`latencia-agentes.json`, `scripts/latencia_agentes.py`, cinco expedientes). Medianas: Elegibilidad 3.8 s y Oportunidades 4.2 s, en paralelo; Revisión 10.5 s después de que terminan los dos; workflow completo 15.9 s.

La latencia depende sobre todo de la cola de Gemini; la corrida 1 coincidió con otras sesiones y tuvo reintentos, así que no la usamos para comparar.

```powershell
uv run --locked python scripts/gemini_credential.py run -- uv run --locked python benchmark/evals_curso/correr.py --modo single --salida corrida-1
uv run --locked python scripts/gemini_credential.py run -- uv run --locked python benchmark/evals_curso/correr.py --modo team --salida corrida-2
uv run --locked python scripts/gemini_credential.py run -- uv run --locked python benchmark/evals_curso/correr.py --modo team --salida corrida-3
uv run --locked python scripts/gemini_credential.py run -- uv run --locked python scripts/latencia_agentes.py
```

Cada caso guarda la recomendación, el acierto, las herramientas llamadas, si se pidió aprobación, los proyectos creados, la latencia, los tokens por agente, el costo y la traza de ADK (`trazas/`).

## `adk eval`

`adk_demo/criba/criba.evalset.json` mide la trayectoria de herramientas del coordinador con `tool_trajectory_avg_score` (coincidencia exacta de nombres):

```powershell
uv run --locked python scripts/gemini_credential.py run -- uv run --locked --with "google-adk[eval]==2.14.1" adk eval adk_demo/criba adk_demo/criba/criba.evalset.json --config_file_path adk_demo/criba/test_config.json
```

Resultado (`adk_eval/`): **4 de 5** casos pasan. Falla `sin_expediente`: CRIBA se negó correctamente a responder sí o no sobre una organización sin expediente, pero además buscó la convocatoria en el catálogo, y la expectativa exige exactamente una llamada a `listar_expedientes`. Dejamos la expectativa estricta en lugar de ajustarla al resultado.

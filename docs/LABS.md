# Aplicación de los labs a Grants

| Material disponible | Qué demuestra Grants | Evidencia |
|---|---|---|
| Day 2, tokenización y costo | Cuenta tokens de dos expresiones equivalentes y estima costo de entrada, respuesta y razonamiento. | [Telemetría de Gemini](../benchmark/evidence/day2-grants-live.json) |
| Day 2, diseño de instrucciones | Compara tres estrategias sobre seis expedientes, a temperatura 0.2, con el mismo modelo y pasajes. Mide aciertos, tokens, costo y aciertos por dólar. | [Ensayo reproducible](../benchmark/prompt_lab.py) |
| Day 2, hiperparámetros y cuota | Repite la misma petición tres veces a cada temperatura y prueba límites de 24 y 512 tokens. El cliente limita el ritmo, acepta la pausa del proveedor y acota los intentos. | [Ensayo](../benchmark/evidence/day2-grants-live.json) · [Cliente](../src/grants/gemini_connection.py) |
| Semana 4, primer agente y herramientas | Abre el agente en ADK, inspecciona los permisos de cada rol y ejecuta un caso público histórico con un expediente sintético. Las llamadas reales quedan asociadas al rol que las emitió. | [Guía web de la demo](DEMO.md#inspector-de-google-adk) · [Traza de tres roles](../benchmark/evidence/team-saef.json) · [Plantilla de la semana 4](https://docs.google.com/document/d/1wYygLQ8xKDQyYItYh_ruymlCSv6X3jKjkoneu9fLt_8/edit) |
| Semana 5, fragmentos y filtros de RAG | El índice de texto en SQLite conserva página, versión y vigencia. En los 48 expedientes, el pasaje exacto estuvo en 21 paquetes iniciales, 47 índices de pasajes y las 48 vistas de páginas del especialista asignado. | [Notebook de semana 5](../../Labs/lab-semana-5/lab_rag_chromadb.ipynb) · [Comprobación de recuperación](../benchmark/evidence/blind-followup-retrieval.json) |
| Semana 6, agente ADK con RAG y casos de referencia | El evaluador sella las decisiones, las páginas y los hechos fechados. La repetición de 36 casos compara la primera versión con las comprobaciones de umbrales. Luego se comparan tres modos en 48 expedientes nuevos. | [Lab de semana 6](../../Labs/lab-semana-6/Lab%20Semana%206.pdf) · [Prueba ciega](../benchmark/blind_followup/README.md) |
| Semana 7, interoperabilidad MCP | Un cliente independiente descubre nueve herramientas de solo lectura del mismo servidor que usa ADK. Verifica la búsqueda filtrada, el rechazo de una página de otra oportunidad, el corte de fechas y las bases de contrapartida. | [Lab de semana 7](../../Labs/lab-semana-7/Lab%20Semana%207.pdf) · [Verificación](../benchmark/evidence/grants-mcp-contract.json) |
| Evaluación y control del contexto | Aplica las comparaciones controladas de Day 2 a tres arquitecturas. Conserva 15 cláusulas decisivas y reduce 22% el tamaño medio del contexto de convocatoria. Cada dictamen pasa por comprobaciones de vigencia, citas y presupuesto. | [Protocolo ciego](../benchmark/blind/README.md) · [Auditoría de recuperación](../benchmark/evidence/blind-retrieval-compacted.json) |
| Comparación pareada fuera del catálogo | Mide el aporte de dos especialistas sobre exactamente el mismo borrador. En 60 expedientes sellados, el equipo añadió 15 decisiones correctas y 33 dictámenes completos frente al agente único y registró cero preparaciones prematuras. | [Resultados y verificación](../benchmark/blind_final_proof/README.md) |

## Day 2 en los expedientes de Grants

| Instrucción | Aciertos | Tokens de entrada medios | USD estimados por seis casos |
|---|---:|---:|---:|
| Breve | 5/6 | 3,186.5 | 0.00481 |
| Reglas explícitas | 5/6 | 3,295.5 | 0.00497 |
| Reglas y ejemplos | 5/6 | 3,376.5 | 0.00509 |

La instrucción breve obtuvo más aciertos por dólar entre las tres pruebas con Gemini 3.1 Flash-Lite. Repetimos esa instrucción con Gemma 4 26B en la API de Gemini. Entregó seis respuestas y acertó cinco con los mismos tokens medios de entrada. La API ofrece Gemma en el plan gratuito. Ambos modelos dieron el mismo dictamen para cada uno de los seis casos. [Ensayo de Gemma](../benchmark/evidence/day2-gemma-live.json) · [Tarifas de Gemma](https://ai.google.dev/gemini-api/docs/pricing#gemma-4)

Las cuatro variantes confundieron el dictamen de HHS posterior a la modificación. La búsqueda recuperó páginas de la versión modificada. La página 8, que especifica la condición decisiva, quedó fuera del paquete inicial. El sistema consulta la página aplicable y pide confirmar la representación de distintas jurisdicciones. Cambiar solo la fecha del mismo expediente reproduce el cambio de `preparar` a `aclarar`. [Prueba de la enmienda](../tests/test_workflow.py) · [Ejecución con evidencia](../benchmark/evidence/triage-live-evidence-gate.json)

Gemini contó 22 tokens para la frase en español y 15 para la frase en inglés. La respuesta con límite de 24 terminó con `MAX_TOKENS`. Con 512 entregó la petición completa. Las tres repeticiones a temperatura 0.2 usaron entre 190 y 213 tokens de salida. A temperatura 1.0 usaron entre 194 y 250. Los intervalos se traslapan y el ensayo utiliza un expediente para estas pruebas de generación. [Conteo de tokens](https://ai.google.dev/gemini-api/docs/tokens) · [Tarifas estándar](https://ai.google.dev/gemini-api/docs/pricing#gemini-3.1-flash-lite)

El ensayo de clasificación observa disposición y costo. El benchmark de Grants exige además evidencia, versión, cálculos y control de escritura. [Protocolo](../benchmark/README.md)

```powershell
uv run --locked python benchmark/prompt_lab.py --out benchmark/runs/day2-reproduccion.json
uv run --locked python benchmark/prompt_lab.py --baseline-model gemma-4-26b-a4b-it --requests-per-minute 4 --out benchmark/runs/day2-gemma-reproduccion.json
```

El [notebook de Day 2](../../gemini_day2_prompt_engineering_contestada.ipynb) conserva los ejercicios de configuración y medición. Los materiales de las semanas 4 a 7 están en la carpeta Labs. El [enunciado del proyecto](requisitos/Intro_Proyecto_Final.pdf) fija los requisitos de la demostración.

# Prueba ciega de revisión secuencial

La prueba reúne 36 expedientes ficticios de seis programas que no se habían indexado ni evaluado en Grants. Cada programa aporta dos expedientes por decisión. Las decisiones, los pasajes y las constancias con sus valores y fechas quedaron sellados antes de consultar el modelo sobre los expedientes. El sello también identifica la revisión del código y las seis convocatorias oficiales. [Protocolo](protocol.json) · [Sello](lock.json) · [Respuestas](gold.json)

| Programa | Requisitos evaluados | Convocatoria oficial |
|---|---|---|
| Science and Technology Centers | Invitación, participación simultánea, doctorado y contrapartida voluntaria | [NSF 24-594](https://www.nsf.gov/funding/opportunities/science-technology-centers-integrative-partnerships/5541/nsf24-594/solicitation) |
| Gen-4 Engineering Research Centers | Titular de la invitación, importes por anualidad, formación y formato de envío | [NSF 24-576](https://www.nsf.gov/funding/opportunities/erc-gen-4-engineering-research-centers/505599/nsf24-576/solicitation) |
| CyberTraining Workforce Development | Presupuesto de piloto, experiencia requerida y candidaturas por persona | [NSF 22-574](https://www.nsf.gov/funding/opportunities/training-based-workforce-development-advanced/nsf22-574/solicitation) |
| Business and International Education | Convenio internacional, contrapartida por ejercicio, declaración y vigencia | [ED 84.153A](https://www.govinfo.gov/content/pkg/FR-2021-06-24/html/2021-13250.htm) |
| American History and Civics National Activities | Experiencia del solicitante, tope anual, subadjudicaciones y prioridad absoluta | [ED 84.422B](https://www.govinfo.gov/content/pkg/FR-2023-04-28/html/2023-08915.htm) |
| Preservice Program Development for Disability Personnel | Elegibilidad, carta de compromiso y máximo del proyecto | [ED 84.325X](https://www.govinfo.gov/content/pkg/FR-2024-01-25/html/2024-01413.htm) |

El flujo fijo aplica reglas locales. Los otros dos modos comparten un borrador de Gemini 3.5 Flash-Lite. En el equipo, Oportunidades verifica requisitos y expedientes. Revisión recibe los pasajes y las constancias que Oportunidades pudo citar. Comprueba las condiciones que cambiarían el dictamen y completa el análisis de alcance y presupuesto. Los tres agentes usan la misma configuración de razonamiento.

Se aplican los umbrales registrados en la prueba anterior. Se requieren cinco decisiones y ocho informes completos adicionales frente a un agente, al menos 24 informes completos del equipo y cero preparaciones prematuras. [Prueba anterior de 42 expedientes](../blind_independent/README.md)

## Resultados en vivo

Se verificaron 108 dictámenes y 390 pasajes literales. Tras tres errores del proveedor se reanudaron solo los casos sin dictamen. El equipo acertó una decisión adicional y completó cuatro informes más. Tuvo cinco preparaciones prematuras. Esta ejecución quedó fuera de la presentación. [Dictámenes](../evidence/blind-adjudication-gemini.json) · [Diferencias por caso](../evidence/blind-adjudication-gemini-paired.json) · [Verificación](../evidence/blind-adjudication-gemini-verification.json) · [Registro de reintentos](../evidence/blind-adjudication-retries.json)

| Medida en los mismos 36 expedientes | Flujo fijo | Un agente | Tres agentes |
|---|---:|---:|---:|
| Decisiones correctas | 12/36 | 26/36 | 27/36 |
| Dictámenes completos | 0/36 | 7/36 | 11/36 |
| Cláusulas decisivas | 0/36 | 18/36 | 20/36 |
| Constancias decisivas vinculadas | 0/36 | 10/36 | 13/36 |
| Preparaciones prematuras | 0 | 2 | 5 |
| Tiempo medio | 0.002 s | 34.8 s | 98.2 s |

Las cinco preparaciones prematuras del equipo omitieron el límite compartido de dos vías, la experiencia exigida a un investigador, el doctorado de la titular, el máximo total de un proyecto y el máximo de la primera anualidad. Los especialistas recibieron la página que contenía la cláusula decisiva para los 36 casos. [Auditoría de recuperación](../evidence/blind-adjudication-retrieval.json)

## Repetición después de corregir los requisitos

Los tres modos volvieron a evaluar los mismos 36 casos. Se aplicó la misma configuración de Gemini 3.5 Flash-Lite. El equipo corrigió las cinco preparaciones prematuras y completó cuatro de esos cinco dictámenes. Los tres errores de decisión restantes fueron aclaraciones en casos listos. Se verificaron 108 dictámenes y 468 pasajes literales. Estos resultados corresponden a casos conocidos. [Dictámenes](../evidence/blind-adjudication-guard-replay-gemini35.json) · [Comparación pareada](../evidence/blind-adjudication-guard-replay-gemini35-paired.json) · [Código](../evidence/blind-adjudication-guard-replay-runtime.zip)

| Medida en los mismos 36 expedientes | Flujo fijo | Un agente | Tres agentes |
|---|---:|---:|---:|
| Decisiones correctas | 12/36 | 26/36 | 33/36 |
| Dictámenes completos | 0/36 | 12/36 | 23/36 |
| Cláusulas decisivas | 0/36 | 21/36 | 29/36 |
| Constancias decisivas vinculadas | 0/36 | 14/36 | 24/36 |
| Preparaciones prematuras | 0 | 3 | 0 |
| Tiempo medio | 0.002 s | 40.3 s | 95.3 s |

## Regresión en casos conocidos

En una repetición de 12 casos, el equipo acertó nueve decisiones y completó tres informes. Todavía omitió una partida de software prohibida y una declaración obligatoria en el resumen. Además, un importe anual sin respaldo en el pasaje se trató como tope del proyecto. Tras corregir estos tres fallos, el equipo acertó y completó los tres expedientes al repetirlos con Gemini. El agente único acertó dos, completó cero y recomendó preparar antes de tiempo una vez. [Repetición inicial](../evidence/blind-independent-controls-replay-gemini35.json) · [Verificación de las tres correcciones](../evidence/blind-independent-final-replay-gemini35.json)

## Reproducir

Usa la revisión archivada y comprueba el sello desde Grants. [Código del experimento](../evidence/blind-adjudication-runtime.zip)

```powershell
uv run --locked python -c "from pathlib import Path; from grants.corpus import Corpus; p = Path('benchmark/blind_adjudication'); Corpus(p / 'corpus', p / 'evidence.sqlite3').ingest()"
uv run --locked python benchmark/blind_protocol.py verify --directory benchmark/blind_adjudication
powershell -NoProfile -File scripts/run_live_benchmark.ps1 -Suite blind -BlindDirectory benchmark/blind_adjudication -Mode compare -Model gemini-3.5-flash-lite -CompactPacket -AuditTeam -ProofAudit -RequestsPerMinute 12 -ParallelCases 6 -Output benchmark/runs/blind-adjudication-reproducir.json
uv run --locked python benchmark/verify_blind_run.py benchmark/runs/blind-adjudication-reproducir.json
```

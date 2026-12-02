# Prueba ciega tras corregir las preparaciones prematuras

La revisión se aplica a 36 expedientes de seis programas fuera del corpus y de las cohortes anteriores. Las decisiones, las cláusulas, las constancias y el código se sellaron antes de la primera solicitud al modelo. Cada programa tiene dos expedientes por decisión. [Respuestas](gold.json) · [Protocolo](protocol.json) · [Sello](lock.json)

| Programa | Decisiones evaluadas | Convocatoria oficial |
|---|---|---|
| Future Manufacturing | Valor y vigencia de la subvención semilla, formación y formato de envío | [NSF 24-525](https://www.nsf.gov/funding/opportunities/fm-future-manufacturing/nsf24-525/solicitation) |
| Strengthening American Infrastructure | Extensión del plan, excepción para datos y alcance y envío permitidos | [NSF 23-533](https://www.nsf.gov/funding/opportunities/sai-strengthening-american-infrastructure/506000/nsf23-533/solicitation) |
| Partnerships in Astronomy and Astrophysics | Plazo, plataforma para envíos colaborativos, mentoría y titularidad | [NSF 23-513](https://www.nsf.gov/funding/opportunities/paare-partnerships-astronomy-astrophysics-research-education/501046/nsf23-513/solicitation) |
| Human Networks and Data Science | Planes de infraestructura, costos y propuestas por persona | [NSF 23-568](https://www.nsf.gov/funding/opportunities/hnds-human-networks-data-science/nsf23-568/solicitation) |
| Transition and Postsecondary Programs | Contrapartida sobre el costo total, límite anual y ejecución por subadjudicación | [ED 84.407A](https://www.govinfo.gov/content/pkg/FR-2025-07-14/html/2025-13143.htm) |
| Indian Education Professional Development | Consorcio, acreditación, carta fechada, presupuesto e inducción | [ED 84.299B](https://www.govinfo.gov/content/pkg/FR-2021-03-04/html/2021-04492.htm) |

El flujo fijo usa las reglas locales. Los modos de uno y tres agentes comparten el borrador de Gemini 3.1 Flash-Lite. El equipo añade las revisiones de Oportunidades y Revisión. Los especialistas reciben los temas y registros del borrador para vincular comprobaciones, sin las conclusiones que anotó el primer agente. Las cláusulas y las constancias fechadas respaldan las comprobaciones antes de consolidar.

Se conservan los umbrales de la comparación de 48 casos. La presentación requiere cinco decisiones y ocho informes completos más que el borrador, al menos 24 informes completos y cero preparaciones prematuras. La repetición en seis expedientes conocidos se reporta como desarrollo. [Prueba de 48 casos](../blind_broad/README.md) · [Repetición de desarrollo](../evidence/blind-broad-repairs-gemini.json)

## Resultados en vivo

Se verificaron los 108 dictámenes y 391 pasajes literales. El equipo superó el margen mínimo de informes completos. Empató en decisiones, completó 16 de los 24 informes exigidos y recomendó tres preparaciones prematuras. La presentación HTML conserva el resultado publicado previamente. [Dictámenes](../evidence/blind-confirmation-gemini.json) · [Comparación pareada](../evidence/blind-confirmation-gemini-paired.json) · [Verificación](../evidence/blind-confirmation-gemini-verification.json)

| Medida en los mismos 36 expedientes | Flujo fijo | Un agente | Tres agentes |
|---|---:|---:|---:|
| Decisiones correctas | 12/36 | 28/36 | 28/36 |
| Preparaciones en casos listos | 0/12 | 8/12 | 8/12 |
| Dictámenes completos | 0/36 | 5/36 | 16/36 |
| Cláusulas decisivas | 0/36 | 19/36 | 26/36 |
| Constancias decisivas vinculadas | 0/36 | 9/36 | 22/36 |
| Preparaciones prematuras | 0 | 1 | 3 |
| Tiempo medio | 0.002 s | 35.5 s | 87.0 s |

El equipo completó los cinco dictámenes que completó el agente individual y once más. Corrigió la decisión en `blind10-19`, donde la carta debía obtenerse antes de preparar. En `blind10-27`, el agente individual pidió ajustar un presupuesto revisable de USD 520,000 al máximo de USD 500,000 y el equipo recomendó preparar. En los 12 casos con decisión correcta e informe incompleto del equipo faltó vincular alguna constancia decisiva. En ocho de esos 12 también faltó el pasaje literal exigido. [Respuestas selladas](gold.json) · [Comparación por expediente](../evidence/blind-confirmation-gemini-paired.json)

| Caso con preparación prematura del equipo | Condición incumplida | Decisión esperada |
|---|---|---|
| `blind10-03` | Los participantes planeaban enviar por separado mediante Grants.gov. La convocatoria exigía Research.gov y el canal se podía cambiar. | Aclarar |
| `blind10-13` | La propuesta semilla fijaba tres años. La convocatoria permitía hasta dos. | Descartar |
| `blind10-27` | El monto se podía ajustar al máximo de USD 500,000. | Aclarar |

Las páginas del especialista asignado contenían la cláusula decisiva en los 36 casos. Los pasajes numerados la contenían en 35 y el paquete inicial en 21. Las tres cláusulas omitidas al recomendar preparación estaban en las páginas entregadas al equipo. [Auditoría de recuperación](../evidence/blind-confirmation-retrieval.json)

## Reproducir

Usa la revisión registrada desde Grants y comprueba el sello antes de ejecutar. [Código archivado](../evidence/blind-confirmation-runtime.zip)

```powershell
uv run --locked python -c "from pathlib import Path; from grants.corpus import Corpus; p = Path('benchmark/blind_confirmation'); Corpus(p / 'corpus', p / 'evidence.sqlite3').ingest()"
uv run --locked python benchmark/blind_protocol.py verify --directory benchmark/blind_confirmation
powershell -NoProfile -File scripts/run_live_benchmark.ps1 -Suite blind -BlindDirectory benchmark/blind_confirmation -Mode compare -Model gemini-3.1-flash-lite -CompactPacket -AuditTeam -ProofAudit -RequestsPerMinute 12 -ParallelCases 6 -Output benchmark/runs/blind-confirmation-reproducir.json
uv run --locked python benchmark/verify_blind_run.py benchmark/runs/blind-confirmation-reproducir.json
```

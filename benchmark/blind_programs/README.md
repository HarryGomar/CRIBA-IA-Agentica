# Prueba ciega de transferencia a cuatro programas

Los 24 expedientes usan cuatro convocatorias oficiales que quedaron fuera del corpus principal y de todas las cohortes anteriores. Cada programa aporta dos casos de preparar, dos de aclarar y dos de descartar. El 19 de noviembre de 2026 se sellaron las fuentes, las constancias fechadas, las respuestas y el código antes de consultar a Gemini. Las rondas son históricas y los expedientes son simulaciones. [Respuestas](gold.json) · [Protocolo](protocol.json) · [Sello](lock.json)

| Programa | Condiciones evaluadas | Fuente oficial |
|---|---|---|
| ExLENT | Extensión de la narrativa y la mentoría, cobros a participantes, empresa elegible | [NSF 25-511](https://www.nsf.gov/funding/opportunities/exlent-experiential-learning-emerging-novel-technologies/nsf25-511/solicitation) |
| Engineering Research Initiation | Extensión, constancia departamental, funciones de PI, historial y excepción posdoctoral | [NSF 24-590](https://www.nsf.gov/funding/opportunities/eri-engineering-research-initiation/nsf24-590/solicitation) |
| HSI Student Experiences | Monto y plazo por modalidad, clasificación institucional, evaluación independiente y carta fechada | [NSF 24-551](https://nsf-gov-resources.nsf.gov/files/nsf24551.pdf) |
| Future of Work | Tope de Research Medium, plan de coordinación, palabras clave, límite de propuestas y subadjudicación | [NSF 23-543](https://www.nsf.gov/funding/opportunities/fw-htf-future-work-human-technology-frontier-core-research/505620/nsf23-543/solicitation) |

El flujo fijo y los modos de uno y tres agentes reciben los mismos 24 expedientes. Los modos agénticos comparten un borrador en Gemini 3.1 Flash-Lite. Oportunidades verifica los requisitos de solicitantes, investigadores y documentos. Revisión verifica la modalidad, los participantes y el presupuesto. Ambos vinculan la regla aplicable con las constancias disponibles al corte. Un dictamen completo también debe pasar las verificaciones de versión, plazo, decisión y aprobación.

La auditoría local recuperó la cláusula decisiva en las páginas del especialista asignado en 24 expedientes, en los pasajes numerados en 23 y en los extractos del borrador en seis. La evaluación mide si cada dictamen aplicó la cláusula y vinculó las constancias. [Auditoría de recuperación](../evidence/blind-programs-retrieval.json)

La revisión anterior corrigió siete decisiones, incluido un envío separado que el equipo había recomendado preparar. Un intento posterior de Gemini 3.5 Flash-Lite llegó a la cuota diaria después de ocho pares. El diagnóstico motivó controles adicionales sobre definitividad y los topes de la modalidad. Se verificó la conexión 3.1 con un expediente de desarrollo antes de sellar estos 24 casos. [Reparación de siete casos](../evidence/blind-unseen-development.json) · [Intento parcial](../evidence/blind-transfer-quota-checkpoint.json) · [Comprobación de Gemini](../evidence/blind-programs-model-check.json)

## Resultados en vivo

Se verificaron los 72 dictámenes y sus 217 pasajes literales. Un expediente se reintentó tras una respuesta JSON incompleta. El equipo entregó cinco informes adicionales que pasaron todas las verificaciones y acertó dos decisiones menos. El resultado quedó por debajo del umbral de publicación de la presentación. [Dictámenes](../evidence/blind-programs-gemini.json) · [Comparación pareada](../evidence/blind-programs-gemini-paired.json) · [Verificación](../evidence/blind-programs-gemini-verification.json)

| Medida en los mismos 24 expedientes | Flujo fijo | Un agente | Tres agentes |
|---|---:|---:|---:|
| Decisiones correctas | 8/24 | 19/24 | 17/24 |
| Dictámenes completos | 0/24 | 2/24 | 7/24 |
| Preparaciones prematuras | 0 | 1 | 2 |
| Tiempo medio | 0.002 s | 35.0 s | 81.9 s |

En `blind7-16` el especialista detectó que el plan excedía tres páginas y devolvió una referencia de página en el campo que exige el código del pasaje. La revisión perdió ese hallazgo. Los esquemas posteriores restringen las respuestas a códigos recuperados y la validación coteja los límites documentales con las constancias fechadas. El equipo corrigió ambas preparaciones prematuras en la repetición de los siete casos fallidos. [Repetición](../evidence/blind-programs-repair-citations-gemini.json) · [Prueba siguiente](../blind_specialists/README.md)

## Reproducir

El archivo de código conserva los 27 archivos registrados y las versiones de dependencias. Usa esa revisión desde Grants, crea el índice local si hace falta y comprueba el sello. [Código archivado](../evidence/blind-programs-runtime.zip)

```powershell
uv run --locked python -c "from pathlib import Path; from grants.corpus import Corpus; p = Path('benchmark/blind_programs'); Corpus(p / 'corpus', p / 'evidence.sqlite3').ingest()"
uv run --locked python benchmark/blind_protocol.py verify --directory benchmark/blind_programs
powershell -NoProfile -File scripts/run_live_benchmark.ps1 -Suite blind -BlindDirectory benchmark/blind_programs -Mode compare -Model gemini-3.1-flash-lite -CompactPacket -AuditTeam -ProofAudit -RequestsPerMinute 12 -ParallelCases 6 -Output benchmark/runs/blind-programs-reproducir.json
uv run --locked python benchmark/verify_blind_run.py benchmark/runs/blind-programs-reproducir.json
```

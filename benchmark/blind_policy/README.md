# Requisitos por modalidad y constancias al corte

La cohorte contiene 48 expedientes sintéticos y ocho avisos oficiales de programas sin uso en los benchmarks anteriores. Hay 16 expedientes de cada decisión. El autor de la implementación anotó las decisiones, los pasajes y las constancias a partir de cada aviso. El [sello](lock.json) fija los expedientes, las fuentes, la [clave de evaluación](gold.json) y el [protocolo](protocol.json) antes de ejecutar Gemini.

| Agencia | Programas |
|---|---|
| NSF | EDU Core Research, Mathematical Sciences Postdoctoral Research Fellowships |
| NEH | Humanities Connections, Sustaining Cultural Heritage Collections |
| IMLS | Native American Basic Grants |
| Department of Education | Innovative Approaches to Literacy, Strengthening Institutions Program, Open Textbooks Pilot |

Los casos prueban límites por modalidad, excepciones para autores de referencias, condiciones documentales, fechas de inicio, elegibilidad institucional y topes que se aplican a un año o al presupuesto completo. Cada obligación tiene un expediente suficiente, uno que requiere aclaración y uno con incompatibilidad fija. Las constancias incorporadas después del corte quedan fuera de la revisión.

Elegibilidad redacta el dictamen de Gemini que conserva el modo de un agente. Oportunidades identifica los requisitos comprobables y vincula los pasajes con los campos del expediente sin ver sus valores. El programa comprueba las condiciones con las observaciones vigentes. Revisión examina los cálculos, los requisitos omitidos y las discrepancias con los textos publicados. La comparación usa el mismo borrador para ambos modos de Gemini.

El protocolo exige seis decisiones correctas adicionales, ocho dictámenes completos adicionales, al menos 32 dictámenes completos del equipo y cero preparaciones prematuras para actualizar la presentación. El verificador reevalúa los dictámenes, los pasajes literales, los valores fechados y la aprobación requerida.

## Resultados parciales

La ejecución devolvió los 48 dictámenes fijos y 17 pares de Gemini. Un error local detuvo el procesamiento de un anexo obligatorio con evidencia fija. En los 17 casos comparables, el flujo fijo, un agente y tres agentes acertaron 7, 12 y 13 decisiones y completaron 0, 4 y 8 dictámenes. El equipo recomendó preparar una vez antes de resolver la elegibilidad. La revisión de los 82 dictámenes guardados volvió a comprobar 242 pasajes literales. [Resultados](../evidence/blind-policy-gemini35-partial.json) · [Verificación](../evidence/blind-policy-gemini35-partial-verification.json)

Los especialistas tuvieron en sus vistas las 48 cláusulas selladas. El índice de pasajes de los especialistas incluyó 45 y el paquete inicial incluyó 24. El equipo dejó pasar a un distrito con 19% frente al mínimo de 20%. También trató una beca anterior como simultánea sin comprobar el periodo. Estos expedientes pasaron a regresión para corregir tanto el dictamen como su respaldo. [Auditoría de recuperación](../evidence/blind-policy-retrieval.json) · [Comparación pareada](../evidence/blind-policy-gemini35-partial-paired.json)

La traza de la regresión mostró que una consulta MCP recuperaba los primeros 20 campos del expediente. La corrección recupera todos los lotes y verifica las constancias incluidas después del primero. En cuatro expedientes conocidos, el equipo acertó las cuatro decisiones frente a una de un agente, completó tres dictámenes y evitó una preparación prematura del borrador. [Verificación de la regresión](../evidence/blind-policy-dated-record-replay-gemini35-verification.json)

## Reproducir

Los archivos coinciden con la [revisión de código archivada](../evidence/blind-policy-runtime.zip). El lanzador reutiliza el acceso guardado a Gemini.

```powershell
uv run --locked python -c "from pathlib import Path; from grants.corpus import Corpus; p = Path('benchmark/blind_policy'); Corpus(p / 'corpus', p / 'evidence.sqlite3').ingest()"
uv run --locked python benchmark/blind_protocol.py verify --directory benchmark/blind_policy
powershell -NoProfile -File scripts/run_live_benchmark.ps1 -Suite blind -BlindDirectory benchmark/blind_policy -Mode compare -Model gemini-3.5-flash-lite -CompactPacket -AuditTeam -ProofAudit -RequestsPerMinute 12 -ParallelCases 6 -Output benchmark/runs/blind-policy-reproducir.json
uv run --locked python benchmark/verify_blind_run.py benchmark/runs/blind-policy-reproducir.json
```

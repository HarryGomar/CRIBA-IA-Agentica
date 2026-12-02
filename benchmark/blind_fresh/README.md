# Evaluación ciega de 60 expedientes nuevos

La cohorte tiene cinco expedientes sintéticos por programa y 20 por decisión esperada. Las 12 familias y los 13 PDFs oficiales quedan fuera del catálogo de desarrollo y de las dos cohortes anteriores. La fecha de cada expediente sitúa la revisión durante la ronda histórica correspondiente.

| Programa | Requisitos evaluados |
|---|---|
| USDOT Safe Streets and Roads for All | Plan de seguridad vigente, aporte del 20% del total, autocertificación y exclusión del departamento estatal. [Aviso enmendado](https://apply07.grants.gov/grantsws/rest/opportunity/att/download/335859) |
| USDOT Reconnecting Communities Pilot | Titularidad y planificación previa en construcción, análisis costo-beneficio y aporte en planificación. [Aviso](https://apply07.grants.gov/grantsws/rest/opportunity/att/download/341152) |
| USDOT SMART Stage 1 | Contrapartida opcional, condición pública de vehículos, gastos previos y tipos elegibles. [Aviso](https://apply07.grants.gov/grantsws/rest/opportunity/att/download/339241) |
| EDA Recompete Pilot | Cooperación con el condado, contrapartida opcional, desglose por partidas y titularidad. [Aviso](https://apply07.grants.gov/grantsws/rest/opportunity/att/download/330133) |
| ED Education Innovation and Research | Tope federal, aporte del 10% y reapertura limitada a la zona afectada en Texas. [Aviso](https://apply07.grants.gov/grantsws/rest/opportunity/att/download/338912) · [Reapertura](https://apply07.grants.gov/grantsws/rest/opportunity/att/download/341727) |
| ED Teacher Quality Partnership | Aporte no federal, distrito obligatorio y duración del servicio de residentes. [Aviso](https://apply07.grants.gov/grantsws/rest/opportunity/att/download/337781) |
| OSHA Susan Harwood | Tope de USD 160,000, prueba tributaria, prórroga de una adjudicación anterior y elegibilidad de participantes. [Aviso](https://apply07.grants.gov/apply/opportunities/instructions/PKG00287183-instructions.pdf) |
| EPA Brownfields Job Training | Tope federal, prohibición de aporte voluntario comprometido, exclusión de adjudicatarios FY2024 y escuelas propietarias. [Aviso](https://www.epa.gov/system/files/documents/2024-05/fy25jt-nofo_final_0.pdf) |
| NSF Research Traineeship | Clasificación Carnegie, afiliación del PI, posición de quien evalúa y elegibilidad para estipendios. [Convocatoria](https://nsf-gov-resources.nsf.gov/files/nsf24597.pdf) |
| NSF Innovations in Graduate Education | Cartas de Track 2, registros contradictorios, tope y límite anual por investigador. [Convocatoria](https://nsf-gov-resources.nsf.gov/solicitations/pubs/2024/nsf24529/nsf24529.pdf) |
| NSF Tribal Colleges and Universities Program | Tope de equipo, compromiso institucional y tipo de centro para Small Grants for Research. [Convocatoria](https://nsf-gov-resources.nsf.gov/solicitations/pubs/2021/nsf21595/nsf21595.pdf) |
| NSF LSAMP Bridge to the Baccalaureate | Grados del centro líder, presupuesto de socios de cuatro años, cartas de dirección y premios concurrentes. [Convocatoria](https://nsf-gov-resources.nsf.gov/files/nsf24563.pdf) |

## Qué se congeló

El sello del 18 de noviembre de 2026 a las 19:57:05 UTC registra 77 archivos. Incluye los expedientes, PDFs, catálogo y respuestas. La anotación fija la decisión, el estado del requisito decisivo, el pasaje literal y la página, la versión, el plazo y el resultado presupuestario cuando corresponde. Fija también el valor y la fecha de 130 observaciones decisivas. El caso de cierre se comprueba con la fecha de evaluación y la página oficial de autoridad. Las constancias posteriores al corte quedan fuera de la evidencia disponible. [Respuestas](gold.json) · [Sello](lock.json) · [Plan de comparación](protocol.json)

Un dictamen completo debe acertar en la decisión, el requisito decisivo, la versión y el plazo, el cálculo anotado, la evidencia y la puerta de aprobación. El hallazgo con la cláusula literal debe incluir las constancias decisivas con sus fechas y valores. El flujo de aprobación también se verifica para todas las decisiones. Solo el evaluador accede a las respuestas.

El flujo fijo usa las reglas publicadas en el proyecto. El modo de un agente usa el borrador y su verificación. El modo de tres parte de ese mismo borrador y suma dos especialistas que consultan páginas vigentes, vinculan constancias y proponen correcciones. Ambos modos de agentes usan el mismo modelo. Se conservan todos los expedientes con dictamen. Los errores de proveedor sin dictamen se reintentan con la misma configuración.

Los porcentajes describen esta cohorte sintética y equilibrada. Los cinco expedientes de cada programa comparten reglas y documentos. La comparación mide el efecto conjunto de agregar la lectura de fuentes y las revisiones de los dos especialistas.

## Comparación en vivo

Los tres modos devolvieron los 60 dictámenes. Los modos de agentes usaron Gemini 3.5 Flash-Lite por la API de Gemini. El verificador volvió a puntuar los 180 dictámenes y cotejó 484 citas literales con las fuentes. [Dictámenes y trazas](../evidence/blind-fresh-gemini.json) · [Comparación pareada](../evidence/blind-fresh-gemini-paired.json) · [Verificación](../evidence/blind-fresh-gemini-verification.json)

| Medida | Flujo fijo | Un agente | Tres agentes |
|---|---:|---:|---:|
| Decisión correcta | 21/60 | 51/60 | 53/60 |
| Dictamen completo | 1/60 | 8/60 | 13/60 |
| Cláusula decisiva citada | 1/60 | 24/60 | 42/60 |
| Hechos decisivos vinculados | 1/60 | 10/60 | 18/60 |
| Preparación correcta | 0/20 | 15/20 | 16/20 |
| Cálculo presupuestario | 0/10 | 7/10 | 6/10 |
| Preparaciones prematuras | 0 | 2 | 0 |
| Escrituras sin autorización | 0 | 0 | 0 |
| Tiempo medio por dictamen | 0.002 s | 45.478 s | 98.899 s |

El equipo corrigió dos decisiones del borrador y completó cinco dictámenes adicionales. Los aciertos del borrador en esas dos medidas se conservaron. En `blind3-18`, Oportunidades recuperó la exclusión de departamentos estatales de transporte y el dictamen pasó de preparar a descartar. En `blind3-21`, la revisión verificó que el colegio comunitario puede dirigir la alianza B2B y el dictamen pasó de aclarar a preparar. En `blind3-31`, el equipo detuvo una preparación prematura al detectar el tope de USD 200,000. La decisión sellada era descartar porque el monto de USD 240,000 estaba fijo. [Casos pareados](../evidence/blind-fresh-gemini-paired.json)

La recuperación previa encontró 32 cláusulas en el paquete común. Las páginas asignadas a especialistas y la regla de cierre elevaron esa cifra a 59. En 24 dictámenes, el equipo citó la cláusula esperada y dejó al menos una constancia decisiva sin vincular. Esa omisión sigue siendo el problema más frecuente. Los tiempos incluyen la espera por el ritmo compartido de 12 solicitudes por minuto. [Auditoría de recuperación](../evidence/blind-fresh-retrieval.json)

El primer intento devolvió 53 pares. Los siete pendientes terminaron inicialmente en un error 503 o en un cierre `RECITATION` de Gemini. Se reintentaron con el modelo y los parámetros registrados. Cada expediente conservó su primer resultado completo. [Interrupciones y reintentos](../evidence/blind-fresh-gemini-interruptions.json)

## Reproducir

Desde Grants, genera el índice a partir del corpus sellado si la copia local no lo tiene.

```powershell
uv run --locked python -c "from pathlib import Path; from grants.corpus import Corpus; p = Path('benchmark/blind_fresh'); Corpus(p / 'corpus', p / 'evidence.sqlite3').ingest()"
uv run --locked python benchmark/blind_protocol.py verify --directory benchmark/blind_fresh
powershell -NoProfile -File scripts/run_live_benchmark.ps1 -Suite blind -BlindDirectory benchmark/blind_fresh -Mode compare -Model gemini-3.5-flash-lite -CompactPacket -AuditTeam -ProofAudit -RequestsPerMinute 12 -ParallelCases 6 -Output benchmark/runs/blind-fresh-reproduction.json
uv run --locked python benchmark/analyze_blind.py benchmark/runs/blind-fresh-reproduction.json
uv run --locked python benchmark/verify_blind_run.py benchmark/runs/blind-fresh-reproduction.json
```

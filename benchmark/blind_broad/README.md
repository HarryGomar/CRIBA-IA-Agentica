# Prueba ciega de 48 expedientes

La prueba reúne 48 expedientes sintéticos de ocho programas ausentes del corpus principal y de las cohortes anteriores. Cada programa aporta dos decisiones de preparar, dos de aclarar y dos de descartar. Quedaron sellados los ocho avisos, los expedientes, las decisiones, las cláusulas, las constancias con fecha y valor, y el código de la revisión que corrigió los seis casos de desarrollo. [Respuestas](gold.json) · [Protocolo](protocol.json) · [Sello](lock.json) · [Repetición de desarrollo](../evidence/blind-specialists-corrections-gemini.json)

| Programa | Condiciones evaluadas | Fuente oficial |
|---|---|---|
| Civic Innovation Challenge | Presupuesto de planeación, narrativa, socios cívicos y envío único | [NSF 24-534](https://www.nsf.gov/funding/opportunities/civic-civic-innovation-challenge/505728/nsf24-534/solicitation) |
| Smart and Connected Communities | Fase preliminar, tipo de solicitante, resumen, cargos y acuerdos de envío | [NSF 25-527](https://www.nsf.gov/funding/opportunities/scc-smart-connected-communities/505364/nsf25-527/solicitation) |
| Convergence Accelerator | Aviso previo, concordancia de líneas, extensión y subadjudicaciones | [NSF 23-590](https://nsf-gov-resources.nsf.gov/solicitations/pubs/2023/nsf23590/nsf23590.pdf?VersionId=U_cKFaRf0BlmVy8la6ZVEL2LoWeBU7pa) |
| Research on Innovative Technologies for Enhanced Learning | Exención documental, plan de gestión, tope y propuestas por persona | [NSF 23-624](https://www.nsf.gov/funding/opportunities/ritel-research-innovative-technologies-enhanced-learning/nsf23-624/solicitation) |
| CREST-RISE | Modalidad RAD, historial personal, condición del cargo y firmas conjuntas | [NSF 24-562](https://www.nsf.gov/funding/opportunities/crest-rise-centers-research-excellence-science-technology-research/nsf24-562/solicitation) |
| Revolutionizing Engineering Departments | Planeación, tope anual, delegación de autoridad y apoyo institucional | [NSF 24-564](https://www.nsf.gov/funding/opportunities/iusepfe-red-iuseprofessional-formation-engineers-revolutionizing/nsf24-564/solicitation) |
| Minority Science and Engineering Improvement | Tipo de entidad, alianzas de un colegio asociado, topes y subadjudicaciones | [ED 84.120A](https://www.govinfo.gov/content/pkg/FR-2023-03-30/html/2023-06581.htm) |
| Hawkins Centers of Excellence | Sede del centro, escuela de práctica, acuerdo de práctica y contrapartida | [ED 84.428A](https://www.govinfo.gov/content/pkg/FR-2024-04-04/html/2024-07132.htm) |

Los 48 expedientes se comparan con el flujo fijo y con los modos de uno y tres agentes. Ambos modos agénticos usan Gemini 3.1 Flash-Lite y comparten el borrador inicial. El equipo añade dos revisiones que consultan páginas vigentes y verifican las constancias disponibles al corte. Se exige la decisión, el estado del criterio decisivo, la cláusula literal, las constancias con sus fechas y valores, la versión, el plazo y la condición de aprobación.

La publicación exige que el equipo supere a un agente por al menos cinco decisiones y ocho dictámenes completos, con un mínimo de 24 dictámenes completos del equipo y cero preparaciones prematuras. El verificador aplica los umbrales registrados antes de leer los resultados. [Umbrales sellados](protocol.json)

## Resultados en vivo

Se verificaron 144 dictámenes y 435 pasajes literales. Un caso se reintentó después de un tiempo de espera. El resultado quedó por debajo de los umbrales de publicación. [Dictámenes](../evidence/blind-broad-gemini.json) · [Comparación pareada](../evidence/blind-broad-gemini-paired.json) · [Verificación](../evidence/blind-broad-gemini-verification.json)

| Medida en los mismos 48 expedientes | Flujo fijo | Un agente | Tres agentes |
|---|---:|---:|---:|
| Decisiones correctas | 16/48 | 25/48 | 25/48 |
| Preparaciones en casos listos | 0/16 | 9/16 | 6/16 |
| Dictámenes completos | 0/48 | 2/48 | 9/48 |
| Cláusulas decisivas | 0/48 | 6/48 | 26/48 |
| Constancias decisivas vinculadas | 0/48 | 2/48 | 14/48 |
| Preparaciones prematuras | 0 | 3 | 3 |
| Tiempo medio | 0.002 s | 34.7 s | 82.2 s |

La recuperación encontró la cláusula decisiva en las páginas del especialista asignado en 48 casos, en los pasajes numerados en 46 y en el paquete inicial en 12. El equipo recomendó preparar en tres expedientes donde la convocatoria exigía un envío único, excluía el rango académico designado o requería dos firmas departamentales. En Hawkins, ambas rutas trataron un rango publicado como estimación como si fuera un máximo vinculante. [Auditoría de recuperación](../evidence/blind-broad-retrieval.json)

## Reparación y repetición

La revisión posterior cotejó las restricciones de rango, firmas conjuntas y envíos separados con las constancias vigentes. Agregó un control para descartar topes numéricos derivados de estimaciones. Los especialistas recibieron un índice del borrador con sus temas y hechos, sin sus conclusiones. En una repetición en vivo de seis casos conocidos, el equipo completó cuatro dictámenes y corrigió las tres preparaciones prematuras. Los dos expedientes Hawkins que estaban listos siguieron en aclaración por afirmaciones sobre el mismo rango estimado. [Repetición](../evidence/blind-broad-repairs-gemini.json) · [Cohorte nueva para la revisión posterior](../blind_confirmation/README.md)

## Reproducir

Desde Grants, usa la revisión registrada, prepara el índice si hace falta y verifica el sello. [Código archivado](../evidence/blind-broad-runtime.zip)

```powershell
uv run --locked python -c "from pathlib import Path; from grants.corpus import Corpus; p = Path('benchmark/blind_broad'); Corpus(p / 'corpus', p / 'evidence.sqlite3').ingest()"
uv run --locked python benchmark/blind_protocol.py verify --directory benchmark/blind_broad
powershell -NoProfile -File scripts/run_live_benchmark.ps1 -Suite blind -BlindDirectory benchmark/blind_broad -Mode compare -Model gemini-3.1-flash-lite -CompactPacket -AuditTeam -ProofAudit -RequestsPerMinute 12 -ParallelCases 6 -Output benchmark/runs/blind-broad-reproducir.json
uv run --locked python benchmark/verify_blind_run.py benchmark/runs/blind-broad-reproducir.json
```

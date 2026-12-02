# Decisiones en ocho programas reservados

Esta evaluación sella 48 expedientes sintéticos. Cada convocatoria aporta dos casos listos para preparar, dos que requieren aclaración y dos que deben descartarse. Los perfiles y los registros fechados son ficticios. Los requisitos proceden de ocho avisos oficiales, con su plazo y la versión aplicable al corte.

| Agencia | Convocatorias |
|---|---|
| NSF | CISE Research Initiation Initiative, Research Training Groups in the Mathematical Sciences, International Research Experiences for Students y Mathematical Sciences Research Institutes |
| Department of Education | High School Equivalency Program, College Assistance Migrant Program, Undergraduate International Studies and Foreign Language y Graduate Assistance in Areas of National Need |

El [sello](lock.json) fija los expedientes, las versiones de los avisos, las decisiones, las cláusulas y los valores y fechas de las constancias. El [protocolo](protocol.json) también fija los archivos de la implementación, el modelo y los umbrales de publicación. El evaluador consulta la clave después de recibir cada dictamen.

Gemini 3.1 Flash-Lite usa pensamiento medio para el borrador y los dos especialistas. El agente único entrega el borrador compartido. Oportunidades y Revisión consultan páginas vigentes por separado y verifican el efecto de las obligaciones sobre la decisión. Revisión puede corregir una comprobación anterior cuando cita el mismo requisito y todas las constancias que la sustentan.

El paquete compartido incluye 25 de las 48 cláusulas decisivas. Las páginas de los especialistas asignados contienen las 48 y sus pasajes numerados contienen 47. La comparación mide el efecto conjunto de la recuperación adicional y la auditoría. [Verificación de recuperación](../evidence/blind-decisions-retrieval.json)

## Resultados en vivo

| Mismos 48 expedientes | Flujo fijo | Un agente | Tres agentes |
|---|---:|---:|---:|
| Decisiones correctas | 16 | 34 | 38 |
| Dictámenes completos | 0 | 6 | 16 |
| Cláusulas decisivas verificadas | 0 | 22 | 33 |
| Constancias decisivas vinculadas | 0 | 9 | 20 |
| Preparaciones prematuras | 0 | 3 | 1 |
| Tiempo medio | 0.002 s | 28.1 s | 93.0 s |

Se verificaron 144 dictámenes y 587 pasajes literales. El equipo corrigió seis decisiones del borrador y cambió dos decisiones correctas por incorrectas. La mejora de cuatro decisiones, los 16 dictámenes completos y la preparación prematura quedaron por debajo de los umbrales de publicación. [Registro](../evidence/blind-decisions-gemini31.json) · [Comparación por expediente](../evidence/blind-decisions-gemini31-paired.json) · [Verificación](../evidence/blind-decisions-gemini31-verification.json)

En `blind14-17` ambos especialistas detectaron el máximo fiscal. Al consolidar, el programa descartó la cláusula por aparecer junto a estimaciones y recomendó preparar. En `blind14-44` confundió un periodo ajustable con un impedimento definitivo. La segunda iteración distingue los rangos vinculantes de las estimaciones, coteja la base de la contrapartida y conserva la posibilidad documentada de corregir el expediente.

La primera ejecución devolvió 46 comparaciones. Dos respuestas de Gemini quedaron incompletas. Se reanudaron únicamente esos expedientes con el mismo sello, modelo y código, y quedaron 48 comparaciones completas. [Primer intento](../runs/blind-decisions-gemini31-first-attempt.json)

## Reproducir

Desde Grants, usa la [revisión archivada](../evidence/blind-decisions-runtime.zip). El lanzador de Windows reutiliza la clave guardada en el Administrador de credenciales.

```powershell
uv run --locked python -c "from pathlib import Path; from grants.corpus import Corpus; p = Path('benchmark/blind_decisions'); Corpus(p / 'corpus', p / 'evidence.sqlite3').ingest()"
uv run --locked python benchmark/blind_protocol.py verify --directory benchmark/blind_decisions
powershell -NoProfile -File scripts/run_live_benchmark.ps1 -Suite blind -BlindDirectory benchmark/blind_decisions -Mode compare -Model gemini-3.1-flash-lite -CompactPacket -AuditTeam -ProofAudit -RequestsPerMinute 12 -ParallelCases 6 -Output benchmark/runs/blind-decisions-reproducir.json
uv run --locked python benchmark/verify_blind_run.py benchmark/runs/blind-decisions-reproducir.json
```

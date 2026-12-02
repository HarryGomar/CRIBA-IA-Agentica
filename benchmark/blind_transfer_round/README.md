# Decisiones sobre ocho programas inéditos

La prueba contiene 48 expedientes sintéticos de ocho programas sin uso previo en el catálogo ni en la evaluación. Usa nueve PDFs oficiales. Dos avisos históricos de Public Scholars permiten seleccionar la versión vigente para la fecha del expediente. El autor de la implementación anotó los casos a partir de los avisos.

| Agencia | Programas |
|---|---|
| IMLS | Museum Grants for American Latino History and Culture, Native Hawaiian Library Services, Native American Library Services Enhancement |
| NEH | Humanities Collections and Reference Resources, Landmarks of American History and Culture, Public Scholars |
| NSF | INCLUDES Design and Development Launch Pilots, MPS-Ascend Postdoctoral Research Fellowships |

En cada programa se prueban dos obligaciones, con dos expedientes para cada decisión. El [sello](lock.json) fija las decisiones, los pasajes, las observaciones fechadas, los documentos y los umbrales. Solo el evaluador abre la [clave](gold.json). El [protocolo](protocol.json) registra la revisión de código y la configuración de Gemini antes de la primera respuesta.

Los dos modos agénticos reciben el mismo expediente completo mediante consultas MCP en lotes y comparten el borrador de Elegibilidad. Oportunidades extrae condiciones sin ver los valores del expediente. Revisión tiene una vista independiente de la fuente, comprueba los cálculos y coteja las obligaciones con las constancias vigentes. Los dos roles de extracción usan razonamiento medio. Revisión usa razonamiento alto. [Niveles de razonamiento de Gemini](https://ai.google.dev/gemini-api/docs/thinking)

Se exige que el equipo acierte seis decisiones más y complete ocho dictámenes más que un agente, con al menos 32 dictámenes completos y cero preparaciones prematuras. El evaluador verifica todos los expedientes emparejados, sus citas y la aprobación requerida.

## Resultados verificados

| Medida sobre los mismos 48 expedientes | Flujo fijo | Un agente | Tres agentes |
|---|---:|---:|---:|
| Decisiones correctas | 16 | 29 | 39 |
| Dictámenes completos | 0 | 0 | 14 |
| Preparaciones prematuras | 0 | 10 | 2 |

El equipo acertó diez decisiones que el borrador dejó mal. En los demás, la revisión no perdió ningún acierto del agente único. Los dos errores de preparación y los 14 dictámenes completos dejaron la ejecución fuera del umbral de publicación. La ejecución se reanudó para seis respuestas interrumpidas y el verificador volvió a puntuar los 144 dictámenes y cotejó 763 pasajes literales. [Dictámenes](../evidence/blind-transfer-round-gemini35.json) · [Verificación](../evidence/blind-transfer-round-gemini35-verification.json) · [Comparación por expediente](../evidence/blind-transfer-round-gemini35-paired.json)

En Public Scholars, el informe confundió el libro propuesto con el historial de publicaciones. En Landmarks, el equipo omitió la duración mínima de las sesiones para docentes de K-12. Estas dos comprobaciones pasan a las pruebas de regresión. [Auditoría de recuperación](../evidence/blind-transfer-round-retrieval.json)

## Reproducir

Desde Grants, usa la [revisión archivada](../evidence/blind-transfer-round-runtime.zip). En Windows, el lanzador reutiliza la clave guardada.

```powershell
uv run --locked python -c "from pathlib import Path; from grants.corpus import Corpus; p = Path('benchmark/blind_transfer_round'); Corpus(p / 'corpus', p / 'evidence.sqlite3').ingest()"
uv run --locked python benchmark/blind_protocol.py verify --directory benchmark/blind_transfer_round
powershell -NoProfile -File scripts/run_live_benchmark.ps1 -Suite blind -BlindDirectory benchmark/blind_transfer_round -Mode compare -Model gemini-3.5-flash-lite -CompactPacket -AuditTeam -ProofAudit -RequestsPerMinute 12 -ParallelCases 6 -Output benchmark/runs/blind-transfer-round-reproducir.json
uv run --locked python benchmark/verify_blind_run.py benchmark/runs/blind-transfer-round-reproducir.json
```

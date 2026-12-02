# Decisiones cerca de los límites de la convocatoria

La prueba contiene 48 expedientes sintéticos de ocho programas sin casos en las evaluaciones anteriores. Cada programa aporta dos condiciones. Para cada condición hay un expediente que la cumple, otro con datos o cambios pendientes y otro con una incompatibilidad fija.

| Agencia | Programas |
|---|---|
| NSF | Mid-scale Research Infrastructure-1, Partnerships for Research and Education in Materials, Build and Broaden y Enabling Partnerships to Increase Innovation Capacity |
| IMLS | Museums for America e Inspire! Grants for Small Museums |
| NEH | Preservation Assistance Grants for Smaller Institutions y Humanities Initiatives at Community Colleges |

Los 48 casos usan avisos públicos y constancias ficticias con valor y fecha. El autor de la implementación también construyó los expedientes a partir de los avisos. El [sello](lock.json) fija los documentos, los casos y la [clave de evaluación](gold.json) antes del primer envío a Gemini. El [protocolo](protocol.json) registra la implementación, el modelo y los umbrales para publicar.

El agente único conserva el borrador de Gemini 3.5 Flash-Lite. El equipo lee páginas completas por separado y asigna observaciones materiales al especialista que debe verificarlas. Revisión coteja las afirmaciones y el sistema conserva la fila completa cuando un fragmento de la misma fila omite parte de la fórmula. La comparación mide el aporte de esos pasos sobre el mismo borrador.

La regresión previa corrigió las seis decisiones en expedientes ya analizados. El equipo completó cinco dictámenes frente a dos del agente único y pasó de dos preparaciones prematuras en el borrador a cero. [Repetición de los casos conocidos](../evidence/blind-conditions-material-replay-gemini35.json)

## Intento en vivo

Gemini detuvo la primera ejecución por cuota diaria. Tras el reinicio, el servicio rechazó el formato de varias respuestas del equipo. Los seis expedientes con dictamen en los tres modos arrojaron 1, 4 y 4 decisiones correctas, respectivamente. Ningún modo completó un dictamen según todos los criterios. El equipo recomendó preparar dos veces antes de resolver un requisito. [Ejecución parcial](../evidence/blind-material-gemini35-partial.json)

La revisión posterior comprobó que la excepción para colecciones distintas no cubría una segunda solicitud del mismo archivo. También sumó la solicitud actual a las participaciones previas del PI. Con formato JSON validado por el sistema, la repetición entregó los 36 dictámenes de los 12 expedientes ya consultados. Las decisiones correctas fueron 4, 9 y 11 y los dictámenes completos 0, 1 y 5. El equipo todavía dejó pasar un museo sin el personal mínimo para su acervo. [Verificación de la repetición](../evidence/blind-material-policy-replay-gemini35-verification.json)

## Reproducir

Desde Grants, usa la [revisión archivada](../evidence/blind-material-runtime.zip). El lanzador reutiliza el acceso guardado en el Administrador de credenciales de Windows.

```powershell
uv run --locked python -c "from pathlib import Path; from grants.corpus import Corpus; p = Path('benchmark/blind_material'); Corpus(p / 'corpus', p / 'evidence.sqlite3').ingest()"
uv run --locked python benchmark/blind_protocol.py verify --directory benchmark/blind_material
powershell -NoProfile -File scripts/run_live_benchmark.ps1 -Suite blind -BlindDirectory benchmark/blind_material -Mode compare -Model gemini-3.5-flash-lite -CompactPacket -AuditTeam -ProofAudit -RequestsPerMinute 12 -ParallelCases 6 -Output benchmark/runs/blind-material-reproducir.json
uv run --locked python benchmark/verify_blind_run.py benchmark/runs/blind-material-reproducir.json
```

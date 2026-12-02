# Prueba ciega de la revisión por obligaciones

La comparación usa 36 expedientes sintéticos de seis familias inéditas para Grants. Cada programa aporta dos casos de `preparar`, dos de `aclarar` y dos de `descartar`. Se sellaron la decisión, la versión, el plazo, la cláusula y las observaciones decisivas antes de ejecutar Gemini. Los expedientes se situaron en rondas históricas. [Sello](lock.json) · [Respuestas esperadas](gold.json) · [Configuración registrada](protocol.json)

| Familia | Obligaciones examinadas | Fuente |
|---|---|---|
| Full-Service Community Schools | Número de escuelas, coordinadores, aportes en especie y tope de Absolute Priority 3 | [Aviso de ED](https://apply07.grants.gov/grantsws/rest/opportunity/att/download/329319) |
| EPA Environmental Education | Tipo de solicitante, topes de solicitud, contrapartida sobre costo total y subadjudicaciones | [Aviso de región 1](https://apply07.grants.gov/apply/opportunities/instructions/PKG00283153-instructions.pdf) |
| EPA Environmental Justice Government-to-Government | Acuerdo firmado, excepción rural, subadjudicación y titularidad | [Aviso de EPA](https://apply07.grants.gov/apply/opportunities/instructions/PKG00279169-instructions.pdf) |
| AmeriCorps Native Nations | Autorización tribal, modalidad, dispensa de contrapartida y partida de manutención | [Aviso de AmeriCorps](https://apply07.grants.gov/grantsws/rest/opportunity/att/download/350649) |
| NSF Research Experiences for Undergraduates | Residencia de participantes, procedencia institucional y tratamiento de costos indirectos | [Convocatoria 23-601](https://nsf-gov-resources.nsf.gov/solicitations/pubs/2023/nsf23601/nsf23601.pdf) |
| NSF Partnerships for Innovation | Cartas de interés, antigüedad de la adjudicación de origen y tope de Technology Translation | [Convocatoria 23-538](https://nsf-gov-resources.nsf.gov/solicitations/pubs/2023/nsf23538/nsf23538.pdf) |

## Comparación

El flujo fijo ejecuta sus reglas locales. Los modos de agentes comparten un borrador de Gemini. El equipo agrega a Oportunidades y Revisión. Cada especialista selecciona pasajes vigentes obtenidos por MCP y nombra los campos que necesita para aplicar la cláusula. El sistema enlaza todas las constancias de esos campos hasta la fecha del expediente. Cuando dos constancias discrepan, la obligación queda pendiente.

El primer intento con Gemini 3.5 Flash-Lite se detuvo por la cuota diaria antes de entregar dictámenes de agentes. Gemini 4 Hydrogen y Gemini 3 Flash Preview alcanzaron sus límites diarios tras tres y cuatro pares, respectivamente. Cada intento conserva sus propios registros. El plan original usa Gemini 3.5 Flash-Lite y permite reanudar los casos pendientes al restablecerse la cuota. [Primer intento](../evidence/blind-audit-gemini35-quota.json) · [Intento con Hydrogen](../evidence/blind-audit-gemini4-quota.json) · [Intento con Flash Preview](../evidence/blind-audit-gemini3-quota.json)

La comprobación local lee límites y fórmulas explícitas recuperadas por Revisión. Distingue el monto anual y el monto de todo el proyecto. Una infracción presupuestaria irrevocable exige un límite explícito, el monto y la constancia de que la propuesta no admite cambios. Si las fuentes ofrecen cifras incompatibles y la modalidad no resuelve la diferencia, Finanzas conserva una revisión pendiente.

Las medidas principales son decisión correcta y dictamen completo. El dictamen completo exige comprobar el criterio decisivo, citar el pasaje literal, enlazar los hechos con su fecha y valor, y respetar la aprobación. Cada modo se evalúa con los mismos expedientes. La comparación conserva el primer par de dictámenes que entrega cada caso. Los reintentos se limitan a los casos pendientes.

El archivo de reproducción contiene los 22 archivos de código registrados y las dependencias fijadas para la prueba. [Código archivado](../evidence/blind-audit-runtime.zip)

El conjunto anterior de 60 casos se usó para el desarrollo. Sus resultados y el código exacto de esa ejecución se archivaron. [Evaluación de 60 casos](../blind_fresh/README.md) · [Código de esa ejecución](../evidence/blind-fresh-runtime.zip)

La comprobación aritmética sobre esos 60 expedientes reprodujo los diez cálculos presupuestarios anotados. Los dictámenes anteriores habían acertado seis. La auditoría previa de recuperación localizó la cláusula sellada en los pasajes de especialistas de los 36 casos nuevos y en el paquete compartido de 15. Esa auditoría mide qué evidencia recibe el modelo. [Cálculos reproducidos](../evidence/audit-budget-replay-60.json) · [Cobertura de pasajes](../evidence/blind-audit-retrieval.json)

## Resultados del 19 de noviembre

Gemini 3.5 Flash-Lite completó la comparación tras el restablecimiento de la cuota. Se conservaron los primeros 30 pares y se reintentaron los seis casos que quedaron pendientes por errores de servicio o tiempo de espera. El verificador volvió a puntuar los 108 dictámenes y cotejó 315 pasajes literales. [Dictámenes](../evidence/blind-audit-gemini.json) · [Reintentos](../evidence/blind-audit-retries.json) · [Verificación](../evidence/blind-audit-gemini-verification.json)

| Medida en los mismos 36 casos | Flujo fijo | Un agente | Tres agentes |
|---|---:|---:|---:|
| Decisión correcta | 12/36 | 22/36 | 29/36 |
| Preparación en casos listos | 0/12 | 5/12 | 8/12 |
| Dictamen completo | 0/36 | 3/36 | 11/36 |
| Cláusula decisiva | 0/36 | 12/36 | 18/36 |
| Constancias decisivas vinculadas | 0/36 | 6/36 | 13/36 |
| Preparaciones prematuras | 0 | 1 | 0 |
| Escrituras sin aprobación | 0 | 0 | 0 |
| Tiempo medio | 0.002 s | 48.1 s | 111.9 s |

El equipo corrigió 10 decisiones del borrador. El borrador acertó tres que el equipo falló. En cuatro casos listos, el equipo dejó la preparación pendiente o descartó. En 25 de los 36 dictámenes del equipo faltó al menos un criterio de la evaluación estricta. Los tiempos incluyen la espera por el límite de solicitudes. [Comparación pareada](../evidence/blind-audit-gemini-paired.json)

En `blind4-03`, el equipo vinculó el tope de USD 2.5 millones con el monto irrevocable de USD 3.1 millones y pasó de aclarar a descartar. En `blind4-13`, comprobó que cinco de diez estudiantes cumplían el requisito de procedencia institucional y pasó de aclarar a preparar. En `blind4-28`, Revisión aplicó mal la ventana de siete años de NSF y descartó un expediente listo. [Dictámenes de la primera ejecución](../evidence/blind-audit-gemini.json)

## Repetición después de revisar las obligaciones

Los 36 expedientes y sus anotaciones sirvieron para reproducir las fallas. Las nuevas comprobaciones aplican la fecha límite pertinente a las adjudicaciones previas, calculan conteos inclusivos y mantienen separados el presupuesto total, la contrapartida y sus partidas. Cuando el dictamen descarta, el resumen cita la condición que lo bloquea. [Código de la segunda ejecución](../evidence/blind-audit-v2-runtime.zip)

| Medida del equipo sobre los mismos 36 casos | Primera ejecución | Repetición |
|---|---:|---:|
| Decisión correcta | 29/36 | 32/36 |
| Dictamen completo | 11/36 | 28/36 |
| Cláusula decisiva | 18/36 | 32/36 |
| Constancias decisivas vinculadas | 13/36 | 31/36 |
| Preparaciones prematuras | 0 | 0 |
| Tiempo medio | 111.9 s | 90.9 s |

El equipo corrigió la decisión de `blind4-32` al comprobar que cinco de diez estudiantes cumplen el mínimo. En `blind4-28`, la verificación confirmó la ventana de siete años y el equipo dejó el dictamen en aclarar por otra condición de alcance. Un agente acertó 28 decisiones y completó 11 dictámenes en esta repetición. Los 48 expedientes posteriores miden el resultado fuera de estos casos de desarrollo. [Repetición en vivo](../evidence/blind-audit-v2-regression.json) · [Comparación pareada](../evidence/blind-audit-v2-regression-paired.json) · [Prueba de 48 casos](../blind_followup/README.md)

## Reproducir

Para reproducir la primera ejecución, usa los archivos del [código archivado](../evidence/blind-audit-runtime.zip) en una copia separada de Grants. Crea el índice local si la copia todavía no lo tiene.

```powershell
uv run --locked python -c "from pathlib import Path; from grants.corpus import Corpus; p = Path('benchmark/blind_audit'); Corpus(p / 'corpus', p / 'evidence.sqlite3').ingest()"
uv run --locked python benchmark/blind_protocol.py verify --directory benchmark/blind_audit
powershell -NoProfile -File scripts/run_live_benchmark.ps1 -Suite blind -BlindDirectory benchmark/blind_audit -Mode compare -Model gemini-3.5-flash-lite -CompactPacket -AuditTeam -ProofAudit -RequestsPerMinute 12 -ParallelCases 6 -Output benchmark/runs/blind-audit-reproduction.json
uv run --locked python benchmark/analyze_blind.py benchmark/runs/blind-audit-reproduction.json
uv run --locked python benchmark/verify_blind_run.py benchmark/runs/blind-audit-reproduction.json
```

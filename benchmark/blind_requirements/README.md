# Prueba ciega de requisitos aplicables

La cohorte contiene 36 expedientes ficticios de seis programas nuevos. Se fijaron dos casos listos para preparar, dos por aclarar y dos por descartar en cada programa. El sello identifica cada decisión esperada, pasaje oficial y constancia con valor y fecha. Las fechas objetivo de NSF se usan para identificar el ciclo histórico. Todos los expedientes corresponden a fechas anteriores a su cierre u objetivo. [Protocolo](protocol.json) · [Sello](lock.json) · [Respuestas](gold.json)

| Programa | Requisitos evaluados | Convocatoria oficial |
|---|---|---|
| Data Science Corps | Plan de datos, tamaño del anexo, elegibilidad y candidaturas por persona | [NSF 24-560](https://www.nsf.gov/funding/opportunities/dsc-data-science-corps/505536/nsf24-560/solicitation) |
| Ethical and Responsible Research | Topes por modalidad, vigencia y aportaciones voluntarias | [NSF 24-604](https://www.nsf.gov/funding/opportunities/er2-ethical-responsible-research/505693/nsf24-604/solicitation) |
| STEM Education Organizational Postdoctoral Research Fellowships | Contrato del PI, titular, vigencia y descripción del proyecto | [NSF 23-545](https://www.nsf.gov/funding/opportunities/stem-ed-oprf-science-technology-engineering-mathematics-education/506153/nsf23-545/solicitation) |
| Upward Bound | Costo por estudiante, tamaño y composición del padrón, vigencia y subadjudicaciones | [ED 84.047A](https://www.govinfo.gov/content/pkg/FR-2021-12-16/html/2021-27235.htm) |
| GEAR UP State Grants | Titular estatal, documentación del aporte, monto y cambios entre ejercicios | [ED 84.334S](https://www.govinfo.gov/content/pkg/FR-2021-04-29/html/2021-08980.htm) |
| Teacher and School Leader Incentive | Aportación sobre monto federal, elegibilidad de la agencia y vigencia | [ED 84.374A](https://www.govinfo.gov/content/pkg/FR-2023-05-24/html/2023-11083.htm) |

El flujo fijo usa reglas locales. Los modos agénticos comparten el borrador de Gemini 3.5 Flash-Lite con razonamiento medio. Oportunidades coteja los requisitos y las constancias de la candidatura. Revisión recibe sus pasajes verificados, revisa el encaje y el presupuesto, y resuelve condiciones que podrían cambiar el dictamen. El sistema calcula los límites, comprueba las cláusulas y registra las observaciones vigentes que aplican a cada requisito.

La publicación exige cinco decisiones y ocho informes completos adicionales frente a un agente, al menos 24 informes completos del equipo y cero preparaciones prematuras. [Prueba anterior](../blind_adjudication/README.md)

La revisión registrada corrigió las cinco preparaciones prematuras en una repetición de los 36 casos anteriores. El equipo acertó 33 decisiones y completó 23 dictámenes. Esta prueba mide la revisión en programas nuevos. [Repetición de desarrollo](../blind_adjudication/README.md#repetición-después-de-corregir-los-requisitos)

## Resultados en vivo

Se verificaron los 108 dictámenes y 415 pasajes literales. En los programas nuevos, el equipo entregó cuatro informes completos adicionales y acertó una decisión menos que un agente. Registró dos preparaciones prematuras. Esta ejecución quedó fuera de la presentación. [Dictámenes](../evidence/blind-requirements-gemini.json) · [Diferencias por caso](../evidence/blind-requirements-gemini-paired.json) · [Verificación](../evidence/blind-requirements-gemini-verification.json)

| Medida en los mismos 36 expedientes | Flujo fijo | Un agente | Tres agentes |
|---|---:|---:|---:|
| Decisiones correctas | 12/36 | 27/36 | 26/36 |
| Dictámenes completos | 0/36 | 8/36 | 12/36 |
| Cláusulas decisivas | 0/36 | 23/36 | 23/36 |
| Constancias decisivas vinculadas | 0/36 | 11/36 | 16/36 |
| Preparaciones prematuras | 0 | 1 | 2 |
| Tiempo medio | 0.002 s | 33.2 s | 94.9 s |

Ambos modos agénticos prepararon un programa fijado en 48 meses cuyo aviso permite 36. El equipo también preparó un expediente con un nombramiento de media jornada cuyo aviso exige tiempo completo. Las páginas del especialista asignado contenían la cláusula decisiva en los 36 casos. El paquete inicial la contenía en 21 y los pasajes numerados en 35. [Auditoría de recuperación](../evidence/blind-requirements-retrieval.json)

## Repetición de las becas posdoctorales

Se corrigieron el límite de vigencia del programa, el requisito de tiempo completo y la fecha de incorporación de una sección exigida. En cuatro expedientes conocidos, el equipo pasó de dos a cuatro decisiones correctas, de cero a cuatro dictámenes completos y de dos preparaciones prematuras a cero. El agente único acertó tres decisiones, completó cero dictámenes y tuvo una preparación prematura. Se verificaron los doce dictámenes y 52 pasajes. Los resultados de la prueba ciega se conservan en la tabla. [Repetición](../evidence/blind-requirements-fellowship-replay.json)

## Corrección de la anotación histórica

El sello marca `blind13-32` como listo por el monto y la duración de una alianza ER2. El [aviso oficial](https://nsf-gov-resources.nsf.gov/files/nsf24604.pdf#page=10) también exige un Project Management Plan como documento suplementario. El expediente carece de una constancia de ese plan. Solicitar esa evidencia fue una decisión defendible en los dos modos. El archivo conserva las puntuaciones selladas originales y este caso quedó fuera de la repetición de diagnóstico posterior.

## Reproducir

Usa la revisión archivada y comprueba el sello desde Grants. [Código registrado](../evidence/blind-adjudication-guard-replay-runtime.zip)

```powershell
uv run --locked python -c "from pathlib import Path; from grants.corpus import Corpus; p = Path('benchmark/blind_requirements'); Corpus(p / 'corpus', p / 'evidence.sqlite3').ingest()"
uv run --locked python benchmark/blind_protocol.py verify --directory benchmark/blind_requirements
powershell -NoProfile -File scripts/run_live_benchmark.ps1 -Suite blind -BlindDirectory benchmark/blind_requirements -Mode compare -Model gemini-3.5-flash-lite -CompactPacket -AuditTeam -ProofAudit -RequestsPerMinute 12 -ParallelCases 6 -Output benchmark/runs/blind-requirements-reproducir.json
uv run --locked python benchmark/verify_blind_run.py benchmark/runs/blind-requirements-reproducir.json
```

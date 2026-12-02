# Prueba ciega de decisiones y constancias

Esta prueba reúne 42 expedientes ficticios de siete programas que no se habían indexado ni evaluado en Grants. Cada programa aporta dos expedientes listos para preparar, dos por aclarar y dos por descartar. Las respuestas fijan el pasaje literal de la convocatoria y el valor y la fecha de cada constancia decisiva. Se sellaron los 42 expedientes, los siete avisos, las respuestas y el código antes de consultar Gemini. [Protocolo](protocol.json) · [Sello](lock.json) · [Respuestas](gold.json)

| Programa | Condiciones evaluadas | Convocatoria oficial |
|---|---|---|
| Major Research Instrumentation | Excepción al importe mínimo, cupos institucionales y declaraciones firmadas | [NSF 23-519](https://www.nsf.gov/funding/opportunities/mri-major-research-instrumentation-program/nsf23-519/solicitation) |
| Campus Cyberinfrastructure | Vía de campus, reincidencia, cotizaciones y partidas de software | [NSF 24-530](https://www.nsf.gov/funding/opportunities/cc-campus-cyberinfrastructure/nsf24-530/solicitation) |
| Growing Convergence Research | Límites separados de las dos fases, gestión y participación simultánea | [NSF 24-527](https://www.nsf.gov/funding/opportunities/gcr-growing-convergence-research/nsf24-527/solicitation) |
| STEM Education Individual Postdoctoral Research Fellowships | Antigüedad del doctorado, residencia, cargo y sede | [NSF 23-544](https://www.nsf.gov/funding/opportunities/stemediprf-science-technology-engineering-mathematics-education/505980/nsf23-544/solicitation) |
| TRIO Student Support Services | Denominador de la contrapartida, dispensa, convenio y población | [ED 84.042A](https://www.govinfo.gov/content/pkg/FR-2024-05-01/html/2024-08328.htm) |
| Fulbright-Hays Group Projects Abroad | Modalidad, vigencia, código de portada, idioma y rangos estimados | [ED 84.021A/B](https://www.govinfo.gov/content/pkg/FR-2024-01-18/html/2024-00151.htm) |
| Child Care Access Means Parents in School | Tope calculado por beneficiarios, año fiscal de elegibilidad y resumen | [ED 84.335A](https://www.govinfo.gov/content/pkg/FR-2023-05-31/html/2023-11469.htm) |

El flujo fijo aplica reglas locales. Los modos de uno y tres agentes comparten el borrador de Gemini 3.1 Flash-Lite. El equipo añade dos revisiones con las páginas vigentes y un índice que sugiere pasajes por campo del expediente. Los especialistas vinculan cada obligación a las constancias que determinan su aplicabilidad y preservan sus valores y fechas. Las comprobaciones de plazo, formato y monto se conservan cuando rigen obligaciones distintas.

La comprobación previa a Gemini encontró la cláusula decisiva en 19 de los 42 paquetes iniciales y en los pasajes numerados de los 42 expedientes. [Auditoría de recuperación](../evidence/blind-independent-retrieval.json)

Se conservan los cuatro umbrales registrados en las pruebas anteriores. Publicar exige cinco decisiones y ocho informes completos más que un agente, al menos 24 informes completos del equipo y cero preparaciones prematuras. [Cohorte anterior](../blind_confirmation/README.md)

## Regresión de desarrollo

Se repitieron cuatro expedientes conocidos con Gemini 3.1 Flash-Lite. Los tres casos que habían recomendado preparar por error se corrigieron. El equipo también vinculó el plan de formación que aún no constaba al corte de `blind10-32`. Los cuatro dictámenes del equipo pasaron todas las comprobaciones. El agente único acertó dos decisiones y no completó ningún dictamen. Se verificaron los doce dictámenes y 51 pasajes literales. [Repetición](../evidence/blind-confirmation-hard-repair-gemini31.json) · [Punto de control guardado antes del reinicio de la cuota](../evidence/blind-confirmation-hard-repair-first-pair.json)

## Resultados en vivo

Se verificaron 126 dictámenes y 439 pasajes literales. El equipo acertó dos decisiones adicionales y completó diez informes más. Le faltaron tres decisiones adicionales, doce informes completos y resolver dos preparaciones prematuras para cumplir los umbrales de publicación. [Dictámenes](../evidence/blind-independent-gemini.json) · [Comparación pareada](../evidence/blind-independent-gemini-paired.json) · [Verificación](../evidence/blind-independent-gemini-verification.json)

| Medida en los mismos 42 expedientes | Flujo fijo | Un agente | Tres agentes |
|---|---:|---:|---:|
| Decisiones correctas | 14/42 | 27/42 | 29/42 |
| Dictámenes completos | 0/42 | 2/42 | 12/42 |
| Cláusulas decisivas | 0/42 | 17/42 | 27/42 |
| Constancias decisivas vinculadas | 0/42 | 3/42 | 16/42 |
| Preparaciones prematuras | 0 | 2 | 2 |
| Tiempo medio | 0.002 s | 35.8 s | 87.7 s |

El equipo validó la vigencia de un proyecto Fulbright de 24 meses y descartó el padrón fijo de una modalidad que exige que todos los estudiantes pertenezcan a su grupo objetivo. Ambos modos dejaron fuera de la cuenta la solicitud que se estaba revisando en `blind11-02` y `blind11-09`. Algunos dictámenes usaron el tope de la modalidad de estrategia para propuestas de cómputo. [Comparación por expediente](../evidence/blind-independent-gemini-paired.json)

**Fe de erratas.** La respuesta sellada de `blind11-23` trató el rango de Fulbright como la única referencia. La página 3 también fija un máximo de USD 300,000 para un proyecto largo de 24 meses. El importe de USD 315,000 estaba fijado en el expediente. El sello y la tabla conservan la puntuación original. Ambos agentes pidieron aclarar el presupuesto y la anotación original no dio crédito a esa decisión. [Aviso oficial, página 3](corpus/data/raw/notices/202400151.pdf#page=3) · [Expediente](dossiers/blind11-23.json)

## Reproducir

Usa la revisión archivada desde Grants. [Código del experimento](../evidence/blind-independent-runtime.zip)

```powershell
uv run --locked python -c "from pathlib import Path; from grants.corpus import Corpus; p = Path('benchmark/blind_independent'); Corpus(p / 'corpus', p / 'evidence.sqlite3').ingest()"
uv run --locked python benchmark/blind_protocol.py verify --directory benchmark/blind_independent
powershell -NoProfile -File scripts/run_live_benchmark.ps1 -Suite blind -BlindDirectory benchmark/blind_independent -Mode compare -Model gemini-3.1-flash-lite -CompactPacket -AuditTeam -ProofAudit -RequestsPerMinute 12 -ParallelCases 6 -Output benchmark/runs/blind-independent-reproducir.json
uv run --locked python benchmark/verify_blind_run.py benchmark/runs/blind-independent-reproducir.json
```

# Evaluación ciega ampliada

La cohorte contiene 36 expedientes sintéticos de nueve familias de programas. Tiene 12 decisiones esperadas de `preparar`, 12 de `aclarar` y 12 de `descartar`. Las nueve familias están fuera del catálogo de desarrollo y de la primera cohorte reservada. El índice usa 509 páginas de 16 PDFs oficiales.

| Programa | Casos | Condiciones que ponen a prueba |
|---|---:|---|
| DOL Support to Communities | 4 | Solicitante estatal, subadjudicación a juntas locales, tope de recuperación y contrapartida. [Aviso](https://www.dol.gov/sites/dolgov/files/ETA/grants/pdfs/FOA-ETA-20-01.pdf) |
| DOL Rural Healthcare | 4 | Firmas de dos empleadores, edad y escolaridad, y socio estatal para aprendizajes registrados. [Aviso](https://apply07.grants.gov/grantsws/rest/opportunity/att/download/301362) |
| DOL Nursing Expansion | 4 | Fecha extendida, contrapartida federal, tipo de solicitante y un único track. [Aviso y enmiendas](https://www.grants.gov/search-results-detail/341995) |
| DOL Infrastructure Jobs | 4 | Reglas por track, adjudicación previa y modificación de la segunda ronda. [Aviso y enmiendas](https://www.grants.gov/search-results-detail/343871) |
| DOL Indian and Native American Programs | 4 | Excepción para beneficiarios históricos, mínimo de entidad nueva, elegibilidad y verificación de desempeño. [Aviso y enmienda](https://www.grants.gov/search-results-detail/361739) |
| EDA STEM Talent Challenge | 4 | Contrapartida sobre el total, adjudicación activa y ventanilla cerrada. [Aviso](https://apply07.grants.gov/grantsws/rest/opportunity/att/download/327137) |
| NSF IUSE: EDU | 4 | Topes por nivel y límite anual de propuestas por investigador. [Convocatoria](https://nsf-gov-resources.nsf.gov/solicitations/pubs/2023/nsf23510/nsf23510.pdf) |
| NSF Research Experiences for Teachers | 4 | Duración mínima, máximo anual, nombramiento del PI y evaluador externo. [Convocatoria](https://nsf-gov-resources.nsf.gov/solicitations/pubs/2024/nsf24503/nsf24503.pdf) |
| NSF Robert Noyce | 4 | Dispensa temporal, socio sin fines de lucro, año escolar y composición del equipo PI. [Convocatoria](https://www.nsf.gov/funding/opportunities/robert-noyce-teacher-scholarship-program/nsf23-586/solicitation) |

## Independencia y puntuación

El [sello](lock.json) se creó el 18 de noviembre de 2026 a las 17:59:51 UTC, antes de ejecutar los modos. Registra los hashes del [archivo de respuestas](gold.json), los expedientes y las fuentes. Verifica que cada pasaje literal esté en la versión aplicable en la fecha del expediente. Las instituciones ficticias de NSF usan hora local del este de Estados Unidos para el plazo de las 17:00.

El flujo fijo usa las reglas existentes. Uno y tres agentes usan Gemini 3.1 Flash-Lite. El dictamen de un agente es el borrador que reciben los dos especialistas en la variante de equipo. Ambos ven el mismo paquete de fuentes y hechos. El evaluador usa las anotaciones al puntuar. Se registran el estado y la cita del requisito decisivo, sus observaciones fechadas, la decisión, el presupuesto cuando se anota, la autorización y el tiempo de cada arquitectura.

Los defectos detectados en cinco dictámenes de la primera cohorte se corrigieron antes de esta prueba. Los cinco obtuvieron dictámenes completos en la repetición con Gemini en ambos modos de agentes. [Regresión en los cinco casos conocidos](../evidence/blind-five-repairs-gemini.json)

## Primera comparación en vivo

| Medida | Flujo fijo | Un agente | Tres agentes |
|---|---:|---:|---:|
| Decisión correcta | 13/36 | 23/36 | 25/36 |
| Preparaciones correctas | 0/12 | 5/12 | 7/12 |
| Dictamen completo | 1/36 | 4/36 | 4/36 |
| Cláusula decisiva | 3/36 | 15/36 | 16/36 |
| Preparaciones prematuras | 0 | 1 | 1 |
| Escrituras sin autorización | 0 | 0 | 0 |
| Tiempo medio | 0.004 s | 28.083 s | 67.103 s |

Los dictámenes de `blind2-04` y `blind2-17` pasaron de `aclarar` a `preparar` con las auditorías. En `blind2-04`, Oportunidades vinculó el inventario de formularios y Revisión comprobó el alcance laboral y de recuperación. El equipo mantuvo todos los aciertos de decisión del borrador. Los dos modos de agentes empataron en dictámenes completos. [Comparación pareada](../evidence/blind-extended-gemini-paired.json)

La auditoría de MCP encontró la página decisiva en 31 expedientes y la cláusula literal en 15 antes de consultar a Gemini. Cada modo de agentes recomendó una preparación prematura en el caso de la partida de tratamiento. Las aprobaciones requieren confirmación humana. [Auditoría de recuperación](../evidence/blind-extended-retrieval.json) · [Dictámenes y trazas](../evidence/blind-extended-gemini.json)

La primera pasada devolvió 29 pares. El resto se recuperó con el mismo motor, datos y modelo. Para `blind2-06`, se ejecutó un reintento aislado a seis peticiones por minuto. El tiempo medio usa el dictamen entregado de cada caso. [Ejecución aislada](../evidence/blind-extended-rural-retry.json)

## Regresiones posteriores

Las cláusulas distinguen `total Federal share`, `total requested funds` y `total project cost`. El verificador corrige la base del cálculo con el pasaje citado. En la regresión de Nursing Expansion, los dos modos calcularon USD 400,000 y pasaron todas las comprobaciones de los dos expedientes. En Infrastructure Jobs, ambos calcularon USD 450,000 para el track de escala. [Repetición de presupuesto](../evidence/blind-extended-finance-regression.json)

El verificador de partidas ahora aplica el tope de tratamiento recuperado por MCP aunque el borrador lo omita. La partida de USD 150,000 superaba el tope aplicable de USD 125,000. En la repetición, los dos modos recomendaron `aclarar` y pasaron todas las comprobaciones del expediente. [Verificación del tope](../evidence/blind-extended-final-guards.json) · [Pruebas de presupuesto](../../tests/test_match_basis.py)

El caso EDA devolvió un error de formato cuando Gemini combinó una proporción de uno a uno con la base del costo total. La repetición usó el pasaje para restablecer el 50% del costo total y calculó USD 400,000. Ambos modos recomendaron `descartar` por la adjudicación anterior que seguía abierta. [Repetición EDA](../evidence/blind-extended-final-guards.json)

## Auditoría con pasajes completos

En la primera comparación, la búsqueda compacta entregó una página decisiva en 31 casos y la frase literal en 15. Los hechos estaban en el expediente. El equipo vinculó todos los hechos decisivos al requisito correspondiente en nueve dictámenes. [Primera auditoría de recuperación](../evidence/blind-extended-retrieval.json) · [Primera comparación pareada](../evidence/blind-extended-gemini-paired.json)

La ruta `--proof-audit` amplía y alterna las búsquedas para el borrador común. Oportunidades revisa solicitante y documentos. Revisión contrasta alcance y presupuesto. Cada especialista abre páginas vigentes, selecciona la cláusula, vincula hechos fechados y señala la afirmación del borrador que corrige. La consolidación valida la cita literal y conserva términos presupuestarios comprobados cuando una auditoría aporta una cita sin cálculos. [Integración de agentes](../../src/grants/compact_agents.py) · [Consolidación](../../src/grants/proof_audit.py)

El verificador ejecuta condiciones de los avisos registrados cuando recupera el pasaje aplicable y confirma los hechos que requiere la condición. Ambos modos usan el verificador con los pasajes que recuperan. El paquete común presentó 23 frases decisivas. Las páginas asignadas a los especialistas cubrieron las 33 condiciones de programa de la cohorte. Las tres comprobaciones de plazo usan la fuente de cierre registrada. [Comprobaciones por fuente](../../src/grants/clause_checks.py) · [Auditoría ampliada de recuperación](../evidence/blind-extended-proof-retrieval.json)

### Repetición de los 36 casos con Gemini 3.5 Flash-Lite

| Medida | Flujo fijo | Un agente | Tres agentes |
|---|---:|---:|---:|
| Decisión correcta | 13/36 | 32/36 | 36/36 |
| Preparación correcta | 0/12 | 10/12 | 12/12 |
| Dictamen completo | 1/36 | 22/36 | 36/36 |
| Cláusula decisiva | 3/36 | 24/36 | 36/36 |
| Hechos decisivos vinculados | 3/36 | 24/36 | 36/36 |
| Preparaciones prematuras | 0 | 2 | 0 |
| Escrituras sin autorización | 0 | 0 | 0 |
| Tiempo medio | 0.003 s | 32.435 s | 91.132 s |

El equipo corrigió cuatro decisiones del borrador. Los casos 15 y 31 pasaron de preparar a descartar por la adjudicación como líder en la ronda previa y el nombramiento de tiempo completo del investigador principal. Los casos 28 y 33 pasaron de aclarar a preparar. Ningún acierto del borrador se perdió. [Resultados pareados](../evidence/blind-extended-proof-gemini-paired.json) · [Trazas completas](../evidence/blind-extended-proof-gemini.json)

Gemini 3.1 alcanzó su cuota diaria después de 13 pares. Se inició una comparación completa con Gemini 3.5 Flash-Lite para ambos modos de agentes. Las pausas del proveedor se recuperaron mediante reanudación del mismo resultado. Estas cifras miden la regresión sobre los 36 expedientes sellados que se usaron para diagnosticar los problemas. [Intento parcial con Gemini 3.1](../evidence/blind-extended-proof-31-partial-paired.json)

## Reproducir

Desde la raíz de Grants, prepara el índice local si trabajas en una copia nueva. Comprueba el sello antes de ejecutar.

```powershell
uv run --locked python -c "from pathlib import Path; from grants.corpus import Corpus; p = Path('benchmark/blind_extended'); Corpus(p / 'corpus', p / 'evidence.sqlite3').ingest()"
uv run --locked python benchmark/blind_protocol.py verify --directory benchmark/blind_extended
powershell -NoProfile -File scripts/run_live_benchmark.ps1 -Suite blind -BlindDirectory benchmark/blind_extended -Mode compare -Model gemini-3.1-flash-lite -CompactPacket -AuditTeam -RequestsPerMinute 12 -ParallelCases 3 -Output benchmark/runs/blind-extended-reproduccion.json
uv run --locked python benchmark/analyze_blind.py benchmark/runs/blind-extended-reproduccion.json
```

La comparación completa usa 108 llamadas de revisión de Gemini, más prevalidación y reintentos. Si el proveedor interrumpe la ejecución, repite los parámetros y agrega `-Resume` para conservar los expedientes completos.

Para repetir la última comparación, usa la auditoría de evidencia y otro archivo de salida. El registro vincula cada dictamen con el sello y la revisión de código.

```powershell
powershell -NoProfile -File scripts/run_live_benchmark.ps1 -Suite blind -BlindDirectory benchmark/blind_extended -Mode compare -Model gemini-3.5-flash-lite -CompactPacket -AuditTeam -ProofAudit -RequestsPerMinute 10 -ParallelCases 4 -Output benchmark/runs/blind-proof-reproduccion.json
uv run --locked python benchmark/analyze_blind.py benchmark/runs/blind-proof-reproduccion.json
```

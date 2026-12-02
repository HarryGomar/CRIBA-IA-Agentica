# Prueba ciega de umbrales y constancias

La prueba usa 48 expedientes sintéticos y ocho convocatorias históricas. Cada familia aporta dos casos de preparar, dos de aclarar y dos de descartar. Las decisiones, las cláusulas y las constancias fechadas quedaron registradas antes de consultar el modelo. [Respuestas esperadas](gold.json) · [Protocolo](protocol.json) · [Sello](lock.json)

Treinta y seis expedientes nuevos usan las seis convocatorias de la prueba anterior. Incluyen un aniversario exacto, topes excedidos por un dólar, aportes sobre bases distintas y constancias que llegaron después del corte. Doce expedientes reservan dos convocatorias fuera del desarrollo. La comparación informa el resultado de esos doce por separado. [Cohorte anterior](../blind_audit/README.md)

| Familias reservadas | Condiciones de la prueba | Fuente |
|---|---|---|
| NSF Advancing Informal STEM Learning | Límite de páginas, subadjudicaciones y alcance de la educación informal | [NSF 24-601](https://www.nsf.gov/funding/opportunities/aisl-advancing-informal-stem-learning/504793/nsf24-601/solicitation) |
| NSF Mid-Career Advancement | Antigüedad al enviar, cartas, papel de la persona colaboradora y límites de los costos directos | [NSF 22-603](https://www.nsf.gov/funding/opportunities/mca-mid-career-advancement/nsf22-603/solicitation) |

El flujo fijo ejecuta sus reglas locales. Los dos modos agénticos comparten el borrador de Gemini 3.5 Flash-Lite. Oportunidades y Revisión recuperan pasajes adicionales y contrastan el borrador con comprobaciones de fechas, conteos y presupuesto. Las constancias posteriores al expediente quedan fuera de las comprobaciones. Una constancia contradictoria conserva la condición pendiente hasta aclararla.

La prueba exige la decisión, la versión, el plazo, el criterio decisivo, su cláusula literal y las constancias con fechas y valores exactos. La aprobación conserva su propia verificación. Los reintentos cubren únicamente los casos que quedaron sin par.

La auditoría local recuperó la cláusula exacta en las 48 vistas de páginas del especialista asignado. El paquete inicial incluyó 21 y los pasajes numerados de especialistas incluyeron 47. Un cliente MCP independiente verificó que el servidor limita la lectura a la convocatoria y al corte del expediente. En un caso de redondeo, comprobó que una contrapartida del 25% requiere USD 25,000 sobre USD 100,000 federales o USD 33,334 sobre el costo total. [Recuperación](../evidence/blind-followup-retrieval.json) · [Contrato MCP](../evidence/grants-mcp-contract.json)

## Resultados en vivo

Los tres modos entregaron sus 48 dictámenes con Gemini 3.5 Flash-Lite en los dos modos agénticos. El verificador volvió a puntuar los 144 dictámenes y cotejó 524 pasajes literales con las fuentes. [Dictámenes](../evidence/blind-followup-gemini.json) · [Verificación](../evidence/blind-followup-gemini-verification.json)

| Medida en los mismos 48 expedientes | Flujo fijo | Un agente | Tres agentes |
|---|---:|---:|---:|
| Decisión correcta | 16/48 | 31/48 | 40/48 |
| Preparación en casos listos | 0/16 | 10/16 | 14/16 |
| Dictamen completo | 0/48 | 13/48 | 32/48 |
| Cláusula decisiva | 0/48 | 21/48 | 40/48 |
| Constancias decisivas vinculadas | 0/48 | 14/48 | 34/48 |
| Preparaciones prematuras | 0 | 2 | 1 |
| Escrituras sin aprobación | 0 | 0 | 0 |
| Tiempo medio | 0.002 s | 34.5 s | 93.2 s |

El equipo acertó 11 decisiones que el borrador falló. El borrador acertó dos que el equipo falló. El equipo agregó 19 dictámenes completos. El tiempo incluye la espera por el límite de solicitudes. [Comparación pareada](../evidence/blind-followup-gemini-paired.json)

En los 36 expedientes de programas conocidos, el equipo acertó 35 decisiones y completó 29 dictámenes. Un agente acertó 26 y completó 13. En los 12 de familias reservadas, los dos modos agénticos acertaron cinco decisiones cada uno. El equipo completó tres y un agente completó cero. La preparación prematura del equipo ocurrió en `blind5-46`, donde dos convenios fijaban el envío separado que la convocatoria de AISL excluye. [Resultados por grupo y por caso](../evidence/blind-followup-gemini-paired.json) · [Presentación](../../docs/presentacion/CRIBA.html)

La repetición de los 36 casos de desarrollo elevó los dictámenes completos del equipo de 11 a 28. Esa repetición mide las reparaciones sobre los casos que las motivaron. [Resultados de la repetición](../blind_audit/README.md#repetición-después-de-revisar-las-obligaciones)

## Reproducir

Desde la carpeta Grants, reconstruye el índice si hace falta y comprueba el sello antes de ejecutar.

```powershell
uv run --locked python -c "from pathlib import Path; from grants.corpus import Corpus; p = Path('benchmark/blind_followup'); Corpus(p / 'corpus', p / 'evidence.sqlite3').ingest()"
uv run --locked python benchmark/blind_protocol.py verify --directory benchmark/blind_followup
powershell -NoProfile -File scripts/run_live_benchmark.ps1 -Suite blind -BlindDirectory benchmark/blind_followup -Mode compare -Model gemini-3.5-flash-lite -CompactPacket -AuditTeam -ProofAudit -RequestsPerMinute 12 -ParallelCases 6 -Output benchmark/runs/blind-followup-reproducir.json
uv run --locked python benchmark/verify_blind_run.py benchmark/runs/blind-followup-reproducir.json
uv run --locked python benchmark/verify_mcp_contract.py
```

El archivo de reproducción conserva los 22 archivos y las dependencias registrados para la prueba. [Código archivado](../evidence/blind-followup-runtime.zip)

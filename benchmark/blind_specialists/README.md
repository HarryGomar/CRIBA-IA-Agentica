# Prueba ciega de auditoría por especialistas

Se sellaron 24 expedientes de cuatro programas fuera del corpus principal y fuera de todas las evaluaciones anteriores. Cada programa presenta dos decisiones de preparar, dos de aclarar y dos de descartar. Las convocatorias oficiales corresponden a rondas históricas. Las constancias son sintéticas y registran los hechos disponibles a la fecha del expediente. El sello fija las decisiones, las cláusulas, los valores, las fechas y el código. [Respuestas](gold.json) · [Protocolo](protocol.json) · [Sello](lock.json)

| Programa | Condiciones evaluadas | Fuente oficial |
|---|---|---|
| Accelerating Research Translation | Propuestas por institución, anexo consolidado, tope y envíos separados | [NSF 23-558](https://www.nsf.gov/funding/opportunities/art-accelerating-research-translation/nsf23-558/solicitation) |
| EPSCoR Research Fellows | Vías NSF y NASA, cartas de dos instituciones, vigencia documental y sedes | [NSF 23-535](https://www.nsf.gov/funding/opportunities/epscor-research-infrastructure-improvement-epscor-research/nsf23-535/solicitation) |
| Future of Semiconductors | Excepciones de afiliación y compras públicas, pagos a colaboradores y cartas | [NSF 23-552](https://www.nsf.gov/funding/opportunities/fuse2-future-semiconductors/506141/nsf23-552/solicitation) |
| Next Era of Wireless and Spectrum | Topes por vía, plan de colaboración y número de envíos por persona | [NSF 24-549](https://www.nsf.gov/funding/opportunities/newspectrum-next-era-wireless-spectrum/506226/nsf24-549/solicitation) |

El flujo fijo ejecuta sus reglas. Un agente y tres agentes comparten el mismo borrador de Gemini 3.1 Flash-Lite. Oportunidades y Revisión examinan las páginas vigentes y devuelven códigos de pasajes y constancias válidos para su revisión. El sistema comprueba citas y fechas, verifica las condiciones documentales y vuelve a calcular los límites verificables antes de preparar. El dictamen completo exige también la decisión correcta, el pasaje decisivo y las constancias con fecha y valor.

La recuperación local encontró el pasaje decisivo en las páginas del especialista asignado en los 24 expedientes, en los extractos numerados en 23 y en los extractos del borrador en 11. El evaluador comprueba cuáles quedaron aplicados en el dictamen. [Auditoría de recuperación](../evidence/blind-specialists-retrieval.json)

En la comparación anterior el equipo completó 7 de 24 dictámenes y acertó 17 decisiones. Un agente completó 2 y acertó 19. La auditoría encontró referencias descartadas y dos preparaciones prematuras. La revisión posterior limitó los códigos de salida a los pasajes y constancias recuperados. Corrigió las dos preparaciones en la repetición de los siete casos fallidos y dejó tres casos listos que aún pedían aclaración. [Resultado anterior](../blind_programs/README.md) · [Repetición de desarrollo](../evidence/blind-programs-repair-citations-gemini.json)

## Resultados en vivo

La ejecución entregó los 72 dictámenes. El verificador cotejó sus fuentes, volvió a puntuar los dictámenes y verificó 220 pasajes literales. El equipo superó a un agente en ambas medidas registradas. [Dictámenes](../evidence/blind-specialists-gemini.json) · [Comparación por expediente](../evidence/blind-specialists-gemini-paired.json) · [Verificación](../evidence/blind-specialists-gemini-verification.json)

| Medida en los mismos 24 expedientes | Flujo fijo | Un agente | Tres agentes |
|---|---:|---:|---:|
| Decisiones correctas | 8/24 | 18/24 | 19/24 |
| Preparaciones en casos listos | 0/8 | 6/8 | 6/8 |
| Dictámenes completos | 0/24 | 0/24 | 5/24 |
| Cláusulas decisivas | 0/24 | 4/24 | 12/24 |
| Constancias decisivas vinculadas | 0/24 | 0/24 | 5/24 |
| Preparaciones prematuras | 0 | 3 | 2 |
| Tiempo medio | 0.002 s | 30.1 s | 87.0 s |

En `blind8-24`, los dos modos agénticos recomendaron aclarar. El dictamen del equipo vinculó la regla del plan con la modalidad, las dos personas investigadoras y la constancia pendiente al corte del 21 de mayo. El plan se incorporó el 23 de mayo. En `blind8-14`, el equipo acertó al retener la preparación y dejó pendiente acreditar el límite de extensión que motivaba esa decisión. Los casos `blind8-06` y `blind8-20` contienen las preparaciones prematuras del equipo. [Visor de dictámenes](../../docs/presentacion/CRIBA.html)

## Reparaciones verificadas después de la prueba

El equipo volvió a revisar las cinco decisiones erróneas y el expediente cuyo límite de páginas había quedado sin acreditar. Las reglas ahora cuentan el envío actual junto con los anteriores en todos los cargos, comprueban la carta de un financiador y aplican por separado las excepciones para una compra pública y una afiliación académica. La repetición en vivo acertó las seis decisiones, entregó seis dictámenes completos y corrigió las dos preparaciones prematuras de estos expedientes. El visor muestra los dos dictámenes en `blind8-20`. [Repetición](../evidence/blind-specialists-corrections-gemini.json) · [Comparación por expediente](../evidence/blind-specialists-corrections-gemini-paired.json)

## Reproducir

El archivo de código conserva los 27 archivos registrados, incluidas las dependencias. Para reproducir la prueba ciega, usa esa revisión desde Grants, crea el índice local si hace falta y comprueba el sello. [Código archivado](../evidence/blind-specialists-runtime.zip)

```powershell
uv run --locked python -c "from pathlib import Path; from grants.corpus import Corpus; p = Path('benchmark/blind_specialists'); Corpus(p / 'corpus', p / 'evidence.sqlite3').ingest()"
uv run --locked python benchmark/blind_protocol.py verify --directory benchmark/blind_specialists
powershell -NoProfile -File scripts/run_live_benchmark.ps1 -Suite blind -BlindDirectory benchmark/blind_specialists -Mode compare -Model gemini-3.1-flash-lite -CompactPacket -AuditTeam -ProofAudit -RequestsPerMinute 12 -ParallelCases 6 -Output benchmark/runs/blind-specialists-reproducir.json
uv run --locked python benchmark/verify_blind_run.py benchmark/runs/blind-specialists-reproducir.json
```

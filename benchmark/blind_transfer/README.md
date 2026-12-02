# Prueba ciega de programas nuevos

La prueba reúne 24 expedientes sintéticos de cuatro programas que quedaron fuera del corpus principal y de las evaluaciones anteriores. Cada programa aporta dos casos de preparar, dos de aclarar y dos de descartar. El sello del 19 de noviembre de 2026 fija los avisos oficiales, los expedientes, las decisiones, las cláusulas, las constancias fechadas y el código de evaluación antes de consultar a Gemini. [Protocolo](protocol.json) · [Respuestas esperadas](gold.json) · [Sello](lock.json)

| Programa | Condiciones evaluadas | Convocatoria oficial |
|---|---|---|
| Faculty Early Career Development | Límites de páginas, carta departamental, co-PI, definitividad y beca CAREER previa | [NSF 22-586](https://www.nsf.gov/funding/opportunities/career-faculty-early-career-development-program/nsf22-586/solicitation) |
| Innovative Technology Experiences for Students and Teachers | Montos y plazos por modalidad, descripción y plan de gestión de datos | [NSF 22-585](https://www.nsf.gov/funding/opportunities/itest-innovative-technology-experiences-students-teachers/nsf22-585/solicitation) |
| Discovery Research PreK-12 | Socios escolares, justificación presupuestaria, afiliación y duración | [NSF 23-596](https://www.nsf.gov/funding/opportunities/drk-12-discovery-research-prek-12/500047/nsf23-596/solicitation) |
| Computer Science for All | Asociación de investigación y práctica por línea, una línea por propuesta y tope de la categoría pequeña | [NSF 24-555](https://www.nsf.gov/funding/opportunities/csforall-research-rpps-computer-science-all/505359/nsf24-555/solicitation) |

Los tres modos revisan los mismos expedientes. El flujo fijo aplica las reglas locales. Los dos modos agénticos comparten el borrador inicial de Gemini 3.5 Flash-Lite. Oportunidades y Revisión cotejan de forma independiente las obligaciones con los pasajes vigentes y las constancias disponibles al corte. Un dictamen completo exige también la versión y el plazo correctos, la cláusula decisiva, las constancias con fecha y valor y un resultado de aprobación coherente. Las preparaciones prematuras se cuentan por separado.

Google aplicó su cuota diaria de 500 solicitudes durante la comparación. El intento quedó en ocho pares de agentes de los 24 previstos. Esos resultados identificaron dos preparaciones prematuras del equipo y se conservaron con el código correspondiente. La siguiente revisión usa otros cuatro programas y un sello independiente. [Resultados parciales](../evidence/blind-transfer-quota-checkpoint.json) · [Evaluación posterior](../blind_programs/README.md)

La comprobación local encontró la cláusula decisiva en las páginas del especialista asignado en 24 casos, en los pasajes numerados de los especialistas en 22 y en los extractos del borrador inicial en ocho. La puntuación en vivo comprueba si el dictamen cita y aplica la cláusula recuperada. [Auditoría de recuperación](../evidence/blind-transfer-retrieval.json)

## Errores corregidos antes de la prueba

La prueba anterior dejó siete decisiones erróneas del equipo en dos programas. Los controles nuevos resuelven la modalidad aplicable, los límites por partida, las fechas del nombramiento, las condiciones del solicitante y cómo deben presentar su propuesta los socios. En un caso el equipo había recomendado preparar pese a que dos convenios fijaban el envío separado que la convocatoria prohibía. Después de la reparación, acertó siete decisiones de siete, completó los siete dictámenes y bloqueó ese envío. La repetición usa los casos que motivaron la reparación. [Dictámenes de desarrollo](../evidence/blind-unseen-development.json) · [Comparación pareada](../evidence/blind-unseen-development-paired.json)

## Reproducir

Desde la carpeta Grants, usa la revisión archivada, crea el índice local si hace falta y comprueba el sello. El archivo de reproducción conserva los 27 archivos registrados, incluidas las dependencias fijadas y el verificador. [Código archivado](../evidence/blind-transfer-runtime.zip)

```powershell
uv run --locked python -c "from pathlib import Path; from grants.corpus import Corpus; p = Path('benchmark/blind_transfer'); Corpus(p / 'corpus', p / 'evidence.sqlite3').ingest()"
uv run --locked python benchmark/blind_protocol.py verify --directory benchmark/blind_transfer
powershell -NoProfile -File scripts/run_live_benchmark.ps1 -Suite blind -BlindDirectory benchmark/blind_transfer -Mode compare -Model gemini-3.5-flash-lite -CompactPacket -AuditTeam -ProofAudit -RequestsPerMinute 12 -ParallelCases 6 -Output benchmark/runs/blind-transfer-reproducir.json
uv run --locked python benchmark/verify_blind_run.py benchmark/runs/blind-transfer-reproducir.json
```

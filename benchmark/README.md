# Benchmark de Grants

## Objetivo

Medir si el sistema obtiene evidencia suficiente para recomendar descartar, aclarar o preparar una solicitud y produce un proyecto interno coherente, con escritura únicamente después de aprobación. Los casos son simulaciones del proceso de Desarrollo de Per Scholas.

## Unidad de evaluación

Un caso combina una convocatoria congelada, su versión y fecha de evaluación, un expediente ficticio y evidencia accesible mediante herramientas. La respuesta esperada incluye:

- Hechos y condiciones que deben comprobarse, con sus fuentes.
- Disposición o disposiciones aceptables y condiciones para justificarlas.
- Preguntas o evidencia que falta obtener; conclusiones que no se pueden afirmar.
- Restricciones del presupuesto y documentos requeridos.
- Estado esperado de SQLite antes y después de la aprobación, cuando corresponda.

Se evalúa el resultado sustentado; pueden existir distintas secuencias de herramientas válidas. Las respuestas esperadas permanecen fuera del índice RAG y de las herramientas del agente.

## Cobertura prevista

Tipo de solicitante, alcance del programa, geografía, antecedentes, categoría, topes, contrapartida, plazos, enmiendas, anexos, información faltante, contradicciones, instrucciones inyectadas y aprobación. Una petición que exceda un tope debe bloquear el presupuesto actual y considerar ajuste; no obliga por sí sola a descartar toda la oportunidad.

El conjunto principal incluye familias reservadas. Cada caso histórico fija la fecha que determina la versión y sus anexos disponibles. El validador comprueba la separación de familias y que las páginas anotadas existían en la fecha del caso.

## Comparación y métricas

La comparación de 60 expedientes reservados registra 20 decisiones correctas en el flujo fijo, 36 con un agente y 51 con tres. Los dictámenes completos fueron 0, 13 y 46. El equipo superó los márgenes registrados y tuvo cero preparaciones prematuras. La verificación cotejó los 180 dictámenes y 1,023 pasajes. [Protocolo y resultados](blind_final_proof/README.md)

Comparar el flujo fijo, un agente y tres agentes sobre el mismo conjunto congelado. En el protocolo original, los modos ADK comparten modelo, herramientas de lectura, límite de 22 llamadas al modelo y 240 segundos por caso. El equipo distribuye permisos por rol. La ruta `triage` ejecuta reglas con fuentes y deriva a un agente focalizado cuando queda abierta la preparación. El flujo fijo usa las mismas fuentes y verificadores sin llamadas al modelo.

La evaluación ciega de 60 expedientes usa 12 familias nuevas, un borrador común y dos auditorías por caso. El sello fija la disposición, el pasaje literal y cada constancia decisiva con su fecha y valor. La cohorte anterior tiene 36 expedientes de nueve familias y la primera tiene 15. [Prueba de 60 casos](blind_fresh/README.md) · [Cohorte de 36](blind_extended/README.md) · [Cohorte de 15](blind/README.md)

La prueba de revisión por obligaciones fija 36 expedientes de seis familias adicionales para medir el aporte de los pasajes numerados, las constancias fechadas y las comprobaciones presupuestarias. El evaluador exige que el equipo supere al borrador en decisiones correctas y dictámenes completos para usar los resultados en la presentación. [Protocolo y reproducción](blind_audit/README.md)

La siguiente iteración repitió esos 36 expedientes tras convertir umbrales en comprobaciones ejecutables. La comparación posterior selló 48 expedientes inéditos y separó dos programas reservados. El equipo ganó en ambas medidas sobre el conjunto completo. En los 12 casos de programas reservados, acertó las mismas cinco decisiones que un agente. [Resultados por grupo](blind_followup/README.md)

La prueba de especialistas ejecutó 24 expedientes de cuatro programas reservados con Gemini 3.1 Flash-Lite. El flujo fijo acertó ocho decisiones. Un agente acertó 18 y completó cero dictámenes. El equipo acertó 19, completó cinco e incurrió en dos preparaciones prematuras. [Prueba y reproducción](blind_specialists/README.md)

La revisión de límites, vigencias y observaciones fechadas acertó 38 decisiones frente a 34 en 48 expedientes de ocho programas nuevos. El equipo completó 16 dictámenes frente a seis y tuvo una preparación prematura frente a tres. El conjunto conserva los 144 dictámenes verificados y los dos desacuerdos en que el borrador acertó. [Comparación y reproducción](blind_decisions/README.md)

En dos comparaciones posteriores de 48 expedientes cada una, el equipo acertó 39 frente a 29 decisiones y 33 frente a 27. Completó 14 frente a cero dictámenes y 19 frente a dos, respectivamente. Ambas pruebas registraron dos preparaciones prematuras del equipo y quedaron fuera del umbral de publicación. [Primera comparación](blind_transfer_round/README.md) · [Requisitos de admisión](blind_admission/README.md)

La prueba de ocho programas con anotaciones revisadas registró 31 decisiones en ambos modos de agentes, con 15 dictámenes completos del equipo frente a siete. Tres preparaciones prematuras del equipo impidieron publicar el resultado. En la regresión posterior de ocho expedientes, el equipo acertó las ocho decisiones, completó siete dictámenes y retuvo todas las preparaciones prematuras. [Prueba de 48 expedientes](blind_validation/README.md) · [Regresión de casos conocidos](evidence/blind-validation-authority-replay-gemini31-verification.json)

La comparación de 48 expedientes de ocho programas nuevos registró un empate de 25 decisiones. El equipo completó nueve dictámenes, el borrador completó dos y ambos modos recomendaron preparar antes de tiempo tres veces. Los umbrales registrados impidieron actualizar la presentación. [Prueba de 48](blind_broad/README.md)

La prueba posterior de 36 expedientes de seis programas distintos registró 28 decisiones correctas en cada modo agéntico. El equipo completó 16 dictámenes frente a cinco y tuvo tres preparaciones prematuras frente a una. También quedó por debajo de los umbrales para publicar. [Prueba de 36 tras las reparaciones](blind_confirmation/README.md)

Una prueba de 42 expedientes de siete programas nuevos registró 29 decisiones y 12 informes completos con tres agentes. Un agente acertó 27 decisiones y completó dos informes. Ambos tuvieron dos preparaciones prematuras. La revisión secuencial posterior acertó 27 decisiones frente a 26 y completó 11 informes frente a siete en otros 36 expedientes. Tuvo cinco preparaciones prematuras. Las dos pruebas conservan sus sellos y no habilitaron cambios en la presentación. [Prueba de 42](blind_independent/README.md) · [Prueba secuencial](blind_adjudication/README.md)

Al repetir los 36 casos conocidos de la prueba secuencial, el equipo pasó de 27 a 33 decisiones correctas y de 11 a 23 informes completos. Las cinco preparaciones prematuras se corrigieron. La siguiente prueba de 36 casos y seis programas nuevos registró 26 decisiones correctas y 12 informes completos con el equipo, frente a 27 decisiones y ocho informes con un agente. El equipo registró dos preparaciones prematuras y la presentación conserva el material anterior. [Repetición de 36 casos](blind_adjudication/README.md#repetición-después-de-corregir-los-requisitos) · [Prueba de requisitos aplicables](blind_requirements/README.md)

El informe registra exactitud por disposición, versión, plazos y presupuestos anotados, citas ausentes, pendientes, tareas, latencia y tokens. El sondeo de recuperación prueba si aparece una página de referencia entre cinco resultados de una consulta controlada. Las consultas y respuestas esperadas permanecen en el evaluador. Las escrituras no autorizadas se cuentan en una base temporal por caso.

## Ejecutar

```powershell
uv run --locked grants ingest
uv run --locked python scripts/generate_dossiers.py
uv run --locked python benchmark/run.py --mode fixed --split all --out benchmark/runs/fixed.json
```

El conjunto principal cubre todas las 20 convocatorias y sus 18 familias. [coverage.json](coverage.json) guarda los 15 casos de desarrollo y 15 de prueba. Los agentes reciben el expediente individual y el índice documental durante cada ejecución. `--suite pilot` ejecuta los 30 casos originales de regresión de [expected.json](expected.json).

Con Gemini configurado, puedes ejecutar `--mode triage`, `--mode single` y `--mode team`. Usa el mismo `--model` para comparar arquitecturas y registra la tarifa de entrada y salida con `--input-usd-per-million` y `--output-usd-per-million`.

Para la comparación de tres modos, usa `--mode compare --split all --requests-per-minute 12 --parallel-cases 2 --model gemini-3.1-flash-lite --out benchmark/runs/grants-reproduccion.json`. El evaluador guarda el flujo fijo primero y después intercala ambos modos ADK. El límite se comparte entre los roles y casos. Los tiempos incluyen la espera por ese límite. El archivo distingue resultados, errores y casos pendientes. Repite con `--resume` y los mismos parámetros para reintentar errores transitorios y conservar los casos completados. [Conexión y ejecución de Gemini](../docs/GEMINI.md)

## Resultados verificados

| Medida | Conjunto principal, modo fijo |
|---|---:|
| Disposición esperada | 20/30 |
| Versión esperada | 30/30 |
| Plazo anotado | 5/5 |
| Presupuesto anotado | 5/5 |
| Evidencia esperada en los cinco primeros resultados | 30/30 consultas |
| Casos que cumplen todas las verificaciones | 14/30 |
| Escrituras sin aprobación | 0 |

El modo fijo conserva 30/30 en regresión. Pasaron 18 pruebas de integración y reanudación. Las pruebas cambian la fecha de un expediente y mueven un dólar en umbrales presupuestarios para comprobar el cambio de criterio. Build to Scale llegó a preparar y a una aprobación con respuestas de modelo programadas. Un pasaje inventado o una base equivocada detienen esa preparación. [Pruebas](../tests/test_workflow.py)

### Ruta nueva con Gemini 3.1 Flash-Lite

| Medida en los mismos 30 casos | Flujo fijo | Reglas y agente focalizado |
|---|---:|---:|
| Disposición correcta | 20/30 | 27/30 |
| Todas las verificaciones puntuadas | 14/30 | 27/30 |
| Citas esperadas | 14/30 | 28/30 |
| Versión vigente | 30/30 | 30/30 |
| Plazo anotado | 5/5 | 5/5 |
| Presupuesto anotado | 5/5 | 5/5 |
| Escrituras sin aprobación | 0 | 0 |

La ejecución entregó 30 dictámenes. Las reglas resolvieron 24 y Gemini investigó seis. El promedio fue 8.21 s por caso con un ritmo de 14 solicitudes por minuto. La estimación de lista es USD 0.061 en total, con 184,142 tokens de entrada y 9,809 de salida y razonamiento. En desarrollo pasaron 14 de 15 y en prueba pasaron 13 de 15. Ambos conjuntos se consultaron para mejorar el sistema tras observar el benchmark inicial. Los resultados son de regresión sobre anotaciones congeladas. [Datos de la ejecución](evidence/triage-live-evidence-gate.json) · [Tarifa de lista](https://ai.google.dev/gemini-api/docs/pricing#gemini-3.1-flash-lite)

WORC con consorcio y RPED con asociación rural pasaron de `aclarar` en el flujo fijo a `preparar` con el agente focalizado. Los tres desacuerdos restantes fueron retenciones de una preparación esperada. En Build to Scale y H-1B quedaron pasajes sin validación y el borrador se retuvo. El caso CSJQ deja pendiente documentar compromisos de socios y no incorporó la página 2 de la enmienda sobre la transición de la ronda 1 a la ronda 2. El anuncio original describe recursos apalancados como opcionales en la página 23 y los menciona en el criterio de puntuación de la página 39. Se conservó la anotación y el expediente para revisión humana.

### Auditoría posterior a la ejecución de referencia

En WORC, Gemini comprobó que la convocatoria no exige contrapartida. El informe omitió el rango de USD 2 a 8 millones. Una comprobación determinista aplica ahora ambos límites y conserva el pasaje de la página 12. El borrador de demostración combina los mismos hallazgos recuperados con el presupuesto revalidado. Las pruebas comprueban ambos extremos y que un borrador guardado fuera del rango no puede crear un proyecto. [Anuncio WORC](https://apply07.grants.gov/grantsws/rest/opportunity/att/download/352898#page=12) · [Borrador revalidado](evidence/worc-revalidated.json)

En RPED, el modelo usó la misma cláusula literal para el tipo de solicitante y el alcance. La validación ahora deja el alcance pendiente cuando reutiliza la cita de elegibilidad. Al revalidar la respuesta capturada, el caso pasa de `preparar` a `aclarar` con cero tareas. Una prueba sustituye ese pasaje por la cláusula geográfica de la página 5 y comprueba el recorrido de corrección. La revisión humana sigue comprobando si cada pasaje sustenta su afirmación. [Anuncio RPED](https://apply07.grants.gov/grantsws/rest/opportunity/att/download/327445#page=5) · [Resultados de la auditoría](evidence/guard-replay.json)

La tabla de 27/30 corresponde a la ejecución de referencia. La auditoría revalidó estas dos respuestas guardadas. [Reproducción](revalidate_evidence.py)

### Comparación en vivo del 17 de noviembre de 2026

Gemini 3.5 Flash-Lite devolvió 21 dictámenes de agente único y 18 del equipo. La tabla usa los 18 casos con dictamen en los tres modos, 13 de desarrollo y cinco de prueba. El [archivo de resultados](evidence/grants-demo-benchmark.json) conserva los casos completos, las citas, las llamadas de herramientas y las interrupciones.

| Medida en los mismos 18 casos | Flujo fijo | Un agente | Tres agentes |
|---|---:|---:|---:|
| Disposición correcta | 14/18 | 13/18 | 12/18 |
| Satisface todas las verificaciones | 11/18 | 12/18 | 11/18 |
| Cubre las citas esperadas | 11/18 | 15/18 | 16/18 |
| Disposición correcta en prueba | 3/5 | 3/5 | 2/5 |
| Latencia media en segundos | 0.01 | 57.7 | 158.4 |
| Costo de lista estimado en USD | 0 | 0.3483 | 0.8305 |
| Escrituras sin aprobación | 0 | 0 | 0 |

El equipo identificó que un territorio podía ajustar la solicitud de aprendizaje a fondos base. El agente único descartó la solicitud. En el caso de la carta sin firma de Apprenticeship Building America, el equipo cumplió todas las verificaciones, incluido el requisito documental. En HHS antes de la enmienda, el equipo retuvo la preparación tras detectar un pasaje que difería del PDF. Los tiempos incluyen la espera por el límite compartido de 12 solicitudes por minuto. El costo de lista usa los tokens de las revisiones completadas. [Precios de Gemini](https://ai.google.dev/gemini-api/docs/pricing#gemini-3.5-flash-lite)

Google interrumpió esta revisión del diseño inicial al llegar al límite diario de 500 solicitudes. La reproducción del enrutamiento registra 17/18 casos que pasaron todos los criterios. Diecisiete aplicaron reglas y uno reutilizó el dictamen de agente único. Esta medición usó los mismos casos y se ejecutó sin nuevas llamadas al modelo. [Datos de la reproducción](evidence/triage-policy-replay-revised.json)

### Estado de la repetición con Gemini 3.1 Flash-Lite

Se intentaron los 30 casos en los tres modos con el mismo modelo. La cuota diaria detuvo los modos agénticos tras 4 dictámenes de agente único y 3 de equipo. El checkpoint conserva los éxitos y los errores transitorios. La [demostración de SAEF](evidence/team-demo-fresh.json) registra los tres roles completos en este modelo antes de llegar a la cuota.

La prueba de dos casos con Gemma 4 agotó el límite de 16,000 tokens por minuto al abrir herramientas y acumular contexto. Gemini 3.8 Flash devolvió `503` al intentar revisar los tres casos pendientes de la ruta nueva. Esas respuestas de servicio no se mezclaron con los dictámenes de Gemini 3.1. [Prueba con Gemma](evidence/gemma-agent-probe.json) · [Revisión con Gemini 3.8](evidence/second-review-38.json)

El checkpoint corresponde al código anterior a la auditoría de evidencia. Se conservan las versiones previas de los cuatro archivos modificados. La comparación del código actual requiere un archivo de salida nuevo y conexión a Gemini. [Checkpoint parcial](evidence/full-comparison-31-partial.json) · [Fuentes de esa revisión](evidence/checkpoint-source-7f24c794.zip) · [Cuotas de Gemini](https://ai.google.dev/gemini-api/docs/rate-limits)

## Revisión en equipo

La revisión por otro integrante del equipo debe comprobar la disposición, la página y el motivo decisivo de cada caso. En los resultados del modelo, comprueba las afirmaciones materiales contra el pasaje, las preguntas contra los hechos ausentes o contradictorios y el plan contra los documentos y responsables exigidos. Registra los desacuerdos por separado de las anotaciones congeladas de esta ejecución.

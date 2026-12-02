# Evaluación ciega de Grants

Los 15 expedientes sintéticos cubren seis familias ausentes del catálogo de desarrollo. Los 11 PDFs oficiales se indexan en 309 páginas. Hay cinco resultados esperados para cada disposición. Entre los casos hay enmiendas, un límite de presupuesto por partida, una excepción territorial, un cambio de reglas de un programa y un plazo cerrado.

| Familia | Casos | Decisión que pone a prueba |
|---|---:|---|
| WANTO | 3 | Adjudicación anterior, cambio en el plazo para antecedentes y tope de apoyos |
| NFJP | 3 | Una solicitud por estado, informes de desempeño y población elegible |
| SCSEP | 2 | Cierre y contrapartida sobre el costo total |
| HVRP | 3 | Dispensa documental, jurisdicción y ventana de egreso |
| NSF ATE | 2 | Regla de antecedentes y liderazgo fiscal del consorcio |
| NSF S-STEM | 2 | Porcentaje dedicado exclusivamente a becas |

## Sello e independencia

El [sello](lock.json) registra la fecha UTC, los hashes de `gold.json`, los expedientes, el catálogo, el manifiesto y los PDFs, y las páginas vigentes que contienen cada cláusula literal. Se creó antes de ejecutar los tres modos. Los expedientes y las anotaciones son sintéticos, elaborados a partir de documentos oficiales. Los agentes reciben un expediente y las herramientas MCP que leen su catálogo. El evaluador abre las anotaciones y comprueba la respuesta. El catálogo de desarrollo permanece separado.

Las fechas se evalúan con los documentos publicados al día del expediente. Los tres casos HVRP se sitúan antes del cambio de fecha de marzo. Los casos NSF usan entidades en la zona este para la hora local de cierre. En la primera enmienda WANTO, el PDF marca 2020 con texto tachado y 2025 como fecha vigente. La transcripción contiene ambas fechas. [Enmienda WANTO](https://apply07.grants.gov/grantsws/rest/opportunity/att/download/348764)

## Puntuación

La comparación conserva el mismo modelo en ambos modos ADK. Puntúa decisión, versión, plazo, estado del requisito anotado, presupuestos anotados y posibilidad de aprobación. La cláusula decisiva se cuenta cuando el dictamen cita un pasaje literal que la contiene. Para el caso de plazo, se acepta la comprobación determinista con la fecha y página anotadas. También se comprueba que el dictamen vincule los hechos decisivos. Una decisión correcta puede perder puntos si pierde esa evidencia. La rúbrica y el archivo completo permiten revisar casos donde otra formulación válida merezca crédito.

Al comparar modos, el denominador común contiene únicamente casos con dictamen en los tres. Las ejecuciones incompletas conservan número de casos planeados, respuestas recibidas y errores de servicio. Los resultados distinguen preparaciones prematuras de aclaraciones conservadoras. El tiempo incluye la espera por el límite del proveedor. Los cálculos de costo se basan en uso de tokens y tarifas de lista.

Con `--compact-packet`, MCP recupera la versión vigente, los pasajes y los hechos fechados. Ambos modos ADK parten de esa evidencia. El diseño inicial enviaba dos notas a Revisión para que redactara un dictamen nuevo. Los códigos de evidencia se resuelven a las páginas y observaciones originales antes de aplicar las comprobaciones. La auditoría de recuperación comprobó la presencia de las 15 cláusulas en el paquete actualizado. [Auditoría de recuperación](../evidence/blind-retrieval.json)

Las ventanas de evidencia de 310 caracteres mantienen las 15 cláusulas y reducen el contexto medio de convocatoria de 13,607 a 10,616 caracteres. Las ventanas se superponen para conservar cláusulas que cruzan un límite. Las consultas parten de los temas del expediente y las páginas vigentes. El auditor usa la clave sellada después de recuperar el paquete. [Auditoría del paquete acotado](../evidence/blind-retrieval-compacted.json)

## Ejecutar

Desde la carpeta Grants, reconstruye el índice si lo necesitas y verifica el sello.

```powershell
uv run --locked grants --corpus-root benchmark/blind/corpus --index benchmark/blind/evidence.sqlite3 ingest
uv run --locked python benchmark/blind_protocol.py verify
uv run --locked python benchmark/run.py --suite blind --mode fixed --split all --out benchmark/runs/blind-fixed.json
powershell -NoProfile -File scripts/run_live_benchmark.ps1 -Suite blind -Mode compare -Model gemini-3.1-flash-lite -CompactPacket -AuditTeam -RequestsPerMinute 10 -ParallelCases 3 -Output benchmark/runs/blind-comparison.json
uv run --locked python benchmark/audit_blind_retrieval.py --out benchmark/runs/blind-retrieval-audit.json
uv run --locked python benchmark/analyze_blind.py benchmark/runs/blind-comparison.json
```

Las correcciones hechas después de revisar respuestas se evalúan como regresión del mismo banco. Para una nueva medición ciega, se sella otro conjunto antes de comparar.

## Primeras ejecuciones y correcciones

El flujo fijo completó los 15 casos. Acertó seis decisiones y pasó todos los criterios en el caso del plazo vencido. Gemini 3.1 Flash-Lite alcanzó la cuota diaria del proyecto. Gemini 4 Hydrogen devolvió dos pares completos antes de alcanzar su cuota. Los registros conservan los casos que quedaron pendientes. [Primer registro](../evidence/blind-baseline-31.json) · [Comparación parcial con Hydrogen](../evidence/blind-hydrogen-paired.json)

En la exclusión WANTO por una adjudicación FY2024, ambos modos registraron `descartar` con Hydrogen. La comprobación quedaba pendiente al agrupar esa exclusión y una condición general de elegibilidad. La consolidación ahora aplica una exclusión respaldada por una regla distinta y deja pendiente una contradicción sobre la misma cláusula. La ejecución parcial con Gemini 3.6 registró la exclusión como comprobada en ambos modos. La comprobación de contrapartida también calcula el monto pendiente cuando el expediente requiere ajustes. En SCSEP, el 10% del costo total equivale a USD 500,000 con una solicitud federal de USD 4.5 millones. [Dictámenes de Gemini 3.6](../evidence/blind-flash36-live.json) · [Pruebas de regresión](../../tests/test_blind_workflow.py)

## Auditoría sobre un borrador compartido

Con `--audit-team`, Elegibilidad genera el borrador en vivo que se registra como resultado de un agente. Oportunidades comprueba vigencia, excepciones y alcance. Revisión comprueba cifras, fechas y constancias. Las dos ramas reciben los estados del primer dictamen y seleccionan por separado la regla y los hechos que la sustentan. El verificador aplica cambios con evidencia recuperada, conserva las comprobaciones resueltas y pide corroboración de ambos roles para una exclusión nueva o para retirar una restricción. Una propuesta con un campo inválido se registra y se descarta de forma individual. [Flujo ADK](../../src/grants/compact_agents.py) · [Verificador](../../src/grants/team_audit.py)

El verificador financiero comprueba la contrapartida cuando el pasaje literal fija el porcentaje y la base. En SCSEP, verifica la constancia de que no hay exención, usa USD 4.5 millones federales y calcula el costo total. Acreditar USD 450,000 deja USD 50,000 pendientes. [Verificador de contrapartida](../../src/grants/finance_audit.py)

Esta comparación usa tres llamadas en total por expediente para medir el efecto de la auditoría sobre el borrador. El tiempo de un agente cubre la recuperación y el primer dictamen. El tiempo del equipo incluye las dos auditorías y la validación. En el primer diseño, el equipo acertó 8 de 15 decisiones y pasó un dictamen completo, frente a 9 decisiones y cinco dictámenes completos del agente único. La primera auditoría paralela mejoró cuatro expedientes en al menos un criterio del análisis pareado. [Diseño inicial](../evidence/blind-original-team-paired.json) · [Primera auditoría del borrador](../evidence/blind-audit-initial-paired.json)

## Primera comparación completa con Gemma

Los tres modos completaron los mismos 15 expedientes. La tabla usa los dictámenes emitidos después de ajustar la arquitectura.

| Criterio | Flujo fijo | Un agente | Tres agentes |
|---|---:|---:|---:|
| Decisión correcta | 6/15 | 9/15 | 9/15 |
| Dictamen completo | 1/15 | 3/15 | 6/15 |
| Cláusula decisiva | 1/15 | 12/15 | 14/15 |
| Hechos decisivos vinculados | 1/15 | 6/15 | 8/15 |
| Presupuesto anotado correcto | 0/4 | 0/4 | 2/4 |
| Tiempo medio | 0.002 s | 49.0 s | 93.1 s |

El equipo mejoró cuatro casos en los criterios pareados de decisión, dictamen completo, cláusula o hechos. Cero casos perdieron alguno de esos criterios. En WANTO, Oportunidades encontró la cláusula exacta que excluye a la entidad por su adjudicación FY2024. En HVRP Ohio, Revisión conectó la exigencia documental con el dato de jurisdicción y la falta de constancia. En SCSEP, la validación produjo el ajuste de USD 50,000. [Comparación pareada y aportes por rol](../evidence/blind-specialist-paired.json) · [Dictámenes y propuestas](../evidence/blind-specialist-live.json)

Todos los modos registraron cero preparaciones prematuras y cero escrituras sin autorización. Los cinco casos esperados como `preparar` siguieron pendientes o descartados en ambos modos ADK. Una cita literal acredita el pasaje recuperado. Aún hay que comprobar cómo se aplica cada condición al expediente, incluso cuando el dictamen supera los campos anotados. La comparación mide la regresión sobre una cohorte ya examinada durante el ajuste.

Esa comparación usó inferencia local con Gemma y ejecuciones reales del flujo ADK. La API de Gemini había indicado HTTP 429 por el límite diario de 500 solicitudes del proyecto. [Intento con Gemini](../evidence/blind-specialist-gemini-quota.json)

## Por qué quedaban pendientes los casos listos

El primer análisis revisó los cinco casos con `preparar` esperado en los dictámenes guardados. El primer ensayo con Gemini avanzó dos. Los otros tres quedaron pendientes por una comprobación documental ausente o por conservar la regla general después de recuperar una excepción válida. Los ensayos siguientes expusieron además una discrepancia entre la aritmética de una partida y los términos del premio. [Dictámenes con Gemma](../evidence/blind-specialist-live.json) · [Primer ensayo con Gemini](../evidence/prepare-failure-gemini.json) · [Ensayo con campos por rol](../evidence/prepare-role-slots-gemini.json)

| Caso | Causa del dictamen anterior | Corrección |
|---|---|---|
| WANTO | La extracción juntaba el año tachado con la fecha vigente. El expediente tenía los tres antecedentes y sus contactos. | La nota editorial conserva la cita original y señala el 27 de junio de 2025 como fecha de corte. El inventario documental tiene su propia cita. [Enmienda, p. 1](corpus/data/raw/notices/348764.pdf#page=1) |
| NFJP | El dictamen conservaba la obligación de adjuntar el cuadro de desempeño después de encontrar la excepción para Categoría A. | La revisión enlaza la enmienda, la constancia de Categoría A y la observación de que falta el cuadro. El hallazgo respalda el dictamen aunque el especialista lo haya registrado bajo elegibilidad. [Enmienda, p. 3](corpus/data/raw/notices/338727.pdf#page=3) |
| HVRP | La revisión mezclaba la obligación del PDF con la regla de 50 millas. | La constancia de territorio permite aplicar la dispensa documental. La distancia sigue siendo un requisito de alcance y se comprueba aparte. [Enmienda, p. 1](corpus/data/raw/notices/350186.pdf#page=1) |
| NSF ATE | El modelo interpretó la preferencia por solicitantes nuevos como una exclusión y omitió verificar las cartas del expediente. | Oportunidades comprueba la vigencia de la restricción y revisa los documentos de forma explícita. La revisión cita las cartas del inventario y el requisito de compromisos de empleadores. [Restricción, p. 2](corpus/data/raw/notices/24584.pdf#page=2) · [Cartas, p. 8](corpus/data/raw/notices/24584.pdf#page=8) |
| NSF S-STEM | El chequeo de alcance quedó vacío con Gemma. Un ensayo con Gemini trató la partida mínima de becas como si fuera el mínimo total del premio. | Revisión entrega comprobaciones propias de alcance y presupuesto. Grants calcula la partida con montos fechados. USD 930,000 de USD 1.5 millones son 62%. [Convocatoria, p. 9](corpus/data/raw/notices/25514.pdf#page=9) |

Ambos modos ADK usan el mismo paquete de evidencia y las mismas comprobaciones aritméticas. En el equipo, Oportunidades devuelve elegibilidad y documentos, mientras que Revisión devuelve alcance y presupuesto. Los hallazgos de los especialistas pueden sustituir un requisito comprobado con la regla vigente o una lectura presupuestaria con el cálculo y sus constancias. La comparación conserva el primer dictamen de Elegibilidad como resultado de un agente. La clave y el sello se conservan íntegros.

## Comparación completa con Gemini

Gemini 3.1 Flash-Lite ejecutó los 15 expedientes con el mismo borrador inicial para ambos modos ADK. Los dos casos que devolvieron errores temporales se reanudaron con el mismo código y configuración. [Ejecución en vivo](../evidence/blind-gemini-preparation.json) · [Análisis pareado](../evidence/blind-gemini-preparation-paired.json)

| Criterio | Flujo fijo | Un agente | Tres agentes |
|---|---:|---:|---:|
| Decisión correcta | 6/15 | 12/15 | 15/15 |
| Preparación en casos listos | 0/5 | 3/5 | 5/5 |
| Dictamen completo | 1/15 | 2/15 | 10/15 |
| Cláusula decisiva | 1/15 | 11/15 | 14/15 |
| Hechos decisivos vinculados | 1/15 | 6/15 | 12/15 |
| Tiempo medio | 0.002 s | 27.8 s | 71.7 s |

El equipo corrigió tres decisiones. La dispensa de Categoría A permitió preparar un caso NFJP. El cálculo de becas permitió preparar un caso S-STEM. Un segundo caso NFJP pasó de descartar a aclarar porque los formularios por estado todavía se podían separar. Los tres modos registraron cero preparaciones prematuras y cero escrituras sin autorización. La regla citada de Track 3 bloqueó al consorcio con un líder fiscal de cuatro años en ambos modos ADK. Los resultados miden los cambios en la cohorte sellada que se usó para diagnosticar los fallos. [Casos y correcciones](../evidence/blind-gemini-preparation-paired.json)

Después de medir la comparación, se retiraron del dictamen las preguntas y tareas que pedían el documento exento. En la comprobación adicional con Gemini, el dictamen NFJP de Categoría A quedó listo para aprobación humana con una tarea de revisión del paquete. [Comprobación adicional de NFJP](../evidence/prepare-nfjp-followup-gemini.json)

## Ejecución local

Gemma 4 E4B también permite ejecutar los dos modos ADK con el mismo paquete. La configuración local conserva el modelo y el origen en el registro. El servidor escucha en la misma computadora. [Pesos oficiales de Gemma 4 E4B](https://huggingface.co/google/gemma-4-E4B-it-qat-q4_0-gguf) · [llama.cpp para Windows, compilación b11804](https://github.com/ggml-org/llama.cpp/releases/tag/b11804)

Desde el directorio del servidor, con los pesos descargados, inicia el modelo.

```powershell
.\llama-server.exe -m gemma-4-E4B_q4_0-it.gguf --alias gemma-4-e4b-it-qat-q4_0 --host 127.0.0.1 --port 8772 --ctx-size 16384 --parallel 2 --reasoning off --no-webui
```

Luego ejecuta desde Grants.

```powershell
uv run --locked python benchmark/run.py --suite blind --mode compare --split all --model gemma-4-e4b-it-qat-q4_0 --local-model-port 8772 --compact-packet --audit-team --parallel-cases 2 --out benchmark/runs/blind-local.json
uv run --locked python benchmark/analyze_blind.py benchmark/runs/blind-local.json
```

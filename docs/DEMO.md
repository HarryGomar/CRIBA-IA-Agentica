# Demostración y rúbrica de Grants

Grants ayuda a Desarrollo a decidir qué solicitudes de financiamiento para formación técnica preparar. Per Scholas aporta el proceso público de referencia. La meta 4.4 orienta el trabajo hacia las competencias para el empleo. [Meta 4.4 de la ONU](https://unstats.un.org/sdgs/metadata/?Target=4.4) · [Proceso público de Desarrollo](https://job-boards.greenhouse.io/perscholashires/jobs/4722085006)

## Recorrido de seis minutos

Desde la carpeta Grants, sigue la [guía de inicio](../README.md) y abre la [presentación HTML](presentacion/CRIBA.html). Las flechas cambian de diapositiva, `N` abre las notas, `O` abre el índice y `F` activa la pantalla completa. Para la parte interactiva, abre la [mesa local](http://127.0.0.1:8765) después de iniciarla.

```powershell
uv run --locked python scripts/serve_demo.py
```

1. **ABA.** Abre `ABA · la alternativa en la enmienda`. Compara las ejecuciones guardadas de un agente y de tres. Ambos piden `aclarar`. El agente único limita sus búsquedas al anuncio original y considera indispensable la carta de la SAA. En `Actividad de ADK`, muestra la búsqueda de Oportunidades entre las fuentes vigentes. El dictamen del equipo cita `337925:p1`, donde la enmienda admite una explicación firmada. [Un agente](../benchmark/evidence/aba-single.json) · [Tres agentes](../benchmark/evidence/aba-team.json)
2. **WORC.** Abre `WORC · investigar y preparar`. En modo fijo queda en `aclarar`. Con el dictamen de Gemini guardado y revalidado queda en `preparar`. Abre `352898:p24` y `exp:signed_sector_partners:1` para confirmar los compromisos. Abre `352898:p12` para verificar que USD 2,607,000 está dentro del rango de USD 2 a 8 millones. [Dictamen revalidado](../benchmark/evidence/worc-revalidated.json)
3. **Aprobación del mismo caso.** En WORC consulta `Proyectos guardados` antes de confirmar. Revisa las cuatro tareas y pulsa `Revisar para aprobar`. Después de confirmar, la mesa presenta un proyecto y cuatro tareas. Una segunda confirmación recupera el mismo proyecto. Para empezar con una base vacía, indica una ruta nueva con `--db runtime/demo-sesion.sqlite3`. [Comprobación de escritura](../tests/test_workflow.py)
4. **Comparación de 60 expedientes.** La diapositiva 8 muestra las decisiones esperadas en los diez programas y enlaza al sello. La 9 compara aciertos y dictámenes completos en dos gráficas. `Ver tabla completa` abre las demás métricas. Tres agentes acertaron 51 decisiones, completaron 46 dictámenes y tuvieron cero preparaciones prematuras. Abre el recorte del PDF de EPA en la diapositiva 10 y el caso `blind24-09`. El aviso admite dos solicitudes por organización líder y la candidatura actual habría sido la tercera. El equipo descartó ese envío porque los cupos ya estaban comprometidos. En el visor, `blind24-20` muestra cómo el equipo pidió aclarar el mismo exceso cuando los compromisos permitían cambios. [Protocolo](../benchmark/blind_final_proof/README.md) · [Sello](../benchmark/blind_final_proof/lock.json) · [Verificación](../benchmark/evidence/blind-final-proof-gemini31-verification.json)
5. **Labs.** La diapositiva 11 conecta el ensayo de Day 2 con la práctica de buscar la cláusula vigente. Los cuatro ensayos de prompts y modelos pasaron por alto el mismo cambio de HHS. En la mesa, `Evaluación` conserva los 27/30 dictámenes completos de la regresión y el caso RPED para explicar cómo un pasaje literal puede corresponder a otro criterio. [Benchmark](../benchmark/README.md) · [Revalidación](../benchmark/evidence/guard-replay.json) · [Labs](LABS.md)

La mesa identifica las ejecuciones guardadas. Las consultas a las páginas y las confirmaciones se ejecutan al pulsar los controles. SQLite registra la aprobación cuando se completa el formulario o se confirma mediante la terminal.

## Correspondencia con el enunciado

| Criterio del enunciado | Evidencia verificable |
|---|---|
| Meta específica, organización y problema | Desarrollo de Per Scholas investiga y califica oportunidades con Programa y Finanzas. En la [propuesta](propuesta/Propuesta_Proyecto_Final_Grants_Agenticos.pdf) aparecen el proceso, la meta 4.4 y tres cifras sectoriales con sus fuentes. |
| Datos públicos y expedientes reproducibles | [20 oportunidades, 48 PDFs oficiales y 1,275 páginas](../data/README.md). El [generador](../data/synthetic/README.md) usa semilla 11310 y distingue observaciones faltantes, contradictorias y posteriores al caso. |
| Decisión que requiere investigación | El programa WORC requirió determinar si el solicitante, la región y los compromisos justificaban preparar un proyecto. El flujo fijo dejó los criterios abiertos. El agente eligió pasajes y propuso tareas tras examinar el expediente. [Dictamen de Gemini](../benchmark/evidence/worc-focused.json) |
| Tres agentes con responsabilidades y herramientas | Rafael Harry Gomar Dawson, Elegibilidad y primer dictamen. Luis Castro, Oportunidades y vigencia. Alejandro Soler, Revisión y verificación de constancias y presupuesto. Oportunidades lee los requisitos vigentes mientras Elegibilidad prepara el borrador. Revisión recibe ambos resultados y verifica qué condiciones aplican. La ejecución archivada de ABA conserva las llamadas MCP de los roles. [Grafo de auditoría](../src/grants/compact_agents.py) · [Herramientas por rol](../src/grants/agents.py) |
| RAG y MCP | Las herramientas buscan en el corpus a la fecha del expediente. Cada pasaje conserva página, versión y hash. El modelo selecciona extractos numerados o recupera la página. El verificador coteja el texto y los IDs antes de consolidar. [Servidor MCP](../src/grants/mcp_server.py) |
| Escritura tras aprobación | Un borrador íntegro y una confirmación explícita con nombre crean un proyecto y sus tareas en una transacción. Las pruebas cubren cancelación, cambio de contenido, reintento simultáneo y reversión si falla la escritura. [Pruebas](../tests/test_workflow.py) |
| Casos de evaluación | 30 expedientes de referencia, 30 del piloto y varias cohortes ciegas. La prueba de decisiones selló 60 expedientes de diez programas reservados y cotejó los 180 dictámenes. [Anotaciones de referencia](../benchmark/coverage.json) · [Prueba de 60 casos](../benchmark/blind_final_proof/README.md) |

La propuesta tiene dos páginas y documenta las tres cifras del problema, los responsables y los tamaños previstos. Las ocho fichas institucionales sitúan la simulación en el proceso de Desarrollo de Per Scholas. [Propuesta](propuesta/Propuesta_Proyecto_Final_Grants_Agenticos.pdf) · [Fichas de Per Scholas](../data/reference/README.md)

## Qué falta demostrar

| Mejora | Evidencia que permitiría comprobarla |
|---|---|
| Validar cuándo conviene escalar al equipo | Formular una regla de escalamiento a partir de los errores observados y comparar su costo y aciertos en otra cohorte sellada. |
| Revisar anotaciones con otra persona | Comparar el acuerdo entre dos evaluadores sobre la cláusula decisiva y la disposición. |
| Medir el beneficio para Desarrollo | Cronometrar una revisión manual y otra asistida del mismo tipo de expediente. Medir el tiempo hasta un dictamen defendible y cuántas condiciones decisivas identifica cada persona. |

Los 30 expedientes principales sirvieron para ajustar el sistema. Los defectos hallados en cinco de los primeros 15 dictámenes reservados se corrigieron y verificaron en una regresión en vivo. La comparación de 36 casos se creó después de esas reparaciones. El enunciado cubre ADK, herramientas, RAG, MCP, aprobación y evaluación. [Repetición de los cinco casos](../benchmark/evidence/blind-five-repairs-gemini.json) · [Enunciado](requisitos/Intro_Proyecto_Final.pdf) · [Labs disponibles](LABS.md)

La comparación entre memoria de casos y procedimientos reutilizables quedó como extensión en la propuesta. Sería útil después de congelar casos nuevos, con los requisitos siempre vinculados a la versión vigente del anuncio. [Propuesta](propuesta/Propuesta_Proyecto_Final_Grants_Agenticos.pdf)

## Inspector de Google ADK

La diapositiva 6 muestra una captura de `Agent Structure` con las dos ramas y su nodo de unión. La 12 muestra el dictamen de ABA y las llamadas de sus tres roles tal como aparecen en la mesa.

Si la sesión tiene acceso a Gemini, se puede mostrar el grafo de los roles y las llamadas MCP en la interfaz que usa el lab de la semana 4.

```powershell
uv run --locked adk web adk_demo --host 127.0.0.1 --port 8090 --no-reload --session_service_uri memory:// --artifact_service_uri memory:// --max_llm_calls 22
```

Abre [el inspector](http://127.0.0.1:8090), selecciona `grants_review` y envía `Investiga el expediente ABA al 12 de abril de 2024. Verifica qué admite la enmienda cuando falta la carta de la SAA.` Los resultados del inspector son eventos de investigación. La mesa de revisión y la terminal consolidan el dictamen y alojan la aprobación. [Guía de ADK](https://adk.dev/get-started/python/) · [Entrada del inspector](../adk_demo/grants_review/agent.py)

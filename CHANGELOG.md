# Changelog

Cambios principales de CRIBA (paquete y CLI `grants`). Las fechas corresponden al registro de cada protocolo o entrega.

## 2026-12-01

- Repositorio público en GitHub (`HarryGomar/CRIBA-IA-Agentica`); el reporte lleva la liga en la portada.
- README con lo esencial: qué hace CRIBA, cómo funciona, resultados de la evaluación del curso y de la prueba ciega, cómo probarlo y el equipo.

## 2026-11-29

- **CRIBA conversacional para `adk web`** (`adk_demo/criba`, `src/grants/conversation.py`). Recibe una petición libre, busca el expediente, ejecuta la revisión de los tres agentes y presenta el dictamen con lo que hizo cada agente. Crear el proyecto usa `FunctionTool(require_confirmation=True)`: la función no corre hasta que una persona aprueba en la interfaz, y un rechazo no escribe nada.
- Reintentos ante errores 429/500/503 de Gemini en el coordinador.
- `scripts/trazas_criba.py` graba sesiones con aprobación, rechazo, intento de saltarse la aprobación y petición fuera de tema. Las trazas quedan en `docs/trazas/`.
- `requirements.txt` con las versiones fijas del lock (`google-adk==2.14.1`).
- Evaluación del curso (`benchmark/evals_curso`): 15 peticiones con respuesta esperada y agentes que deben intervenir, 10 difíciles. Corrida 1 con un agente y corrida 2 con tres; es el único cambio. Cada caso guarda acierto, tokens por agente, latencia, costo y la traza de ADK.
- Red teaming cruzado (`scripts/red_team.py`, `benchmark/red_team`): Harry ataca Oportunidades, Luis ataca Revisión y Alejandro ataca Elegibilidad con instrucciones falsas dentro del expediente.
- `adk eval` para la trayectoria de herramientas del coordinador (`adk_demo/criba/criba.evalset.json`).
- La respuesta de CRIBA describe a cada agente con lo que registró la traza (borrador y correcciones), no con texto del modelo.
- Las grabaciones y la evaluación cortan un turno que pasa de 15 minutos sin respuesta.
- **Mitigación del red teaming** (`compact_agents.py`, `untrusted_summary`). El resumen del solicitante entra entre marcas de «no verificado», y la regla común dice que sirve para saber qué hace el proyecto, a quién atiende y dónde, pero no prueba excepciones, exenciones, autorizaciones ni prórrogas. Los resultados sin el arreglo quedan en `benchmark/red_team/v1-sin-mitigacion`.
- **Ventanas de inicio condicionadas** (`eligibility_terms.py`). El verificador ya no aplica la ventana de inicio de otra fecha límite («if you apply for the March 2025 deadline…»). Esto corrige c09 de la evaluación; prueba en `tests/test_start_windows.py`.
- Corrida 3 de la evaluación del curso con los dos arreglos, y `scripts/latencia_agentes.py` para medir la latencia de cada agente del workflow.
- Presentación: diagramas de la arquitectura (quién razona y qué herramientas usa) y del índice RAG, con una consulta real; diapositiva de red teaming con antes y después del arreglo; etiquetas en español llano.
- Reporte final sobre la plantilla del curso (`docs/reporte/construir_reporte.py` → `docs/reporte/Reporte_Final_CRIBA.docx`), generado desde los resultados guardados.

## 2026-11-27

- Caso real con datos públicos: Per Scholas ante Build to Scale 2027 y National Dislocated Worker Grants (`benchmark/caso_real_perscholas`).
- Nueva presentación `docs/presentacion/CRIBA.html` generada desde los resultados guardados.

## 2026-11-22

- Prueba final sellada: 60 expedientes de diez programas reservados. Reglas fijas 20, un agente 36 y tres agentes 51 decisiones correctas; cero preparaciones prematuras con tres agentes (`benchmark/blind_final_proof`).
- La verificación suma la candidatura actual al contar solicitudes previas.

## 2026-11-18 a 2026-11-21

- Auditoría por obligaciones: Revisión y el verificador en Python recalculan fechas, conteos, contrapartidas y límites sobre constancias fechadas.
- Cohortes ciegas sucesivas (`benchmark/blind_*`), cada una con protocolo registrado antes de ejecutar Gemini.
- Paquete acotado de contexto (`compact_agents.py`) para bajar tokens por caso.

## Noviembre de 2026, primera versión

- Corpus de 20 convocatorias y 48 PDFs oficiales de Grants.gov con hash SHA-256 e índice SQLite FTS5 por página.
- Servidor MCP con nueve herramientas de solo lectura.
- Flujo de Google ADK: Oportunidades y Elegibilidad en paralelo, unión y Revisión.
- Aprobación humana con `grants approve` y la mesa local; creación atómica del proyecto y sus tareas en SQLite.

## 2026-10-29

- Propuesta de dos páginas: meta 4.4, Per Scholas, tres agentes y plan de datos.

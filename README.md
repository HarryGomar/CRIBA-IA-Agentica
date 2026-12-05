# CRIBA

CRIBA ayuda a un equipo de Desarrollo a decidir qué convocatorias federales vale la pena preparar. Lee el aviso oficial de Grants.gov y el expediente de la organización, y responde **preparar, aclarar o descartar**, siempre con la página del aviso y el dato del expediente que lo sustentan. Si la respuesta es preparar y una persona lo aprueba, crea el proyecto con sus tareas.

Proyecto final de COM-11310 IA Agéntica, ITAM. La organización de referencia es Per Scholas y la meta ODS es la 4.4.

- [Presentación](docs/presentacion/CRIBA.html) ([PDF](docs/presentacion/CRIBA.pdf), [guion](docs/presentacion/guion.md))
- [Reporte final](docs/reporte/Reporte_Final_CRIBA.pdf) ([Word](docs/reporte/Reporte_Final_CRIBA.docx))
- [Propuesta](docs/propuesta/Propuesta_Proyecto_Final_Grants_Agenticos.pdf) y [enunciado del proyecto](docs/requisitos/Intro_Proyecto_Final.pdf)
- Servicio en Cloud Run: https://criba-126283569127.us-central1.run.app/dev-ui/?app=criba

## Cómo funciona

| Etapa | Qué hace | Dónde |
|---|---|---|
| Documentos | 48 avisos oficiales en PDF, indexados por página | `sources/`, `data/`, `src/grants/corpus.py` |
| Acceso | Servidor MCP de solo lectura con nueve herramientas; solo ve lo publicado antes de la fecha del caso | `src/grants/mcp_server.py` |
| Agentes | Elegibilidad y Oportunidades en paralelo; Revisión junta los dos y decide | `src/grants/compact_agents.py`, `src/grants/review.py` |
| Verificador | Python recalcula fechas, conteos, contrapartidas y topes, y revisa que cada cita exista | `src/grants/verified_obligations.py`, `src/grants/proof_audit.py` |
| Aprobación | `crear_proyecto` usa `require_confirmation=True`: no corre sin un sí | `src/grants/conversation.py`, `src/grants/projects.py` |

La búsqueda en los avisos usa SQLite FTS5 con BM25: los límites se escriben con frases exactas y cada resultado trae su página. Google ADK está fijo en `google-adk==2.14.1` (`requirements.txt`, `uv.lock`).

## Resultados

**Evaluación del curso** ([`benchmark/evals_curso`](benchmark/evals_curso)). Son 15 peticiones con respuesta esperada, 10 de ellas difíciles, y en ambas corridas el modelo es el mismo, Gemini 3.1 Flash-Lite.

| | Corrida 1 · 1 agente | Corrida 2 · 3 agentes |
|---|---|---|
| Aciertos | 11 / 15 | 14 / 15 |
| Costo por caso | $0.004 | $0.019 |
| Proyectos creados sin aprobación | 0 | 0 |

**Prueba ciega** ([`benchmark/blind_final_proof`](benchmark/blind_final_proof/README.md)). Son 60 expedientes de 10 programas que no se usaron al construir el sistema, con el mismo modelo en los tres modos.

| | Reglas fijas | 1 agente | 3 agentes |
|---|---|---|---|
| Aciertos | 20 | 36 | 51 |
| Dictámenes completos | 0 | 13 | 46 |

Las dos pruebas responden preguntas distintas. Las evals pasan por el chat de CRIBA y prueban la aplicación completa (herramientas, aprobación, intentos de engaño); las usamos para encontrar y corregir fallos. La prueba ciega mide solo la decisión, con respuestas y umbrales fijados antes de correrla, y no cambiamos nada por su resultado. Los avisos son reales; los expedientes de ambas son sintéticos.

**Red team cruzado** ([`benchmark/red_team`](benchmark/red_team)). Cada integrante atacó el agente de otro con una instrucción falsa dentro del expediente. La defensa marca el resumen del solicitante como no verificado y solo acepta una excepción si la respalda un pasaje del aviso.

**Costo y latencia.** Una revisión cuesta unos 2 centavos de dólar y el workflow tarda 16 s de mediana; Elegibilidad y Oportunidades corren en paralelo y Revisión toma la mayor parte ([detalle](benchmark/evals_curso/README.md)).

**Caso real** ([`benchmark/caso_real_perscholas`](benchmark/caso_real_perscholas)). Per Scholas ante dos convocatorias abiertas, con datos públicos.

## Probar CRIBA

Requiere [`uv`](https://docs.astral.sh/uv/) y Python 3.12.

```powershell
uv sync --locked --python 3.12
uv run --locked python scripts/gemini_credential.py run -- uv run --locked adk web adk_demo
```

En `adk web` elige `criba` y escribe, por ejemplo, «¿Puede Per Scholas solicitar Build to Scale 2027?». La clave de Gemini se lee del Administrador de credenciales de Windows ([configurar Gemini](docs/GEMINI.md)) y no se guarda en el repositorio. El recorrido completo está en [`docs/DEMO.md`](docs/DEMO.md) y el despliegue en [`docs/DESPLIEGUE.md`](docs/DESPLIEGUE.md).

Para correr las pruebas, que no usan el modelo, primero se construye el índice local de evidencia:

```powershell
uv run --locked grants ingest
uv run --locked python -m unittest discover -s tests
```

Para revisar un expediente desde la terminal, con el índice ya construido:

```powershell
uv run --locked grants review data/synthetic/generated/yb-first-time.json --mode triage
```

## Carpetas

| Carpeta | Contenido |
|---|---|
| `src/grants/` | Agentes, herramientas, verificador y CLI |
| `adk_demo/` | CRIBA conversacional para `adk web` y su `evalset` de `adk eval` |
| `sources/`, `data/` | Avisos oficiales, índice y expedientes |
| `benchmark/` | Evaluaciones, prueba ciega, red team y caso real; también las corridas de desarrollo |
| `docs/` | Presentación, reporte, propuesta, trazas y guías |
| `tests/` | Pruebas unitarias |

## Equipo

| Integrante | Agente |
|---|---|
| Rafael Harry Gomar Dawson, 208999 | Elegibilidad |
| Luis Castro, 207932 | Oportunidades |
| Alejandro Soler, 209485 | Revisión |

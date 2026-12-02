# Gemini y el proyecto de Google Cloud

El [enunciado del proyecto final](requisitos/Intro_Proyecto_Final.pdf) pide un sistema en Google ADK con tres o más agentes, búsqueda de evidencia, MCP, una escritura con aprobación humana y casos de evaluación. El equipo puede demostrar ese recorrido con ADK y SQLite locales y Gemini en Google. Un despliegue en Cloud Run o Agent Platform sería una entrega adicional al enunciado disponible.

## Ejecutar con Google AI Studio

En [API Keys de Google AI Studio](https://aistudio.google.com/api-keys), crea una clave para el proyecto Grants. AI Studio vincula la clave con un proyecto de Google Cloud que define el acceso y la cuota. [Documentación de claves y proyectos de Google](https://ai.google.dev/gemini-api/docs/api-key)

Desde Grants, después de instalar e indexar como indica la [guía de inicio](../README.md):

```powershell
powershell -NoProfile -File scripts/run_live_benchmark.ps1 -Mode triage -Model gemini-3.1-flash-lite -Output benchmark/runs/grants-reproduccion.json
```

En Windows, el primer uso abre una ventana con entrada oculta y guarda la clave en el Administrador de credenciales de tu cuenta, como `Grants/Gemini API key`. El benchmark y la mesa local reutilizan esa clave en este equipo. Si configuraste la clave en la sesión o seleccionaste Google Cloud, el lanzador usa esa conexión. La revisión usa los expedientes sintéticos incluidos.

Para guardar o sustituir la clave en este equipo, ejecuta `uv run --locked python scripts/gemini_credential.py save`. Usa `status` en lugar de `save` para verificar si hay una clave guardada. Para una revisión desde la terminal, antepón `uv run --locked python scripts/gemini_credential.py run --` al comando de Grants. [Administrador de credenciales de Windows](https://support.microsoft.com/windows/credential-manager-1b5c916a-6a16-889f-8581-fc16e8165ac0)

El conjunto principal tiene 30 casos por modo. `-Suite blind -BlindDirectory benchmark/blind_fresh` usa los 60 expedientes reservados. El archivo indicado en `-Output` se actualiza tras cada caso. El script comparte 12 solicitudes por minuto entre dos evaluaciones simultáneas por defecto. Puedes ajustar el ritmo con `-RequestsPerMinute` y la concurrencia con `-ParallelCases`. El cliente reintenta una petición transitoria y respeta la pausa que indica Gemini cuando se alcanza el límite por minuto. Para continuar una ejecución detenida, usa el mismo `-Output` y los mismos parámetros, y añade `-Resume`. Usa un archivo de salida nuevo tras cambiar el código o los datos. [Cuotas de AI Studio](https://aistudio.google.com/rate-limit)

La estimación de Gemini 3.1 Flash-Lite usa USD 0.25 por millón de tokens de entrada de texto y USD 1.50 por millón de tokens de salida y razonamiento. El cargo real depende del plan y de la cuenta. [Precios de la API de Gemini](https://ai.google.dev/gemini-api/docs/pricing#gemini-3.1-flash-lite)

Para comparar el flujo fijo, un agente y el equipo con la misma versión de Gemini, inicia otro registro.

```powershell
powershell -NoProfile -File scripts/run_live_benchmark.ps1 -Mode compare -Model gemini-3.1-flash-lite -Output benchmark/runs/comparacion-reproduccion.json
```

Con `-Suite blind -CompactPacket`, cada expediente usa como máximo una solicitud para el agente único y tres para el equipo. La comparación completa necesita hasta 60 solicitudes exitosas, además de los reintentos. Gemini 4 Hydrogen usa pensamiento `low` y un esquema de salida de ADK. [Cohorte y comandos](../benchmark/blind/README.md) · [Configuración de Gemini 4 Hydrogen](https://aistudio.google.com/docs/whats-new-gemini-4-hydrogen)

`-AuditTeam` comparte el borrador en la comparación. Ejecuta un borrador y dos auditorías por expediente para un total de 108 llamadas en los 36 casos, más prevalidación y reintentos. El registro conserva el origen de cada dictamen, las propuestas de cada rol y las correcciones aplicadas. [Comando de la cohorte ampliada](../benchmark/blind_extended/README.md#reproducir)

La comparación ciega de 60 casos usa Gemini 3.5 Flash-Lite, `-ProofAudit` y 180 llamadas de revisión, más prevalidación y reintentos. El registro conserva los borradores, las auditorías y la verificación de evidencia. La regresión de 36 casos usa el mismo modelo. La primera cohorte de 15 conserva una ejecución local con Gemma 4 E4B. [Reproducir los 60 casos](../benchmark/blind_fresh/README.md#reproducir) · [Regresión de 36](../benchmark/evidence/blind-extended-proof-gemini.json) · [Ejecución local](../benchmark/blind/README.md#ejecución-local)

La prueba de revisión por obligaciones usa 36 expedientes de seis familias nuevas. Reserva 108 solicitudes de revisión para el borrador común y las dos auditorías, más prevalidación y reintentos. El límite diario se aplica al proyecto de Google y se restablece a medianoche del Pacífico. [Comando y protocolo](../benchmark/blind_audit/README.md#reproducir) · [Límites de Gemini](https://ai.google.dev/gemini-api/docs/rate-limits)

La comparación de 48 expedientes reserva 144 llamadas de revisión con el mismo modelo. En Windows, el lanzador reutiliza la clave guardada para recuperar un intento después de un error de servicio. [Prueba y comandos](../benchmark/blind_followup/README.md#reproducir)

La prueba de especialistas usa Gemini 3.1 Flash-Lite con 24 expedientes. La comparación requiere 72 llamadas para el borrador y las dos revisiones, además de cualquier reintento. [Prueba y comandos](../benchmark/blind_specialists/README.md#reproducir)

## Ejecutar con credenciales del proyecto de Google Cloud

Cuando el equipo disponga de un proyecto de Google Cloud con acceso al API `aiplatform.googleapis.com`, puede ejecutar el mismo benchmark con las credenciales de aplicación de su cuenta. [Guía de autenticación de Google ADK](https://adk.dev/get-started/google-cloud/)

```powershell
gcloud auth application-default login
$env:GOOGLE_GENAI_USE_ENTERPRISE = "true"
$env:GOOGLE_CLOUD_PROJECT = "<id-del-proyecto>"
$env:GOOGLE_CLOUD_LOCATION = "global"
uv run --locked grants model-status --model <modelo-disponible-en-el-proyecto>
```

Selecciona un modelo y ubicación habilitados para el proyecto. Para comparar, usa ese mismo modelo en los dos modos ADK y un archivo de salida nuevo. La autenticación de Google Cloud gestiona las credenciales de aplicación.

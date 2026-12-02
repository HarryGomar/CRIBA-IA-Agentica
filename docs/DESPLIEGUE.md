# Despliegue de CRIBA en Cloud Run

CRIBA corre en Google Cloud Run con la interfaz de `adk web` (Google ADK 2.14.1) y el agente `criba`.

| Dato | Valor |
|---|---|
| URL | https://criba-126283569127.us-central1.run.app (interfaz en `/dev-ui/?app=criba`) |
| Proyecto de GCP | `criba-itam` |
| Región | `us-central1` |
| Servicio | `criba` |
| Modelo | Gemini 3.1 Flash-Lite (clave de AI Studio) |
| Recursos | 2 vCPU, 2 GiB, tiempo máximo por petición 900 s, 0 a 1 instancia |

## Qué contiene la imagen

El [`Dockerfile`](../Dockerfile) parte de `python:3.12-slim`, instala las dependencias fijas de [`requirements.txt`](../requirements.txt) y copia solo lo que CRIBA lee al ejecutarse. La lista blanca está en [`.gcloudignore`](../.gcloudignore): son 261 archivos y unos 41 MB.

- `src/grants/`: el código. `/app/src` queda registrado en Python con un archivo `.pth`, porque el servidor MCP corre como subproceso con un entorno mínimo que no hereda `PYTHONPATH`.
- `adk_demo/criba/`: el agente que muestra `adk web`.
- `sources/` y `data/raw/`: el catálogo de avisos y los PDF oficiales.
- `data/processed/evidence.sqlite3`: el índice BM25 (SQLite FTS5) del piloto.
- `data/synthetic/generated/`: los expedientes del piloto.
- `benchmark/blind_final_proof/` y `benchmark/caso_real_perscholas/`: los expedientes `blind24-*` y `perscholas-*`, cada uno con su corpus y su `evidence.sqlite3`.

El servicio arranca así:

```
adk web /app/adk_demo --host 0.0.0.0 --port $PORT --no-reload --session_service_uri memory:// --artifact_service_uri memory://
```

Las sesiones y los artefactos viven en memoria. La base de proyectos que escribe `crear_proyecto` está en `/tmp/criba-adk.sqlite3` (variable `CRIBA_PROJECTS_DB`) y los borradores en `/app/runtime/drafts`. Las dos son copias efímeras: se borran cuando la instancia se apaga, lo cual basta para una demostración. Como las sesiones viven en memoria, el servicio usa una sola instancia como máximo (`--max-instances 1`), para que una conversación no cambie de instancia a la mitad.

## Clave de Gemini

La clave nunca entra en la imagen, en el repositorio ni en la línea de comandos:

1. Vive en el Administrador de credenciales de Windows (`scripts/gemini_credential.py`).
2. Un script pequeño la lee con `read_key()` y la pasa por la entrada estándar a `gcloud secrets versions add criba-gemini-key --data-file=-`.
3. Cloud Run la monta desde Secret Manager como la variable `GOOGLE_API_KEY` (`--set-secrets`).
4. La cuenta de servicio del runtime tiene `roles/secretmanager.secretAccessor` solo sobre ese secreto.

## Comandos

Se requiere el SDK de Google Cloud (`winget install Google.CloudSDK`) y una cuenta de facturación activa.

```powershell
gcloud auth login
gcloud projects create criba-itam --name="CRIBA ITAM"
gcloud billing projects link criba-itam --billing-account=<ID_DE_FACTURACION>
gcloud config set project criba-itam
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com secretmanager.googleapis.com
gcloud secrets create criba-gemini-key --replication-policy=automatic
```

Cargar la clave (se lee del Administrador de credenciales y entra por la entrada estándar; no se imprime):

```powershell
uv run -q --locked python -c "import subprocess,sys; sys.path.insert(0,'scripts'); from gemini_credential import read_key; subprocess.run(['gcloud.cmd','secrets','versions','add','criba-gemini-key','--data-file=-'], input=read_key().encode(), check=True)"
```

Permisos de la cuenta de servicio predeterminada (`<NUMERO>-compute@developer.gserviceaccount.com`), que compila y ejecuta:

```powershell
gcloud secrets add-iam-policy-binding criba-gemini-key --member="serviceAccount:<NUMERO>-compute@developer.gserviceaccount.com" --role=roles/secretmanager.secretAccessor
gcloud projects add-iam-policy-binding criba-itam --member="serviceAccount:<NUMERO>-compute@developer.gserviceaccount.com" --role=roles/run.builder
```

En un proyecto nuevo, la compilación también necesitó `roles/serviceusage.serviceUsageConsumer`, `roles/storage.objectViewer`, `roles/logging.logWriter` y `roles/artifactregistry.writer` para la misma cuenta. Además hay que esperar un minuto a que se propaguen.

Compilar y desplegar desde la raíz del proyecto (Cloud Build usa el `Dockerfile`):

```powershell
gcloud run deploy criba --source . --region us-central1 --allow-unauthenticated --set-secrets "GOOGLE_API_KEY=criba-gemini-key:latest" --memory 2Gi --cpu 2 --timeout 900 --max-instances 1 --min-instances 0 --concurrency 20
```

Ver los registros y apagar el servicio:

```powershell
gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name=criba" --limit 50
gcloud run services delete criba --region us-central1
```

## Acceso público

El servicio es público (`--allow-unauthenticated`) para que el profesor pueda abrir la URL sin una cuenta de Google. `adk web` no tiene inicio de sesión, así que cualquiera con la URL puede usar la cuota de Gemini. El límite de una instancia acota ese gasto. Después de la calificación conviene borrar el servicio o quitar el acceso público:

```powershell
gcloud run services remove-iam-policy-binding criba --region us-central1 --member=allUsers --role=roles/run.invoker
```

## Costo aproximado

- **Cloud Run:** la facturación es por petición y la instancia se apaga sin tráfico (`min-instances 0`). Una revisión dura alrededor de 1.5 minutos con 2 vCPU y 2 GiB. El nivel gratuito (180 000 vCPU-s y 360 000 GiB-s al mes) cubre cientos de revisiones, así que el costo es de $0.
- **Cloud Build:** de 3 a 5 minutos por despliegue. Entra en los 2 500 minutos gratuitos al mes; si no, cuesta unos centavos.
- **Artifact Registry:** una imagen de unos 400 MB, alrededor de $0.04 al mes (hay 0.5 GB gratuitos).
- **Secret Manager:** un secreto activo, unos $0.06 al mes.
- **Gemini 3.1 Flash-Lite:** unos $0.02 por revisión de tres agentes. Se cobra a la clave de AI Studio, no a este proyecto.

Total: **menos de $0.20 al mes** con uso de demostración, más unos $0.02 de Gemini por revisión.

## Capturas

- [`nube-1-expedientes.png`](presentacion/capturas/nube-1-expedientes.png): «¿Qué expedientes puedes revisar?»
- [`nube-2-blind24-12.png`](presentacion/capturas/nube-2-blind24-12.png): revisión de `blind24-12`.
- [`nube-3-aprobacion.png`](presentacion/capturas/nube-3-aprobacion.png): `crear_proyecto` pide la confirmación de ADK.

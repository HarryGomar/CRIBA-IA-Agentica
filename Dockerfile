# Imagen de CRIBA para Cloud Run: interfaz de adk web con el agente adk_demo/criba.
# La clave de Gemini NO va en la imagen: Cloud Run la inyecta como GOOGLE_API_KEY desde Secret Manager.
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app/src \
    CRIBA_PROJECTS_DB=/tmp/criba-adk.sqlite3

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt \
 # El servidor MCP corre como subproceso con un entorno mínimo (sin PYTHONPATH): registrar src en Python.
 && echo /app/src > "$(python -c 'import site; print(site.getsitepackages()[0])')/criba.pth"

# Código, catálogo de avisos, PDFs oficiales, índices BM25 y expedientes (ver .gcloudignore).
COPY . .
RUN useradd --create-home criba && mkdir -p /app/runtime && chown -R criba /app
USER criba

EXPOSE 8080
CMD exec adk web /app/adk_demo --host 0.0.0.0 --port "${PORT:-8080}" --no-reload \
    --session_service_uri memory:// --artifact_service_uri memory://

# Caso real: Per Scholas

Revisión en vivo de una organización real con datos públicos, ante dos convocatorias abiertas en Grants.gov. Todo se consultó el 27 de noviembre de 2026.

## Organización

Per Scholas Inc es una organización sin fines de lucro (EIN 04-3252955). Da formación tecnológica gratuita en más de 25 ciudades de Estados Unidos. Cada dato del expediente cita su fuente pública: ProPublica Nonprofit Explorer y perscholas.org. Los datos que solo la organización conoce quedaron fuera a propósito: el monto que pediría, las cartas de gobiernos y la contrapartida. `crear_expedientes.py` genera los dos expedientes (`synthetic: false`).

## Convocatorias

| Convocatoria | Agencia | Cierre | Documento |
|---|---|---|---|
| FY 2027 Build to Scale (EDA-B2S-2027) | Departamento de Comercio | 26 feb 2027 | 355722 |
| National Dislocated Worker Grants, TEGL 09-24 Cambio 1 | Departamento de Trabajo | 31 dic 2028 | 351889 |

Los PDFs se descargaron de Grants.gov y su SHA-256 está en `corpus/sources/manifest.json`.

## Resultados

| Convocatoria | Reglas fijas | 1 agente | 3 agentes |
|---|---|---|---|
| Build to Scale | Aclarar | Aclarar | Aclarar |
| Dislocated Worker Grants | Aclarar | Aclarar | Aclarar |

Las tres versiones piden aclarar, porque falta el monto. Difieren en el requisito de quién puede solicitar:

- **Build to Scale:** 1 agente marcó el requisito de solicitante como «cumple». Con 3 agentes quedó como «falta dato», citando la página 27. Esa página exige que una organización sin fines de lucro presente resoluciones o cartas de apoyo de un gobierno estatal o local.
- **Dislocated Worker Grants:** las dos versiones agénticas detectan que Per Scholas no es agencia estatal ni junta de fuerza laboral. Por eso necesitaría que el gobernador la designe (página 17).

Los resultados están en `resultados/`: `{caso}-{fixed|single|team}.json`. La primera ejecución de 3 agentes en Build to Scale falló con un error HTTP 503 de Gemini y se repitió. El archivo `-team.json` guardado es el de esa segunda ejecución.

## Cómo repetirlo

Desde la carpeta Grants, con la clave de Gemini guardada:

```
uv run --locked python benchmark/caso_real_perscholas/crear_expedientes.py
uv run --locked grants --corpus-root benchmark/caso_real_perscholas/corpus --index benchmark/caso_real_perscholas/evidence.sqlite3 ingest
uv run --locked python scripts/gemini_credential.py run -- uv run --locked grants --corpus-root benchmark/caso_real_perscholas/corpus --index benchmark/caso_real_perscholas/evidence.sqlite3 review benchmark/caso_real_perscholas/dossiers/perscholas-b2s-2027.json --mode team --compact-packet --audit-team --proof-audit --model gemini-3.1-flash-lite --json
```

Gemini no es determinista, así que una nueva ejecución puede redactar distinto los hallazgos.

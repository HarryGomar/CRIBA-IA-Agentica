# Fuentes y procedencia

El catálogo conserva las copias de la auditoría previa e incluye la ampliación a 20 convocatorias. El manifiesto distingue el material importado de las copias obtenidas el 17 de noviembre de 2026.

## Documentos y páginas citados

| Fuente | Uso | Copia local |
|---|---|---|
| [ONU, meta 4.4](https://unstats.un.org/sdgs/metadata/?Target=4.4) | Meta ODS específica | Solo referencia web |
| [Per Scholas, descripción del puesto de Desarrollo](https://job-boards.greenhouse.io/perscholashires/jobs/4722085006) | Proceso de investigación, calificación y preparación de solicitudes | Solo referencia web; puede dejar de estar publicada |
| [Per Scholas, información institucional](https://www.perscholas.org/about/) | Misión y programas | Solo referencia web |
| [Per Scholas, apoyo de fundaciones](https://www.perscholas.org/get-involved/support-us/foundation-giving/) | Contexto de financiamiento | Solo referencia web |
| [GrantStation, 2025 State of Grantseeking: Key Findings](https://grantstation.com/sites/default/files/imageLibrary/SoG/2025/2025%20State%20of%20Grantseeking%20Report%20Key%20Findings.pdf) | Equipos de 1–2 personas: 64.9%, p. 2; principal dificultad de encaje: 12.5%, p. 5. Datos sectoriales sobre actividad de 2024 | `docs/fuentes/grantstation_2025_key_findings.pdf` |
| [CEP, Before and After 2020](https://cep.org/wp-content/uploads/2023/07/Before_and_After_2020.pdf) | Mediana de 15 horas para propuestas en 2021–2022; contexto pp. 3–4, metodología p. 12. No es una medición de Per Scholas | `docs/fuentes/cep_before_after_2020.pdf` |
| [YouthBuild 2025, FOA-ETA-26-38](https://files.simpler.grants.gov/opportunities/e1f118fb-8e9d-4c86-b0c3-e9e5c5e0b59d/attachments/939d5bbe-33df-49e9-85b9-a9252b8ae9bb/YouthBuild_2025_FOA-ETA-26-38.pdf) | Requisitos, categorías y topes; anuncio histórico | `data/raw/grants_gov/documents/YouthBuild_2025_FOA-ETA-26-38.pdf` |
| Enunciado del curso, proporcionado por el usuario | Requisitos del proyecto | `docs/requisitos/Intro_Proyecto_Final.pdf` |

## APIs y anexos del corpus

- [Documentación search2](https://www.grants.gov/api/common/search2): búsqueda mediante `POST https://api.grants.gov/v1/api/search2`.
- [Documentación fetchOpportunity](https://www.grants.gov/api/common/fetchopportunity): detalle mediante `POST https://api.grants.gov/v1/api/fetchOpportunity` con `opportunityId`.
- [Anexo WDQI 305740](https://apply07.grants.gov/grantsws/rest/opportunity/att/download/305740): vinculado al registro 332280 por sus metadatos.
- [Formulario de riesgos para WDQI 305741](https://apply07.grants.gov/grantsws/rest/opportunity/att/download/305741).
- [Anuncio HHS inicial 325605](https://apply07.grants.gov/grantsws/rest/opportunity/att/download/325605): publicado el 6 de marzo de 2023.
- [Anexo HHS revisado 326576](https://apply07.grants.gov/grantsws/rest/opportunity/att/download/326576): vinculado al registro 343849 por sus metadatos.
- [Formulario de riesgos para YouthBuild 349941](https://apply07.grants.gov/grantsws/rest/opportunity/att/download/349941): vinculado al registro 361057.

`api_requests.json` conserva los parámetros de búsqueda devueltos por la API y las peticiones de detalle, junto con la ruta del resultado local. Volver a ejecutar una petición consulta el estado actual; no reproduce necesariamente el snapshot histórico. El benchmark debe usar los archivos congelados.

La API de Simpler.Grants.gov es un servicio distinto. Que el PDF de YouthBuild esté alojado en su dominio no significa que sus endpoints o requisitos de autenticación coincidan con los de Grants.gov.

## Integridad y cobertura

`corpus.json` vincula los 48 PDFs indexados a sus convocatorias, fechas y versiones. `manifest.json` registra el tamaño, SHA-256, procedencia y fecha cuando existe. `scripts/verify_assets.py` comprueba las copias locales. Las 17 respuestas detalladas nuevas guardan el resultado público de la API y omiten el token del encabezado JSON.

Los PDF de las [convocatorias del Departamento de Trabajo](https://www.dol.gov/agencies/eta/grants/apply/find-opportunities) y de otras agencias se comprobaron contra los tamaños de los metadatos de Grants.gov. Los formularios idénticos cuentan una vez. En los casos con dos rondas, la reapertura condicional del anuncio requiere la confirmación posterior antes de recomendar preparar.

No se importaron borradores descartados ni la instalación temporal de FontTools. Para generar la propuesta bastan las tipografías estáticas y dependencias declaradas. Los documentos originales permanecen en sus ubicaciones anteriores como respaldo; esta carpeta contiene las copias de trabajo y no depende de aquellas rutas.

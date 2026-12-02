# Inventario del corpus

El catálogo de evaluación cubre 20 convocatorias de 18 familias. Sus 48 PDFs únicos incluyen anuncios iniciales, revisiones completas, enmiendas parciales y anexos de solicitud. El índice recupera texto de 1,275 páginas. El [catálogo](../sources/corpus.json) registra cada ID, familia, versión, fecha, ventana de solicitud y URL.

Hay convocatorias de formación técnica, aprendizaje registrado, reingreso laboral, economías rurales y colocación sectorial. Las de organizaciones con atribuciones gubernamentales, consorcios educativos o poblaciones restringidas permiten probar exclusiones relevantes para un proveedor de capacitación.

Las 23 respuestas de Grants.gov incluyen 20 detalles en el catálogo, dos búsquedas congeladas y un detalle exploratorio de CDC. Los metadatos JSON ayudan a rastrear el origen. Los 48 documentos contabilizados son PDFs distintos registrados en el manifiesto. Las [fichas públicas de Per Scholas](reference/README.md) aportan contexto institucional.

## Uso y límites

Conserva los originales en `raw/`. `grants ingest` comprueba su integridad y genera el índice en `processed/`. Las fechas del catálogo proceden de los anuncios y de los metadatos oficiales. Para una copia actualizada que muestra una fecha posterior a la carga, se usa la fecha posterior. Una enmienda parcial se consulta junto con el anuncio vigente. Los anexos del catálogo son los seleccionados para el proyecto y cada solicitud completa exige revisar la lista vigente del financiador.

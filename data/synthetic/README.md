# Expedientes sintéticos

`uv run --locked python scripts/generate_dossiers.py` genera 54 expedientes ficticios en `generated/`. El benchmark principal usa 30. El conjunto de regresión conserva los 30 casos originales, de los cuales seis también forman parte del conjunto principal. La semilla 11310 fija las variaciones de presupuesto. Los casos de frontera establecen sus montos explícitamente. Usa `--out` para generar una variante en otra carpeta.

`scenarios.json` y `expanded_scenarios.json` definen los perfiles y cambios de cada caso. Cada observación tiene valor, fuente ficticia y fecha. Para representar un hecho desconocido, omite la observación. Para representar una discrepancia, usa dos observaciones de fuentes distintas con valores incompatibles. La fecha de evaluación limita qué observaciones puede usar la revisión.

Todos los perfiles llevan `synthetic: true`. Las anotaciones esperadas se guardan en [benchmark](../../benchmark/README.md) y requieren revisión independiente.

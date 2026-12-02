# Requisitos de admisión y constancias fechadas

Esta comparación usa 48 expedientes sintéticos de ocho programas reservados. Los ocho avisos oficiales históricos suman 349 páginas. La clave incluye 16 expedientes para cada decisión. El autor de la implementación anotó las decisiones, las cláusulas y las constancias decisivas antes de ejecutar Gemini. [Sello](lock.json) · [Protocolo](protocol.json) · [Fuentes oficiales](corpus/sources/manifest.json)

| Medida sobre los mismos 48 expedientes | Flujo fijo | Un agente | Tres agentes |
|---|---:|---:|---:|
| Decisiones correctas | 16 | 27 | 33 |
| Dictámenes completos | 0 | 2 | 19 |
| Preparaciones prematuras | 0 | 3 | 2 |
| Revisión promedio | 0.002 s | 26.4 s | 88.9 s |

El dictamen del agente único es el borrador de Gemini que recibe el equipo. Los especialistas buscan en las fuentes vigentes y contrastan el borrador con las constancias al corte. El equipo ganó seis decisiones y conservó todos los aciertos del agente único. El verificador reconstruyó la puntuación de 144 dictámenes y cotejó 683 pasajes con los PDFs. Los dos errores de preparación y la falta de 13 dictámenes completos para llegar a 32 dejaron esta ejecución fuera del umbral de publicación. [Dictámenes](../evidence/blind-admission-gemini31.json) · [Verificación](../evidence/blind-admission-gemini31-verification.json) · [Comparación por expediente](../evidence/blind-admission-gemini31-paired.json)

Los dos dictámenes prematuros omitieron la separación entre la dirección del proyecto y la representación autorizada. La herramienta de lectura cortaba el aviso de Museums Empowered antes de la página 60, donde aparece la regla. En McNair y Educational Opportunity Centers, algunos dictámenes compararon el monto de varios años con un tope anual. Otro dictamen aplicó a Research una fórmula de contrapartida de Non-research. [Auditoría de recuperación](../evidence/blind-admission-retrieval.json) · [Revisión ejecutada](../evidence/blind-admission-runtime.zip)

En la revisión siguiente, MCP pagina todo el aviso aplicable. El evaluador de condiciones comprueba la separación de cargos, la posibilidad de corregir la designación, los topes anuales y las ramas de financiamiento. La extracción y la revisión conservan las constancias fechadas que respaldan cada comprobación.

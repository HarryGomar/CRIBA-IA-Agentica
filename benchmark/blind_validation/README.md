# Comparación con anotaciones revisadas

La prueba usa 48 expedientes sintéticos de ocho programas inéditos y 127 páginas de avisos oficiales. Antes de la primera llamada, se reconstruyeron las decisiones con el presupuesto, la duración, la modalidad y los requisitos concurrentes del expediente. Se sellaron 16 decisiones de cada tipo junto con las cláusulas literales y las constancias fechadas. [Sello](lock.json) · [Protocolo](protocol.json) · [Auditoría de anotaciones](../../runtime/blind-authoring/audit_validation.py)

| Medida sobre 48 expedientes | Flujo fijo | Un agente | Tres agentes |
|---|---:|---:|---:|
| Decisiones correctas | 16 | 31 | 31 |
| Dictámenes completos | 0 | 7 | 15 |
| Preparaciones prematuras | 0 | 1 | 3 |

Los auditores recuperaron más cláusulas y constancias, pero perdieron cuatro decisiones que el borrador acertó y recuperaron otras cuatro. El verificador cotejó 144 dictámenes y 811 pasajes literales. El empate en decisiones, los 15 dictámenes completos y las tres preparaciones prematuras dejaron la ejecución fuera del umbral de publicación. [Dictámenes](../evidence/blind-validation-gemini31.json) · [Verificación](../evidence/blind-validation-gemini31-verification.json) · [Resultados emparejados](../evidence/blind-validation-gemini31-paired.json)

Dos preparaciones prematuras pasaron por alto el plazo específico de planeación al comprobar la duración total de un proyecto escolar. La otra omitió el cupo institucional de NSF I-Corps Hubs. El revisor también confundió un presupuesto exigido para una posible prórroga con la duración inicial en Perkins. En dos casos de SFEC, pidió una fórmula cuantitativa cuando el aviso exigía aportaciones después del primer año sin fijar un porcentaje. Esos desacuerdos pasan a la regresión. [Auditoría de recuperación](../evidence/blind-validation-retrieval.json) · [Código ejecutado](../evidence/blind-validation-runtime.zip)

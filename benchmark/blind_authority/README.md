# Decisiones con avisos corregidos

Se congelaron 48 expedientes sintéticos de ocho programas inéditos, 11 avisos oficiales y 220 páginas. La clave conserva la cláusula, la versión, el plazo y los valores y fechas de las constancias. La auditoría previa cotejó simultáneamente los requisitos de cada candidatura. [Anotaciones](gold.json) · [Protocolo](protocol.json) · [Sello](lock.json)

Gemini 3.5 Flash-Lite produjo dictámenes de los dos modos en 47 expedientes. El caso `blind22-07` recibió un HTTP 503 tras varios reintentos.

| Los mismos 47 expedientes | Flujo fijo | Un agente | Tres agentes |
| --- | ---: | ---: | ---: |
| Decisiones correctas | 16 | 34 | 33 |
| Dictámenes completos | 0 | 11 | 25 |
| Preparaciones prematuras | 0 | 4 | 2 |

El equipo acertó dos decisiones que el borrador único falló y perdió tres que el borrador acertó. Confundió un identificador de prioridad con un conteo, pasó por alto una obligación de contrapartida y omitió el segundo grupo de expertos requerido. Esos casos sirvieron como regresiones para la revisión siguiente. El intento quedó fuera de la presentación. [Ejecución](../evidence/blind-authority-gemini35.json) · [Análisis por pares](../evidence/blind-authority-gemini35-paired.json) · [Constancia de ejecución incompleta](../evidence/blind-authority-gemini35-incomplete.json)

Antes de esta ejecución se corrigió una importación que interrumpía el procesamiento de enmiendas. La repetición conservó los expedientes y las respuestas y se lanzó desde el principio. Una pausa por cuota diaria y varios reintentos por disponibilidad se retomaron con la misma revisión y el mismo modelo. [Intento interrumpido](../evidence/blind-authority-gemini35-interrupted.json) · [Revisión registrada](../evidence/blind-authority-final-runtime.zip)

La revisión posterior volvió a ejecutar 11 expedientes conocidos con Gemini 3.1 Flash-Lite. El flujo fijo acertó 3 decisiones, el agente único 6 y el equipo 11. Los dictámenes completos fueron 0, 4 y 9. El equipo registró cero preparaciones prematuras. La verificación cotejó 33 dictámenes y 166 pasajes literales. [Repetición de desarrollo](../evidence/blind-authority-obligation-replay-gemini31.json) · [Verificación](../evidence/blind-authority-obligation-replay-gemini31-verification.json)

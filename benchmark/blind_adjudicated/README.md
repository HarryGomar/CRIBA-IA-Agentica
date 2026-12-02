# Prueba reservada de decisiones y requisitos

La cohorte contiene 60 expedientes sintéticos de diez programas inéditos de ED, NSF y NEH. Cada programa aporta seis expedientes. Hay 20 casos de cada decisión. Se incluyeron topes anuales y totales, asignaciones mínimas, límites documentales, requisitos de consorcio y personal, calendarios y constancias registradas después del corte. [Programas y fuentes](corpus/sources/corpus.json)

Para cada caso se congelaron la decisión, la cláusula vigente y los valores y fechas de sus constancias. La auditoría previa evaluó simultáneamente dos requisitos de cada expediente, además del plazo y la versión. El control de novedad comparó el número de convocatoria, la familia y la huella de los PDFs con los corpus anteriores. Una primera selección se retiró antes de llamar a Gemini porque incluía dos programas ya representados y el PDF que contenía la corrección junto al aviso anterior. La cohorte registrada usa el documento oficial de la corrección. [Entradas congeladas](input-freeze.json) · [Anotaciones](gold.json) · [Sello](lock.json) · [Control previo](../evidence/blind-adjudicated-preflight-rejected.json)

Elegibilidad produce el mismo borrador para los dos modos con Gemini. Oportunidades extrae condiciones de los avisos vigentes en paralelo. Revisión recibe ambas salidas y coteja las constancias. El verificador calcula las condiciones que tienen una cláusula y datos fechados suficientes. [Grafo de ADK](../../src/grants/compact_agents.py) · [Verificación de requisitos](../../src/grants/verified_obligations.py) · [Protocolo](protocol.json)

Para publicar se exigen los 60 casos emparejados, ocho decisiones correctas adicionales, diez dictámenes completos adicionales y al menos 40 dictámenes completos del equipo. También se exigen cero preparaciones prematuras del equipo. Un dictamen completo supera todos los controles, incluida la decisión, la cláusula y sus constancias fechadas.

## Resultados en vivo

| Los mismos 60 expedientes | Flujo fijo | Un agente | Tres agentes |
| --- | ---: | ---: | ---: |
| Decisiones correctas | 20 | 41 | 54 |
| Dictámenes completos | 0 | 18 | 48 |
| Preparaciones prematuras | 0 | 4 | 1 |
| Tiempo medio | 0.003 s | 39.3 s | 99.4 s |

El equipo acertó 15 decisiones que el borrador falló y perdió dos que el borrador acertó. La verificación cotejó los 180 dictámenes y 1,059 pasajes. El caso `blind23-45` bloqueó la publicación porque el equipo omitió sumar la solicitud actual a la candidatura previa de la misma persona. La siguiente revisión calcula ambos envíos contra el límite del aviso. [Ejecución](../evidence/blind-adjudicated-gemini31.json) · [Análisis por pares](../evidence/blind-adjudicated-gemini31-paired.json) · [Verificación](../evidence/blind-adjudicated-gemini31-verification.json) · [Prueba de regresión](../../tests/test_verified_obligations.py)

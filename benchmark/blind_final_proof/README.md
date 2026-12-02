# Prueba reservada de decisiones y cupos

El conjunto contiene 60 expedientes sintéticos de diez oportunidades históricas de ED, NSF, NEH y EPA. Se verificó que las familias, los números de convocatoria y los PDFs fueran nuevos en relación con el catálogo y las pruebas anteriores. El corpus incorpora una prórroga y un aviso con modificaciones publicadas por el organismo convocante. [Programas y avisos](corpus/sources/corpus.json)

Se congelaron 20 decisiones de preparar, 20 de aclarar y 20 de descartar. Cada respuesta identifica el requisito aplicable, su pasaje y los valores con fechas del expediente. La auditoría previa cotejó dos requisitos por caso, el plazo y la versión. En los cupos de presentación, la solicitud actual se suma a las registradas antes del corte. [Entradas congeladas](input-freeze.json) · [Anotaciones](gold.json) · [Sello](lock.json)

El borrador de Elegibilidad es el resultado del agente único. Oportunidades lee las páginas vigentes mientras se prepara ese borrador. Revisión recibe ambas salidas. El verificador calcula los cupos de presentación, los periodos y los topes que se pueden comprobar con evidencia fechada. [Protocolo](protocol.json) · [Cupos](../../src/grants/submission_limits.py) · [Revisión por roles](../../src/grants/compact_agents.py)

El criterio de publicación exige completar los 60 casos en los tres modos. El equipo debe lograr al menos ocho decisiones correctas adicionales, diez dictámenes completos adicionales, 40 dictámenes completos y cero preparaciones prematuras.

## Resultados en vivo

| Los mismos 60 expedientes | Flujo fijo | Un agente | Tres agentes |
| --- | ---: | ---: | ---: |
| Decisiones correctas | 20 | 36 | 51 |
| Dictámenes completos | 0 | 13 | 46 |
| Preparaciones prematuras | 0 | 5 | 0 |
| Tiempo medio | 0.006 s | 49.1 s | 101.7 s |

El equipo acertó 19 decisiones que el borrador falló. El borrador acertó cuatro que el equipo falló. La revisión añadió 34 dictámenes completos y perdió uno que el borrador había completado. Gemini 3.1 Flash-Lite generó los dictámenes de los dos modos con agentes. El verificador recalculó las puntuaciones de los 180 dictámenes y cotejó 1,023 pasajes literales. Se cumplieron los criterios de publicación. [Salida completa](../evidence/blind-final-proof-gemini31.json) · [Comparación por expediente](../evidence/blind-final-proof-gemini31-paired.json) · [Verificación](../evidence/blind-final-proof-gemini31-verification.json)

En `blind24-09` y `blind24-20`, el agente único recomendó preparar. El equipo comprobó el límite de dos solicitudes en el aviso de EPA y sumó la candidatura actual a las dos previas. El dictamen descartó el envío con cupos comprometidos y pidió aclarar el que permitía modificar los compromisos. La auditoría de recuperación encontró la cláusula decisiva en 30 paquetes iniciales y en 54 vistas del especialista asignado. [Comparación por expediente](../evidence/blind-final-proof-gemini31-paired.json) · [Auditoría de recuperación](../evidence/blind-final-proof-retrieval.json)

Una importación faltante interrumpió el primer intento antes de guardar dictámenes de Gemini. Se corrigió el error y se ejecutaron los 60 expedientes con las mismas entradas y los mismos criterios. La cuota diaria pausó la ejecución tras 38 casos emparejados. Después del reinicio de la cuota, se completaron los 22 expedientes restantes con la misma revisión y el mismo modelo. [Intento interrumpido](../evidence/blind-final-proof-gemini31-interrupted.json) · [Punto de reanudación](../evidence/blind-final-proof-quota-status.json) · [Revisión ejecutada](../evidence/blind-final-proof-final-runtime.zip)

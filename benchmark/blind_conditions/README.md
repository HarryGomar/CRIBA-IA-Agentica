# Comparación de condiciones vinculadas

Los 48 expedientes corresponden a ocho programas sin casos en las comparaciones anteriores. Cada programa aporta dos expedientes listos, dos con evidencia o ajustes pendientes y dos con impedimentos documentados. La prueba reúne decisiones sobre fases, cupos, plazos, documentos y bases de contrapartida.

| Agencia | Programas |
|---|---|
| NSF | Pathways to Enable Open-Source Ecosystems, Responsible Design, Development, and Deployment of Technologies y CyberCorps Scholarship for Service |
| Department of Education | TRIO Talent Search |
| NEH | Digital Humanities Advancement Grants y Public Humanities Projects |
| IMLS | Laura Bush 21st Century Librarian y National Leadership Grants for Libraries |

Los avisos son públicos. Las entidades, montos, convenios y registros fechados de los expedientes son simulados. Los autores de la implementación también construyeron los casos. El sello comprueba que las cláusulas corresponden al aviso vigente y que las constancias conservan sus fechas y valores. [Clave de evaluación](gold.json) · [Sello](lock.json) · [Protocolo](protocol.json)

Gemini 3.1 Flash-Lite genera el mismo borrador para ambos modos agénticos. Oportunidades inspecciona el aviso y Revisión confronta las comprobaciones y los límites de la categoría elegida. El borrador y Oportunidades usan pensamiento medio. La revisión final usa pensamiento alto. La comparación mide el sistema completo, con más contexto y cálculo en el modo de equipo.

El piloto de expedientes anteriores reveló un cupo que debía contar la propuesta actual. El código de esa comprobación se registró antes de enviar cualquiera de estos 48 expedientes. Los hashes de la clave, los expedientes y las fuentes coinciden entre los dos sellos. [Registro anterior a la primera llamada](pre-inference-registration/lock.json)

## Resultado parcial

Gemini 3.1 Flash-Lite agotó las solicitudes diarias del proyecto. Los tres modos devolvieron dictámenes para los mismos 34 expedientes. Sobre ese subconjunto, el flujo fijo acertó 11 decisiones, el agente único 23 y el equipo 22. Los modos agénticos completaron 13 dictámenes cada uno. El agente único recomendó preparar antes de tiempo cuatro veces y el equipo dos. Se revalidaron los 116 dictámenes devueltos y 458 citas literales. [Registro](../evidence/blind-conditions-gemini31-partial.json) · [Pares](../evidence/blind-conditions-gemini31-partial-paired.json) · [Verificación](../evidence/blind-conditions-gemini31-partial-verification.json)

En `blind15-02` los especialistas calcularon la contrapartida con la exclusión correcta. El dictamen conservó también un cálculo extraído de una fila incompleta y retuvo la candidatura. En `blind15-03` se omitió la regla que impide dirigir el proyecto a una persona matriculada a tiempo completo. La siguiente revisión usa filas completas y asigna a cada especialista observaciones que deben justificarse con un pasaje.

Tres casos marcados como listos carecían de constancia de anexos obligatorios. En `blind15-08` faltaba el inventario de personal y socios. En `blind15-30` faltaba el plan de sostenibilidad del Nivel III. En `blind15-39` faltaba la lista de objetos e ilustraciones de la exposición. Pedir esas constancias era defendible. El registro conserva las puntuaciones selladas y la evaluación siguiente comprueba los anexos por modalidad al construir los expedientes. [Aviso POSE, p. 19](https://nsf-gov-resources.nsf.gov/files/nsf24606.pdf#page=19) · [Aviso DHAG, p. 15](https://www.neh.gov/sites/default/files/DHAG%20NOFO%202025%20030625_0.pdf#page=15) · [Aviso PHP, p. 25](https://www.neh.gov/sites/default/files/2024-08/Public%20Humanities%20Projects%202024%20and%202025%20NOFO.pdf#page=25)

## Reproducir

Usa la [revisión archivada](../evidence/blind-conditions-runtime.zip) desde la carpeta Grants. El lanzador reutiliza la clave de Gemini del Administrador de credenciales de Windows.

```powershell
uv run --locked python -c "from pathlib import Path; from grants.corpus import Corpus; p = Path('benchmark/blind_conditions'); Corpus(p / 'corpus', p / 'evidence.sqlite3').ingest()"
uv run --locked python benchmark/blind_protocol.py verify --directory benchmark/blind_conditions
powershell -NoProfile -File scripts/run_live_benchmark.ps1 -Suite blind -BlindDirectory benchmark/blind_conditions -Mode compare -Model gemini-3.1-flash-lite -CompactPacket -AuditTeam -ProofAudit -RequestsPerMinute 12 -ParallelCases 6 -Output benchmark/runs/blind-conditions-reproducir.json
uv run --locked python benchmark/verify_blind_run.py benchmark/runs/blind-conditions-reproducir.json
```

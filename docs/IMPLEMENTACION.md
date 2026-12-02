# Plan de implementación

## Flujo que debe completar el prototipo

Un responsable proporciona el proyecto de capacitación y un expediente de organización. El sistema consulta oportunidades, recupera los documentos aplicables y relaciona requisitos con hechos documentados. Entrega una recomendación por oportunidad:

- **Descartar:** una condición documentada impide continuar o el programa queda fuera del alcance.
- **Aclarar:** falta evidencia decisiva o existe una contradicción que debe resolverse.
- **Preparar:** conviene iniciar la preparación, con requisitos y pendientes explícitos; no implica adjudicación ni certificación del financiador.

El revisor presenta convocatoria, versión, fecha de evaluación, presupuesto, tareas y documentos faltantes. Una aprobación humana de ese contenido permite crear el proyecto y sus tareas en SQLite. Cualquier cambio invalida la aprobación. El ejecutor debe impedir escrituras duplicadas.

## Agentes y herramientas previstas

| Agente | Decisiones | Herramientas |
|---|---|---|
| Oportunidades | Qué candidatos y documentos investigar; qué versión corresponde | Búsqueda, detalle de convocatoria, descarga y consulta RAG |
| Elegibilidad | Qué requisito aplica, qué hecho falta y qué preguntar | Consulta del expediente, RAG, verificación de fechas, montos y condiciones |
| Revisión | Qué conclusiones están sustentadas y qué trabajo proponer | Lectura de ambas investigaciones, validadores y preparación del paquete de aprobación |

Google ADK coordina los agentes y MCP expone herramientas acotadas. El código resuelve la aritmética y las condiciones establecidas. Los agentes eligen qué evidencia obtener y cómo resolver incertidumbres. La aprobación requiere una acción humana en la mesa de revisión o en la terminal.

## Estado y evidencia

Cada hecho debe conservar valor, fuente, sección o página, versión y fecha de consulta. El expediente distinguirá confirmado, desconocido y contradictorio. Las oportunidades necesitan un identificador estable y una fecha de evaluación; los anuncios históricos se prueban en su contexto temporal.

El paquete de aprobación debe almacenarse con un identificador de contenido. El ejecutor verificará que la aprobación corresponde al mismo contenido antes de escribir. Los perfiles sintéticos llevarán esa etiqueta y no se presentarán como hechos de Per Scholas.

## Estado de la implementación

| Requisito | Implementación |
|---|---|
| Tres agentes ADK | En el modo básico, Oportunidades y Elegibilidad investigan en paralelo y Revisión recibe las dos notas. La revisión por obligaciones conserva el borrador común, verifica los pasajes con Oportunidades y entrega sus constancias al revisor para una comprobación adicional. |
| RAG y MCP | El índice FTS5 devuelve fragmentos de 48 PDFs con ID, página, versión y hash. Las herramientas limitan la lectura a las fuentes disponibles en la fecha del caso. |
| Condiciones verificables | Python selecciona la ventana vigente, comprueba exclusiones explícitas y calcula montos y contrapartidas. El revisor decide qué evidencia consultar para resolver los criterios que requieren interpretación. |
| Revisión de nuevos programas | Para preparar, el revisor verifica solicitante, alcance, presupuesto y documentos. El sistema comprueba los pasajes citados y recalcula el presupuesto con los valores del expediente. |
| Ruta focalizada | Una condición decisiva y comprobada puede cerrar el dictamen. Si las reglas dejan abierta la preparación, un agente recibe el expediente y pasajes de la versión vigente. Puede corregir una respuesta con citas ausentes antes de consolidar. |
| Aprobación | El operador local ve el borrador, introduce su nombre y confirma el identificador SHA-256. SQLite registra la aprobación, el proyecto y las tareas en una transacción. Un reintento con el mismo contenido recupera el proyecto existente. |
| Evaluación | Los 30 casos principales cubren las 20 convocatorias. Las 18 familias quedan separadas entre desarrollo y prueba. Las pruebas de integración usan ADK y MCP con respuestas de modelo programadas. |

Oportunidades revisa quién puede presentar y qué anexos exige el aviso. Revisión verifica alcance, vigencia y presupuesto y puede corregir una comprobación anterior si conserva la cláusula y las constancias que la sustentan. Los validadores comparan importes anuales con límites anuales, eligen el límite de la modalidad documentada y conservan las fechas de cada valor. Ante una discrepancia comprobada, la posibilidad de corregir el expediente determina si corresponde aclarar o descartar.

## Ejemplos de decisión

- WDQI Round 8 exige una agencia estatal de fuerza laboral como solicitante principal y limita la participación según el historial de subvenciones WDQI.
- YouthBuild cambia el tope según los antecedentes y exige formación práctica en construcción. El piloto revisa la contrapartida y las exenciones documentadas.
- HHS Workforce Analytics tiene un anuncio original y una modificación de marzo de 2023. La modificación aclara cómo representar jurisdicciones distintas entre los sitios piloto.
- State Apprenticeship Expansion Formula amplía el cierre de marzo 18 a marzo 27. El territorio de un caso tiene acceso solo a fondos base.
- Build to Scale exige una contrapartida no federal del 50% del costo total. Un aporte equivalente a la mitad de lo solicitado queda corto.
- H-1B One Workforce exige recursos apalancados equivalentes al 25% de lo solicitado. El requisito es independiente de la contrapartida.

## Validez de las conclusiones

Los dictámenes se evaluaron con expedientes sintéticos y anuncios históricos. El equipo puede reproducir una enmienda y verificar una aprobación con la [mesa de revisión](DEMO.md). La evaluación retiene los desacuerdos y las citas ausentes para que otra persona compruebe qué sostiene cada fuente. [Protocolo y resultados](../benchmark/README.md)

La búsqueda pública en vivo ayuda a descubrir candidatas. Para evaluar una candidata hay que incorporar su anuncio y su versión al catálogo. Un caso evaluado el día del cierre pide confirmar la hora. El registro de aprobación identifica al operador local por el nombre que introduce en la terminal.

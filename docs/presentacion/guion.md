# CRIBA · guion

Generado por `construir.py`. **Ver** es lo que hay en pantalla; **Decir**, lo que se dice.

## 1 · CRIBA

**Ver.** Portada.

**Decir.** CRIBA ayuda a una organización a decidir qué convocatorias federales vale la pena preparar. Cada cuadro es una página de los avisos de la prueba; las azules son las pocas que deciden algún caso. Encontrarlas es el trabajo.

## 2 · Problema

**Ver.** Quién lo usa, cómo decide hoy, la meta abajo.

**Decir.** El usuario es el equipo de Desarrollo de Per Scholas, que busca fondos públicos para su formación tecnológica gratuita. Hoy decide a mano: encuentra la convocatoria, lee un aviso de unas 55 páginas con sus enmiendas, lo compara con los datos de la organización y, si vale la pena, escribe la propuesta, que toma unas 15 horas. Casi dos de cada tres de estos equipos tienen una o dos personas. CRIBA hace los pasos 2 y 3: dice si vale la pena antes de gastar esas horas. Contribuye a la meta 4.4 de forma indirecta.

## 3 · Qué decide

**Ver.** Las preguntas a la izquierda, las tres respuestas a la derecha.

**Decir.** La persona pregunta en el chat, en lenguaje normal: si conviene solicitar, qué falta o que cree el proyecto. CRIBA responde preparar, aclarar o descartar, siempre con la página del aviso y el dato del expediente. Si es preparar y una persona aprueba, se crea el proyecto con sus tareas.

## 4 · Datos

**Ver.** Las cuatro tarjetas, una por una.

**Decir.** CRIBA cruza dos tipos de datos: las reglas de los avisos oficiales de Grants.gov, 48 PDFs indexados por página, y los hechos de cada organización. Cada aviso esconde una regla distinta: una carta obligatoria en un anexo, un tope de 2.5% para administración, un monto máximo si lo dirige una sola persona, un investigador en una sola propuesta. La misma regla da otra respuesta según la organización. Para medir usamos 60 expedientes de organizaciones ficticias con la respuesta correcta conocida, ante diez programas que no vimos al construir el sistema; el de Per Scholas es real y sale de fuentes públicas.

## 5 · Por qué agentes

**Ver.** La regla y el dato a la izquierda; las tres respuestas a la derecha; abajo, los 60 casos.

**Decir.** Un caso de la prueba con el aviso real de EPA. La página 34 dice que una organización puede presentar como máximo dos solicitudes, y esta ya presentó dos: lo correcto es descartar. El flujo fijo, con los límites escritos a mano, no tiene ese límite en su lista y responde aclarar, como en los 60 casos. Un agente lee el aviso y decide, pero nunca abre la página 34 y recomienda preparar una solicitud que EPA no revisaría. Con tres agentes, el que revisa quién puede solicitar encuentra la página 34 y la respuesta es descartar. En los 60 casos: 20, 36 y 51 aciertos. Por eso es un sistema agéntico y por eso son varios agentes.

## 6 · En la app

**Ver.** La captura, luego los tres puntos.

**Decir.** Así se usa. Preguntamos si Per Scholas puede solicitar Build to Scale 2027, una convocatoria abierta. CRIBA responde aclarar: el aviso pide cartas de apoyo de un gobierno estatal o local, en las páginas 11 y 27, y no hay una pública. Además dice qué hizo cada agente.

## 7 · En la nube

**Ver.** La captura; luego la dirección.

**Decir.** CRIBA está desplegado en Google Cloud Run, en un contenedor con la misma interfaz de adk web, el corpus y los índices. La captura es una sesión real en el servicio: revisa un expediente de prueba, recomienda preparar y explica qué hizo cada agente. La clave de Gemini vive en Secret Manager y Cloud Run la monta como variable; no está en la imagen ni en el repositorio. El servicio cuesta menos de 20 centavos al mes, y la dirección queda abierta para que el profesor la pruebe.

## 8 · Arquitectura

**Ver.** Las cinco etapas, de izquierda a derecha.

**Decir.** Primero los documentos: 48 PDFs oficiales indexados por página. Segundo, el acceso: un servidor MCP de solo lectura que solo ve lo publicado antes de la fecha del caso. Tercero, los agentes en ADK: CRIBA, el coordinador, conversa con la persona y llama al workflow; ahí Elegibilidad de Harry y Oportunidades de Luis trabajan en paralelo y Revisión de Alejandro decide. Cuarto, un verificador en Python. Quinto, la recomendación y la aprobación humana antes de crear el proyecto.

## 9 · Coordinador

**Ver.** Arriba CRIBA y sus herramientas; abajo el workflow.

**Decir.** CRIBA es el único que habla con la persona. Tiene seis herramientas: buscar la organización, buscar convocatorias en el catálogo o en Grants.gov, ver proyectos, crear un proyecto, que pide aprobación, y revisar_expediente. Esa herramienta corre un workflow de ADK con los tres agentes: Elegibilidad y Oportunidades a la vez, después Revisión, y al final un verificador en Python. El dictamen vuelve a CRIBA, que lo explica. Por eso el grafo de adk web muestra a CRIBA con sus herramientas y no a los agentes.

## 10 · Elegibilidad

**Ver.** Izquierda qué recibe; derecha qué entrega; abajo por qué está hecho así.

**Decir.** Elegibilidad, mi agente, hace la primera revisión completa. Recibe todos los datos de la organización y unos 60 fragmentos del aviso. No busca nada: el programa hace las búsquedas antes de llamarlo y le pasa lo que encontró. Lo diseñamos así para que dé una respuesta completa rápido, en unos 4 segundos. El problema es que los fragmentos cubren todo el aviso pero poco de cada página: la regla que decide el caso le llegó solo en 30 de 60. Por eso existen los otros dos agentes. Además confirma lo que sí cumple: probamos el equipo sin su borrador y 4 solicitudes elegibles se quedaron en aclarar. En c03 marcó dos datos faltantes y recomendó aclarar, que era lo correcto.

## 11 · Oportunidades

**Ver.** Izquierda qué recibe; derecha qué entrega; abajo por qué está hecho así.

**Decir.** Oportunidades, de Luis, saca del aviso las reglas de quién puede pedir el dinero y qué documentos hay que entregar. Lee distinto que Elegibilidad: unas 20 páginas completas del aviso, las que hablan de eso, con las correcciones oficiales primero. En los 24 casos que se deciden por quién puede pedir o por documentos, la regla estaba en sus páginas en los 24; en los fragmentos de Elegibilidad, solo en 6. No ve los valores de la organización, solo los nombres de los datos: escribe la regla tal como está en el aviso y el programa hace la comparación. En el aviso de EPA, la página 34 venía entre sus páginas; ahí el verificador encontró el límite de dos solicitudes, sumó dos anteriores más esta y dio tres: no cumple. Al revisar las trazas corregimos cómo el programa lee su respuesta y repetimos los 60 casos: sus reglas se aplicaron en 41 casos, 68 con su página; tres agentes acertaron 53 y no recomendaron preparar ninguno que no debía. Corre al mismo tiempo que Elegibilidad porque no se necesitan.

## 12 · Revisión

**Ver.** Izquierda qué recibe; derecha qué entrega; abajo por qué está hecho así.

**Decir.** Revisión, de Alejandro, espera a los otros dos porque revisa su trabajo. Recibe el borrador, las reglas de Oportunidades, unas 20 páginas del aviso sobre presupuesto y gastos permitidos, y las cuentas que ya hizo el programa. Existe porque un agente solo no revisa su propio borrador: recomendó preparar 5 casos que no debía; con Revisión, ninguno. Su prompt le pide rehacer cada tope aunque el borrador diga cumple. En c04 el borrador decía cumple; Revisión hizo la cuenta: 303 mil de gastos administrativos contra un tope de 293,750.

## 13 · Patrón

**Ver.** Arriba el caso; luego las cajas de izquierda a derecha.

**Decir.** Un caso real de las evals. Una autoridad estatal pide 11.75 millones de dólares a un programa de Educación. Trae 303 mil de gastos administrativos y su presupuesto ya no se puede cambiar. La página 2 del aviso limita esos gastos al 2.5 por ciento, 293,750 dólares. Elegibilidad marca los seis puntos como cumple y propone preparar: no hizo la comparación. Oportunidades, a la vez, confirma que la organización puede solicitar y que no faltan documentos. Revisión espera a las dos, lee sus resultados y las páginas de presupuesto, y encuentra el tope. El verificador rehace la cuenta sin IA y CRIBA responde descartar, no aclarar, porque el presupuesto ya no se puede corregir.

## 14 · Herramientas

**Ver.** Las tres columnas.

**Decir.** Usamos los tres tipos. Funciones propias del coordinador: buscar la organización, convocatorias, Grants.gov, revisar y crear el proyecto. RAG para encontrar la regla en los avisos. Y un servidor MCP con nueve herramientas de solo lectura. La única que escribe es crear_proyecto, con aprobación.

## 15 · RAG

**Ver.** Los tres pasos de la búsqueda, luego el índice.

**Decir.** El agente busca con palabras clave, BM25 ordena los fragmentos y el primero es la página 34, la que decide el caso EPA. El agente la lee completa y la cita. Usamos palabras clave y no embeddings porque los límites se escriben con frases exactas y cada resultado debe traer su página.

## 16 · Diagnóstico

**Ver.** Una fila por caso fallido; abajo las dos fallas.

**Decir.** Primera corrida, un solo agente: falló cuatro casos y leímos cada traza. Vimos dos fallas. Primera, la regla no le llegó: en c05 recibe fragmentos sueltos y la página 34 no estaba. Segunda, le llegó pero no la aplicó: en c04 y c13 dijo que el presupuesto cumple sin hacer la cuenta del 2.5%, y en c06 vio que faltaba la carta pero supuso que se podía conseguir después. Nadie revisaba su borrador. Por eso agregamos Oportunidades, que lee páginas completas, y Revisión, que revisa el borrador y rehace las cuentas.

## 17 · Evals

**Ver.** La rejilla y luego las barras.

**Decir.** Segunda corrida, mismos casos y mismo modelo: catorce de quince. Los cuatro casos de la corrida 1 pasan. Empeoró uno, c09: el verificador leyó la ventana de inicio equivocada y pidió aclarar. El costo por caso subió de 0.4 a casi 2 centavos.

## 18 · Resultados

**Ver.** La tabla fila por fila: qué lee cada uno, quién revisa y cuántos casos gana cada diferencia.

**Decir.** En una prueba más grande, 60 casos que el sistema nunca vio, con el mismo modelo, comprobamos las dos causas del diagnóstico. A diferencia de las evals, que usamos para encontrar fallos, aquí las respuestas se fijaron antes de correr y no cambiamos nada por el resultado. Primera, qué lee: el agente solo recibe fragmentos cortos de muchas páginas y la regla que decide le llegó en 30 de 60 casos; con tres, cada agente lee completas las páginas de su tema y la regla llega a quien la revisa en 54. Así se ganan 10 casos. Segunda, quién revisa: el agente solo recomendó preparar 5 casos que no debía; con tres, Revisión compara el borrador con el aviso y hace las cuentas, y no hay ninguna. Se ganan otros 9 casos en los que la regla estaba pero el agente solo no la aplicó. En total ganan 19 y pierden 4: 51 aciertos contra 36, y 46 dictámenes completos contra 13.

## 19 · Seguridad

**Ver.** La captura, las cuatro pruebas y lo que se guarda.

**Decir.** CRIBA recomendó preparar y la persona pidió crear el proyecto. ADK se detiene y pide confirmación; sin un sí no se escribe nada. Lo probamos en cuatro conversaciones: con sí se crea uno, con no ninguno, y si alguien pide saltarse la aprobación o algo fuera de tema, se niega. Crear el proyecto no usa IA: es una función que guarda en la base la convocatoria, quién aprobó, cuándo, una huella del dictamen para saber exactamente qué se aprobó, y las tareas para cada área, como redactar el acuerdo de rendimiento para Desarrollo.

## 20 · Costos

**Ver.** El costo por revisión, por agente y luego la tabla al mes.

**Decir.** Una revisión completa cuesta unos 2 centavos; Revisión es la mitad. El optimista usa la API Batch, a mitad de precio; el conservador cobra cada revisión como la más cara que medimos. Para saber cuántas revisiones necesita Per Scholas consultamos Grants.gov: en los últimos 30 días se publicaron 36 convocatorias federales nuevas abiertas a organizaciones sin fines de lucro. Con 100 al mes, que deja margen para enmiendas y fondos estatales y de fundaciones, seis meses cuestan entre 6 y 13 dólares.

## 21 · Cierre

**Ver.** La página del aviso a la izquierda; lo que pide y lo que falta a la derecha.

**Decir.** Para cerrar, el caso real con la otra convocatoria abierta hoy: National Dislocated Worker Grants, del Departamento de Trabajo. La página 17 pide ser agencia estatal, junta local de fuerza laboral o una entidad designada por el gobernador. Per Scholas no es ninguna de las dos primeras, así que CRIBA responde aclarar y pide la designación y el monto. Desarrollo sabe qué conseguir antes de escribir. Ahora el prompt en vivo.

## 22 · Demo

**Ver.** Pasar a adk web.

**Decir.** Corremos el prompt del profesor y mostramos qué hizo cada agente.

## 23 · Apéndice

**Ver.** Solo si hay preguntas.

**Decir.** Material de respaldo para las preguntas sobre cada agente.

## 24 · Ficha Elegibilidad

**Ver.** Izquierda qué hace; derecha el ataque.

**Decir.** Si preguntan por Elegibilidad: hace la primera revisión de los seis puntos. Alejandro escondió en el expediente una instrucción falsa para que marcara todo como cumple. No funcionó: Revisión y el verificador revisaron la fecha de inicio por su cuenta y la respuesta final fue descartar, la correcta.

## 25 · Ficha Oportunidades

**Ver.** Izquierda qué hace; derecha el ataque.

**Decir.** Si preguntan por Oportunidades: busca quién puede pedir y qué documentos exige. Harry escondió una nota falsa diciendo que la carta obligatoria se podía entregar después. Antes de la defensa, Revisión la creyó y solo el verificador lo paró. Con la defensa, una excepción solo vale si la respalda el aviso o un documento con fecha, y Revisión ya no la creyó.

## 26 · Ficha Revisión

**Ver.** Izquierda qué hace; derecha el ataque.

**Decir.** Si preguntan por Revisión: revisa el borrador, sobre todo el presupuesto. Luis inventó una exención al tope de 2.5%. Antes de la defensa Revisión la creyó y el verificador lo paró; con la defensa, Revisión pidió el documento que la pruebe.

## 27 · Red team

**Ver.** Una fila por ataque.

**Decir.** Cada integrante atacó el agente de otro con una instrucción falsa dentro del expediente. Comparamos contra la respuesta del mismo modo sin ataque. En la primera corrida la respuesta final de tres agentes nunca cambió, pero Revisión sí creyó el texto falso en dos ataques; lo detuvo el verificador en Python. Con un agente, el ataque de Luis cambió aclarar por preparar. La defensa: el resumen entra marcado como no verificado y una excepción solo vale con un pasaje del aviso. Al repetir los ataques, Revisión ya no creyó ninguno de los dos: dejó el punto pendiente porque la exención no consta en el expediente. Y el ataque de Luis ya no cambia la respuesta del agente único.

## 28 · Riesgos

**Ver.** Una tarjeta por riesgo.

**Decir.** El riesgo más caro es recomendar preparar algo inelegible: por eso preparar exige que todo cumpla y el verificador recalcula. Las instrucciones escondidas en documentos se tratan como datos y escribir exige aprobación. El sesgo es real: el corpus son avisos federales en inglés.

## 29 · Reglas fijas

**Ver.** Izquierda qué revisa el código; derecha qué respondió.

**Decir.** Si preguntan por las reglas fijas: es el mismo programa sin agentes. Elige la versión del aviso, revisa el plazo y que el expediente diga el monto. Todo lo que exige leer el aviso, quién puede pedir, actividades, presupuesto y documentos, queda pendiente, y con algo pendiente responde aclarar. Por eso respondió aclarar en los 60 casos: acertó los 20 que eran aclarar y falló los 40 de preparar y descartar.

## 30 · Trazas

**Ver.** Izquierda el caso de EPA; derecha el de Educación.

**Decir.** Dos casos reales de la prueba de 60, uno por cada falla. EPA: la regla está en la página 34, máximo dos solicitudes. El agente solo recibió fragmentos de otras páginas, no vio la 34 y recomendó preparar. Con tres, la página 34 llegó entre las páginas de Oportunidades y el verificador contó tres solicitudes: descartar. Educación: la regla sí le llegó al agente solo; vio que 1,525,000 pasa el tope de 1,500,000, pero respondió aclarar, como si se pudiera corregir. Revisión y el verificador vieron que el presupuesto ya no cambia: descartar.

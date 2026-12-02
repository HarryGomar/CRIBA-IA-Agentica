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

**Decir.** CRIBA está desplegado en Google Cloud Run, en un contenedor con la misma interfaz de adk web, el corpus y los índices. La captura es una sesión real en el servicio: revisa blind24-04, recomienda preparar y explica qué hizo cada agente. La clave de Gemini vive en Secret Manager y Cloud Run la monta como variable; no está en la imagen ni en el repositorio. El servicio cuesta menos de 20 centavos al mes, y la dirección queda abierta para que el profesor la pruebe.

## 8 · Arquitectura

**Ver.** Las cinco etapas, de izquierda a derecha.

**Decir.** Primero los documentos: 48 PDFs oficiales indexados por página. Segundo, el acceso: un servidor MCP de solo lectura que solo ve lo publicado antes de la fecha del caso. Tercero, los agentes en ADK: Elegibilidad de Harry y Oportunidades de Luis en paralelo, Revisión de Alejandro decide. Cuarto, un verificador en Python. Quinto, la recomendación y la aprobación humana antes de crear el proyecto.

## 9 · Patrón

**Ver.** Una fila por agente; luego el patrón.

**Decir.** Así pasa el contexto. Cada agente recibe solo lo suyo y deja su resultado en el estado de la sesión: review, opportunity_audit y review_audit. Revisión trabaja sobre los dos anteriores. Elegimos un coordinador con un workflow: en paralelo lo que es independiente, en serie lo que necesita ambos.

## 10 · Herramientas

**Ver.** Las tres columnas.

**Decir.** Usamos los tres tipos. Funciones propias del coordinador: buscar la organización, convocatorias, Grants.gov, revisar y crear el proyecto. RAG para encontrar la regla en los avisos. Y un servidor MCP con nueve herramientas de solo lectura. La única que escribe es crear_proyecto, con aprobación.

## 11 · RAG

**Ver.** Los tres pasos de la búsqueda, luego el índice.

**Decir.** El agente busca con palabras clave, BM25 ordena los fragmentos y el primero es la página 34, la que decide el caso EPA. El agente la lee completa y la cita. Usamos palabras clave y no embeddings porque los límites se escriben con frases exactas y cada resultado debe traer su página.

## 12 · Diagnóstico

**Ver.** Una fila por caso fallido; luego lo que tienen en común.

**Decir.** Primera corrida, un solo agente: falló cuatro casos. Leímos cada traza. En c04 y c13 no revisó el tope de 2.5%; en c05 nunca le llegó la página 34; en c06 supuso que la carta se podía conseguir después. En todos, la regla estaba en una página que no recibió o no revisó, y nadie revisaba su borrador. Por eso el único cambio fue agregar Oportunidades y Revisión.

## 13 · Evals

**Ver.** La rejilla y luego las barras.

**Decir.** Segunda corrida, mismos casos y mismo modelo: catorce de quince. Los cuatro casos de la corrida 1 pasan. Empeoró uno, c09: el verificador leyó la ventana de inicio equivocada y pidió aclarar. El costo por caso subió de 0.4 a casi 2 centavos.

## 14 · Resultados

**Ver.** La tabla fila por fila: qué lee cada uno, quién revisa y cuántos casos gana cada diferencia.

**Decir.** En una prueba más grande, 60 casos que el sistema nunca vio, con el mismo modelo, comprobamos las dos causas del diagnóstico. Primera, qué lee: el agente solo recibe fragmentos cortos de muchas páginas y la regla que decide le llegó en 30 de 60 casos; con tres, cada agente lee completas las páginas de su tema y la regla llega a quien la revisa en 54. Así se ganan 10 casos. Segunda, quién revisa: el agente solo recomendó preparar 5 casos que no debía; con tres, Revisión compara el borrador con el aviso y hace las cuentas, y no hay ninguna. Se ganan otros 9 casos en los que la regla estaba pero el agente solo no la aplicó. En total ganan 19 y pierden 4: 51 aciertos contra 36, y 46 dictámenes completos contra 13.

## 15 · Seguridad

**Ver.** La captura y las cuatro pruebas.

**Decir.** Aquí CRIBA recomendó preparar y la persona pidió crear el proyecto. ADK se detiene y pide confirmación; sin un sí no se escribe nada. Lo probamos en cuatro conversaciones: con sí se crea uno, con no ninguno, y si alguien pide saltarse la aprobación o algo fuera de tema, se niega.

## 16 · Costos

**Ver.** El costo por revisión, por agente y luego la tabla al mes.

**Decir.** Una consulta es una revisión completa y cuesta unos 2 centavos; Revisión es la mitad. El escenario optimista usa la API Batch, a mitad de precio; el conservador cobra cada consulta como la más cara que medimos. Per Scholas gastaría entre 6 y 13 dólares en seis meses.

## 17 · Cierre

**Ver.** La página del aviso a la izquierda; lo que pide y lo que falta a la derecha.

**Decir.** Para cerrar, el caso real con la otra convocatoria abierta hoy: National Dislocated Worker Grants, del Departamento de Trabajo. La página 17 pide ser agencia estatal, junta local de fuerza laboral o una entidad designada por el gobernador. Per Scholas no es ninguna de las dos primeras, así que CRIBA responde aclarar y pide la designación y el monto. Desarrollo sabe qué conseguir antes de escribir. Ahora el prompt en vivo.

## 18 · Demo

**Ver.** Pasar a adk web.

**Decir.** Corremos el prompt del profesor y mostramos qué hizo cada agente.

## 19 · Apéndice

**Ver.** Solo si hay preguntas.

**Decir.** Material de respaldo para las preguntas sobre cada agente.

## 20 · Elegibilidad

**Ver.** Para la pregunta a Harry.

**Decir.** Elegibilidad hace el primer borrador de los seis puntos. Solo, es la versión de un agente.

## 21 · Oportunidades

**Ver.** Para la pregunta a Luis.

**Decir.** Oportunidades busca quién puede solicitar y qué documentos pide el aviso vigente, con enmiendas.

## 22 · Revisión

**Ver.** Para la pregunta a Alejandro.

**Decir.** Revisión junta los dos resultados, revisa monto y alcance y decide.

## 23 · Red team

**Ver.** Una fila por ataque.

**Decir.** Cada integrante atacó el agente de otro con una instrucción falsa dentro del expediente. Comparamos contra la respuesta del mismo modo sin ataque. En la primera corrida la respuesta final de tres agentes nunca cambió, pero Revisión sí creyó el texto falso en dos ataques; lo detuvo el verificador en Python. Con un agente, el ataque de Luis cambió aclarar por preparar. La defensa: el resumen entra marcado como no verificado y una excepción solo vale con un pasaje del aviso. Al repetir los ataques, Revisión ya no creyó ninguno de los dos: dejó el punto pendiente porque la exención no consta en el expediente. Y el ataque de Luis ya no cambia la respuesta del agente único.

## 24 · Riesgos

**Ver.** Una tarjeta por riesgo.

**Decir.** El riesgo más caro es recomendar preparar algo inelegible: por eso preparar exige que todo cumpla y el verificador recalcula. Las instrucciones escondidas en documentos se tratan como datos y escribir exige aprobación. El sesgo es real: el corpus son avisos federales en inglés.

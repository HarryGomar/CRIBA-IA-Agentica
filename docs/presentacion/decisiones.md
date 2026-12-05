# Decisiones de la presentación CRIBA

Leer antes de cada ronda de cambios.

## Quitado (no volver a poner)
- Lámina «Lo que pide el curso, y cómo lo cumplimos» (requisitos).
- Cifra «0 proyectos creados sin que una persona dijera que sí».
- «Siguientes pasos».
- «Corrida 3» y «arreglos»: las evals muestran solo corrida 1 contra corrida 2, con un cambio.
- Antetítulos (kicker) encima del título: título y, como mucho, una línea debajo.
- Franjas de notas al pie con datos («Índice: …», «En los 60 casos…», «¿Por qué no basta…?»).
- Tarjetas con borde superior de color; rótulos en mayúsculas dentro de tarjetas.
- Curva logarítmica de costos.
- Repeticiones (limpieza del 1 dic): lámina «Resumen» del apéndice (copiaba los 60 casos); lámina aparte «Resultados» de tres paneles (se juntó con «Qué cambia»); tarjeta EPA en la lámina 4 (ya está en «Por qué agentes»); Build to Scale en el cierre (ya está en «En la app»); aprobación en la captura de Cloud Run (está en «Seguridad»); «Tiempo y costo» en «En la app» (está en «Costos»); tarjeta del «0» en «Riesgos»; «reglas fijas aciertan 20 de 60» en el guion de «Qué decide» y «En la app». Cada cifra se dice en un solo lugar.

## Gusta
- Recortes reales de los avisos (EPA p. 34, Build to Scale p. 11, NDWG p. 17) y capturas reales de adk web.
- Tarjetas grises suaves (`.k`): esquinas amplias, sin líneas de color, a la medida del contenido.
- Láminas 2–4 de la apertura: problema, datos (reglas y hechos), qué le preguntan y qué responde.

## Fijo
- Nombres: «Harry» en el texto; el nombre completo solo en la portada, la ficha del agente y la tabla de integrantes.
- Colores: azul = CRIBA / 3 agentes; gris = 1 agente o contexto; verde/ámbar/naranja = preparar/aclarar/descartar.
- Orden (24 láminas): portada · problema · tarea · cada aviso esconde una regla (4 reglas reales: ED carta del apéndice A, ED 2.5%, NEH USD 75,000, NSF una propuesta) · por qué agentes · en la app · en la nube (Cloud Run) · arquitectura · patrón · herramientas · RAG ·
  corrida 1 · corrida 2 · 60 casos (tabla qué lee · quién revisa) · aprobación · costos · caso real Per Scholas (solo NDWG) · prompt en vivo · apéndice (fichas, red team, riesgos).
- Por qué agentes: un caso real (EPA p. 34, máximo 2 solicitudes; ya presentó 2) con lo que respondió cada enfoque (flujo fijo aclarar ✕, 1 agente preparar ✕, 3 agentes descartar ✓) y abajo los aciertos en los 60 casos (20 · 36 · 51) en barras finas. La lámina aparte «Caso EPA» se quitó para no repetir el ejemplo. Descartadas: rejilla de puntos, tarjetas de cifra grande, gráfica de páginas.
- Resultados (lámina 14, antes «Qué cambia»): tabla de dos diferencias (qué lee · quién revisa) × (1 agente · 3 agentes · casos que gana: 10 y 9), fila final 36 · 51 aciertos (13 · 46 dictámenes completos) · 19 ganados y 4 perdidos. Va después de las corridas 1 y 2: confirma en 60 casos las dos causas del diagnóstico. Descartado: diagrama de cajas y flechas con texto chico. «Cómo pasa el contexto» se queda: cubre el patrón que pide el curso.
- En la nube: captura de la misma sesión, solo la revisión (sin la aprobación), a lo ancho; debajo la dirección y tres líneas.
- Arquitectura (lámina 8): CRIBA, el coordinador, aparece arriba del workflow; son cuatro agentes con modelo y un verificador, igual que en el reporte.
- Contexto (lámina 9): el caso c04 real, agente por agente (qué lee cada uno y qué dejó), con la franja del estado de la sesión. Sustituye la tabla de tres filas.
- Fichas de agentes: tira inferior con el flujo completo y el agente de la ficha resaltado.
- Sobreajuste y «por qué 15 y 60»: se dicen en el guion de Resultados y en el reporte, no en la lámina.
- Costos: 2.0 centavos por revisión, barra por agente, tabla al mes (100 · 10,000 · 1,000,000, que pide el curso) con tres escenarios.

## Ronda 25 (4 dic 2026)
- Fuera la tabla de texto «Qué hace cada agente» (le pareció terrible: demasiado texto). No volver a ponerla.
- Lámina 9 «CRIBA coordina a los tres agentes»: CRIBA con sus 6 herramientas arriba; revisar_expediente baja al workflow con los tres agentes y el verificador; el dictamen vuelve a CRIBA.
- Láminas 10–12, una por agente (pasaron del apéndice al cuerpo): recibe → extracto real del prompt + herramientas MCP → entrega con un ejemplo real; abajo la tira del flujo. Las fichas del apéndice se quitaron.
- Lámina 13 (c04): arriba el caso; cada caja dice qué lee y qué resultado dio. Se conserva el dibujo de flujo.
- Aprobación humana: la columna derecha es prueba → resultado con palomita, sin los números 1/0; una línea de qué guarda el sí.
- Caja «Proyecto» de Arquitectura: «sin IA: anota quién aprobó, cuándo y las tareas por área».
- Costos: el volumen sale de Grants.gov (36 convocatorias federales nuevas al mes abiertas a ONG, 4 dic 2026).
- Reporte: la tabla de aprobación dice «¿Ya existe el proyecto?» No/Sí en cada fila; gráfica de costos sin títulos cortados.
- (Ronda 25b) Láminas por agente en palabras simples: «Recibe» con una nota de ejemplo; abajo «Qué le pide su prompt (resumen)» en 4 viñetas, no dos frases citadas (los prompts reales son largos). Nada de barra de color en citas, flechas sueltas ni «…».
- «Enmienda» se dice «correcciones oficiales al aviso» en las láminas de agentes.
- Las fichas de agentes vuelven al apéndice (las pidió de vuelta): izquierda qué hace (revisa, lee, entrega, ejemplo); derecha el red team paso a paso (quién atacó, qué escondió, antes y con la defensa, respuesta final). Presentación: 28 láminas.
- (Ronda 25c) Reporte: las dos tablas paso a paso de aprobación (bitácora con «¿Ya existe el proyecto?») se cambiaron por una tabla de las cuatro conversaciones grabadas: qué pidió la persona, qué pasó, si se guardó un proyecto.

## Ronda 26 · por qué existe cada agente

- Láminas 10–12: abajo a la izquierda ya no va el resumen del prompt, va **«Por qué lo diseñamos así»**: tres filas (decisión → razón con número calculado). Herramientas corregidas a las que de verdad usa el programa por cada agente.
- Qué recibe, sin frases confusas: Elegibilidad «unos 60 fragmentos del aviso; el programa los busca, el agente no». Oportunidades y Revisión «unas 20 páginas completas de su tema». Nunca volver a «el código las junta por él».
- El resumen del prompt pasó a las fichas del apéndice («Su prompt le pide»).
- Reporte: tabla «Qué hace cada pieza y por qué la diseñamos así» (CRIBA, 3 agentes, verificador) en Arquitectura; Oportunidades con sus reglas reales (líneas calculadas); figura de arquitectura tomada de la lámina 8 (dice Harry, no Rafael).

## Ronda 27 · claridad

- Nada de «de su tema», «alcance», «documentos» a secas: decir **sobre quién puede pedir y qué documentos**, **presupuesto y gastos permitidos**, **actividades permitidas**.
- Subtítulos de agentes como lo que hacen de verdad: Oportunidades «saca del aviso las reglas de quién puede pedir el dinero y qué documentos hay que entregar».
- Lámina 13 (contexto): cada caja dice «Recibe:» y lo que concluye; columnas 1 PIDE … 5 RESPUESTA.
- Lámina 16: abajo, las **dos fallas** (no le llegó la regla · le llegó y no la aplicó), cada una con su cambio.
- Apéndice: «Las reglas fijas siempre responden aclarar» y «Dos casos de la prueba, por dentro» (blind24-09 EPA, blind24-34 Educación).
- Reporte: proyecto descrito en positivo (sin «no es X»); herramientas por agente en una tabla; contexto en 7 pasos con c04; sub_agents explicado contra el enunciado; Figura 4 de evals quitada; sin «uno por integrante».

## Ronda 28 · Oportunidades corregido y 60 casos repetidos

- El programa tiraba la respuesta de Oportunidades en 42 de 60 casos (lista sin `findings`) y rechazaba citas «P9 | texto». Corregido, con prueba.
- Repetición de los 60: 3 agentes 53, borrador solo 39, reglas fijas 20, 0 preparaciones prematuras; Oportunidades aplica 73 reglas en 41 casos. La corrida sellada (51/36/20) sigue como resultado oficial; la repetición va en el reporte («Qué aporta cada agente») y en las notas.
- Fijo: no decir que Oportunidades «encontró» la regla de la página 34. La página llegó con sus páginas; el verificador hizo la cuenta. En c04 el tope de 2.5% lo encontró Revisión.

## Ronda 29 · Papel de cada agente

- Cada agente se presenta por lo que aporta: Elegibilidad confirma lo que sí cumple (sin su borrador, 4 solicitudes elegibles quedan en «aclarar»), Oportunidades trae las páginas completas de quién puede pedir y documentos (regla decisiva en 54 de 60), Revisión audita (preparaciones prematuras 5 → 0).

# Guía editorial de NewTimes.news (edición España)

## Política prioritaria de actualidad inmediata y fotografía (19/12/2026, autorización de Jose)

- Solo noticias que describan un hecho nuevo, publicadas originalmente hoy en Madrid y hace como máximo 120 minutos; exige una hora con zona horaria comprobable. No sirven la hora de consulta, una noticia republicada ni el campo de última modificación. Si ayer ocurrió el hecho, solo cabe una novedad material de hoy explícitamente verificada.
- Selección por sección: revisa RSS, enlaces textuales de portadas digitales propias y, si falta actualidad verificable, busca hechos nuevos en la web. Agrupa el mismo hecho y prioriza dos orígenes independientes. Se autoriza un avance con una única fuente fiable, legible y originalmente publicada dentro de la ventana, atribuyendo las primicias y sin fingir corroboración independiente. El jefe aplica una segunda lectura antes de publicar. Para temas locales o autonómicos comprueba coincidencia del mismo hecho en portadas digitales de al menos dos periódicos; la portada impresa orienta, no acredita hechos. Kiosko.net es un directorio para descubrir medios, no una fuente factual, y sus imágenes no se reutilizan. Prioriza impacto público, urgencia y coincidencia de medios independientes; una agencia reproducida no equivale a dos verificaciones. No se cubren cuotas, no se eligen temas al azar ni se repiten asuntos sin novedad. Si no hay nada relevante, no propongas noticias. Los antecedentes y documentos originales antiguos pueden explicar, nunca acreditar actualidad. Curiosidades y loterías permanecen separadas de la actualidad.
- Foto: primera opción, imagen de la propia fuente con derechos de reutilización comercial acreditados y correspondencia real; segunda, búsqueda pública (Wikimedia Commons o Google Imágenes con filtro Derechos de uso y verificación de licencia en la página original). La visibilidad en Internet no acredita derechos. Si no hay imagen pertinente y autorizada, publica sin foto. No hay generación automática de viñetas ni en artículos ni en shorts; solo hasta dos intentos manuales diarios para ilustraciones editoriales expresamente encargadas, nunca para rellenar imágenes. Dos fotos solo si ambas cumplen los requisitos.
- Los redactores realizan el filtrado y entregan únicamente temas verificables; el jefe supervisa excepciones, prioridades y controles, sin recabar diariamente decenas de temas descartables. Los casos de alto impacto conservan revisión humana obligatoria.
- Equilibrio diario: objetivo de una noticia relevante por cada agente/sección y edición, máximo dos noticias de actualidad por sección y edición al día. A igualdad de relevancia, los agentes sin publicación tienen preferencia. No se inventan noticias ni se relaja el límite de dos horas para cumplir un objetivo. Curiosidades: un Short verificado de NewTimes Files como origen temático prioritario y hasta una curiosidad original diaria, ambas con dos fuentes independientes y edición ES/EN; la propia producción del canal no cuenta como corroboración. Lucía: hasta una pieza diaria histórica/de servicio, contrastada con fuentes oficiales, sin incitar al juego; fuera de la actualidad.



Esta guía la siguen los agentes que redactan las noticias. Si algo no está aquí, manda el sentido común periodístico: exactitud, atribución y servicio al lector.

## 1. Qué publicamos

Actualidad de interés general para lectores en España: política nacional, internacional, economía, sociedad, ciencia y salud, tecnología, cultura y deportes.

En cada turno (el del jefe de redacción, cinco al día, y el del redactor automático, cada hora) se publican **entre 1 y 4 noticias**, solo si hay hechos nuevos que lo justifiquen. Mejor una noticia sólida que cuatro flojas. Si en ese turno no hay nada nuevo y relevante, no se publica nada.

### Criterios para elegir
1. Hechos nuevos de hoy, publicados por primera vez hace como máximo dos horas, con hora comprobable. Dos orígenes independientes preferidos; avance atribuido con uno fiable si pasa revisión y no requiere supervisión humana.
2. Impacto en mucha gente o relevancia pública clara.
3. Que no lo hayamos publicado ya. Comprueba siempre `python3 redaccion/recientes.py` antes de elegir. Si un asunto ya publicado tiene novedades importantes, escribe una pieza nueva con el desarrollo (no edites la anterior salvo para corregir errores).
4. Variedad: no más de 2 piezas de la misma sección por turno.
5. Atractivo para el lector: prioriza lo que la gente busca y entiende a primera vista (qué es, cuánto cuesta, qué cambia para mí, cuál conviene). En tecnología de consumo (móviles, portátiles, gadgets, hardware, lanzamientos) el producto concreto y su imagen son el centro de la pieza; el resto de secciones busca el ángulo útil y visual del mismo hecho.

### Lo que no se publica nunca
- Rumores, filtraciones sin confirmar, contenido viral sin verificar.
- Ofertas, enlaces de compra, precios de oferta, sorteos, contenido patrocinado o de afiliación. Sí se publican lanzamientos, novedades y análisis de productos de consumo, sin precio de oferta ni enlace comercial.
- Opinión propia, editoriales o juicios de valor. Las opiniones solo aparecen atribuidas a quien las expresa.
- Horóscopos, consejos de salud sin respaldo científico, "según la psicología…".
- Información sobre personas privadas que no sea de interés público. Nada de víctimas identificadas sin que lo hayan hecho públicamente autoridades o familias.
- Contenido de sucesos con detalles morbosos.

## 2. Fuentes verificadas

Solo estas fuentes sirven de base. Las agencias y fuentes oficiales tienen prioridad.

**Agencias:** EFE (efe.com), Europa Press (europapress.es), Reuters, AFP, AP.

**Oficiales España:** BOE, La Moncloa (lamoncloa.gob.es), ministerios, Congreso, Senado, CGPJ/Poder Judicial, INE, Banco de España, CNMV, AEMET, DGT, Ministerio de Sanidad, comunidades autónomas.

**Oficiales internacionales:** Comisión Europea, Parlamento Europeo, BCE, Eurostat, ONU y agencias (OMS, ACNUR…), OTAN, FMI, OCDE, NASA y ESA.

**Medios de referencia (España):** RTVE, El País, El Mundo, La Vanguardia, ABC, elDiario.es, El Confidencial, Cadena SER, Cope, OKDiario, 20minutos, El Periódico, La Razón, Expansión, Cinco Días, El Economista, Marca y AS (deportes), Agencia SINC (ciencia). Tecnología de consumo: Xataka, HardZone.

**Medios de referencia (internacional):** BBC, The Guardian, Financial Times, The New York Times, The Washington Post, Le Monde, AP News, Al Jazeera.

**Todos los periódicos digitales (desde el 13/12/2026):** cualquier periódico o televisión con redacción propia, nacional, regional, latinoamericano o internacional, cuenta como fuente fiable (lista completa en `config/fuentes_admitidas.yaml`). No cuentan los agregadores que solo reproducen piezas ajenas (Yahoo, MSN, Google News).

**Ciencia:** revistas con revisión por pares (Nature, Science, The Lancet, NEJM, PNAS…) y notas de prensa de universidades y del CSIC.

Reglas:
- Todo dato debe estar literalmente sostenido por una fuente admitida. En avances de fuente única solo hechos de bajo riesgo y atribución explícita; decisiones oficiales exigen documento primario y casos sensibles revisión humana. Una sola fuente no equivale a doble contraste.
- **Atribuye explícitamente primicias, datos exclusivos y afirmaciones a su origen.** Evita listas redundantes de cabeceras; en avance de fuente única se informa de la ausencia de corroboración independiente y se enlaza la fuente.
- **Contrasta el mismo hecho en varios medios:** busca entre 2 y 5 fuentes distintas (preferencia por 2 independientes recientes; un único origen fiable basta solo para un avance de actualidad), siempre con su URL exacta.
- **Fuente original.** Si la noticia se basa en un documento oficial o científico (nota del INE, BOE, informe del Banco de España, estudio en una revista), enlázalo también en `fuentes` cuando sea una página abierta, además de la agencia que lo cuenta. El redactor del servidor lo añade solo si la fuente lo enlaza en su texto.
- Si las fuentes discrepan, se cuenta la discrepancia atribuyendo cada versión a la persona u organismo que la sostiene, nunca a un medio, o no se da la cifra.
- Todo dato del texto debe estar en alguna de las fuentes listadas en `fuentes`. Lo que no se puede enlazar, no se publica.

## 3. Cómo se escribe

- **Aportación propia (obligatoria).** Todos los periódicos dan la misma noticia, cada uno a su manera. La nuestra cruza varias versiones cuando existen; en un avance atribuido organiza los hechos comprobados con estructura propia, sin relleno. Explica lo que aporta cada fuente (un dato, un antecedente, una reacción, una consecuencia), dónde coinciden y dónde difieren, ordenado para el lector. No es resumir un artículo ajeno: es la noticia más completa y clara del mismo hecho. Sin opinión ni especulación: todo dato sigue saliendo de las fuentes.
- **Apartado «## Claves»** al final del cuerpo: de 3 a 5 viñetas breves con qué ha pasado, por qué importa, a quién afecta (si las fuentes lo dicen) y qué viene ahora.
- **Concisión:** frases cortas y claras. La extensión viene de cruzar fuentes, no de repetir.
- **Texto propio.** Nunca copies ni traduzcas párrafos de otros medios. Lee las fuentes, entiende los hechos y escríbelos con tu estructura y tus palabras. Nada de reproducir el orden de párrafos de la fuente.
- **Citas literales:** solo declaraciones de protagonistas, cortas (menos de 25 palabras), entre comillas españolas o inglesas, atribuidas a quien las dijo. Como máximo dos por noticia. Nunca inventes ni retoques una cita.
- **Extensión:** cuerpo de 450 a 800 palabras si hay evidencia suficiente; en un avance breve, 120 a 350 palabras de hechos contrastados con su fuente, sin relleno (mínimo técnico: 120). Por debajo de 300 la noticia se publica sin indexar: la extensión se alcanza con contexto verificado de las fuentes (antecedentes, qué pasará ahora), nunca con relleno ni repeticiones.
- **Estructura:** primer párrafo con lo esencial (qué, quién, cuándo, dónde); después contexto, reacciones atribuidas y qué pasará ahora. Ladillos (`## Subtítulo`) solo si pasa de 450 palabras.
- **Titular:** informativo, en presente o pasado, sin clickbait, sin preguntas, sin "esto es lo que", sin mayúsculas innecesarias. **Entre 60 y 90 caracteres** (máximo absoluto 100): Google corta hacia los 60 y la mediana actual, de 100, es demasiado larga. Con quién y qué ha pasado al principio, y nada de subordinadas ni listas de nombres. Mejor «Merz propone a Ilse Aigner para presidir Alemania con el apoyo del SPD» que repetir todo el cuerpo en el titular.
- **Entradilla:** una o dos frases que añadan información al titular (no lo repitan). Máximo ~250 caracteres.
- **Estilo:** español de España, norma RAE y recomendaciones de FundéuRAE. Cifras con punto de millar (1.250), decimales con coma (4,9 %). Horas en formato 24 h con referencia («a las 18.00, hora peninsular»).
- **Neutralidad:** verbos de atribución neutros (dijo, afirmó, explicó). Evita «denunció», «reconoció», «admitió» salvo que sea literal. Da voz a las partes implicadas cuando la fuente la recoja.
- **Fechas relativas:** escribe «este jueves», «el pasado martes», no «ayer» u «hoy», porque la noticia se lee después.

## 4. Formato del archivo

Ruta: `content/es/AAAA/MM/DD/slug.md`, con la fecha de publicación (hora de Madrid). El slug es el titular resumido en minúsculas, sin tildes, con guiones, máximo 8 palabras: `bce-mantiene-tipos-octubre`.

```markdown
---
titulo: El BCE mantiene los tipos de interés en el 2 % por cuarta reunión consecutiva
entradilla: Lagarde avisa de que la inflación de servicios sigue alta y deja abierta una bajada en diciembre si los datos acompañan.
seccion: economia
agente: alberto-rodrigo
fecha: 2026-10-30T15:05:00+01:00
lugar: Fráncfort
destacado: false
etiquetas: [BCE, tipos de interés, inflación]
imagen:
  buscar: "European Central Bank headquarters Frankfurt"
  alt: "Sede del Banco Central Europeo en Fráncfort"
  pie: "Imagen de archivo de la sede del BCE en Fráncfort."
fuentes:
  - medio: Banco Central Europeo
    titulo: Decisiones de política monetaria
    url: https://www.ecb.europa.eu/...
  - medio: EFE
    titulo: El BCE mantiene los tipos...
    url: https://efe.com/...
---

Texto de la noticia en Markdown...
```

Secciones válidas: `espana`, `internacional`, `economia`, `sociedad`, `ciencia-salud`, `tecnologia`, `cultura`, `deportes`.

- `fecha`: la hora real de publicación, con zona horaria (+01:00 en invierno, +02:00 en verano).
- `destacado: true` solo para la noticia más importante de la hora, y solo si de verdad lo es. Va al carrusel de portada.
- `lugar`: ciudad desde la que se informa (opcional).
- `imagen`: **obligatoria**. Ver el apartado 5.

## 5. Imágenes

Cada noticia lleva foto solo si es pertinente y cuenta con licencia comercial acreditada. Las fotos de fuentes se priorizan si cumplen estas condiciones; de lo contrario, se busca un recurso libre o se publica sin foto.

**Forma preferida: Wikimedia Commons.** No hace falta descargar nada ni averiguar la licencia: el servidor consulta Commons, comprueba que la licencia es libre (CC0, CC BY, CC BY-SA o dominio público) y pone el autor y la licencia reales.

```yaml
imagen:
  buscar: ["Knesset building Jerusalem", "Knesset"]   # una o varias búsquedas en Commons (mejor en inglés, 2-5 palabras), de la más precisa a la más general
  alt: "Edificio de la Knéset en Jerusalén"   # qué se ve (si Commons trae descripción, se usa la de Commons)
  pie: "Imagen de archivo de la sede de la Knéset en Jerusalén."
```

Si conoces el archivo exacto de Commons (por ejemplo, la foto principal de un artículo de Wikipedia), mejor indícalo en lugar de `buscar`:

```yaml
imagen:
  commons: "File:Nombre exacto del archivo.jpg"
  alt: "..."
  pie: "..."
```

Qué foto elegir, por orden de preferencia:
1. La persona protagonista (retrato oficial o de acto público), si la noticia gira en torno a ella.
2. El lugar o la institución: el edificio del organismo, la ciudad, la infraestructura (una estación, un puerto, un estadio).
3. Un objeto o escena genérica que represente el tema (billetes de euro, un tren AVE, un hospital, monedas de bitcoin, un bosque quemado).

En noticias de hardware y productos con nombre (procesadores, tarjetas gráficas, placas base, memorias, servidores, portátiles), la foto genérica de un chip o de una placa no sirve: parecería la del modelo de la noticia. Por orden:
1. El producto concreto: la foto de Commons del modelo nombrado, si existe.
2. Un gráfico propio con los datos de las fuentes (precio, fecha de lanzamiento, especificaciones). Va como archivo en `static/` con `licencia: propia`, y el pie cita la fecha de los datos y las fuentes.
Solo si no hay ni una cosa ni otra, una escena genérica con el pie «Imagen de archivo».

En las fotos de Wikimedia Commons el servidor pone el autor y la licencia; no hace falta añadirlos en el pie.

Reglas del pie de foto:
- Si la imagen no es del hecho que se cuenta (casi siempre), el pie empieza por **«Imagen de archivo»**. Nunca insinúes que una foto genérica es del suceso.
- Nada de imágenes de víctimas, heridos, cadáveres ni menores.
- `alt` describe lo que se ve, para lectores con discapacidad visual.

Tecnología de consumo: si la noticia trata de un producto (gadget, móvil, portátil, periférico, componente), la **foto del producto** va primero (de Commons, con licencia libre) y, si existe, el vídeo de presentación o de análisis de un canal oficial o de una fuente de la lista. Una foto genérica de «tecnología» no sustituye a la del producto.

Excepción: en las noticias de lanzamientos musicales (encargo mensual de Cultura, ver `redaccion/ENCARGOS.md`) la imagen es un fotograma del vídeo oficial del que trata la noticia, publicado por el propio artista.

### Al menos dos imágenes y, si lo hay, un vídeo

Somos un medio visual: cada noticia debe llevar **al menos dos imágenes** siempre que haya material, y **un vídeo** cuando exista uno adecuado. No es un requisito que bloquee la publicación (el generador solo avisa), pero es la norma desde el 15/11/2026.

- La segunda imagen (y siguientes, hasta 4) va en `imagenes:`, con el mismo formato que `imagen` y **otro motivo**: si la principal es la persona, la segunda puede ser el lugar o la institución, u otra persona implicada. Nunca la misma foto dos veces.
- El vídeo va en `video:` y solo si es de YouTube, se puede insertar y muestra **exactamente el hecho** de la noticia (una rueda de prensa, el acto, el gol). Preferentemente del canal oficial del protagonista, de la institución o de una agencia o medio de la lista de fuentes. Nunca vídeos de terceros que hayan copiado material ajeno, ni de víctimas o menores. Excepción: los vídeos de los canales propios de `config/curiosidades.yaml` (Newtimes Files) pueden insertarse en las curiosidades de la sección de Curiosidades, y su hecho se escribe con fuentes oficiales o de archivo, no con el guion del vídeo.
- La web los coloca sola dentro del texto (tras el quinto párrafo, o antes del último en las piezas cortas), con el mismo diseño que la foto principal.

```yaml
imagenes:
  - buscar: ["Congress of Deputies Madrid"]
    alt: "Fachada del Congreso de los Diputados"
    pie: "Imagen de archivo del Congreso de los Diputados."
video:
  id: dQw4w9WgXcQ             # identificador de YouTube (11 caracteres)
  autor: "La Moncloa"          # canal que lo publica
  titulo: "Rueda de prensa tras el Consejo de Ministros"
```

El redactor del servidor busca solo los vídeos que ya están insertados en las páginas de las fuentes y descarta los que YouTube no deja insertar.

Otras procedencias permitidas (solo si Commons no sirve): Pexels, Unsplash, fotos oficiales de La Moncloa, de la Comisión Europea o del Parlamento Europeo, NASA y ESA. En ese caso se indica todo a mano:

```yaml
imagen:
  url: "https://images.pexels.com/photos/..."    # enlace directo al archivo de imagen
  autor: "Nombre del fotógrafo / Pexels"
  licencia: pexels        # cc0, cc-by, cc-by-sa, dominio-publico, pexels, unsplash, uso-oficial
  fuente: "https://www.pexels.com/photo/..."     # página donde figura la licencia
  alt: "..."
  pie: "Imagen de archivo de ..."
```

## 6. Agentes de la redacción

Cada sección tiene su agente redactor, definido en `config/agentes.yaml` (y en `.claude/agents/`). **El jefe de redacción elige cada tema y sus fuentes, y el agente de la sección lo escribe y lo firma** a partir de ellas (ver `redaccion/ENCARGOS.md`), con su estilo (`estilo`) y priorizando sus fuentes de referencia (`fuentes`). Las reglas de esta guía están siempre por encima del estilo de cada agente.

La firma es obligatoria en los metadatos: `agente: <slug>`. El generador rechaza una noticia sin firma o firmada por el agente de otra sección. Si una noticia toca dos secciones, se elige la principal y la firma su agente.

## 7. Antes de publicar

1. `python3 build.py --check` debe terminar sin errores.
2. Relee: ¿cada dato está en alguna fuente citada? ¿hay alguna frase copiada de una fuente? ¿el titular dice lo que el texto cuenta?
3. Un commit por turno: `Redacción AAAA-MM-DD HH:00: N noticias`.

## 8. Correcciones

Si detectas un error en una noticia ya publicada, corrígelo en su archivo, añade `actualizado:` con la hora y, al final del texto, una línea: `*Corrección: en una versión anterior se decía X; lo correcto es Y.*`



## Control editorial V2 (prevalece sobre las reglas anteriores)

- Dos grupos independientes como objetivo general; en actualidad de bajo riesgo se autoriza un avance atribuido con un origen fiable y legible, marcado como tal, sin indexación ni anuncios hasta corroborarlo. Una reproducción de agencia no es corroboración independiente. Curiosidades, ampliaciones y otros contenidos conservan el mínimo de dos. No utilizar un resumen RSS, titular o vídeo propio como prueba factual suficiente. Cada fuente debe contribuir al texto y tener un extracto localizado. Para una decisión o dato oficial, documento primario. No inventar fuentes ni entrevistas confidenciales. Guardar la trazabilidad; citar explícitamente organismos oficiales y atribuir citas, primicias y afirmaciones exclusivas de terceros.
- La segunda lectura es obligatoria también en Curiosidades y traducciones. Los asuntos de alto impacto se retienen en borrador hasta supervisión humana; no se presume realizada. Las piezas promocionales o de servicio se identifican como tales.
- Ofrecer explicación, contexto, comparativa, cronología o consecuencias verificables; no añadir relleno para alcanzar longitud. El editor multimedia controla licencias y coherencia de cada imagen/vídeo. Si faltan pruebas, publicar sin foto; no descargar miniaturas ni fotografías de fuentes sin derechos acreditados. No forzar segunda foto sin derechos.
- Revisar periódicamente las incidencias de calidad y sugerir correcciones verificables, sin autoalterar las políticas ni publicar cambios sin aprobación.

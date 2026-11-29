---
titulo: El INE publica un servidor MCP para que asistentes de IA consulten sus datos oficiales
entradilla: Las cifras se toman en tiempo real de la API pública del instituto, y cada respuesta indica la tabla de origen para que el usuario pueda comprobarla.
seccion: tecnologia
agente: jaime-ia
fecha: '2026-11-29T15:10:00+01:00'
destacado: false
etiquetas:
- INE
- inteligencia artificial
- estadística
- MCP
- datos abiertos
imagen:
  buscar:
  - Instituto Nacional de Estadística Madrid
  - Instituto Nacional de Estadistica
  alt: Edificio del Instituto Nacional de Estadística en Madrid
  pie: Imagen de archivo del Instituto Nacional de Estadística.
fuentes:
- medio: INE
  titulo: El INE publica un servidor MCP para mejorar la respuesta de la IA en la búsqueda de sus datos oficiales
  url: https://www.ine.es/dyngs/masINE/noticia.htm?cid=15
- medio: Xataka
  titulo: El INE ya permite conectar agentes de IA con su MCP oficial. Acabo de probarlo y me ha creado una gráfica del paro en minutos
  url: https://www.xataka.com/robotica-e-ia/ine-permite-conectar-agentes-ia-su-mcp-oficial-acabo-probarlo-me-ha-creado-grafica-paro-minutos
- medio: INE
  titulo: Inicio /Datos Abiertos
  url: https://www.ine.es/dyngs/DAB/es/index.htm?cid=1722
imagenes:
- buscar:
  - artificial intelligence assistant chat interface
  - artificial intelligence chatbot
  alt: Interfaz de un asistente de inteligencia artificial en una pantalla
  pie: Imagen de archivo de un asistente de inteligencia artificial.
---

El Instituto Nacional de Estadística (INE) ha publicado su servidor Model Context Protocol (MCP) institucional, una herramienta que permite a los asistentes de inteligencia artificial (IA) consultar directamente sus estadísticas oficiales, como la tasa de paro o la inflación. El MCP es un protocolo estándar que conecta un modelo de IA con fuentes de información externas, de modo que el asistente pueda pedir datos a esas fuentes en lugar de responder solo con lo que aprendió durante su entrenamiento.

El INE explica que cada cifra que muestra el asistente procede de su API pública, es decir, de la interfaz que permite a los programas pedir datos a un servicio informático. No se toma de la memoria del modelo ni de una búsqueda en la web. Además, cada respuesta indica la operación estadística de la que sale el dato, la tabla con su enlace y los filtros aplicados, de manera que el usuario puede verificarlo.

El instituto señala un problema frecuente. Cuando alguien pregunta a un asistente por una cifra oficial, este puede dar un dato provisional cuando ya existe uno definitivo, un dato que ya no está al día o uno encontrado en páginas no oficiales. En el peor de los casos, puede ofrecer una cifra verosímil que no coincide con la publicada. Con la estadística oficial, esas diferencias importan.

Según el INE, el servidor permite formular la consulta en lenguaje natural, sin conocer la estructura de las tablas ni sus variables. El asistente localiza la operación, la tabla y los filtros adecuados. Como ejemplo, el instituto menciona una pregunta sobre cómo han evolucionado los precios en España en el último mes: el asistente consulta las estadísticas publicadas en ese momento y devuelve el resultado con el enlace a la tabla. El servidor es reutilizable y funciona con cualquier modelo o aplicación compatible con MCP.

El código, la guía de instalación y los recursos están disponibles en el repositorio de GitHub del INE, que incluye instrucciones para determinados asistentes y una guía de uso para instalarlo en un ordenador. El instituto anuncia además que en los próximos días desplegará un servidor propio, de forma que no haga falta instalar nada en local. Las mejoras se irán publicando en nuevas versiones.

Un periodista que ha probado la herramienta describe un resultado positivo, aunque con condiciones. Según su relato, la instalación en su ordenador tardó unos diez minutos y la primera consulta, sobre la evolución demográfica, unos cinco. Una comparación de la evolución del paro y de la inflación desde 2019, con gráficas, necesitó unos ocho minutos. Sus reservas son dos: por ahora hace falta manejar Python y la terminal, o disponer de un agente que lo haga, y conviene abrir la tabla que enlaza cada respuesta para comprobar que la cifra coincide. En sus pruebas coincidía.

El INE enmarca el servidor en su trabajo para que sus estadísticas estén preparadas para la IA, con datos bien descritos, accesibles por máquinas y que citan siempre su fuente.

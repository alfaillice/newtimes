# NewTimes.news: crecimiento y SEO

Documento vivo. Lo actualiza la revisión semanal (y cualquier revisión manual): prioridades, estado de cada acción y datos disponibles.
Leyenda: ✅ hecho y verificado · 🛠 hecho, pendiente de verificar en producción · 📋 preparado/recomendado · ⛔ bloqueado (necesita a JM Triviño)

## Prioridades vigentes (ordenadas por impacto, urgencia y esfuerzo)

| # | Acción | Impacto | Urgencia | Esfuerzo | Responsable | Estado |
|---|---|---|---|---|---|---|
| 1 | Search Console: propiedad verificada y los 3 sitemaps enviados por JM el 07/12 (sitemap.xml, sitemap-noticias.xml, en/sitemap-noticias.xml). Siguiente: revisar «Duplicada: Google ha elegido otra canónica» con la exportación de URL y medir cobertura cada semana | Muy alto | — | — | JM (hecho) + Claude (seguimiento) | ✅ (según JM; sin acceso de Claude a Search Console) |
| 2 | Edición EN: JM retira definitivamente (07/12, tarde) las 269 noticias EN anteriores al 28/11 (reelaboraciones de otros medios): archivos borrados (404 desde el siguiente despliegue) y 410 preparado en deploy/nginx-antiguas.conf (requiere reejecutar el instalador). Las EN posteriores al 28/11 siguen publicadas e indexables | Alto | — | — | JM (decidió) + Claude (aplicó) | 🛠 |
| 3 | Google News: desde marzo de 2025 no hay alta manual en Publisher Center; la inclusión es automática para sitios que cumplen las políticas de contenido. Lo que depende de nosotros: Search Console (punto 1), sitemap de noticias, nombre del sitio (WebSite JSON-LD) y favicon múltiplo de 48 px (PNG 96 px y favicon.ico añadidos el 07/12) | Alto | Media | — | Claude (técnico) + JM (Search Console) | 🛠 |
| 4 | Noticias sin indexar: del 7 al 13/12, 145 de 157 noticias ES indexables (92 %; la semana anterior 86 %) y 92 de 104 EN. Redactor a 320-550 palabras (afb1d52), luego 450-800 con 3-5 medios y ampliación diaria de las cortas (#17, 13/12). Seguimiento diario en la tarea «AdSense: seguimiento diario» | Alto | Media | — | Claude | ✅ (mejorando) |
| 5 | Secciones flojas (7 al 13/12): Ciencia y salud ES 7 y EN 2; EN society 5, technology 7. Criterios de encargos actualizados (revisión 10) | Medio | Media | Bajo | Claude | 🛠 |
| 6 | Análisis originales con datos oficiales (uno por semana): investidura y calendario de las Cortes, sorteo de Navidad del 22/12, operaciones de tráfico de Navidad (DGT), calendario laboral de 2027 | Alto | Alta | Medio | Claude (jefe de redacción) | 📋 |
| 7 | Fuente original: ⚠ cae a ES 7 de 155 y EN 5 de 105 (antes 35 y 22); una al día o ninguna desde el 08/12. Encargos: priorizar temas con documento oficial; redactor: busca el documento entre 6 enlaces en vez de 3 (revisión 10). Hipótesis no comprobada: más peso de Europa Press, que rara vez enlaza el documento | Alto | Alta | Bajo | Claude | 🛠 |
| 8 | Curiosidades: JM confirma (07/12) una sola fuente admitida y legible; las fuentes no las presentan como leyendas. Guía alineada | Medio | — | — | JM + Claude | ✅ |
| 9 | API de Anthropic: la clave del VPS dejó de valer el 09/12 00:02 y no se publicó nada hasta el 10/12 19:50 (≈43 h; el 09/12 cero noticias). La alerta funcionó (incidencia #4 en GitHub). Pendiente: recarga automática, aviso de gasto y que la clave no caduque o se revoque sin sustituta | Muy alto | Alta | 10 min | JM | ⛔ |
| 10 | Perfiles de marca (X, Bluesky, Telegram, canal de WhatsApp) y añadirlos a `perfiles` en config/site.yaml (hoy `sameAs` vacío). Textos listos abajo | Medio | Media | 1 h | JM + Claude | ⛔ |
| 11 | Alta en Bing Webmaster Tools (importar desde Search Console, ya posible) | Medio | Media | 10 min | JM | ⛔ |
| 12 | Pilares editoriales propios (explicador + enlaces), no listas: `/tema/` y secciones están en noindex | Medio | Baja | Medio | Claude | 📋 |
| 13 | «Cómo trabajamos» afirma revisión diaria de JM: mantenerla solo si se hace (auditoría AdSense 28/11) | Medio | Media | 5 min | JM | ⛔ |
| — | Verificado en producción el 14/12 (WebFetch con ?c=): robots con 3 sitemaps, ads.txt con pub-8207026302114375, sitemap-noticias ES 40 URLs (12/12 09:15 a 14/12 08:22) con news:title, nombre e idioma; portada 200 con h1 y canonical; noticias con firma de agente IA, Claves, 4 medios enlazados, 4 relacionadas, etiquetas, fotos de Commons con licencia y enlace a «Cómo trabajamos». Auditoría programada del domingo corrió el 14/12 07:04 UTC (49232101270, éxito) | | | | | |

### Textos para abrir perfiles (JM crea la cuenta; Claude añade la URL a `perfiles`)
- Nombre: NewTimes.news. Usuario: `newtimesnews` (o el más parecido disponible).
- Bio ES: «Periódico digital escrito por agentes de inteligencia artificial, con fuentes enlazadas en cada noticia. Supervisión humana.»
- Bio EN: «Digital newspaper written by AI agents, with sources linked in every story. Human oversight.»
- Enlace: https://newtimes.news (o /en/). Imagen: `/img/logo.svg`. La autoría de IA debe verse en la bio.
- Automatización posible con el RSS (`/rss.xml`, `/en/rss.xml`) cuando existan las cuentas.

## Registro de revisiones

### Revisión 10 · 14/12/2026 09:00 (semanal, programada)
**Contexto**: semana de la caída de la API (09-10/12), los vídeos cortos (#8, #9, #15), la portada con vídeo (#11), Loterías (#12-#14) y el plan AdSense (#17, 13/12: 3-5 medios, «Claves», 450-800 palabras y ampliación diaria de las cortas).

**Datos verificados**
- Ritmo (seo_salud.py --dias 7, 14/12 08:59): ES 25 en 24 h y 155 en 7 d; EN 18 y 105 (objetivos 14 y 8). Archivos por día ES 7-13/12: 34, 24, **0**, 16, 36, 27, 20; EN: 23, 25, **0**, 5, 22, 19, 10. La semana anterior, ES 259 y EN 157.
- Causa del hueco: `docs/estado-api.md` pasó a «caída» el 09/12 00:02 (HTTP 401 invalid x-api-key) y a «ok» el 10/12 19:55, tras corregir la clave («Encargos ... reencolados tras corregir la clave de API»). ≈43 h sin publicar. El workflow «Alerta API» abrió la incidencia #4 (su «failure» es intencionado, para avisar).
- Mayor hueco diurno (24 h): ES 2,0 h; EN 3,0 h.
- Indexables (build.es_indexable, sin Curiosidades, 7-13/12): ES 145 de 157 (92 %; la semana anterior 86 %); EN 92 de 104.
- Secciones ES (7 d): internacional 34, España 28, cultura 22, deportes 19, economía 13, sociedad 10, curiosidades 10, tecnología 9, ciencia-salud 7 ⚠, loterías 3. EN: world 38, culture 14, sport 12, business 11, curiosities 10, technology 7, spain 6, society 5, science-health 2 ⚠.
- Titulares: mediana ES 79 y EN 69 caracteres (objetivo 60-90 cumplido). Una sola fuente: ES 1, EN 0. **Documento original: ES 7 de 155 y EN 5 de 105** (antes 35 y 22); por día ES desde el 08/12: 1, 0, 1, 0, 3, 0.
- Fuentes ES: europapress.es 60, elmundo.es 52, lavanguardia.com 36, eldiario.es 34. EN: bbc.co.uk 61, theguardian.com 57, euronews.com 31, aljazeera.com 31.
- Producción (WebFetch, ya disponible): ver fila «Verificado» de la tabla. sitemap.xml es un urlset de más de 120.000 caracteres (no se pudo contar entero con la herramienta).
- URLs: siguen saliendo slugs cortados en palabra colgada en ES (`...-comision-estatal-sobre-7`).
- Tareas (list_triggers): jefe de redacción SUCCEEDED (último 13/12 21:06 Madrid); vídeo e imágenes SUCCEEDED (13/12 22:40); tendencias desactivada (la hace el turno de las 9:06); nuevas: «AdSense: seguimiento diario» (10:13) y comprobación de la Lotería (22/12).
- `build.py --check`: 1372 artículos válidos, 0 errores.
- `site:newtimes.news` y "NewTimes.news" (buscador de la herramienta, no Google): ningún resultado propio.
- No disponible: Search Console y analítica (sin acceso), red directa a newtimes.news desde el entorno (proxy 403; WebFetch sí).

**Cambios** 🛠 (rama `claude/project-thread-d67m1u`, PR a main)
- redactor.slugify: más palabras colgadas (según, ante, bajo, durante, cuando...) y quita el número suelto tras una de ellas (probado: `eisenkot-anuncia-gobierno-aprobara-comision-estatal`). Solo URLs nuevas.
- redactor.fuente_original: busca el documento oficial entre 6 enlaces de las fuentes en vez de 3 (solo descargas, sin API).
- ENCARGOS.md: datos de la semana; priorizar temas con documento oficial; ciencia y salud, sociedad y Tecnolog-IA.

**Problemas**
- 43 h sin publicar por la clave de la API: el mayor golpe a la frescura desde el lanzamiento (Google News valora la regularidad).
- Fuente original en caída libre (de 35 a 7 en ES).
- Séptima semana sin datos de Search Console en el repositorio (JM tiene acceso desde el 07/12).
- Ciencia y salud EN casi vacía (2 en 7 días).

### Revisión 9 · 07/12/2026 09:00 (semanal, programada)
**Contexto**: semana de la nueva sección Curiosidades (c517fc4, 30/11; vídeos del canal NewTimes Files), columna lateral en el artículo (2546d5b), auditoría y sustitución de imágenes genéricas (d8ef05e) y relajación del criterio de fuentes en Curiosidades (af02beb).

**Datos verificados**
- Ritmo (seo_salud.py --dias 7, 07/12 08:59): ES 44 en 24 h y 259 en 7 d; EN 35 y 157 (objetivos 14 y 8). Archivos por día ES 30/11-6/12: 34, 41, 35, 40, 38, 33, 40; EN: 19, 23, 17, 20, 26, 18, 30. Todos los días por encima del objetivo.
- Mayor hueco diurno: ES 2,5 h; EN 2,0 h (la semana anterior 6,0 h).
- Indexables: ES 206 de 259 (25 son Curiosidades, de las que 4 se indexan; de las 234 noticias, 32 sin indexar, todas por tener menos de 300 palabras: 164-299, 12 de España). EN 129 de 157.
- Secciones ES (7 d): España 63, internacional 32, cultura 30, deportes 28, curiosidades 25, sociedad 24, economía 24, tecnología 23, ciencia-salud 10 ⚠. EN: world 53, curiosities 25, business 21, technology 17, sport 13, science-health 8, spain 8, culture 8, society 4 ⚠.
- Titulares: mediana ES 78 y EN 71 caracteres. Uno de más de 110 en 24 h (Curiosidades, Tunguska, 115). Una sola fuente: 14 en cada edición. Documento original: ES 35 de 259, EN 22 de 157.
- Fuentes ES: elmundo.es 97, eldiario.es 64, abc.es 54, lavanguardia.com 47. EN: bbc.co.uk 88, theguardian.com 80, aljazeera.com 52.
- Encargos descartados 30/11-6/12: 97 (la semana anterior 63); motivo principal, «menos de 2 medios distintos». `pendientes/` vacío. Los dos descartes «no pasa build.py --check» fueron por titulares casi iguales a otros ya publicados (correcto).
- Producción (workflow «Auditoría producción», ejecución 47777107510, lanzada a mano 08:04 UTC): robots con 3 sitemaps; ads.txt 200; sitemap.xml 616 URLs (178 /en/, 0 /tema/, 14 sin lastmod); sitemap-noticias ES 54 URLs (última hace 0,7 h) y EN 34 (hace 1,5 h); portadas ES y EN 200 con h1, canonical, hreflang y JSON-LD; 3 noticias con NewsArticle (autor, fechas, 3 imágenes), descriptions 135-149; 301/410 heredados. Críticos: ninguno. La programada del lunes 30/11 sí corrió, pero a las 19:25 UTC (13 h tarde).
- URLs: los slugs de 8 palabras acaban a menudo en palabras colgadas (`/en/2026/12/07/us-says-f-16-downed-near-hormuz-was/`, `...-europe-s-far`).
- Tareas (list_triggers): jefe de redacción SUCCEEDED (último disparo 06/12 21:06 Madrid); tendencias (07/12) e imágenes (06/12 22:40) SUCCEEDED; vigilante desactivado desde el 28/11.
- `build.py --check`: 1395 artículos válidos, 0 errores.
- `site:newtimes.news` y "NewTimes.news" (buscador de la herramienta, no Google): ningún resultado propio.
- No disponible: WebFetch (permiso no concedido en ejecución desatendida; sustituido por el workflow), Search Console, analítica, red saliente a newtimes.news desde este entorno (proxy 403).

**Cambios** 🛠 (pendientes de verse en las noticias nuevas)
- fa1628a: `redactor.slugify` quita el genitivo inglés y las palabras finales colgadas (probado: `us-says-f-16-downed-near-hormuz`, `le-pen-meet-meloni-rome-europe-far-right`); solo afecta a URLs nuevas. Curiosidades: titular de 60 a 90 caracteres, sin comillas ni rótulo. Feeds EN: BBC Education (society) y NPR Arts & Life (culture), dominios admitidos; si fallan, el redactor los salta. ENCARGOS.md con los datos de la semana y temas de servicio de diciembre con fuente oficial. Auditoría de producción programada el domingo 17:20 UTC.
- afb1d52: extensión objetivo 320-550 palabras (antes 250-500) en el redactor ES y EN, GUIA.md y GUIDE.md, con contexto verificado y sin relleno.

**Decisiones de JM (07/12, tras la revisión)**: reactivar la indexación de toda la edición EN (noindex_temporal vacío; 311 de 460 indexables, publicidad EN sin cambios) y aceptar una sola fuente en Curiosidades (guía alineada).

**Primeros datos de Search Console (captura de JM, 07/12, informe de páginas no indexadas)**: 404 1.489 · página alternativa con canónica adecuada 1.372 · noindex 47 · con redirección 20 · rastreada sin indexar 1.535 · descubierta sin indexar 390 · duplicada con otra canónica elegida por Google 1. Ejemplos revisados con JM: 404, alternativa con canónica, noindex y rastreada sin indexar son de la web anterior (/noticias/, /es/noticias/, /fr/actualites/, www) o secciones (noindex desde el 28/11); el último rastreo de «rastreada sin indexar» es del 10/11. Las redirecciones (http, www, /es/, /categoria/) son correctas. **Problema real: «Descubierta: actualmente sin indexar» (390)** son noticias actuales indexables (10 de 10 ejemplos del 30/10-6/11 con 447-583 palabras y 2-3 medios) que Google conoce y aún no ha rastreado (último rastreo N/D): presupuesto de rastreo bajo de un dominio nuevo con miles de URL antiguas. Sin bloqueo técnico en robots ni en nginx; pedido a JM la prueba en vivo de una URL. Falta el número de páginas indexadas. Lectura inicial: «rastreada/descubierta sin indexar» es el problema principal (juicio de calidad y autoridad de Google sobre un sitio nuevo); los 404 probablemente son la web anterior (los 410 se cuentan como 404) y las alternativas, variantes de URL; confirmar con ejemplos.

**Problemas**
- Sexta semana sin Search Console: no hay dato de indexación real ni de tráfico.
- Edición EN, tercera semana sin decisión (prioridad 2).
- Curiosidades con una sola fuente sin contrastar (af02beb), en contradicción con su guía: decisión editorial de JM (prioridad 8).
- 14 % de las noticias ES fuera del índice por longitud (corregido en el redactor; medir el lunes 14/12).
- Descartes al alza (97): el requisito de dos medios funciona, pero cuesta llamadas a la API sin resultado.

### Revisión 8 · 30/11/2026 09:15 (semanal, programada)
**Contexto**: semana de la auditoría AdSense del 28/11 (sin nombres de medios en 902 textos, secciones en noindex e80be37, edición EN en pausa 049cf99, portada rediseñada, vigilante desactivado, agentes de tendencias e imágenes) y de las elecciones generales del 29N.

**Datos verificados**
- Ritmo (seo_salud.py --dias 7, 30/11 08:58): ES 33 en 24 h y 155 en 7 d; EN 15 y 129 (objetivos 14 y 8). Por día ES 23-29/11: 21, 21, 23, 23, 17, 16, 23 (todos ≥ 14); EN: 18, 13, 19, 23, 18, 18, 16.
- Indexables (criterio de build.es_indexable): ES 147 de 155 en 7 d (95 %, la semana anterior 12 % del archivo); todos los días ≥ 14. EN: 31 de 129, todas posteriores a la pausa del 28/11 (0 del 23 al 27/11). El informe nocturno daba 128 de 129 en EN porque no contaba el noindex temporal: corregido.
- Mayor hueco diurno: ES 2,2 h; EN 6,0 h ⚠.
- Secciones ES (7 d): España 47, deportes 31, internacional 18, sociedad 17, economía 16, cultura 13, tecnología 9, ciencia-salud 4 ⚠. EN: world 54, sport 19, business 14, spain 12, technology 10, culture 7, science-health 7, society 6.
- Titulares: mediana ES 78 y EN 72 caracteres (objetivo cumplido). Una sola fuente: 0 en ambas ediciones. Documento original: ES 8 de 155, EN 5 de 129. Fuentes ES: europapress.es 72, eldiario.es 51, elmundo.es 46, bbc.co.uk 43.
- Encargos descartados 23-29/11: 63 (102 la semana anterior); motivos principales: cifras sin fuente, verificación, «menos de 2 medios», nombres de medios en el texto. `pendientes/` vacío. Tendencias del 30/11: 0 temas.
- Producción (workflow «Auditoría producción», ejecución 46377963640, lanzada a mano 07:59 UTC; la programada de las 6:20 no corrió, segunda semana): robots con 3 sitemaps; ads.txt 200; sitemap.xml 278 URLs (48 /en/, 0 /tema/, 14 sin lastmod); sitemap-noticias ES 43 URLs (última hace 0,6 h) y EN 31 (hace 0,4 h); portadas ES y EN 200 con h1, canonical, hreflang, JSON-LD; 3 noticias con NewsArticle (autor, fechas, 3 imágenes), descriptions 134-156; 301/410 heredados. Críticos: ninguno. Description de la portada ES: 80 caracteres (es el lema; sin cambio).
- Vigilancia portada: fallos de noche (28/11 22:43 y 29/11 23:03 UTC) porque build.py oculta la barra de última hora si la última noticia tiene más de 2 h; el aviso decía «no se encuentra la barra»: corregido para distinguirlo.
- Tareas (list_triggers): jefe de redacción SUCCEEDED (último disparo 29/11 18:06 Madrid; el de las 21:06 no figura); tendencias e imágenes SUCCEEDED; vigilante de la redacción desactivado desde el 28/11.
- `build.py --check`: 979 artículos válidos, 0 errores.
- `site:newtimes.news` y "NewTimes.news" (buscador de la herramienta, no Google): ningún resultado propio.
- No disponible: WebFetch (sustituido por el workflow), Search Console, analítica, red saliente a newtimes.news desde este entorno (proxy 403).

**Cambios** (3b37960) 🛠
- `redaccion/seo_salud.py`: «Indexables» descuenta `config/noindex_temporal.yaml` (probado: EN 31 de 129, igual que build.py).
- `.github/workflows/vigilancia-portada.yml`: si falta la barra, informa «sin noticia en las últimas 2 h» en vez de error de formato.
- `redaccion/ENCARGOS.md`: criterios con datos de esta semana (ciencia y salud y tecnología; agenda posterior al 29N con fechas oficiales; fuente original 8 de 155).

**Problemas**
- Edición EN incoherente: la pausa del 28/11 retira las antiguas por falta de originalidad, pero el redactor EN sigue igual y sus piezas nuevas se indexan. Decisión de JM (prioridad 2).
- Quinta semana sin Search Console: no hay dato de indexación real ni de tráfico.
- Ciencia y salud casi desaparecida en ES (4 en 7 días).
- El cron semanal de la auditoría en GitHub Actions no corre los lunes (dos semanas): se lanza a mano en cada revisión.

### Revisión 7 · 23/11/2026 09:15 (semanal, programada)
**Contexto**: el 22/11 se aplicaron los cambios por el rechazo de AdSense (noindex en noticias con menos de 300 palabras o un solo medio, en `/tema/`, hemeroteca y juegos; redactor con dos medios obligatorios; sin nombres de medios en el texto). El historial de git se reescribió ese día: `main` empieza en 9001ba4 (22/11 09:36 UTC), así que el git log no cubre del 16 al 21/11.

**Datos verificados**
- Ritmo (seo_salud.py --dias 7): ES 28 en 24 h y 157 en 7 días; EN 18 y 97 (objetivos 14 y 8). Por día (build.py) ES 15-23/11: 35, 33, 29, **2, 8**, 37, 19, 30, 3; EN: 14, 22, 12, **0, 4**, 21, 20, 21, 3. El bache del 18-19/11 es la caída del saldo de la API (incidencia documentada en el proyecto); `docs/estado-api.md` da «ok» desde el 20/11 09:11.
- Indexables (300+ palabras y 2 medios): ES 67 de 538 (12 %), EN 53 de 229 (23 %). En 24 h: ES 16, EN 14. Del 22/11 en adelante ES 16 de 33 y EN 15 de 24; el 23/11, 6 de 6.
- Secciones 7 d ES: deportes 28, internacional 25, España 24, sociedad 20, economía 18, cultura 15, ciencia-salud 14, tecnología 13 (más equilibrado que la semana anterior). EN: world 29, sport 15, business 12, culture 10, science-health 10, technology 8, society 8, spain 5 ⚠.
- Titulares: mediana ES 80 y EN 72 caracteres (objetivo 60-90 cumplido). Fuentes: europapress.es 82, elpais.com 36, bbc.co.uk 35; infobae.com 2. Documento original: ES 1 de 157, EN 2 de 97.
- Encargos descartados 16-22/11: 102 (8, 14, 20, 24, 6, 15, 15); el 21-22/11, 4 por «menos de 2 medios», 6 por cifras, 9 por «sin texto suficiente».
- Producción (workflow «Auditoría producción», ejecución 45135175115, 08:00 UTC, lanzada a mano: la programada de las 6:20 no corrió): robots.txt con 3 sitemaps; ads.txt 200; sitemap.xml 201 URLs (85 /en/, 0 /tema/, 14 sin lastmod); sitemap-noticias ES 16 URLs (última hace 1,7 h) y EN 16 (hace 0,4 h); portadas ES y EN 200 con h1 (✅ verificado), canonical, hreflang y JSON-LD; 3 noticias con NewsArticle (autor, fechas, 3 imágenes) y BreadcrumbList, descriptions de 132-156 caracteres; 301/410 heredados. Críticos: ninguno.
- Vigilancia portada: falla de madrugada (22/11 02:02 y 23/11 02:28 UTC) por falta de noticia de menos de 3 h; de día, correcta.
- `build.py --check`: 767 artículos válidos, 0 errores. Tareas: jefe de redacción y vigilante SUCCEEDED (22/11 21:06 y 21:42 Madrid).
- `site:newtimes.news` y "NewTimes.news" (buscador de la herramienta, no Google): ningún resultado propio.
- No disponible: WebFetch (no está en las herramientas de esta ejecución; sustituido por el workflow), el sitemap desde este entorno (proxy 403), Search Console, analítica.

**Cambios** (7be4f31) 🛠
- `redaccion/ENCARGOS.md`: el jefe da siempre dos dominios admitidos distintos (antes bastaba una agencia, lo que ya no publica ni indexa) y no pide atribuciones a medios; criterios de crecimiento con datos de esta semana.
- `redaccion/seo_salud.py`: línea «Indexables» por edición, con el mismo criterio que `build.es_indexable` (probado: ES 16 en 24 h y 28 en 7 d; EN 14 y 31). Se verá en `docs/salud-seo.md` esta noche.

**Problemas**
- El SEO ha pasado de volumen a calidad: 88 % del archivo ES fuera del índice. Es coherente con la política de AdSense, pero el crecimiento orgánico depende ahora de producir cada día suficientes noticias indexables y de análisis originales.
- Una semana más sin Search Console: no hay ningún dato de impresiones ni de indexación real.
- Los textos no nombran medios en el cuerpo: las fuentes siguen enlazadas al final, pero conviene vigilar que las citas y discrepancias se atribuyan a personas u organismos concretos para no perder transparencia (requisito de Google News).
- La auditoría programada del lunes no se ejecutó (posible efecto de la reescritura del historial); vigilar el próximo lunes.

### Revisión 6 · 16/11/2026 09:15 (semanal, programada)
**Datos verificados**
- Ritmo (seo_salud.py --dias 7, contenido del repositorio): ES 39 noticias en 24 h y 247 en 7 días (objetivo 14/día); EN 20 en 24 h y 125 en 7 días (objetivo 8/día). Por día 10-15/11: ES 42, 30, 45, 42, 31, 39; EN 18, 21, 14, 18, 21, 19. Mayor hueco diurno: 1,8 h ES y 3,0 h EN (el informe anterior daba 9-10 h porque contaba la noche: corregido).
- Secciones (7 d) ES: internacional 52, España 41, deportes 39, sociedad 36, economía 24, ciencia-salud 20, cultura 19, tecnología 16. EN: world 37, sport 18, science-health 15, business 14, spain 13, culture 11, society 11, technology 6.
- Titulares: mediana ES 79 caracteres (209 de 247 pasan de 70), EN 71. Objetivo 60-90 cumplido en mediana.
- Fuentes ES: europapress.es 183, bbc.co.uk 50, theguardian.com 35, elpais.com 30; Infobae ya no aparece. Una sola fuente: 198 de 247 (ES) y 100 de 125 (EN). Con documento original oficial o científico: 0 de 372.
- Encargos 10-16/11: unos 114 encargados (suma de los commits «Encargos»), 59 descartados (33 verificación, 17 cifras sin fuente, 5 el agente, 3 sin texto, 1 YAML); `pendientes/` vacío.
- **Producción, por primera vez desde la revisión 2** (workflow «Auditoría producción», ejecución 43829046561, 08:10 UTC): robots.txt con los 3 sitemaps; ads.txt 200; sitemap.xml 778 URLs (197 /en/, 141 /tema/, 37 sin lastmod); sitemap-noticias ES 68 URLs (última hace 1,8 h) y EN 42 (hace 0,6 h); portadas ES y EN 200, 11 KB con gzip, canonical, hreflang es/en/x-default, NewsMediaOrganization y WebSite, sin h1; cabeceras cache-control 60 s, HSTS, nosniff, CSP y referrer-policy; 3 noticias recientes con NewsArticle (autor, fechas, 3 imágenes) y BreadcrumbList, descriptions de 161-178 caracteres; `/categoria/espana/` 301 a la portada y `/noticias/…` 410, es decir, el instalador ya está aplicado. Vigilancia portada: 21 ejecuciones desde el 10/11, todas correctas.
- `build.py --check`: 513 artículos válidos, 0 errores. Tareas (list_triggers): jefe de redacción y vigilante SUCCEEDED en su último disparo (15/11 21:06 y 19:12 Madrid).
- `site:newtimes.news` y "NewTimes.news" (buscador de la herramienta, no Google): ningún resultado propio.
- No disponible: WebFetch a newtimes.news (permiso no respondido en ejecución desatendida, tercera vez), red saliente del entorno (no se pudieron probar nuevos RSS), Search Console, analítica.

**Cambios**
- 6137899 🛠: el redactor del servidor añade como fuente el documento oficial o científico que la fuente enlaza en su texto (INE, BOE, Banco de España, OMS, revistas…), solo si es una página concreta y legible, y el agente solo puede usarlo para datos del mismo hecho (probado con HTML simulado: ignora menús, pies y PDF); GUIA.md y GUIDE.md lo piden. `seo_salud.py` mide «Con documento original» y no cuenta la noche como hueco. Nueva `redaccion/auditoria_produccion.py` y workflow semanal (lunes 6:20 UTC) y bajo demanda ✅ (ejecutado con éxito). h1 accesible en las portadas ES y EN (construcción local revisada; en producción todavía sin h1 a las 08:10 UTC, pendiente del siguiente despliegue).
- afe44bf ✅ en el repositorio: criterios de crecimiento para el jefe de redacción en ENCARGOS.md (fuente original, Tecnolog-IA, temas de servicio, seguimiento de temas con página propia).

**Problemas**
- Rigor percibido: 80 % de noticias con una sola fuente y ninguna con el documento original. Para Google News y E-E-A-T es hoy la mayor debilidad del contenido.
- La mitad de los encargos del jefe se descartan: gasto de plan y de API sin noticia.
- Segunda imagen de relleno en algunas noticias.
- Sin Search Console ni Publisher Center, el volumen alcanzado no se puede convertir en datos ni en presencia en Google News.

### Revisión 5 · 09/11/2026 22:00 (manual, a petición de JM)
**Datos verificados**
- Producción legible por WebFetch (portada al día: última noticia 18:11 del 09/11; title y description correctos; Open Graph, canonical, robots con max-image-preview y selector de edición). En construcción local: NewsMediaOrganization, WebSite, NewsArticle, BreadcrumbList e hreflang presentes; `sameAs` vacío.
- Ritmo (redaccion/seo_salud.py): ES 15 noticias en 24 h, mayor hueco entre 7 y 23 h de 10,3 h (no hubo publicación entre las 18:11 y las 22:00 pese al turno de las 20:05); EN 11 en 24 h. Secciones ES (7 d): internacional 17, economía 11, España 10, deportes 7, sociedad 7, tecnología 6, ciencia-salud 6, cultura 4.
- Titulares ES: mediana 100 caracteres y 68 de 68 por encima de 70 (EN: mediana 63). Causa probable de títulos cortados en Google.
- Fuentes ES (7 d): infobae.com sigue en cabeza (72 enlaces de 68 noticias), seguido de eldiario.es 17 y aljazeera.com 10; Europa Press solo 9. 10 de 68 noticias con una sola fuente; EN 8 de 11.
- `build.py --check`: 157 artículos válidos, 0 errores.

**Cambios** (commits c7157fe y 723610f) 🛠 pendiente de verificar en producción
- Redacción: jefe a 5 turnos, titulares a 5 al día con filtro de legibilidad, autónomo ES horario a las :20, sobremuestreo de candidatas (detalle en `redaccion/ENCARGOS.md`).
- Secciones: título y descripción propios por sección y edición (antes «Economía | NewTimes.news» y una descripción genérica); las páginas 2+ añaden el número de página a ambos.
- Noticias: `keywords`, `wordCount` e `isAccessibleForFree` en NewsArticle; `article:modified_time` y `article:tag` en Open Graph.
- GUIA.md: titular entre 60 y 90 caracteres (máximo 100).
- `redaccion/seo_salud.py` y `newtimes-salud.timer`: informe diario sin API en `docs/salud-seo.md` (requiere reejecutar `instalar-redactor.sh`).

**Cadencia de gestión decidida**
- Diaria, gratuita (VPS, 23:30): `docs/salud-seo.md`.
- Semanal, Claude (lunes 8:58): revisión completa con prompt ampliado (frescura, Google News, titulares, secciones, oportunidades de tráfico).
- No se añade tarea diaria de Claude: con Search Console parado no habría datos nuevos que justifiquen el gasto de plan.

**Problemas**
- Infobae sigue siendo la fuente enlazada principal (reproducción de EFE/Europa Press): los encargos y el redactor deben enlazar la agencia original.
- Sin Search Console no hay medición real; es el mayor freno para decidir con datos.
- El hueco de la tarde-noche del 09/11 debería cerrarse con el nuevo horario; comprobar en la próxima revisión.

### Revisión 4 · 09/11/2026 09:30
**Cambios desde la revisión 3** (git log, 44 commits en 8 días): la redacción pasa a encargos; instalado el redactor del servidor (primer commit `[servidor]` el 08/11 23:10 UTC, noticia del ANC); titulares y temporizadores en el VPS; jefe de redacción a dos turnos (9:06 y 18:06) con Sonnet; vigilante una vez al día.

**Datos verificados**
- Volumen ES (recientes.py 168): 63 noticias antes de retirar duplicados, 60 después. Por día: 06/11 49, 07/11 3, 08/11 10, 09/11 1. Secciones: internacional 15, economía 10, España 9, deportes 7, sociedad 7, ciencia-salud 6, tecnología 5, cultura 4.
- Edición EN: 7 noticias en total, 3 esta semana (00:35–01:35 del 09/11, ya desde el VPS). Fuentes Guardian, Al Jazeera, BBC; una de ellas con una sola fuente, atribuida en todo el texto.
- Fuentes ES: 228 enlaces; infobae.com 76 (33 %), eldiario.es 19, aljazeera.com 10, pbs.org 5, unitel.bo 4, diariosigloxxi.com 4. Mediana 534 palabras, mínimo 290. Todas con imagen y firma de agente.
- Titulares ES: mediana 101 caracteres, máximo 112, 4 por encima de 110.
- `build.py --check`: 141 artículos válidos, 0 errores (tras los cambios). Encargos: `pendientes/` y `descartados/` vacíos.
- Tareas (list_triggers): jefe y vigilante SUCCEEDED, últimos disparos el 08/11 a las 21:41 y 21:47 UTC. El historial no recoge por qué el 07/11 hubo solo 3 noticias.
- Construcción local: 270 URLs en sitemap.xml (antes de retirar), 14 en sitemap-noticias, 3 en /en/; canonical, og, NewsArticle y BreadcrumbList presentes; 510 temas, 66 indexables.
- Móvil local (Playwright, 390 px, sin AdSense ni red real): sin desbordamiento horizontal, CLS 0, 8-9 peticiones; portada 287 KB sin comprimir.
- `site:newtimes.news` y "NewTimes.news" (buscador de la herramienta, no Google): ningún resultado propio.
- Producción: **no verificada**. WebFetch rechazó robots.txt, sitemaps, ads.txt y portada (permiso no respondido en ejecución desatendida); no se usó otro método. Tampoco se pudo revisar la licencia de las imágenes publicadas: Commons no responde desde el entorno.

**Cambios** ✅ en el repositorio · 🛠 pendiente de verificar en producción
- a6a2f75: retirados 3 duplicados del 06/11 (Bruna, Cumbre Iberoamericana, UCO/Koldo), manteniendo las versiones con fuentes originales; `build.py --check` rechaza titular y entradilla muy parecidos en la misma sección y 24 h (probado: detecta el par de la Cumbre, ninguno de los 141 restantes). 301 preparados en nginx-antiguas.conf (requieren el instalador; mientras, 404).
- 4e41be4: relacionadas por etiquetas poco frecuentes, también entre secciones (revisado el HTML en 3 noticias); fuentes WOFF2 con WOFF de respaldo, 206 → 163 KB (comprobado que el navegador solo descarga las WOFF2); «Cómo trabajamos» y «How we work» explican la verificación automática y que no hay revisión humana previa de cada noticia; GUIA.md pide el hecho principal en los primeros 70 caracteres del titular.

**Problemas**
- Redactor autónomo: sin commits entre 01:36 y 08:50 del 09/11 aunque había turnos ES a las 07:05 y EN a las 04:35, 07:35 y 08:35 (Madrid). Puede ser falta de temas o un fallo: solo se ve en journalctl.
- Sin Search Console ni acceso a producción no hay ninguna medición de resultados.
- Marca invisible en el buscador disponible; `sameAs` vacío.
- Ritmo irregular entre el 06/11 y el 08/11.

### Revisión 3 · 06/11/2026 07:40
**Cambios desde la revisión 2** (git log): ~20 commits de redacción el 31/10–01/11, botones de compartir (Threads, Instagram, TikTok), carrusel de portada; **ningún commit entre el 01/11 09:13 y el 06/11 07:30 (hora de Madrid)**. Hoy, a las 07:32, el vigilante hizo una edición de recuperación (840000d, 4 noticias) y a la vez el jefe de redacción publicó 4 (7d6effb); una pieza duplicada del caso Koldo se retiró (ccdc5ca).

**Datos verificados**
- Hueco de publicación: 4 días y 22 h sin noticias (git log). En ese tiempo sitemap-noticias.xml quedó vacío (la construcción local sin noticias de 48 h genera `<urlset>` vacío) y la portada se quedó en el 01/11.
- Tareas (list_triggers): jefe de redacción, vigilante y esta revisión se dispararon todas a las 06:22 del 06/11 y figuran actualizadas a esa hora; la de TikTok terminó el 05/11 en 3 segundos. No hay registro de las ejecuciones intermedias, así que la causa del hueco no se puede demostrar desde aquí.
- `site:newtimes.news` y "NewTimes.news" (buscador de la herramienta, no Google): ningún resultado propio; dominan Phoenix/Miami New Times y New Times (Ruanda).
- Producción: **no verificada**. WebFetch rechazó todas las URLs de newtimes.news (permiso no concedido en una ejecución desatendida); no se usó otro método.
- Volumen (recientes.py 168, antes de la recuperación): 74 noticias; internacional 17, deportes 12, España 11, economía 10, sociedad 9, tecnología 5, cultura 5, ciencia-salud 5. Por día: 30/10 19, 31/10 46, 01/11 9, 02–05/11 0.
- Fuentes de esas 74 noticias: 255 enlaces; infobae.com 96 (37 %), eldiario.es 12, unitel.bo 12, aljazeera.com 9, yahoo 9, diariosigloxxi.com 4. Mediana 511 palabras, mínimo 233. Todas con imagen y firma de agente (el check exige agente correcto por sección).
- `build.py --check`: 85 artículos válidos, 0 errores (tras la recuperación). Construcción local: canonical, og, NewsArticle con datePublished/dateModified y RSS presentes.

**Cambios (commit 92fcd44)** ✅ en el repositorio
- `build.py --check` avisa, sin bloquear, cuando una noticia de las últimas 6 h enlaza una reproducción (infobae.com, yahoo.com, msn.com, unitel.bo, diariosigloxxi.com) y remite al apartado 2 de GUIA.md. Probado con una noticia de prueba con fecha actual (dos avisos, 0 errores) y retirada antes del commit.

**Problemas**
- Hueco de casi 5 días: el problema más grave del periodo; para Google News la regularidad pesa más que cualquier ajuste técnico.
- Vigilante y jefe de redacción pueden publicar a la vez (duplicado de hoy).
- Infobae sigue siendo la fuente principal; el redactor del servidor no está activo.
- Sin acceso a producción ni a Search Console, no hay medición.

### Revisión 2 · 31/10/2026 21:40
**Cambios desde la revisión 1** (git log): 50 commits; edición en inglés `/en/` con 4 noticias (c014a77), redactor automático en el servidor con la API de Claude (d095676, requiere instalación en el VPS), menú fijo, reglas de rigor (duplicados, datos solo si están en las fuentes), retirada de una noticia duplicada.

**Datos verificados**
- `site:newtimes.news` y "NewTimes.news" (buscador de la herramienta, no Google): ningún resultado propio; dominan Phoenix/Miami New Times. Sin Search Console no hay dato de indexación real.
- Producción (WebFetch con `?c=`): robots.txt con sitemap.xml + sitemap-noticias.xml + /en/sitemap-noticias.xml; sitemap-noticias con 62 URLs de las últimas 48 h, todas `es`; sitemap.xml con 140 URLs (26 de `/en/`, 21 `/tema/`), algunas sin lastmod; ads.txt correcto; portada al día (última noticia 21:11, 43 noticias del día, enlace "English edition").
- Noticias revisadas: Jamenei (ES, Juan de la Torre, 4 fuentes, foto CC BY 4.0) y Blocus (EN, Álvaro Luna, 5 fuentes, foto CC BY 2.0). Firma de agente y nota de IA presentes.
- Volumen (recientes.py 168): 62 noticias en 2 días; internacional 14, España 10, economía 9, deportes 9, sociedad 8, tecnología 4, cultura 4, ciencia-salud 4. En las últimas 12 h, Tecnolog-IA 0.
- Fuentes de las 62 noticias: 210 enlaces; infobae.com 81 (39 %, reproducciones de EFE/Europa Press), unitel.bo 11, yahoo 7, y varios dominios fuera de la lista de GUIA.md (diariosigloxxi, 1027wbow, mdjonline…). Mediana 514 palabras, mínimo 322.
- Tareas: jefe de redacción horario, último turno 31/10 21:06 (Madrid) SUCCEEDED; vigilante 21:12 SUCCEEDED. `build.py --check`: 66 artículos válidos, 0 errores.
- No disponible: Search Console, analítica, PageSpeed/CrUX, estado del redactor del servidor en el VPS.

**Cambios (commit 968090c)** 🛠
- hreflang es/en/x-default en portadas de sección (página 1), equipo y fichas de agente (antes solo en la portada). Las noticias no llevan hreflang porque cada edición escribe las suyas.
- NewsArticle: `author.url` apunta a la ficha del agente (`/equipo/<slug>/`, `/en/team/<slug>/`) en vez de a "Cómo trabajamos".
- sitemap.xml: lastmod en fichas de agente (última noticia firmada) y en la página de equipo.
- Validado con `build.py --check` y construcción local revisando el HTML generado; pendiente de verificar en producción.

**Problemas**
- Dependencia de reproducciones (Infobae, Unitel, Yahoo) como fuente enlazada: resta autoridad y algunos dominios no están en la lista de GUIA.md.
- Desequilibrio de secciones (tecnología, cultura y ciencia infrarrepresentadas).
- Marca invisible en buscadores; sin Search Console no se puede medir.
- Riesgo de duplicados entre el redactor del servidor y la tarea horaria si ambos están activos.

### Revisión 1 · 30/10/2026 18:55
**Datos verificados**
- `site:newtimes.news`: Google tiene indexadas URLs de la web anterior (`/noticias/<id>/...`, `/es/noticias/...`). Ninguna URL de la web nueva aún.
- Búsqueda "newtimes.news": ningún resultado propio; la marca compite con New Times (Ruanda), Miami/Phoenix New Times.
- Producción: robots.txt con los dos sitemaps; sitemap-noticias válido con 6 noticias; ads.txt correcto; botón Directo, bloque de publicidad y "Configurar cookies" presentes.
- Medición local (aproximada, sin AdSense ni red real): portada móvil 32 KB propios/12 peticiones, noticia 74 KB/8, CLS 0,000.
- No disponible: PageSpeed Insights (API inaccesible desde el entorno), cabeceras HTTP reales, Search Console, analítica.

**Cambios (commit 269d2f4)** 🛠
- Páginas `/tema/<etiqueta>/` enlazadas desde cada noticia; noindex si tienen menos de 3 noticias.
- BreadcrumbList en noticias; NewsMediaOrganization y WebSite en portada.
- `robots: max-image-preview:large` y `fetchpriority="high"` en la imagen principal.
- sitemap.xml con `lastmod`.
- IndexNow tras cada construcción en el servidor.
- nginx: 301 de `/categoria/*` a secciones; 410 para noticias de la web anterior (requiere reejecutar el instalador).

## Datos que faltan para medir
- Search Console (ES y EN): impresiones, clics, CTR, posición, cobertura, Discover, Google News.
- Analítica de visitas: ninguna instalada (opción sin cookies: Plausible/Umami en el VPS).
- AdSense: aprobación, RPM, ingresos.
- Core Web Vitals reales (CrUX), cuando haya tráfico; PageSpeed no accesible desde el entorno de revisión (se podría añadir a la auditoría de GitHub Actions con la API pública de PageSpeed).
- Registro del redactor del VPS (`journalctl`), gasto real de API acumulado y coste de los encargos descartados (97 en la semana).
- Qué parte de las noticias publicadas viene de encargos del jefe y cuál del redactor autónomo (los commits no lo distinguen).
- Estado de los feeds nuevos (BBC Education, NPR Arts): `python3 redaccion/servidor/redactor.py --feeds` en el VPS.
- Licencias de las imágenes en producción (Commons no responde desde el entorno de revisión).
- Enlaces entrantes (no hay herramienta de backlinks disponible).
- Impresiones y clics de las noticias indexables frente a las noindex (solo con Search Console).
- Originalidad de los textos EN frente a sus fuentes (necesario para decidir la pausa).
- Ya resuelto (14/12): WebFetch funciona en la revisión programada. Falta: causa de la caída de la fuente original (comparar `fuente original enlazada` en `journalctl -u newtimes-redactor` antes y después del 08/12).
- Ya resuelto: la auditoría programada sí corre, con retraso de horas (se adelanta al domingo); el turno de las 21:06 dispara.

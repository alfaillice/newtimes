# Seguimiento diario del plan AdSense

Lo escribe cada mañana la tarea «AdSense: seguimiento diario de NewTimes». Un bloque por día, el más reciente arriba.
Criterio para pedir la revisión: 3-4 semanas estables con >90 % de noticias nuevas con Claves y ≥3 medios, y la mayoría del archivo ampliado e indexable.

## 2026-12-18

**La ampliación EN sigue sin correr (0 de 40) y ya se sabe por qué: la pasada ES gasta las 100 búsquedas del tope diario y la EN arranca con el tope agotado.** El resto mejora: ES amplía 9 (ayer 7) y las noticias nuevas cumplen todo al 86 % en ES y EN (ayer 85 % y 80 %).

- Archivo ES: 1206 noticias, 746 indexables (61,9 %, ayer 61,0 %), 460 sin indexar (321 cortas <300 palabras, 376 con un solo medio, 2 en la lista temporal; se solapan).
- Archivo EN: 338 noticias, 298 indexables (88,2 %, ayer 88,0 %), 40 sin indexar (14 cortas, 29 de un solo medio, 0 en la lista temporal; igual que ayer).
- Últimas 24 h (hasta las 10:14): ES 28 noticias, 27 con Claves, media 3,5 medios y 636 palabras, 24 cumplen todo (86 %). EN 14, 13 con Key points, 3,1 medios y 608 palabras, 12 cumplen todo (86 %). La ventana se solapa con la de ayer, que se midió a las 04:00.
- No cumplen por extensión (<450, todas indexables): ue-abre-dos-ultimos-grupos 436, burnham-propone-abolir-lores 318, telefonica-cierra-venta-mexico 399, netflix-wins-us-rights 411 (EN). Son las mismas de ayer: no hay fallos nuevos.
- Curiosidades sigue sin reglas: poyais (ES 417 y EN 408) sin Claves y con 1 medio, sin indexar. Es la única que falla en Claves o medios.
- Ampliación (b05a6bc6, 05:21): 9 ES ampliadas, las 9 indexables ahora (6 con 3 medios y 3 con 2; lluvias-persistentes queda en 449 palabras).
- Por qué no rinde más (journalctl): tope de 100 búsquedas agotado a las 05:21 (≈1,35 $); desde ahí todas las ES salen «sin fuentes suficientes». Siguen los 403 de El País y The Objective y un descarte de la verificación. La pasada EN listó 40, probó una (poyais, fuente YouTube) sin búsqueda y gastó 0 tokens.
- Foto de Feijóo: ya no se comprueba 42e7dc59b0e213db (vetada por licencia en el PR #26) y no sale en ninguna página. El retrato CC0 de Commons «Alberto Núñez Feijóo 2025a (cropped)» sale en 13 noticias (ayer 12), p. ej. es/11-20 hierro y mando único, es/11-15 derogar, es/11-13 nacionalidad. El logo vetado d21cc98075cc9802 no aparece.

**Siguiente acción:** repartir el tope de búsquedas entre ES y EN (o dar a EN su propio tope) para que la pasada EN amplíe; exigir 450 palabras al redactor y Claves y ≥3 medios a Curiosidades. Criterio de AdSense: día 3 de la racha (95 % de noticias nuevas con Claves y ≥3 medios); el archivo aún no está mayoritariamente ampliado (500 sin indexar, ayer 509).

## 2026-12-17

**La ampliación rinde menos: 7 noticias (ayer 15), todas ES, y EN sigue sin procesarse (39 pendientes, 0 intentos). EN suma 1 noticia sin indexar (40, ayer 39).** Las noticias nuevas mejoran: ES 85 % y EN 80 % cumplen todo (ayer 56 % y 27 %). Medido el 18/12 a las 04:00 (la pasada del 17 se cortó).

- Archivo ES: 1202 noticias, 733 indexables (61,0 %, ayer 58,7 %), 469 sin indexar (323 cortas <300 palabras, 385 con un solo medio, 2 en la lista temporal; se solapan).
- Archivo EN: 334 noticias, 294 indexables (88,0 %, ayer 87,8 %), 40 sin indexar (14 cortas, 29 de un solo medio, 0 en la lista temporal).
- Últimas 24 h: ES 26 noticias, 25 con Claves, media 3,6 medios y 643 palabras, 22 cumplen todo (85 %). EN 10, 9 con Key points, 3,1 medios y 612 palabras, 8 cumplen todo (80 %).
- No cumplen por extensión (<450, todas indexables): ue-abre-dos-ultimos-grupos 436, burnham-propone-abolir-lores 318, telefonica-cierra-venta-mexico 399, netflix-wins-us-rights 411 (EN).
- Curiosidades sigue sin reglas: poyais (ES 417 y EN 408 palabras) sin Claves y con 1 medio, ambas sin indexar.
- Ampliación (d8b8a22, 05:12): 7 ES ampliadas, las 7 indexables ahora (6 con 3 medios; davidovich-copa-davis 2 medios y 370 palabras; subida-smi 447).
- Por qué no rinde más (journalctl): el tope de 100 búsquedas se agotó otra vez (≈1,32 $), 25 «sin fuentes suficientes», 30 lecturas con 403 y 4 rechazos de la verificación. La pasada EN listó 39 noticias y no gastó ni un token.
- Foto de Feijóo: la foto de Expansión (/img/n/42e7dc59b0e213db) ya no sale en ninguna página, a propósito: el PR #26 (16/12) la vetó por falta de licencia y la cambió por el retrato CC0 de Commons «Alberto Núñez Feijóo 2025a (cropped)». Sale en 12 noticias que lo nombran (p. ej. es/12-06 acuerdo con Vox, es/12-14 Alma Ezcurra, es/11-10 renta activación). El logo vetado d21cc98075cc9802 no aparece.

**Siguiente acción:** arreglar la pasada EN de `--ampliar` (no hace nada), subir el tope de búsquedas o repartirlo entre ES y EN, exigir 450 palabras al redactor y aplicar Claves y ≥3 medios a Curiosidades. Desde mañana, comprobar la foto nueva de Feijóo en vez de 42e7dc59b0e213db. Criterio de AdSense: día 2 de la racha (94 % de noticias nuevas con Claves y ≥3 medios); el archivo aún no está mayoritariamente ampliado (509 sin indexar).

## 2026-12-16

**El PR #19 funciona: la ampliación sube a 15 noticias de 61 intentadas (ayer 2 de 79) y todas las noticias nuevas desde el PR llevan Claves y ≥3 medios.** Lo único que empeora: EN suma 1 noticia sin indexar (europe-takes-260m, 162 palabras).

- Archivo ES: 1150 noticias, 675 indexables (58,7 %, ayer 56,1 %), 475 sin indexar (325 cortas <300 palabras, 391 con un solo medio, 2 en la lista temporal; se solapan).
- Archivo EN: 319 noticias, 280 indexables (87,8 %, ayer 87,7 %), 39 sin indexar (14 cortas, 28 de un solo medio, 0 en la lista temporal; ayer 38).
- Últimas 24 h: ES 36 noticias, 36 con Claves, media 3,0 medios y 647 palabras, 20 cumplen todo (56 %, ayer 56 %). EN 11, 11 con Key points, 2,5 medios y 569 palabras, 3 cumplen todo (27 %, ayer 21 %).
- Desde el PR #19 (15/12, 19:30): ES 15 noticias, 15 con ≥3 medios, 13 cumplen todo. EN 3, 3 con ≥3 medios, 2 cumplen todo. Las de 2 medios de las 24 h son todas anteriores al PR.
- Ahora el fallo es la extensión: constitucional-suspende-ley-concebido 383, lamine-yamal-250-millones 400, audiencia-nacional-condena-fernandez-diaz 393, nuek-minsait 441 (indexables, pero bajo 450) y europe-takes-260m-astronaut 162 (EN, sin indexar).
- Ampliación (fa6248a, 05:19): 15 ES ampliadas, las 15 indexables ahora (10 con ≥3 medios, 5 con 2; una, dos-aviones-jfk, queda en 391 palabras). EN: 1 intento, 0 ampliadas.
- Por qué no rinde más (journalctl, 61 intentos): 27 «sin fuentes suficientes», 19 descartadas por la verificación (3 por nombrar a El País en el texto), 38 lecturas con 403 (sobre todo El País) y el tope de 100 búsquedas web se agotó (8 noticias sin búsqueda). Coste de la pasada ≈ 1,34 $.
- Al ritmo de hoy (15 al día) el archivo sin indexar (514) tardaría unas 5 semanas, frente a casi 9 meses ayer.
- Foto de Feijóo: correcta. /img/n/42e7dc59b0e213db-1200.jpg sale en es/11-10 renta activación, es/12-14 Alma Ezcurra, en/12-01 govern all Spaniards y en las demás páginas que lo nombran. El logo vetado d21cc98075cc9802 no aparece en ninguna página.

**Siguiente acción:** pedir a los redactores el mínimo de 450 palabras antes de publicar (hoy solo exige medios), que la ampliación procese también EN (39 pendientes, solo 1 intento) y no lea El País (403). Valorar subir el tope de búsquedas de `--ampliar`. Criterio de AdSense: aún no se cumple (día 3; primer día con 100 % de noticias nuevas con Claves y ≥3 medios).

## 2026-12-15

**La ampliación empeora: 2 noticias de 79 intentadas (ayer 4 de 80). Al ritmo actual el archivo sin indexar (527) tardaría casi 9 meses.** Las noticias nuevas mejoran mucho: Claves en el 100 %, pero solo el 46 % llega a ≥3 medios + ≥450 palabras.

- Archivo ES: 1114 noticias, 625 indexables (56,1 %, ayer 54,7 %), 489 sin indexar (331 cortas <300 palabras, 405 con un solo medio, 2 en la lista temporal; se solapan).
- Archivo EN: 308 noticias, 270 indexables (87,7 %, ayer 86,7 %), 38 sin indexar (13 cortas, 28 de un solo medio, 0 en la lista temporal).
- Últimas 24 h: ES 32 noticias, 32 con Claves, media 2,9 medios y 682 palabras, 18 cumplen todo (56 %, ayer 19 %). EN 14, 14 con Key points, 2,3 medios y 642 palabras, 3 cumplen todo (21 %, ayer 16 %).
- El fallo que queda es casi solo el de medios: 24 de las 25 que no cumplen se quedan en 2 medios (ES 14, EN 10; EN sobre todo juan-de-la-torre, 5 de 8). Además 3 ES y 2 EN bajan de 450 palabras (p. ej. reino-unido-atribuye-rusia-ciberataque 397, muere-estudiante-vigo-avalancha 386, australian-open 300, brussels-clears-france 423).
- No hubo Curiosidades en 24 h: el canal de YouTube da 503 y el flujo escribe 0 (07:17 y 14:17 UTC de ayer y hoy). Por eso no aparece el problema de ayer con jose-asensio.
- Ampliación (d4bbeb2 y 89984e1, 03:50-03:55 UTC): miley-cyrus-casa-baterista (550 palabras) e india-moves-expand-parliament (698). Ambas con 2 medios: pasan a indexables, pero no llegan a los 3.
- Por qué no rinde (journalctl, 79 intentos): 65 «sin fuentes suficientes» (la búsqueda solo halla 1 medio; en EN casi todas son Curiosidades con fuente YouTube ilegible, y El País da 403), 9 «el agente descarta el tema» por «no hay hechos nuevos de las últimas horas», 3 rechazadas por la verificación. El arreglo pedido ayer no está hecho.
- Foto de Feijóo: correcta. /img/n/42e7dc59b0e213db-1200.jpg sale en es/11-10 renta activación (portada), es/12-14 Alma Ezcurra (en el cuerpo, la portada es un gráfico) y en/12-01 govern all Spaniards. El logo vetado d21cc98075cc9802 no aparece en ninguna página.

**Siguiente acción:** arreglar `--ampliar` (quitar el descarte por «sin hechos nuevos», buscar más allá del primer medio y no depender de YouTube ni de El País) y exigir el 3.er medio en Redacción/Newsroom antes de publicar. Criterio de AdSense: aún no se cumple (día 2).

## 2026-12-14

**La ampliación corre pero apenas rinde: 4 noticias de 80 intentadas (ES 4/30, EN 0/10 y 0/38 en la segunda pasada). Solo el 18 % de las noticias nuevas cumple Claves + ≥3 medios + ≥450 palabras.** Es el primer día: no hay día anterior con el que comparar.

- Archivo ES: 1082 noticias, 592 indexables (54,7 %), 490 sin indexar (332 cortas <300 palabras, 405 con un solo medio, 2 en la lista temporal; se solapan).
- Archivo EN: 294 noticias, 255 indexables (86,7 %), 39 sin indexar (14 cortas, 28 de un solo medio, 0 en la lista temporal).
- Últimas 24 h: ES 27 noticias, 9 con Claves, media 2,4 medios y 488 palabras, 5 cumplen todo (19 %). EN 19, 8 con Key points, 2,2 medios y 540 palabras, 3 cumplen todo (16 %).
- Desde que entró el PR #17 (13/12, 22:33): ES 12 noticias, 9 con Claves, 5 con ≥3 medios, 10 con ≥450 palabras. EN 11 noticias, 8 con Key points, 3 con ≥3 medios, 8 con ≥450.
- Las 6 que no llevan Claves desde el PR #17 son todas de Curiosidades (jose-asensio, 3 ES + 3 EN): ese flujo no aplica las reglas nuevas (sin Claves, 1-2 medios, 358-485 palabras; Baler queda sin indexar con 1 medio).
- Redacción, Encargos y Newsroom ya ponen Claves en el 100 %, pero la mitad se queda en 2 medios (p. ej. seis-militares-mueren-ataque-drones, aemet-preve-nieblas, ue-aplaza-debate-sanciones, kuwait-reports-drone, instagram-facebook-whatsapp).
- Ampliación (commit a11ad92c, 04:00): 4 ampliadas, las 4 ES y las 4 indexables (iran-atribuye-fuego-amigo, beatriz-corredor, decenas-migrantes-asilo, jensen-huang). 3 de 4 siguen con 2 medios y una con 386 palabras.
- Por qué no rinde (journalctl, 80 intentos): 46 «sin fuentes suficientes» (la búsqueda solo halla 1 medio; en EN casi todas son Curiosidades cuya fuente es YouTube y no se puede leer), 21 «el agente descarta el tema» por «no hay hechos nuevos de las últimas horas» (aplica el filtro de actualidad de las noticias nuevas a una ampliación), 7 rechazadas por la verificación y 2 con texto demasiado corto.
- Al ritmo de hoy (4 al día) el archivo sin indexar (529) tardaría más de 4 meses.
- Foto de Feijóo: correcta. /img/n/42e7dc59b0e213db-1200.jpg sale en las 3 páginas donde build la pone (es/11-10 renta activación, es/12-13 equipo negociador, en/12-01 govern all Spaniards). El logo vetado d21cc98075cc9802 no aparece en ninguna página. Otras 2 que buscan a Feijóo usan una foto de la fuente (Europa Press) porque build no repite una misma imagen en dos noticias; es lo previsto.

**Siguiente acción:** quitar en `--ampliar` el descarte por «sin hechos nuevos», buscar medios para Curiosidades sin depender de YouTube y que el flujo de Curiosidades aplique Claves y ≥3 medios. Hasta arreglarlo, el criterio de AdSense no avanza.

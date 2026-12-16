# Auditoría de licencias de imágenes y vídeos (16/12/2026)

Orden de Jose (16/12/2026): auditar todas las imágenes y vídeos publicados y reemplazar los que no
tengan la licencia acreditada; para los que falten, una viñeta estilo cómic como marca de NewTimes.

## Qué se revisó

Todas las páginas de noticia construidas en el VPS (`/srv/newtimes/public`, ES y EN), leyendo el
crédito de cada foto y de cada vídeo corto. Script: `redaccion/servidor/auditar_imagenes.py`
(se puede repetir: `python3 redaccion/servidor/auditar_imagenes.py /srv/newtimes/public`).
Detalle pieza a pieza de lo no acreditado: `docs/auditoria-imagenes-2026-12.csv`.

| Piezas | Cuántas | Veredicto |
|---|---:|---|
| Noticias revisadas | 1.495 | |
| Fotos revisadas | 2.804 (2.540 distintas) | |
| Commons con licencia libre (CC0, CC BY, CC BY-SA, dominio público) | 1.914 | Acreditadas. 22 llevan «autor desconocido», que es lo que dice Commons. |
| Fotograma del vídeo de YouTube insertado | 103 | Se mantienen: son la portada del reproductor del vídeo que se inserta. |
| **Foto del medio fuente** («imagen de la fuente», og:image) | **714** | **No acreditadas.** Retiradas. |
| **URL pegada sin autor ni licencia** (panel) | **67** | **No acreditadas.** Retiradas. |
| **Foto de Feijóo de Expansión** (foto fija) | **3** | **No acreditada.** Sustituida por retrato CC0 del PP en Commons. |
| Subidas marcadas «propia» cuyo nombre indica que vienen de otra web | 3 | Dudosas. Retiradas de sus noticias hasta que Jose confirme (aula, GTA VI, Halifax 1917). |
| Vídeos cortos revisados | 54 | |
| **Vídeos con fotos de las fuentes** | **43** | **No acreditados.** Se rehacen con fotos libres o se retiran. |
| Vídeos solo con fotos libres | 11 | Acreditados. |
| Banners de sección de la portada | 9 | Los créditos se habían borrado (`creditos.json` vacío) y 3 fotos no tenían origen conocido: 5 se han vuelto a sacar de su archivo de Commons y los 9 llevan crédito visible. |

En total, **784 fotos (774 distintas) en 654 noticias** y **43 vídeos** no tenían la licencia
acreditada. En 237 noticias la afectada era la foto principal.

## Qué se ha cambiado (PR de esta auditoría)

1. **build.py** ya no publica la foto de los medios fuente ni ninguna imagen descargada de otra web
   sin autor y una licencia de la lista (`imagen_acreditada`). La imagen se sustituye sola: primero la
   siguiente foto libre de la noticia (Commons) y, si no hay, la **viñeta de NewTimes**.
2. **Viñeta de NewTimes** (`vinetas.py`): ilustración propia en estilo cómic (marco de tinta, líneas
   cinéticas, trama de puntos en el color de la sección, cartela amarilla con sección y lugar, titular
   rotulado y marca NewTimes). El dibujo central lo hace la IA para cada noticia
   (`redaccion/servidor/vinetas_ia.py`, temporizador `newtimes-vinetas`, 30 por hora, <0,01 € cada uno);
   mientras no lo hay, lleva el pictograma de la sección. Nunca caras de personas reales, logotipos ni
   texto inventado. El pie dice «Ilustración: Viñeta de NewTimes.news, ilustración hecha con IA».
3. **Vídeos cortos** (`shorts.py`): solo fotos con licencia libre. `shorts.py --auditar` rehace los 43
   vídeos afectados con fotos libres (mismo guion) o los retira si no hay ninguna.
4. **Panel de supervisión**: una imagen por URL exige autor y licencia (y la dirección donde figura);
   las imágenes adicionales ya no admiten URL sueltas.
5. **Créditos**: el autor enlaza a la página de la foto y la licencia a su texto, como piden CC BY y CC BY-SA.
6. **Feijóo**: foto fija `File:Alberto Núñez Feijóo 2025a (cropped).jpg` (Partido Popular, CC0); la de
   Expansión queda vetada (`vetadas_web: 42e7dc59b0e213db`).

## Resultado (construcción completa de prueba en el VPS con este PR)

| Después del cambio | Cuántas |
|---|---:|
| Fotos no acreditadas | **0** (antes 784) |
| Fotos principales de Commons con licencia libre | 1.364 |
| Fotograma del vídeo insertado | 101 |
| Viñetas de NewTimes (noticias sin ninguna foto libre) | 28 |
| Fotos adicionales libres | 750 |
| Vídeos con fotos de fuentes | 43 (se rehacen con `shorts.py --auditar` al desplegar) |

La mayoría de las noticias afectadas ya tenían una segunda foto libre de Commons, que pasa a ser la
principal; solo 28 se quedan sin ninguna y llevan viñeta. La primera construcción tras fusionar tarda
unos 13 minutos (rehace las tarjetas para compartir); las siguientes, lo de siempre.

## Regla a partir de ahora (para todos los agentes)

Solo se publica una imagen si es de Wikimedia Commons con licencia libre, de un organismo oficial con uso
libre acreditado, material de prensa oficial, una foto propia de verdad, el fotograma del vídeo insertado o
una viñeta de NewTimes. Nunca la foto que publica un medio con su noticia.

## Pendiente

- Desplegar: fusionar el PR, `sudo bash /srv/newtimes/redactor/deploy/instalar-vinetas.sh` y
  `shorts.py --auditar` (lo hace Claude tras el sí de Jose).
- Jose: confirmar si las tres subidas (aula de colegio, fondo de GTA VI, Halifax 1917) son fotos suyas; si lo
  son, se vuelven a poner.
- Los fotogramas de YouTube (103) se mantienen como portada del vídeo insertado; si Jose prefiere no usarlos
  como foto principal, se cambian por viñeta.

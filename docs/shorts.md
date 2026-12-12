# Vídeos cortos (shorts) de las noticias

Desde el 12/12/2026 el servidor hace un vídeo horizontal (16:9, 1920x1080; así lo pidió Jose) de 40-50 s de las noticias más importantes
y lo muestra en la página de la noticia («La noticia en N segundos»), con datos estructurados
`VideoObject` para Google.

- Programa: `redaccion/servidor/shorts.py`. Temporizador `newtimes-shorts.timer`: cada hora de
  8:40 a 22:40 (Madrid), un vídeo por pasada (máximo 15 al día; Jose quiere entre 5 y 20). Elige, entre
  las indexables de las últimas 4 horas, primero las destacadas y después las de más medios distintos. Instalación: `sudo bash /srv/newtimes/redactor/deploy/instalar-shorts.sh`.
- Guion: Claude Haiku resume la noticia publicada con sus propios datos (cada cifra se comprueba contra
  el texto). Si la API falla, resumen extractivo (entradilla y primeras frases).
- Voz: Piper, voz `es_ES-davefx-medium`, licencia CC0. Sin coste.
- Imágenes: solo con licencia libre (Commons CC0/CC BY/CC BY-SA/dominio público, Pexels, Unsplash,
  material de prensa, propias) **y pertinentes**: el nombre del archivo tiene que nombrar a un
  protagonista de la noticia. Se buscan en Commons por las etiquetas que son nombres propios de dos o
  más palabras. Nunca se usan fotos de otros medios ni ilustraciones generadas. Sin foto pertinente,
  no hay vídeo. Respeta las fotos vetadas de `config/imagenes_personas.yaml`.
- Créditos: cada foto lleva su autor y licencia en pantalla; el cierre cita las fuentes y la voz.
- Archivos: `/srv/newtimes/videos/<edición>/AAAAMMDD-slug.{mp4,jpg,vtt}` (fuera de Git); `build.py`
  los copia a `/v/`. La noticia recibe un bloque `short:` (archivo, duración, guion, créditos).
- Quitar un vídeo: borrar el bloque `short:` de la noticia.
- Coste: menos de 0,01 € de API por vídeo (unos 0,10 € al día); el montaje dura ~1 min de CPU.
- Portada (12/12/2026, petición de Jose): si una noticia tiene vídeo, en la portada (carrusel y
  tarjetas) se ve el vídeo en lugar de la foto, sin sonido y en bucle, con un botón «▶ Play» que lleva a
  la noticia. Es una versión ligera aparte (`-vista.mp4`: solo las fotos con movimiento, sin rótulos ni
  sonido, 854x480, ~0,3 MB). Se descarga solo cuando entra en pantalla; con «ahorro de datos» o
  «reducir movimiento» se queda el póster. Los vídeos son solo para newtimes.news, no para YouTube ni TikTok.

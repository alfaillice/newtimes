# Encargos: el jefe de redacción elige, los agentes del servidor escriben

El jefe de redacción (Claude) elige los temas y deja un archivo por noticia en `redaccion/encargos/pendientes/`. En el servidor, `newtimes-encargos.timer` mira cada 5 minutos: si hay encargos, `redactor.py --encargos` descarga las fuentes, escribe con el agente de la sección (Haiku, por API), contrasta y publica. Si no hay encargos no llama a la API.

## Titulares

A las 8:50, 11:50, 14:50, 17:50 y 20:50 (Madrid), `newtimes-titulares.timer` guarda en `redaccion/encargos/titulares.yaml` los titulares recientes de los RSS, con sección, medio, título, enlace, resumen y hora de publicación original. No usa la API. Antes de guardarlos descarga cada página y **descarta las que el servidor no puede leer** (muro de pago, bloqueo): todo lo que figura en la lista es utilizable como fuente. Así el jefe elige sobre fuentes que el servidor puede leer.

## Horario diario (Madrid)

| Hora | Quién | Qué |
|---|---|---|
| 8:50, 11:50, 14:50, 17:50, 20:50 | Servidor | Titulares legibles, sin API |
| 9:06, 12:06, 15:06, 18:06, 21:06 | Jefe de redacción (Claude) | Deja hasta 4 encargos; el servidor los publica hacia las :15 |
| Cada 5 min | Servidor | Escribe y publica los encargos pendientes |
| :20 de cada hora, 7-23 h, y 0, 3 y 6 h | Servidor | Redactor autónomo ES: elige entre RSS legibles y publica hasta 2 |
| :35 de cada hora, 7-23 h, y 0, 3 y 6 h | Servidor | Redactor autónomo EN |

El autónomo sale a las :20 para encontrar ya publicados los encargos del jefe y no repetir temas. No pide temas de relleno. Objetivo de una noticia relevante por sección y edición al día, máximo dos; a igualdad de relevancia prioriza los agentes sin publicación. Si no hay noticias relevantes y corroboradas dentro de 120 minutos, el turno queda vacío.

## Formato

Archivo `redaccion/encargos/pendientes/AAAAMMDD-HHMM-slug.yaml`:

```yaml
seccion: economia
tema: "Una o dos frases con el hecho concreto que debe contar la noticia."
destacado: false
fuentes:
  - medio: Europa Press
    titulo: "Titular de la pieza"
    url: https://www.europapress.es/economia/...
    publicada: "AAAA-MM-DDTHH:MM:SS+01:00"  # si consta en RSS; la página se contrasta
  - medio: INE
    titulo: Nota de prensa
    url: https://www.ine.es/...
```

- Entre 1 y 4 fuentes, con su URL `https` exacta y dominio en `config/fuentes_admitidas.yaml`. Deben ser páginas abiertas: el agente solo sabe lo que hay en ellas.
- **Al menos dos orígenes informativos independientes, ambos publicados hoy hace como máximo dos horas** de `config/fuentes_admitidas.yaml` que cuenten el mismo hecho (agencias, medios o el documento oficial; `cincodias.elpais.com` y `elpais.com` cuentan como uno). Se comprueba la primera publicación en cada fuente; si no se acredita la hora o el hecho es antiguo, se descarta. Los antecedentes no cuentan como actualidad. Da todas las piezas que encuentres en `titulares.yaml` o en la web; si el hecho solo lo cuenta un grupo independiente, elige otro tema.
- Las noticias no nombran medios en el texto (las fuentes van al final): no pidas en `tema` que se atribuya algo a un medio.
- `destacado: true` en una como mucho.
- Pon `tema` y `titulo` siempre **entre comillas dobles** (y escapa con `\"` las comillas interiores): un «: » sin comillas rompe el YAML. Antes del commit, comprueba los archivos con `python3 -c "import yaml,sys; [yaml.safe_load(open(f)) for f in sys.argv[1:]]" redaccion/encargos/pendientes/*.yaml`.
- El `tema` solo orienta: no incluyas datos que no estén en las fuentes, porque el verificador descartará la noticia.

## Criterios de crecimiento (revisión SEO 6, 16/11/2026; actualizados en la 9, 07/12)

Al elegir entre temas de igual interés, el jefe de redacción prefiere, por este orden:

1. **Fuente original.** Si la pieza de agencia se basa en un documento oficial o científico abierto (nota del INE, BOE, Banco de España, AEMET, DGT, estudio en una revista), ponlo también en `fuentes`. ⚠ Ha caído: del 7 al 13/12 lo enlazaban 7 de 155 noticias ES y 5 de 105 EN (la semana anterior, 35 y 22; desde el 8/12, una al día o ninguna). En cada turno, si algún tema tiene documento oficial o estudio abierto, encárgalo con ese enlace en `fuentes`; entre dos temas de interés parecido, elige el que lo tenga. Cuenta como segunda fuente.
2. **Secciones flojas**: Ciencia y salud sigue siendo la más floja (7 noticias ES y 2 EN del 7 al 13/12, frente a 34 de internacional; la semana anterior, 10). Un tema de ciencia o salud por turno si `titulares.yaml` o `tendencias.yaml` traen alguno con hechos nuevos; mejor si hay estudio, agencia sanitaria (Ministerio de Sanidad, ISCIII, EMA, OMS) u organismo oficial que enlazar como fuente original. Sociedad (10) y Tecnolog-IA (9) también bajaron: uno de cada por turno cuando haya hechos. Internacional y España no necesitan más de dos temas por turno. (Datos de la revisión SEO 10, 14/12.)
3. **Temas de servicio que la gente busca**, siempre con hechos de fuentes admitidas y sin especular: avisos naranja o rojo de la AEMET (zonas, horas), huelgas con fechas y servicios mínimos, operaciones especiales de tráfico de la DGT, plazos y calendarios oficiales (campaña de la renta, festivos, cambio de hora), resultados de los grandes partidos con datos del encuentro. El titular dice qué, dónde y cuándo. En diciembre, cuando haya hechos publicados por la fuente oficial: sorteo extraordinario de Navidad del 22/12 (Loterías y Apuestas del Estado: premios, dónde cayeron, plazos de cobro y tributación), operaciones especiales de tráfico de Navidad y Año Nuevo (DGT), avisos de la AEMET, calendario laboral y festivos de 2027 (BOE y boletines autonómicos) y huelgas de transporte en fiestas. Nada de previsiones ni cifras que la fuente oficial no haya dado.
4. **Seguimiento de los grandes asuntos** (tras las elecciones generales del 29N: escrutinio definitivo y voto exterior, constitución de las Cortes, ronda de consultas del rey e investidura; huelga educativa de Madrid; vivienda; Ucrania; inteligencia artificial): cuando haya un hecho nuevo, nombra el asunto en el campo `tema` con esas mismas palabras para que el agente use la etiqueta existente y la cobertura quede enlazada. Las páginas `/tema/` ya no se indexan (22/11); el valor está en noticias completas y con dos fuentes. Después del 29N, prioriza piezas de servicio con fechas oficiales (calendario de la investidura, plazos de la Junta Electoral) sobre reacciones repetidas.

## Encargo mensual de Cultura: lanzamientos musicales

Una vez al mes, una tarea programada de Claude deja este encargo (sin fuentes: las busca el servidor):

```yaml
tipo: lanzamiento-youtube
```

El servidor lee el RSS público de los canales oficiales de `config/lanzamientos.yaml` (Nyomi Jet y Pressente), descarta los *shorts*, los vídeos de más de 60 días y los que ya tienen noticia (campo `video:`), y elige el más reciente. Jesús Lozano escribe una pieza breve con el título, la fecha y la descripción del artista, sin valorar la obra; pasa la misma verificación que el resto. La noticia lleva `video: <id>`, que inserta el reproductor en lugar de la foto, y como imagen un fotograma del propio vídeo (`licencia: video-oficial`, solo de `i.ytimg.com` y solo del vídeo indicado). Si no hay lanzamiento nuevo, el encargo pasa a descartados con ese motivo.

## Qué comprueba el servidor antes de publicar

1. Que las fuentes estén admitidas y tengan texto suficiente.
2. Que todas las cifras de dos o más dígitos estén en las fuentes (solo en la edición española).
3. Una segunda lectura del modelo contra las fuentes: cifras, fechas, nombres, cargos, citas y atribuciones.
4. `build.py --check`.

Si algo falla, no se publica y el encargo pasa a `redaccion/encargos/descartados/` con su `motivo`. Si falla la API, se reintenta hasta 3 veces.

## Puesta en marcha

1. En el VPS: `sudo bash /srv/newtimes/repo/deploy/instalar-redactor.sh`, tras actualizar el repositorio.
2. Probar sin publicar (escribe el archivo, pero no hace commit; bórralo después): dejar un encargo y ejecutar, como indica el instalador, `redactor.py --encargos --prueba`.
3. Activo desde el 09/11/2026: las tareas programadas de Claude ya usan este sistema (los textos de abajo).

## Instrucciones para el cambio

**Jefe de redacción**, en lugar de los pasos 3 a 5:

> 3. Elige hasta 4 temas nuevos de actualidad, como máximo 2 por sección, solo si hay hechos que lo justifiquen; ejecuta antes `python3 redaccion/recientes.py 48` y da prioridad a las secciones sin cobertura.
> 4. No uses agentes ni escribas noticias. Lee `redaccion/ENCARGOS.md` y `redaccion/encargos/titulares.yaml`, que el servidor actualiza diez minutos antes de cada turno. Elige los temas de esa lista y usa sus enlaces como fuentes, con una agencia siempre que exista; solo busca en la web si hace falta una fuente más de `config/fuentes_admitidas.yaml`. Deja un encargo por noticia en `redaccion/encargos/pendientes/`.
> 5. Haz commit "Encargos AAAA-MM-DD HH:00: N temas" (hora de Madrid) y `git push` a main. Si falla por cambios remotos, `git pull --rebase` y reintenta una vez.

**Vigilante**, añadir en el paso 2:

> e) Encargos en `redaccion/encargos/pendientes/` con más de 30 minutos y los descartados del último día, con su motivo. Si hay pendientes atascados, el redactor del servidor no está funcionando: dilo para que JM Triviño revise `sudo journalctl -u newtimes-encargos -n 30`.

Al activarlo, actualizar también los apartados 1 y 6 de `GUIA.md` y `TAREA.md`, y las páginas «Cómo trabajamos» y «How we work», porque los agentes dejarán de investigar por su cuenta.

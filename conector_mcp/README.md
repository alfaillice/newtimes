# Conector MCP público de NewTimes.news para ChatGPT

Servidor MCP (Model Context Protocol) que deja a ChatGPT, o a cualquier cliente MCP, consultar la
información pública del periódico: buscar noticias, leerlas enteras con sus fuentes y ver la última hora
de cada edición. Es **solo lectura**: no publica, no edita y no toca la redacción ni el panel.

**No sustituye al MCP administrativo.** El VPS ya tiene `newtimes-mcp.service` (acceso editorial
restringido, con su propio dominio y puerto). Este conector es otro servicio,
`newtimes-mcp-publico.service`, con su propio puerto (3003), su propio entorno de Python y su propio
fragmento de nginx. Los dos funcionan a la vez y por separado; instalar, reiniciar o parar uno no afecta al otro.

| | MCP administrativo (ya existente) | MCP público (este) |
|---|---|---|
| Servicio | `newtimes-mcp.service` | `newtimes-mcp-publico.service` |
| Puerto local | el suyo | 3003 |
| URL | la suya, en otro dominio | `https://newtimes.news/mcp` |
| nginx | su propio sitio | `snippets/newtimes-mcp-publico.conf` (incluido en el sitio newtimes) |
| Acceso | restringido | solo lectura de lo ya publicado, sin autenticación |

## Herramientas que expone

| Herramienta | Para qué sirve | Parámetros |
|---|---|---|
| `search` | Busca noticias por palabras en titulares, etiquetas y entradillas (sin importar tildes). Devuelve `results` con `id`, `title`, `url`, entradilla, sección, fecha y edición. | `query`, `edicion` (`es`/`en`, opcional: por defecto las dos), `limite` (1-50) |
| `fetch` | Texto completo de una noticia, con autor, fechas, etiquetas y la lista de fuentes citadas. | `id` (el que da `search`, o la URL de la noticia) |
| `ultimas_noticias` | Últimas noticias publicadas, de la más reciente a la más antigua. | `edicion` (`es`/`en`), `seccion` (opcional: «Deportes», «Economía», «World»…), `limite` |
| `secciones` | Secciones de una edición y cuántas noticias tiene cada una en el índice. | `edicion` |

Todas llevan la marca `readOnlyHint`, así que ChatGPT no pide confirmación para usarlas.
`search` y `fetch` siguen la forma que ChatGPT usa para buscar y citar fuentes.

## De dónde saca los datos

Lee lo mismo que ve un lector, sin base de datos ni claves:

- `/buscar/indice.json` y `/en/search/indice.json` (índice del buscador, últimas 3000 noticias por edición)
- `/directo/feed.json` y `/en/live/feed.json` (última hora, con autor y hora exacta)
- la página HTML de cada noticia (cuerpo sin fotos, anuncios ni scripts; fuentes; metadatos)

En el VPS lee la web construida directamente del disco (`/srv/newtimes/public`), así que no hace
peticiones a la red. En otro ordenador lee `https://newtimes.news`. Guarda los índices 2 minutos en memoria.

## Puesta en marcha en el VPS (para añadirlo a ChatGPT)

ChatGPT necesita una URL pública con HTTPS. El script de instalación deja el servidor en
`127.0.0.1:3003` y lo publica en **`https://newtimes.news/mcp`** a través de nginx:

```bash
sudo bash /srv/newtimes/repo/deploy/instalar-mcp-publico.sh
```

Crea un entorno de Python aparte (`/srv/newtimes/mcp-publico-venv`) con el paquete `mcp`,
instala y arranca el servicio `newtimes-mcp-publico`, y añade `location = /mcp` al sitio newtimes.news.
Después hace tres comprobaciones:

1. el servidor responde por HTTP en `127.0.0.1:3003` (pide `tools/list`);
2. responde a través de nginx en `https://newtimes.news/mcp`;
3. el estado de `newtimes-mcp.service` (MCP administrativo) no ha cambiado.

**Si falla cualquiera de ellas, o cualquier paso anterior** (puerto 3003 ocupado, `nginx -t` falla…),
el script termina con error y deshace lo hecho en esa ejecución: para y desactiva el servicio, retira la
unidad, quita el fragmento y el cambio de nginx y recarga nginx. Si ya había una versión instalada, la
deja como estaba. Solo queda el entorno de Python, que no se ejecuta solo. Se puede repetir sin problema; tras actualizar el código, basta con
`sudo systemctl restart newtimes-mcp-publico`.

Comprobación:

```bash
curl -s -X POST https://newtimes.news/mcp \
  -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
```

Registros: `journalctl -u newtimes-mcp-publico -f`.

## Añadirlo en ChatGPT

1. En ChatGPT (web), activa el **modo desarrollador**: *Configuración → Conectores (o «Aplicaciones») →
   Avanzado → Modo desarrollador*. En cuentas de empresa lo tiene que permitir el administrador.
2. Añade el servidor MCP: en esa misma pantalla, *Crear* (en versiones recientes, *Plugins → «+» →
   Add custom MCP server*), marca «Confío en este proveedor» y rellena:
   - **Nombre:** NewTimes.news
   - **Descripción:** Noticias de NewTimes.news en español e inglés
   - **URL del servidor:** `https://newtimes.news/mcp`
   - **Autenticación:** Sin autenticación (el conector solo da información ya pública)
3. Acepta el aviso, instálalo y actívalo en la conversación. Prueba con:
   «¿Cuáles son las últimas noticias de deportes en NewTimes?» o
   «Busca en NewTimes qué se ha publicado sobre la Lotería de Navidad y resúmelo con las fuentes».

Los nombres exactos de los menús de ChatGPT cambian a menudo; la guía oficial está en
<https://developers.openai.com/api/docs/guides/developer-mode>.

## Probarlo en local

```bash
python3 -m venv /tmp/mcp-publico-venv && /tmp/mcp-publico-venv/bin/pip install -r conector_mcp/requirements.txt
# contra la web pública:
/tmp/mcp-publico-venv/bin/python conector_mcp/servidor.py --puerto 8000
# o contra una web construida en local (python3 build.py --out /tmp/pub):
NEWTIMES_MCP_PUBLICO_ORIGEN=/tmp/pub /tmp/mcp-publico-venv/bin/python conector_mcp/servidor.py --puerto 8000
```

Para un cliente MCP local por stdio (Claude Desktop, Cursor…): `python conector_mcp/servidor.py --stdio`.
Para probarlo desde ChatGPT sin el VPS, se puede exponer el puerto con un túnel (p. ej. `ngrok http 8000`)
y usar `https://<túnel>/mcp`, añadiendo el nombre del túnel a `NEWTIMES_MCP_PUBLICO_HOSTS`.

Pruebas (no necesitan red, root ni el VPS):

```bash
# entorno aislado, con las mismas dependencias que instala el VPS
python3 -m venv /tmp/mcp-publico-venv && /tmp/mcp-publico-venv/bin/pip install -r conector_mcp/requirements.txt
/tmp/mcp-publico-venv/bin/python -m unittest discover -s tests -p "test_*mcp*.py" -v
```

- `test_conector_mcp.py`: búsqueda, lectura y separación del MCP administrativo.
- `test_conector_mcp_http.py`: arranca el servidor de verdad en un puerto libre y le habla por HTTP,
  a mano (JSON-RPC) y con el cliente MCP oficial. Se omite si falta `mcp`.
- `test_instalar_mcp_publico.py`: ejecuta el instalador con systemctl, nginx y curl simulados y comprueba
  que, si falla una comprobación, sale con error y no deja nada activo.

GitHub las ejecuta en cada PR que toque el conector (`.github/workflows/conector-mcp.yml`).

## Variables de entorno

| Variable | Por defecto | Uso |
|---|---|---|
| `NEWTIMES_MCP_PUBLICO_ORIGEN` | `https://newtimes.news` | Carpeta de la web construida o URL de la que leer |
| `NEWTIMES_MCP_PUBLICO_HOSTS` | `newtimes.news` | Nombres de host admitidos en la cabecera `Host` (protección contra DNS rebinding) |
| `NEWTIMES_MCP_PUBLICO_PUERTO` | `3003` | Puerto local |

## Archivos

- `conector_mcp/datos.py`: lectura de índices y noticias (solo biblioteca estándar)
- `conector_mcp/servidor.py`: servidor MCP (paquete `mcp` 2.x, transporte HTTP «streamable» sin estado)
- `deploy/newtimes-mcp-publico.service`, `deploy/nginx-mcp-publico.conf`, `deploy/instalar-mcp-publico.sh`: instalación en el VPS
- `tests/test_conector_mcp.py`, `tests/test_conector_mcp_http.py`, `tests/test_instalar_mcp_publico.py`: pruebas

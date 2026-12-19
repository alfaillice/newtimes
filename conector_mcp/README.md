# Conector MCP de NewTimes.news para ChatGPT

Servidor MCP (Model Context Protocol) que deja a ChatGPT, o a cualquier cliente MCP, consultar la
información pública del periódico: buscar noticias, leerlas enteras con sus fuentes y ver la última hora
de cada edición. Es **solo lectura**: no publica, no edita y no toca la redacción ni el panel.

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
sudo bash /srv/newtimes/repo/deploy/instalar-mcp.sh
```

Hace tres cosas: crea un entorno de Python aparte (`/srv/newtimes/mcp-venv`) con el paquete `mcp`,
instala y arranca el servicio `newtimes-mcp`, y añade `location = /mcp` a nginx. Si `nginx -t` falla,
deja nginx como estaba. Se puede repetir sin problema; tras actualizar el código, basta con
`sudo systemctl restart newtimes-mcp`.

Comprobación:

```bash
curl -s -X POST https://newtimes.news/mcp \
  -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
```

Registros: `journalctl -u newtimes-mcp -f`.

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
python3 -m venv /tmp/mcp-venv && /tmp/mcp-venv/bin/pip install -r conector_mcp/requirements.txt
# contra la web pública:
/tmp/mcp-venv/bin/python conector_mcp/servidor.py --puerto 8000
# o contra una web construida en local (python3 build.py --out /tmp/pub):
NEWTIMES_MCP_ORIGEN=/tmp/pub /tmp/mcp-venv/bin/python conector_mcp/servidor.py --puerto 8000
```

Para un cliente MCP local por stdio (Claude Desktop, Cursor…): `python conector_mcp/servidor.py --stdio`.
Para probarlo desde ChatGPT sin el VPS, se puede exponer el puerto con un túnel (p. ej. `ngrok http 8000`)
y usar `https://<túnel>/mcp`, añadiendo el nombre del túnel a `NEWTIMES_MCP_HOSTS`.

Pruebas: `python3 -m unittest discover -s tests -p test_conector_mcp.py -v` (no necesitan red ni `mcp`).

## Variables de entorno

| Variable | Por defecto | Uso |
|---|---|---|
| `NEWTIMES_MCP_ORIGEN` | `https://newtimes.news` | Carpeta de la web construida o URL de la que leer |
| `NEWTIMES_MCP_HOSTS` | `newtimes.news` | Nombres de host admitidos en la cabecera `Host` (protección contra DNS rebinding) |
| `NEWTIMES_MCP_PUERTO` | `3003` | Puerto local |

## Archivos

- `conector_mcp/datos.py`: lectura de índices y noticias (solo biblioteca estándar)
- `conector_mcp/servidor.py`: servidor MCP (paquete `mcp` 2.x, transporte HTTP «streamable» sin estado)
- `deploy/newtimes-mcp.service`, `deploy/nginx-mcp.conf`, `deploy/instalar-mcp.sh`: instalación en el VPS
- `tests/test_conector_mcp.py`: pruebas

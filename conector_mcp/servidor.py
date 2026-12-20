#!/usr/bin/env python3
"""Conector MCP de NewTimes.news para ChatGPT (y cualquier cliente MCP).

Expone, solo en lectura, la información pública del periódico:
  search            busca noticias por palabras (las dos ediciones)
  fetch             texto completo de una noticia, con sus fuentes
  ultimas_noticias  últimas noticias de una edición o sección
  secciones         secciones de cada edición

Uso:
  python3 conector_mcp/servidor.py                       # HTTP en 127.0.0.1:3003/mcp
  python3 conector_mcp/servidor.py --puerto 8000
  python3 conector_mcp/servidor.py --stdio               # para clientes locales
  NEWTIMES_MCP_PUBLICO_ORIGEN=/srv/newtimes/public python3 ...   # lee la web del disco (VPS)

Variables de entorno:
  NEWTIMES_MCP_PUBLICO_ORIGEN   carpeta de la web construida o URL (por defecto https://newtimes.news)
  NEWTIMES_MCP_PUBLICO_HOSTS    nombres de host admitidos, separados por comas (por defecto newtimes.news)
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Literal

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from mcp.server.mcpserver import MCPServer  # noqa: E402  (mcp >= 2)
from mcp.server.mcpserver.exceptions import ToolError  # noqa: E402
from mcp.server.transport_security import TransportSecuritySettings  # noqa: E402
from mcp.types import ToolAnnotations  # noqa: E402

from conector_mcp import datos as D  # noqa: E402

FUENTE = D.Fuente(os.environ.get("NEWTIMES_MCP_PUBLICO_ORIGEN") or None)
SOLO_LECTURA = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)

servidor = MCPServer(
    name="newtimes",
    title="NewTimes.news",
    description="Noticias de NewTimes.news (edición en español e inglés), en solo lectura.",
    website_url=D.SITIO,
    version="1.0.0",
    instructions=(
        "Conector de NewTimes.news, periódico digital con edición en español (es) y en inglés (en). "
        "Usa «search» para encontrar noticias por tema y «fetch» con el id devuelto para leer el texto completo "
        "y sus fuentes. Usa «ultimas_noticias» para la última hora de una edición o sección. "
        "Cita siempre la URL de la noticia y, si procede, las fuentes originales que lista."
    ),
)

Edicion = Literal["es", "en"]


@servidor.tool(name="search", title="Buscar noticias", annotations=SOLO_LECTURA,
               description="Busca noticias de NewTimes.news por palabras clave en titulares, etiquetas y entradillas. "
                           "Devuelve una lista de resultados con id, title y url; pasa el id a «fetch» para leer la noticia.")
def search(query: str, edicion: Edicion | None = None, limite: int = 10) -> dict:
    """query: palabras a buscar. edicion: «es» o «en» (por defecto las dos). limite: 1-50."""
    resultados = D.buscar(FUENTE, query, edicion, limite)
    return {"results": [{"id": r["id"], "title": r["titulo"], "url": r["url"], "text": r["entradilla"],
                         "section": r["seccion"], "date": r["fecha"], "edition": r["edicion"]} for r in resultados]}


@servidor.tool(name="fetch", title="Leer noticia", annotations=SOLO_LECTURA,
               description="Devuelve el texto completo de una noticia de NewTimes.news, con su entradilla, autor, fecha, "
                           "etiquetas y las fuentes citadas. Acepta el id de «search» o la URL de la noticia.")
def fetch(id: str) -> dict:  # noqa: A002  (nombre que espera ChatGPT)
    try:
        n = D.leer_noticia(FUENTE, id)
    except ValueError as e:
        raise ToolError(str(e)) from e
    except OSError as e:  # archivo o página inexistente
        raise ToolError(f"no existe ninguna noticia con id {id}") from e
    texto = (n["entradilla"] + "\n\n" + n["texto"]).strip()
    return {"id": n["id"], "title": n["titulo"], "text": texto, "url": n["url"],
            "metadata": {"edicion": n["edicion"], "seccion": n["seccion"], "autor": n["autor"],
                         "publicada": n["publicada"], "actualizada": n["actualizada"],
                         "etiquetas": n["etiquetas"], "fuentes": n["fuentes"]}}


@servidor.tool(name="ultimas_noticias", title="Últimas noticias", annotations=SOLO_LECTURA,
               description="Últimas noticias publicadas en NewTimes.news, de la más reciente a la más antigua. "
                           "Filtra por edición («es» o «en») y, si quieres, por sección (p. ej. «Deportes», «Economía», "
                           "«World», «Business»; consulta «secciones»).")
def ultimas_noticias(edicion: Edicion = "es", seccion: str | None = None, limite: int = 10) -> dict:
    return {"noticias": D.ultimas(FUENTE, edicion, seccion, limite)}


@servidor.tool(name="secciones", title="Secciones", annotations=SOLO_LECTURA,
               description="Lista las secciones de una edición de NewTimes.news y cuántas noticias tiene cada una en el índice.")
def secciones(edicion: Edicion = "es") -> dict:
    return {"edicion": edicion, "secciones": D.secciones(FUENTE, edicion)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stdio", action="store_true", help="usar stdio en vez de HTTP")
    ap.add_argument("--host", default=os.environ.get("NEWTIMES_MCP_PUBLICO_HOST", "127.0.0.1"))
    ap.add_argument("--puerto", type=int, default=int(os.environ.get("NEWTIMES_MCP_PUBLICO_PUERTO", "3003")))
    args = ap.parse_args()
    if args.stdio:
        servidor.run("stdio")
        return
    hosts = [h.strip() for h in os.environ.get("NEWTIMES_MCP_PUBLICO_HOSTS", "newtimes.news").split(",") if h.strip()]
    permitidos = hosts + ["127.0.0.1", "localhost", f"127.0.0.1:{args.puerto}", f"localhost:{args.puerto}"]
    seguridad = TransportSecuritySettings(enable_dns_rebinding_protection=True, allowed_hosts=permitidos,
                                          allowed_origins=[f"https://{h}" for h in hosts] + ["https://chatgpt.com"])
    # Sin estado: cada petición es independiente (más robusto detrás de nginx y en reinicios)
    servidor.run("streamable-http", host=args.host, port=args.puerto, streamable_http_path="/mcp",
                 stateless_http=True, json_response=True, transport_security=seguridad)


if __name__ == "__main__":
    main()

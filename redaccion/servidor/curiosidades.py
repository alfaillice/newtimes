#!/usr/bin/env python3
"""Curiosidades de NewTimes.news: datos reales y comprobables, fuera de la redacción de noticias.

Curiosidades no es noticia: no pasa por encargos ni por el redactor de actualidad, y no va a la
portada, a «Lo último», a la hemeroteca ni al RSS general. Cada ejecución:
  1. busca hechos curiosos con la búsqueda web de la API de Claude;
  2. comprueba que cada fuente está admitida y se puede leer (las mismas reglas que las noticias);
  3. escribe el artículo con el agente de la sección (jose-asensio), con al menos dos imágenes
     y un vídeo si hay uno en las fuentes, y lo verifica contra ellas;
  4. si pasa build.py --check, hace commit y push: el servidor publica en unos minutos.

Uso: python3 redaccion/servidor/curiosidades.py [--max 3] [--canal 1] [--prueba]
  --canal N  hasta N curiosidades de vídeos del canal de config/curiosidades.yaml, solo Shorts verificados
             y todavía sin artículo (--max 0 desactiva la búsqueda web)
  --prueba   escribe los archivos pero no hace commit ni push
"""
import argparse
import json
import os
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import redactor as R  # API, lectura de páginas, vídeos, verificación y escritura compartidas con las noticias

SECCION = "curiosidades"
AGENTE = "jose-asensio"
CATEGORIAS = ["naturaleza", "geografía", "historia", "ciencia", "tecnología", "cultura",
              "cuerpo humano", "espacio", "animales", "matemáticas"]

GUIA = """Guía de Curiosidades de NewTimes.news

Curiosidades no es noticia. Cada artículo cuenta un hecho real, verificable y sorprendente, para lectores curiosos que vuelven por el gusto de aprender algo.

1. Hecho real y comprobable: exige dos orígenes informativos independientes, además del vídeo propio que inspira el tema. Cada dato del texto está en esa fuente; nada de rumores ni datos sin fuente. Si la propia fuente lo presenta como leyenda o tradición, se dice así.
2. Sorpresa explicada: qué es, por qué ocurre y qué se sabe con seguridad.
3. Alcance honesto: si es una hipótesis, un estudio concreto o un hallazgo preliminar, se dice.
4. Sin actualidad: no empieces con «hoy» ni «esta semana» ni cites cifras de la última hora.
5. Tono de divulgación, cercano y claro. El titular enseña el dato en 60 a 90 caracteres (máximo 100), sin comillas alrededor ni dos puntos de rótulo («La explosión de Tunguska: …»).
6. Imágenes pertinentes con licencia comercial acreditada; si no hay foto adecuada, publica sin ella. Nunca viñetas automáticas. Un vídeo solo si corresponde exactamente al tema.
   Si la curiosidad nace de un vídeo del canal propio (Newtimes Files), ese vídeo se inserta, pero el texto se escribe solo con lo que confirman las fuentes oficiales o de archivo, nunca con el guion del vídeo.
7. Nada de consejos médicos, ofertas ni contenido comercial.
8. Ningún medio de comunicación nombrado en el texto; las fuentes van al final, con su enlace."""


def publicados_recientes(n: int = 60, seccion: str = SECCION) -> list:
    """Títulos de las últimas curiosidades publicadas, para no repetir tema."""
    titulos = []
    for ruta in sorted((R.RAIZ / "content" / "es").rglob("*.md"), reverse=True):
        cabecera = ruta.read_text(encoding="utf-8")[:800]
        if f"seccion: {seccion}" not in cabecera:
            continue
        for linea in cabecera.splitlines():
            if linea.startswith("titulo:"):
                titulos.append(linea.split(":", 1)[1].strip().strip("\"'"))
                break
        if len(titulos) >= n:
            break
    return titulos


def claude_con_busqueda(sistema: str, usuario: str, max_tokens: int = 8000) -> str:
    """Como R.claude, pero con la herramienta de búsqueda web de la API."""
    cuerpo = json.dumps({
        "model": os.environ.get("NEWTIMES_MODELO", "claude-haiku-5-5"),
        "max_tokens": max_tokens,
        "system": sistema,
        "tools": [{"type": "web_search_20250305", "name": "web_search", "max_uses": 8}],
        "messages": [{"role": "user", "content": usuario}],
    }).encode()
    pet = urllib.request.Request(R.API, data=cuerpo, headers={
        "x-api-key": os.environ["ANTHROPIC_API_KEY"],
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    })
    try:
        with urllib.request.urlopen(pet, timeout=300) as r:
            resp = json.loads(r.read())
    except urllib.error.HTTPError as e:
        detalle = R._detalle_http(e)
        R.log(f"ERROR de la API: {detalle}")
        if 400 <= e.code < 500 and e.code not in (408, 409, 429):
            raise R.ErrorAPI(f"API: {detalle}") from e
        raise R.Reintentar(f"API: {detalle}") from e
    except OSError as e:
        raise R.Reintentar(f"API: {e}") from e
    uso = resp.get("usage", {})
    R.GASTO["entrada"] += uso.get("input_tokens", 0)
    R.GASTO["salida"] += uso.get("output_tokens", 0)
    if resp.get("stop_reason") not in ("end_turn", "stop_sequence", None):
        raise ValueError(f"respuesta incompleta de la API: {resp.get('stop_reason')}")
    return "".join(b.get("text", "") for b in resp.get("content", []) if b.get("type") == "text")


def buscar_candidatas(n: int, ya_publicadas: list) -> list:
    ahora = datetime.now(R.TZ)
    evitar = "\n".join("- " + t for t in ya_publicadas) or "- (ninguno)"
    categorias = ", ".join(CATEGORIAS)
    cfg = R._admitidas()
    dominios = ", ".join(cfg["fuertes"])
    sistema = ("Eres el documentalista de la sección Curiosidades de NewTimes.news. Buscas hechos reales, "
               "comprobables y sorprendentes. Respondes solo con JSON válido.")
    usuario = f"""Hoy es {ahora:%d/%m/%Y}. Busca en la web {n * 3 + 2} hechos reales y curiosos, cada uno apoyado en fuentes
oficiales, científicas o de agencias (NASA, ESA, CSIC, universidades, museos, organismos oficiales, Nature, Science, EFE, Europa Press…).
Ejemplos del tipo de dato que buscamos: nieve en el Sáhara, pueblos sin calles, el país más antiguo, pulpos con tres corazones, delfines que duermen con medio cerebro.
Reparte las categorías entre estas: {categorias}.
No es noticia de actualidad: el hecho debe ser verdadero y seguir siéndolo, no una polémica ni una cifra de hoy.
No repitas ninguno de estos temas ya publicados:
{evitar}

Las URL tienen que ser de estos dominios de fuentes oficiales, científicas o de agencias, y de ningún otro: {dominios}.
Para cada hecho indica la URL exacta de cada página que hayas abierto en la búsqueda (1 a 3 por hecho) y el nombre del medio u organismo.
Responde solo con este JSON:
{{"candidatas": [{{"tema": "frase que describe el hecho", "categoria": "una de las categorías", "fuentes": [{{"medio": "nombre", "url": "https://..."}}]}}]}}"""
    datos = R.extraer_json(claude_con_busqueda(sistema, usuario, 8000))
    return datos.get("candidatas") or []


CONFIG_CANAL = R.RAIZ / "config" / "curiosidades.yaml"
_TEXTOS_PROPIOS: dict = {}   # url -> texto de la fuente del canal propio (no admitida, pero necesaria para traducir)


def buscar_fuentes_video(video: dict) -> dict:
    """Para un vídeo del canal propio: busca las fuentes oficiales o de archivo que confirman su hecho central."""
    ahora = datetime.now(R.TZ)
    dominios = ", ".join(R._admitidas()["fuertes"] + R._admitidas()["medios"])
    sistema = ("Eres el documentalista de la sección Curiosidades de NewTimes.news. Buscas fuentes primarias que "
               "confirmen un hecho histórico. Respondes solo con JSON válido.")
    usuario = f"""Hoy es {ahora:%d/%m/%Y}. Nuestro vídeo «{video['titulo']}» (publicado el {video['publicado']:%d/%m/%Y})
cuenta un hecho de historia. Descripción del vídeo:
{video['descripcion'][:1500] or '(sin descripción)'}

Busca en la web las fuentes que confirmen el hecho central: archivos, bibliotecas, museos, BOE, universidades,
organismos oficiales u obras académicas; también vale la web de curiosidades supercurioso.com, porque es entretenimiento. Las URL tienen que ser de estos dominios, y de ningún otro: {dominios}.
Indica la URL exacta de cada página que hayas abierto (1 a 3).
Responde solo con este JSON:
{{"tema": "frase que describe el hecho central", "fuentes": [{{"medio": "nombre", "url": "https://..."}}]}}
Si no encuentras fuentes que confirmen el hecho, responde {{"tema": "", "fuentes": []}}."""
    return R.extraer_json(claude_con_busqueda(sistema, usuario, 6000))


def insertable(vid: str) -> bool:
    """El vídeo del canal solo se inserta si YouTube deja insertarlo (oEmbed responde)."""
    try:
        json.loads(R.descargar("https://www.youtube.com/oembed?format=json&url="
                               + urllib.parse.quote(f"https://www.youtube.com/watch?v={vid}"), 100_000))
        return True
    except Exception:  # noqa: BLE001
        return False


def candidatas_canal(n: int) -> list:
    """Hasta n vídeos del canal (solo Shorts verificados) que aún no tienen artículo, cada uno con sus fuentes."""
    cfg = (yaml.safe_load(CONFIG_CANAL.read_text(encoding="utf-8")) or {}).get("canal") or {}
    dias = int(cfg.get("dias", 0))   # 0: todos los vídeos del canal, sin límite de fecha
    limite = datetime.now(R.TZ) - timedelta(days=dias) if dias else datetime.min.replace(tzinfo=R.TZ)
    ya = R._videos_publicados()
    recientes = []
    try:
        recientes = [v for v in R.videos_canal({"nombre": cfg["nombre"], "canal": cfg["canal"],
                                                "canal_id": cfg["canal_id"]}, modo="shorts")
                     if v["id"] not in ya and v["publicado"] >= limite]
    except Exception as e:  # noqa: BLE001
        R.log(f"AVISO no se pudo leer el canal de curiosidades: {e}")
    recientes.sort(key=lambda v: v["publicado"], reverse=True)
    candidatas = []
    for v in recientes[:max(1, min(5, int(cfg.get("intentos", 3))))]:
        if len(candidatas) >= n:
            break
        if not insertable(v["id"]):
            R.log(f"vídeo no insertable, se reintenta otro día: {v['titulo']}")
            continue
        try:
            datos = buscar_fuentes_video(v)
        except (R.ErrorAPI, R.Reintentar, ValueError) as e:
            R.log(f"no se pudieron buscar fuentes para {v['id']}: {e}")
            continue
        if not datos.get("fuentes"):
            R.log(f"vídeo sin fuentes oficiales o de archivo: {v['titulo']}")
            continue
        candidatas.append({"tema": str(datos.get("tema") or v["titulo"]).strip(), "categoria": "historia",
                           "fuentes": datos["fuentes"], "video": v})
    return candidatas


def fuentes_legibles(candidata: dict) -> list:
    fuentes = []
    for f in candidata.get("fuentes") or []:
        url = str(f.get("url", "")).strip()
        if not url.startswith("https://") or not R.clasificar(url):
            R.log(f"  fuente no admitida o no válida: {url}")
            continue
        texto = R.texto_pagina(url)
        if len(texto) < R.MIN_LEGIBLE:
            R.log(f"  fuente sin texto legible: {url}")
            continue
        fuentes.append({"medio": str(f.get("medio") or R.dominio(url)),
                        "titulo": R._titulo_html(url) or url, "url": url, "texto": texto})
    return fuentes


def prompts(agente: dict, tema: str, fuentes: list, videos: list, ahora: datetime, propio: dict | None = None):
    bloque = "\n\n".join(f"### FUENTE {n}: {f['medio']}\n{f['texto'][:9000]}" for n, f in enumerate(fuentes, 1))
    lista_videos = "\n".join(f"[{v['id']}] «{v['titulo']}» — canal: {v['autor']}" for v in videos) or "(ninguno)"
    if propio:
        lista_videos += (f"\n\nVÍDEO PROPIO: la curiosidad nace de nuestro vídeo «{propio['titulo']}» (fuente «canal propio en YouTube»). "
                         f"Ese vídeo se inserta en el artículo: en el campo \"video\" escribe \"{propio['id']}\". "
                         "Cuenta el hecho con tus palabras, usando solo lo que confirmen las fuentes oficiales o de archivo; "
                         "la descripción del vídeo solo aporta el enfoque.")
    sistema = f"""Eres {agente['nombre']}, autor de la sección Curiosidades de NewTimes.news. Tu estilo: {agente['estilo']}

Sigue esta guía (manda sobre tu estilo):
{GUIA}"""
    usuario = f"""Hoy es {ahora:%d/%m/%Y}. Escribe un artículo de curiosidades sobre: {tema}

Usa ÚNICAMENTE los hechos de estas fuentes. No añadas ningún dato, cifra, nombre ni cita que no aparezca en ellas.
Escribe con tus palabras y tu propia estructura. Citas literales: máximo dos, cortas, solo si están en la fuente.
Evita menciones innecesarias a medios, pero atribuye citas, primicias y afirmaciones específicas de terceros; las fuentes oficiales se enlazan y la trazabilidad interna se conserva.
El titular y la entradilla no afirman más que el cuerpo ni que las fuentes: sin precisiones de hora, lugar o resultado que no estén escritas en ellas.

{bloque}

VÍDEOS DE YOUTUBE insertados en las fuentes (elige uno solo si muestra exactamente este hecho):
{lista_videos}

Es la sección de entretenimiento de NewTimes.news, no de noticias: si la historia es una leyenda o un cuento popular,
cuéntala como tal y di que es una leyenda; no inventes nombres, fechas, cifras ni citas que no estén en las fuentes.

Imágenes: propón una o dos búsquedas específicas en Wikimedia Commons (en inglés, 2-5 palabras, de la más precisa a la más general),
una para la foto principal y otra para una segunda foto de un motivo distinto relacionado con el hecho.

Responde solo con este JSON:
{{"titulo": "...", "entradilla": "...", "lugar": "lugar del hecho o vacío", "etiquetas": ["...", "..."],
 "imagen_buscar": ["búsqueda principal", "..."], "imagen_alt": "qué se ve", "imagen_pie": "Imagen de archivo de ...",
 "imagen2_buscar": ["búsqueda de la segunda foto", "..."], "imagen2_alt": "qué se ve", "imagen2_pie": "Imagen de archivo de ...",
 "video": "id de la lista de vídeos o vacío",
 "cuerpo": "texto en Markdown, 250-450 palabras, párrafos separados por línea en blanco"}}
Si las fuentes no bastan para un artículo riguroso, responde {{"descartar": "motivo"}}."""
    return sistema + R.lecciones_calidad(agente), usuario


def dos_imagenes(ruta: Path) -> bool:
    """Comprueba en el archivo escrito que tiene la foto principal y al menos una segunda."""
    cabecera = yaml.safe_load(ruta.read_text(encoding="utf-8").split("---", 2)[1]) or {}
    return bool(cabecera.get("imagen", {}).get("buscar")) and len(cabecera.get("imagenes") or []) >= 1


def escribir(candidata: dict, agente: dict, ahora: datetime, seccion=SECCION):
    tema = str(candidata.get("tema", "")).strip()
    if not tema:
        return None
    fuentes = fuentes_legibles(candidata)
    if seccion == "loterias":
        fuentes = [f for f in fuentes if R.CE.es_primaria(f["url"], R._admitidas()["fuertes"])]
    if not any(R.CE.es_primaria(f["url"], R._admitidas()["fuertes"]) for f in fuentes):
        R.log(f"descartada (sin documento original u oficial): {tema}")
        return None
    if len(fuentes) < max(2, R.FUENTES_MINIMAS):
        R.log(f"descartada (sin suficientes fuentes legibles): {tema}")
        return None
    propio = candidata.get("video")   # vídeo del canal propio: se inserta y su descripción cuenta como fuente
    extra = {"origen_curiosidad": "propia"} if seccion == SECCION else {}
    if propio:
        texto = (f"Canal: {propio['artista']}\nTítulo del vídeo: {propio['titulo']}\n"
                 f"Publicado el {propio['publicado']:%d/%m/%Y}\n\nDescripción del vídeo:\n"
                 f"{propio['descripcion'] or '(sin descripción)'}")
        _TEXTOS_PROPIOS[propio["url"]] = texto
        fuentes.append({"medio": f"{propio['artista']} (canal propio en YouTube)", "titulo": propio["titulo"],
                         "url": propio["url"], "texto": texto, "medio_propio": True})
        videos = []
        extra = {"video": {"id": propio["id"], "autor": propio["artista"], "titulo": propio["titulo"]},
                 "origen_curiosidad": "short-newtimesfiles", "origen_url": f"https://www.youtube.com/shorts/{propio['id']}"}
    else:
        videos = R.videos_fuentes(fuentes)
    sistema, usuario = prompts(agente, tema, fuentes, videos, ahora, propio)
    if seccion == "loterias":
        usuario += "\nPieza de servicio o historia documentada de la lotería: no actualidad, no recomendaciones de apuestas, estrategias, promesas de ganancias ni llamadas a jugar. Coteja los datos oficiales."
    # El mismo flujo que las noticias: texto, cifras frente a fuentes, verificación y build --check.
    ruta = R._escribir({"seccion": seccion, "destacado": False, "videos": videos},
                       agente, fuentes, sistema, usuario, ahora, extra=extra, entretenimiento=True)
    return ruta


def traducir(ruta_es: str, agente_en: dict, ahora: datetime):
    """Versión inglesa del mismo artículo: la misma información, las mismas fuentes y la misma firma.
    Se verifica contra las fuentes; si no pasa, no se publica ninguna de las dos versiones."""
    origen = R.RAIZ / ruta_es
    _, cabecera, cuerpo = origen.read_text(encoding="utf-8").split("---", 2)
    meta = yaml.safe_load(cabecera)
    fuentes = fuentes_legibles({"fuentes": [{"medio": f["medio"], "url": f["url"]} for f in meta["fuentes"]
                                            if f["url"] not in _TEXTOS_PROPIOS]})
    # La fuente del canal propio no está admitida, pero su texto se guardó al escribir el artículo.
    fuentes += [{"medio": f["medio"], "titulo": f.get("titulo", f["url"]), "url": f["url"], "texto": _TEXTOS_PROPIOS[f["url"]]}
                for f in meta["fuentes"] if f["url"] in _TEXTOS_PROPIOS]
    if len(fuentes) < len(meta["fuentes"]):
        R.log(f"  fuentes que ya no se leen: {ruta_es}")
        return None
    sistema = f"""You are {agente_en['nombre']}, author of the Curiosities section of NewTimes.news (English edition). Your style: {agente_en['estilo']}

You translate and adapt the Spanish article below into British English for English-speaking readers. It must say exactly what the Spanish says: no new facts, figures, names or quotes, and the same sources. Keep dates and figures identical. Preserve attribution of quotations and exclusive claims; avoid unnecessary outlet mentions. Respond only with JSON."""
    usuario = f"""ARTICLE (Spanish)
Titular: {meta['titulo']}
Entradilla: {meta.get('entradilla', '')}
Lugar: {meta.get('lugar', '')}

{cuerpo.strip()}

Respond only with this JSON:
{{"titulo": "...", "entradilla": "...", "lugar": "place or empty", "etiquetas": ["...", "..."],
 "imagen_alt": "what is shown", "imagen_pie": "File image of ...",
 "imagen2_alt": "what is shown", "imagen2_pie": "File image of ...",
 "cuerpo": "Markdown, 250-450 words, paragraphs separated by a blank line"}}"""
    d = R.extraer_json(R.claude(sistema, usuario, 12000))
    if not d.get("titulo") or not d.get("cuerpo"):
        R.log("  versión inglesa sin titular o texto")
        return None
    d["seccion"] = "curiosities"
    control = R.verificar_editorial(d, fuentes, R.FUENTES_MINIMAS)
    R._registrar_calidad(agente_en, d, control)
    if control["problemas"] or control["revision_humana"]:
        R.log("  versión inglesa no verificada: " + "; ".join(control["problemas"])[:300])
        return None

    def pie(texto_pie):
        texto_pie = (texto_pie or "File image.").strip()
        return texto_pie if texto_pie.startswith("File image") else "File image. " + texto_pie

    en = dict(meta)
    en["fuentes"] = [{"medio": f["medio"], "titulo": f["titulo"], "url": f["url"], "rol": f["rol_editorial"]} for f in control["usadas"]]
    en["control_editorial"] = {"version": 2, "grupos_evidencia": control["grupos"], "primarias": control["primarias"], "aporte": (control["aporte"] or {}).get("tipo"), "revisado_humano": False, "tipo": "editorial"}
    en.update({"titulo": d["titulo"].strip(), "entradilla": d.get("entradilla", "").strip(),
               "seccion": "curiosities", "agente": agente_en["slug"],
               "etiquetas": d.get("etiquetas") or meta.get("etiquetas") or []})
    if d.get("lugar"):
        en["lugar"] = d["lugar"].strip()
    en["imagen"] = {**meta["imagen"], "alt": d.get("imagen_alt") or meta["imagen"].get("alt", ""),
                    "pie": pie(d.get("imagen_pie"))}
    if meta.get("imagenes"):
        en["imagenes"] = [{**meta["imagenes"][0], "alt": d.get("imagen2_alt") or meta["imagenes"][0].get("alt", ""),
                           "pie": pie(d.get("imagen2_pie"))}]
    relativo = origen.relative_to(R.RAIZ / "content" / "es").parent
    carpeta = R.RAIZ / "content" / "en" / relativo
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = carpeta / f"{R.slugify(en['titulo'])}.md"
    if ruta.exists():
        return None
    ruta.write_text("---\n" + yaml.safe_dump(en, allow_unicode=True, sort_keys=False, width=1000) + "---\n\n"
                    + d["cuerpo"].strip() + "\n", encoding="utf-8")
    ok, salida = R.check()
    if not ok:
        R.log("  versión inglesa no pasa build.py --check: " + salida[-300:])
        ruta.unlink()
        return None
    R.log(f"  OK {ruta.relative_to(R.RAIZ)} — {en['titulo']}")
    return str(ruta.relative_to(R.RAIZ))


def publicar(rutas: list, ahora: datetime, loteria: str | None = None) -> None:
    msg = f"Secciones independientes {ahora:%Y-%m-%d}: {len(rutas) // 2} curiosidades ES/EN + {int(bool(loteria))} lotería de servicio [servidor]"
    if loteria:
        rutas = [*rutas, loteria]
    R.git("add", "--", *rutas)
    R.git("commit", "-q", "-m", msg)
    if R.git("push", "-q", "origin", "HEAD:main", ok=True).returncode:
        R.git("pull", "-q", "--rebase", "origin", "main")
        R.git("push", "-q", "origin", "HEAD:main")


def _escribir_pares(candidatas: list, tope: int, agente: dict, agente_en: dict) -> list:
    """Escribe y verifica hasta `tope` curiosidades (en español e inglés) de la lista de candidatas."""
    pares = []
    for c in candidatas:
        if len(pares) >= tope:
            break
        ruta = None
        try:
            ruta = escribir(c, agente, datetime.now(R.TZ))
            if not ruta:
                continue
            ruta_en = traducir(ruta, agente_en, datetime.now(R.TZ))
        except Exception as e:  # noqa: BLE001
            R.log(f"  fallo al escribir: {e}")
            ruta_en = None
        if not ruta_en:
            if ruta:
                (R.RAIZ / ruta).unlink()
            R.log(f"descartada (sin versión inglesa verificada): {c.get('tema', '')}")
            continue
        pares.append((ruta, ruta_en))
    return pares


def cobertura_independiente_hoy(ahora):
    n = {"canal": 0, "propia": 0, "loterias": 0}
    ruta = R.RAIZ / "content/es" / ahora.strftime("%Y/%m/%d")
    for p in ruta.glob("*.md"):
        try:
            meta = yaml.safe_load(p.read_text(encoding="utf-8").split("\n---", 1)[0][3:]) or {}
            if meta.get("seccion") == "loterias":
                n["loterias"] += 1
            elif meta.get("seccion") == SECCION:
                vid = meta.get("video") or {}
                es_canal = meta.get("origen_curiosidad") == "short-newtimesfiles" or (isinstance(vid, dict) and "newtimesfiles" in str(vid.get("autor", "")).lower().replace(" ", ""))
                n["canal" if es_canal else "propia"] += 1
        except (OSError, ValueError, TypeError, yaml.YAMLError):
            continue
    return n


def buscar_loterias_diaria():
    ya = "\n".join(publicados_recientes(60, "loterias"))
    usuario = f"""Busca dos propuestas de historia, patrimonio o funcionamiento administrativo de los sorteos en España,
para una pieza informativa de Lucía Navarro. No noticias de última hora, no consejos de apuestas, no estrategias,
no recomendación de jugar, ni promesas de ganancias. Evita temas ya publicados: {ya}.
Cada propuesta debe tener al menos dos documentos independientes verificables (SELAE, BOE, archivos/bibliotecas
nacionales, Ministerio de Hacienda u organismos oficiales admitidos). Nunca inventes URL ni afirmaciones.
Devuelve solo JSON: {{"candidatas":[{{"tema":"hecho verificable","fuentes":[{{"medio":"organismo","url":"https://..."}}]}}]}}.
Si no se sostiene, lista vacía."""
    return R.extraer_json(claude_con_busqueda("Documentalista de servicio público de NewTimes; responde JSON estricto.", usuario)).get("candidatas") or []


def main() -> None:
    ap = argparse.ArgumentParser(description="Curiosidades ES/EN y contenido diario de servicio de loterías.")
    ap.add_argument("--max", type=int, default=1, help="curiosidad propia; el catálogo limita a una diaria")
    ap.add_argument("--canal", type=int, default=1, help="Shorts del canal propio; el catálogo limita a uno diario")
    ap.add_argument("--solo-canal", action="store_true", help="solo el Short, sin curiosidad propia ni pieza de loterías")
    ap.add_argument("--prueba", action="store_true", help="no hace commit ni push")
    a = ap.parse_args()
    ahora = datetime.now(R.TZ)
    config = yaml.safe_load((R.RAIZ / "config/agentes.yaml").read_text(encoding="utf-8"))
    politica = yaml.safe_load(CONFIG_CANAL.read_text(encoding="utf-8")) or {}
    agente = next(x for x in config["es"] if x["slug"] == AGENTE)
    agente_en = next(x for x in config["en"] if x["slug"] == AGENTE)
    hoy = cobertura_independiente_hoy(ahora)
    cupo_canal = max(0, min(1, a.canal, int(politica.get("canal", {}).get("maximo", 1))) - hoy["canal"])
    # El temporizador instalado pasa --max 0 --canal 10: la política diaria prevalece sin reiniciar systemd.
    cupo_propio = 0 if a.solo_canal else max(0, min(1, max(a.max, int(a.canal > 0)), int(politica.get("propias_diarias", 1))) - hoy["propia"])
    pares = []
    if cupo_canal:
        try:
            pares += _escribir_pares(candidatas_canal(2), cupo_canal, agente, agente_en)
        except (R.ErrorAPI, R.Reintentar, ValueError) as e:
            R.log(f"no se pudieron preparar Shorts del canal: {e}")
    if cupo_propio:
        try:
            pares += _escribir_pares(buscar_candidatas(1, publicados_recientes()), cupo_propio, agente, agente_en)
        except (R.ErrorAPI, R.Reintentar, ValueError) as e:
            R.log(f"no se pudieron preparar curiosidades propias: {e}")
    loteria = None
    if not a.solo_canal and hoy["loterias"] < min(1, int(politica.get("loterias_diarias", 1))):
        lucia = next(x for x in config["es"] if x["slug"] == "lucia-navarro")
        try:
            for candidata in buscar_loterias_diaria()[:2]:
                loteria = escribir(candidata, lucia, datetime.now(R.TZ), seccion="loterias")
                if loteria:
                    break
        except (R.ErrorAPI, R.Reintentar, ValueError) as e:
            R.log(f"no se pudo preparar la pieza de lotería: {e}")
    R.informar_gasto()
    if not (pares or loteria) or a.prueba:
        R.log(f"{len(pares)} curiosidades ES/EN y {int(bool(loteria))} piezas de lotería escritas; sin commit")
        return
    publicar([r for par in pares for r in par], ahora, loteria)
    R.log(f"Publicadas {len(pares)} curiosidades ES/EN y {int(bool(loteria))} piezas de lotería")


if __name__ == "__main__":
    main()


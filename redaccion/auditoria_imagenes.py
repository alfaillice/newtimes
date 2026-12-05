#!/usr/bin/env python3
"""Auditoría de imágenes: reproduce la cadena de build.py y dice qué noticia acaba con la
ilustración genérica (sin foto real). Solo lee: no cambia el sitio.

Cadena de build.py (ver preparar_foto, completar_imagenes y asegurar_foto):
  1) imagen de vídeo de YouTube, si la noticia lleva 'video'
  2) imagen principal ('imagen': Commons, url o archivo)
  3) imágenes adicionales ('imagenes') como respaldo
  4) og:image de las fuentes
  5) si nada de lo anterior sirve: ilustración generada (la genérica)

Uso (en GitHub Actions, con red): python3 redaccion/auditoria_imagenes.py [--salida informe.json]
"""
import argparse
import importlib.util
import json
import pathlib
import re
import sys
import tempfile
from types import SimpleNamespace

import yaml

RAIZ = pathlib.Path(__file__).resolve().parent.parent
FM = re.compile(r"^---\n(.*?)\n---\n", re.S)


def cargar_build():
    spec = importlib.util.spec_from_file_location("build", RAIZ / "build.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["build"] = mod  # las dataclasses de build.py necesitan registrar el módulo
    spec.loader.exec_module(mod)
    return mod


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", default="informe-imagenes.json")
    ap.add_argument("--probar", default="", help="JSON con términos de Commons a probar uno a uno")
    args = ap.parse_args()
    b = cargar_build()
    tmp = pathlib.Path(tempfile.mkdtemp())
    salida, cache = tmp / "public", tmp / "cache"
    cache.mkdir(parents=True, exist_ok=True)
    if args.probar:
        art = SimpleNamespace(ruta_fuente="probar", edicion="es", titulo="probar",
                              seccion={"nombre": "probar", "color": "#1f3a5f"}, fecha_iso="")
        for termino in json.loads(args.probar):
            avisos = []
            foto = b._preparar_imagen(art, {"buscar": [termino], "alt": "prueba", "pie": "prueba"}, salida, cache, avisos)
            print("PROBAR", json.dumps({"termino": termino, "ok": bool(foto), "motivo": " / ".join(avisos), "archivo": foto and foto.get("archivo"), "autor": foto and foto.get("autor"), "licencia": foto and foto.get("licencia"), "alt": foto and foto.get("alt")}, ensure_ascii=False))
        return 0
    informe = []
    for p in sorted((RAIZ / "content").glob("*/20*/**/*.md")):
        texto = p.read_text(encoding="utf-8")
        m = FM.match(texto)
        if not m:
            continue
        meta = yaml.safe_load(m.group(1)) or {}
        if "seccion" not in meta:
            continue
        rel = str(p.relative_to(RAIZ))
        edicion = "en" if "/content/en/" in "/" + rel else "es"
        seccion = {"nombre": str(meta.get("seccion")), "color": "#1f3a5f"}
        art = SimpleNamespace(ruta_fuente=rel, edicion=edicion, titulo=str(meta.get("titulo", "")),
                              seccion=seccion, fecha_iso=str(meta.get("fecha", "")))
        avisos = []
        fila = {"ruta": rel, "edicion": edicion, "titulo": art.titulo, "seccion": meta.get("seccion"),
                "fecha": str(meta.get("fecha", ""))[:10], "resultado": None, "motivo": ""}
        # 1) vídeo
        foto = None
        if meta.get("video"):
            vid = meta["video"] if isinstance(meta["video"], dict) else {"id": meta["video"]}
            try:
                foto = b.imagen_de_video(SimpleNamespace(**vars(art), video=vid), salida, cache, avisos)
            except Exception as e:  # noqa: BLE001
                avisos.append(str(e))
            if foto:
                fila.update(resultado="video", motivo="")
                informe.append(fila)
                continue
        # 2) principal
        if meta.get("imagen"):
            foto = b._preparar_imagen(art, meta["imagen"], salida, cache, avisos)
            if foto:
                fila.update(resultado="principal", motivo="")
                informe.append(fila)
                continue
        principal_motivo = " / ".join(avisos)
        avisos.clear()
        # 3) adicionales
        for im in meta.get("imagenes") or []:
            foto = b._preparar_imagen(art, im, salida, cache, avisos)
            if foto:
                fila.update(resultado="adicional", motivo=principal_motivo)
                break
        if foto:
            informe.append(fila)
            continue
        # 4) og:image de fuentes
        for f in meta.get("fuentes") or []:
            url = str(f.get("url", ""))
            og = b.og_de(url, cache) if url.startswith("https://") else ""
            if not og:
                continue
            foto = b._preparar_imagen(art, {"url": og, "autor": str(f.get("medio") or "Fuente"),
                                            "licencia": "source image" if edicion == "en" else "imagen de la fuente",
                                            "alt": art.titulo, "minimo": 600}, salida, cache, avisos)
            if foto:
                fila.update(resultado="og_fuente", motivo=principal_motivo)
                break
        if foto:
            informe.append(fila)
            continue
        # 5) genérica
        fila.update(resultado="GENERICA", motivo=principal_motivo or "sin imagen declarada",
                    imagen=meta.get("imagen"))
        informe.append(fila)
    pathlib.Path(args.salida).write_text(json.dumps(informe, ensure_ascii=False, indent=1), encoding="utf-8")
    cont = {}
    for f in informe:
        cont[f["resultado"]] = cont.get(f["resultado"], 0) + 1
    print("RESUMEN", json.dumps(cont, ensure_ascii=False))
    for f in informe:
        if f["resultado"] != "principal" and f["resultado"] != "video":
            print("DETALLE", json.dumps(f, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())

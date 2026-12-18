#!/usr/bin/env python3
"""Auditoría integral sin red ni cambios en publicaciones. Señales, no dictámenes jurídicos."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
import control_editorial as CE
import control_medios as CM


def auditar(raiz):
    filas = []
    referencias = defaultdict(list)
    textos = defaultdict(list)
    for ed in ("es", "en"):
        for ruta in sorted((raiz / "content" / ed).glob("[0-9][0-9][0-9][0-9]/[0-9][0-9]/[0-9][0-9]/*.md")):
            row = {"ruta": ruta.relative_to(raiz).as_posix(), "edicion": ed, "titulo": "", "agente": "", "seccion": "",
                   "palabras": 0, "dominios": 0, "imagenes_declaradas": 0, "short": False, "video": False,
                   "bloqueos": [], "revision": []}
            filas.append(row)
            b, r = row["bloqueos"], row["revision"]
            try:
                _, y, cuerpo = ruta.read_text(encoding="utf-8-sig").split("---", 2)
                m = yaml.safe_load(y)
                if not isinstance(m, dict):
                    raise ValueError("cabecera no es mapa")
            except Exception:
                b.append("cabecera_invalida")
                continue
            row.update({k: str(m.get(k) or "") for k in ("titulo", "agente", "seccion")})
            row["palabras"] = len(cuerpo.split())
            if row["palabras"] < 150:
                r.append("texto_breve_revisar_valor")
            if m.get("propio") is True and not row["agente"]:
                row["agente"] = "autor-humano"
            if not all(row[k] for k in ("titulo", "agente", "seccion")):
                b.append("metadatos_incompletos")
            control = m.get("control_editorial") or {}
            if m.get("propio") is not True and (not isinstance(control, dict) or control.get("version") != 2):
                r.append("sin_verificacion_v2")
            fuentes = [f for f in (m.get("fuentes") or []) if isinstance(f, dict)]
            urls = [CE.canonica(f.get("url")) for f in fuentes]
            dominios = {re.sub(r"^https://([^/]+).*", r"\1", u) for u in urls if u}
            row["dominios"] = len(dominios)
            if any(not u for u in urls):
                r.append("url_fuente_invalida")
            if len(set(urls)) < len(urls):
                r.append("fuente_repetida")
            if len(dominios) < 2:
                r.append("menos_de_dos_dominios")
            if any(CE.alerta_titulos(row["titulo"], f.get("titulo", "")) for f in fuentes):
                r.append("posible_fuente_irrelevante")
            if CE.riesgo(row["titulo"], str(m.get("entradilla", "")) + " " + cuerpo):
                if not (isinstance(control, dict) and control.get("revisado_humano") is True):
                    r.append("alto_impacto_sin_revision_humana_registrada")
            if CE.necesita_primaria(row["titulo"], m.get("entradilla", ""), row["seccion"]) and not (isinstance(control, dict) and control.get("primarias")):
                r.append("revisar_documento_primario")
            imagenes = [m.get("imagen")] + (m["imagenes"] if isinstance(m.get("imagenes"), list) else [])
            for idx, img in enumerate(imagenes):
                if not isinstance(img, dict) or not img:
                    if idx == 0:
                        r.append("sin_imagen_principal_declarada")
                    continue
                row["imagenes_declaradas"] += 1
                if img.get("commons") or img.get("buscar"):
                    r.append("commons_pendiente_de_comprobar_archivo_real")
                    key = "commons:" + CE.normal(img["commons"]) if img.get("commons") else "consulta:" + CE.normal(img["buscar"])
                    referencias[(ed, key)].append((row, idx))
                elif img.get("url") or img.get("archivo"):
                    if not CM.evidencia_licencia(img):
                        b.append("imagen_directa_sin_evidencia_licencia")
                    else:
                        r.append("imagen_directa_requiere_revision_visual")
                    key = "directa:" + str(img.get("url") or img.get("archivo"))
                    referencias[(ed, key)].append((row, idx))
                else:
                    r.append("declaracion_imagen_incompleta")
                if not img.get("alt") or not img.get("pie"):
                    r.append("imagen_sin_alt_o_pie")
            row["short"] = bool(m.get("short"))
            if row["short"] and not CM.short_acreditado(m["short"]):
                b.append("short_sin_manifiesto_verificable")
            row["video"] = bool(m.get("video"))
            if row["video"]:
                from types import SimpleNamespace
                if not CM.video_apto(SimpleNamespace(titulo=row["titulo"], entradilla=m.get("entradilla", "")), m["video"]):
                    r.append("video_externo_relevancia_pendiente")
            normal = CE.normal(cuerpo)
            if normal:
                textos[(ed, hashlib.sha256(normal.encode()).hexdigest())].append(row)
    for (_, clave), refs in referencias.items():
        if len({r["ruta"] for r, _ in refs}) > 1:
            flag = "consulta_imagen_repetida_no_prueba_foto_igual" if clave.startswith("consulta:") else "recurso_imagen_declarado_repetido"
            for row, _ in refs:
                row["revision"].append(flag)
    for grupo in textos.values():
        if len(grupo) > 1:
            for row in grupo:
                row["revision"].append("cuerpo_identico")
    for row in filas:
        for k in ("bloqueos", "revision"):
            row[k] = sorted(set(row[k]))
        row["estado"] = "bloquear_medio_o_revisar" if row["bloqueos"] else "revision" if row["revision"] else "sin_alertas_estructurales"
    return filas


def resumen(filas):
    return {"articulos": len(filas), "ediciones": dict(Counter(r["edicion"] for r in filas)),
            "estados": dict(Counter(r["estado"] for r in filas)),
            "bloqueos": dict(Counter(x for r in filas for x in r["bloqueos"])),
            "revision": dict(Counter(x for r in filas for x in r["revision"])),
            "por_agente": {a: {"articulos": len(rs), "bloqueos": sum(bool(r["bloqueos"]) for r in rs),
                                "alertas": dict(Counter(x for r in rs for x in r["revision"] + r["bloqueos"]))}
                           for a in sorted({r["agente"] for r in filas}) if (rs := [r for r in filas if r["agente"] == a])},
            "alcance": "Markdown y metadatos de todo el checkout; NO acredita licencias reales, bytes servidos, fotogramas, veracidad de cada afirmación ni aprobación de AdSense."}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, default=RAIZ)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--public", type=Path, help="opcional: comprueba además HTML y archivos del directorio generado del VPS")
    args = p.parse_args()
    filas = auditar(args.root)
    if not filas:
        raise SystemExit("No se encontraron artículos fechados: auditoría incompleta")
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / "hemeroteca.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]))
        w.writeheader()
        w.writerows({**r, "bloqueos": " | ".join(r["bloqueos"]), "revision": " | ".join(r["revision"])} for r in filas)
    datos = resumen(filas)
    if args.public:
        from servidor.auditar_imagenes import piezas, NO_ACREDITADAS
        medias = list(piezas(args.public))
        if not medias:
            raise SystemExit("Directorio público sin medios: no se acredita la revisión de producción")
        huellas, apariciones = {}, defaultdict(set)
        for m in medias:
            src = m.get("src", "")
            flags = []
            if m["clase"] in NO_ACREDITADAS or m["clase"] == "fotograma-youtube":
                flags.append("credito_no_acredita_derechos")
            if m["tipo"] == "video":
                flags.append("comprobar_fotogramas_y_manifiesto")
            archivo = (args.public / src.lstrip("/").split("?")[0]).resolve()
            if not archivo.is_relative_to(args.public.resolve()) or not src.startswith("/") or not archivo.is_file():
                flags.append("archivo_local_no_verificado")
            elif m["tipo"] != "video":
                try:
                    if src not in huellas:
                        huellas[src] = CM.huella(archivo)
                    apariciones[huellas[src]].add(m["pagina"])
                except Exception:
                    flags.append("imagen_no_decodificable")
            m["alertas"] = flags
        for m in medias:
            h = huellas.get(m["src"])
            if h is not None and len(apariciones[h]) > 1:
                m["alertas"].append("huella_repetida_revisar")
            m["alertas"].append("pertinencia_visual_y_licencia_real_pendientes")
        with (args.out / "medios_renderizados.csv").open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(medias[0]))
            w.writeheader()
            w.writerows({**m, "alertas": " | ".join(m["alertas"])} for m in medias)
        datos["medios_renderizados"] = {"recursos": len(medias), "paginas": len({m["pagina"] for m in medias}),
            "alertas": dict(Counter(x for m in medias for x in m["alertas"]))}
    (args.out / "resumen.json").write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in datos.items() if k != "por_agente"}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

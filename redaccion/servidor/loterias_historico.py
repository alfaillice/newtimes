"""Histórico de resultados de la sección Loterías, para el buscador de sorteos anteriores.

selae.py y once.py guardan aquí cada resultado que publican (nunca se inventa ni se rellena hacia
atrás: el histórico empieza el día en que entró en marcha, 15/12/2026). Se guarda fuera de la web,
en /srv/newtimes/loterias-historico/, un fichero por juego y año (<clave>-<AAAA>.json, {fecha: resultado}),
porque cada construcción rehace la carpeta pública. publicar() copia esos ficheros a
/loterias/historico/ y escribe /loterias/historico/indice.json con los juegos y fechas disponibles.
"""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

DIR = Path("/srv/newtimes/loterias-historico")


def clave_once(juego: str) -> str:
    """«Cupón Diario» -> «ONCE-cupon-diario»."""
    t = unicodedata.normalize("NFKD", juego).encode("ascii", "ignore").decode().lower()
    return "ONCE-" + re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def guardar(carpeta: Path, clave: str, nombre: str, fecha: str, registro: dict) -> bool:
    """Guarda (o actualiza) el resultado de un sorteo. Devuelve True si cambió algo."""
    if not re.fullmatch(r"\d{4}-\d\d-\d\d", fecha or "") or not re.fullmatch(r"[A-Za-z0-9-]+", clave):
        return False
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = carpeta / f"{clave}-{fecha[:4]}.json"
    datos = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {"nombre": nombre, "sorteos": {}}
    if datos["sorteos"].get(fecha) == registro and datos.get("nombre") == nombre:
        return False
    datos["nombre"] = nombre
    datos["sorteos"][fecha] = registro
    ruta.write_text(json.dumps(datos, ensure_ascii=False, sort_keys=True), encoding="utf-8")
    return True


def publicar(carpeta: Path, salida: Path) -> None:
    """Copia el histórico a <salida>/loterias/historico/ y escribe su índice."""
    destino = salida / "loterias" / "historico"
    if not (salida / "loterias").exists():
        return
    destino.mkdir(exist_ok=True)
    juegos: dict = {}
    for ruta in sorted(carpeta.glob("*-[0-9][0-9][0-9][0-9].json")) if carpeta.exists() else []:
        try:
            datos = json.loads(ruta.read_text(encoding="utf-8"))
        except ValueError:
            continue
        clave = ruta.stem[:-5]
        j = juegos.setdefault(clave, {"clave": clave, "nombre": datos.get("nombre") or clave, "fechas": []})
        j["fechas"].extend(datos.get("sorteos", {}).keys())
        (destino / ruta.name).write_text(ruta.read_text(encoding="utf-8"), encoding="utf-8")
    for j in juegos.values():
        j["fechas"].sort(reverse=True)
    (destino / "indice.json").write_text(json.dumps({"juegos": list(juegos.values())}, ensure_ascii=False),
                                         encoding="utf-8")

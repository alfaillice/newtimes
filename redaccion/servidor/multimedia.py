#!/usr/bin/env python3
"""Vega: preparación de fotografías verificadas, independiente del redactor."""
import argparse
import hashlib
import json
import sys
import tempfile
import time
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
import build
TZ = ZoneInfo("Europe/Madrid")


def firma_medios(x):
    """Una revisión del pie, origen o acreditación invalida el estado anterior."""
    datos = [x.imagen, x.imagenes, x.titulo, x.entradilla, x.etiquetas]
    return hashlib.sha256(json.dumps(datos, ensure_ascii=False, sort_keys=True, default=str).encode()).hexdigest()


def supervision_reciente(x, ahora, ventana):
    try:
        fecha = datetime.fromisoformat(str(x.supervision.get("medios") or ""))
        return fecha.tzinfo is not None and ahora - ventana <= fecha <= ahora
    except (ValueError, TypeError):
        return False


def ordenar_candidatos(arts, ready, intentos, ahora, ventana, limite):
    """Prioriza cambios del supervisor y alterna ediciones en cada turno.
    Los intentos fallidos no monopolizan los primeros puestos indefinidamente.
    """
    colas = {"es": [], "en": []}
    for x in arts:
        firma = firma_medios(x)
        preparado = ready.get(x.ruta_fuente, {}).get("firma") == firma
        anterior = intentos.get(x.ruta_fuente, {})
        ultima = anterior.get("fecha", "") if anterior.get("firma") == firma else ""
        clave = (not (supervision_reciente(x, ahora, ventana) and not preparado and not ultima),
                 preparado, ultima, -x.fecha.timestamp())
        colas[x.edicion].append((clave, x))
    for cola in colas.values():
        cola.sort(key=lambda t: t[0])
    salida = []
    mientras = True
    while mientras and len(salida) < limite:
        mientras = False
        for ed in ("es", "en"):
            if colas[ed] and len(salida) < limite:
                salida.append(colas[ed].pop(0)[1])
                mientras = True
    return salida


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max", type=int, default=10)
    ap.add_argument("--horas", type=int, default=24)
    ap.add_argument("--estado", type=Path, default=Path("/srv/newtimes/.estado-multimedia.json"))
    ap.add_argument("--marca", type=Path, default=Path("/srv/newtimes/.media-pendiente"))
    a = ap.parse_args()
    ahora = datetime.now(TZ)
    ventana = timedelta(hours=max(1, min(24, a.horas)))
    try:
        anterior = json.loads(a.estado.read_text())
    except (OSError, ValueError):
        anterior = {}
    cfg = build.cargar_config()
    arts = []
    for ed in ("es", "en"):
        if cfg["ediciones"][ed].get("activa"):
            arts += [x for x in build.cargar_articulos(cfg, ed, TZ, [], [])
                     if ahora - ventana <= x.fecha <= ahora or supervision_reciente(x, ahora, ventana)]
    firmas = {x.ruta_fuente: firma_medios(x) for x in arts}
    # Las entradas de estado antiguas (sin firma) o con otra revisión no son evidencia.
    ready = {k: v for k, v in (anterior.get("ready") or {}).items() if v.get("firma") == firmas.get(k) and k in firmas}
    intentos = {k: v for k, v in (anterior.get("intentos") or {}).items() if k in firmas}
    resultados = []
    candidatos = ordenar_candidatos(arts, ready, intentos, ahora, ventana, max(0, a.max))
    # Mantener las cuotas existentes y reservar una parte para cada edición activa.
    ediciones = [ed for ed in ("es", "en") if any(x.edicion == ed for x in candidatos)]
    with tempfile.TemporaryDirectory(prefix="newtimes-media-") as tmp:
        for ed in ediciones:
            build._LIMITE_RED = time.monotonic() + 65 / len(ediciones)
            build._RESTANTES_RED = 40 // len(ediciones)
            for x in (x for x in candidatos if x.edicion == ed):
                avisos = []
                build.preparar_foto(x, Path(tmp), RAIZ / ".cache" / "img", avisos)
                f = x.foto
                intentos[x.ruta_fuente] = {"firma": firmas[x.ruta_fuente], "fecha": ahora.isoformat()}
                if f:
                    ready[x.ruta_fuente] = {"firma": firmas[x.ruta_fuente], "archivo": f["archivo"],
                                            "licencia": f["licencia"], "autor": f["autor"]}
                else:
                    ready.pop(x.ruta_fuente, None)
                resultados.append({"ruta": x.ruta_fuente, "foto": bool(f), "aviso": " / ".join(avisos)[:250]})
    info = {"generado": ahora.isoformat(), "recientes": len(arts), "revisadas": len(resultados),
            "ready": ready, "intentos": intentos, "resultados": resultados}
    a.estado.parent.mkdir(parents=True, exist_ok=True)
    tmp = a.estado.with_suffix(".tmp")
    tmp.write_text(json.dumps(info, ensure_ascii=False, indent=2))
    tmp.replace(a.estado)
    if (anterior.get("ready") or {}) != ready:
        a.marca.touch()
    print(f"Vega: {len(resultados)} noticias revisadas, {len(ready)}/{len(arts)} con fotografía acreditada preparada")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

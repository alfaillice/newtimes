#!/usr/bin/env python3
"""Vega: preparación de fotografías verificadas, independiente del redactor."""
import argparse
import json
import sys
import tempfile
import time
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
RAIZ=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(RAIZ))
import build
TZ=ZoneInfo("Europe/Madrid")

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--max",type=int,default=10)
    ap.add_argument("--horas",type=int,default=24)
    ap.add_argument("--estado",type=Path,default=Path("/srv/newtimes/.estado-multimedia.json"))
    ap.add_argument("--marca",type=Path,default=Path("/srv/newtimes/.media-pendiente"))
    a=ap.parse_args()
    ahora=datetime.now(TZ)
    try: anterior=json.loads(a.estado.read_text())
    except (OSError,ValueError): anterior={}
    cfg=build.cargar_config()
    arts=[]
    for ed in ("es","en"):
        if cfg["ediciones"][ed].get("activa"):
            arts += [x for x in build.cargar_articulos(cfg,ed,TZ,[],[]) if ahora-timedelta(hours=min(24,a.horas)) <= x.fecha <= ahora]
    arts.sort(key=lambda x:x.fecha,reverse=True)
    candidatas_antes=dict(anterior.get("candidatas") or anterior.get("ready") or {})
    candidatas=dict(candidatas_antes)
    repasos=dict(anterior.get("repasos") or {})
    ready={}
    registro=build.CM.RegistroFotos()
    resultados=[]
    # Por turnos se investigan primero los artículos recientes sin fotografía.
    arts.sort(key=lambda x:(repasos.get(x.ruta_fuente,""), x.ruta_fuente in candidatas_antes))
    build._LIMITE_RED=time.monotonic()+65
    build._RESTANTES_RED=40
    with tempfile.TemporaryDirectory(prefix="newtimes-media-") as tmp:
        for x in arts[:a.max]:
            avisos=[]
            build.preparar_foto(x,Path(tmp),RAIZ/".cache"/"img",avisos,registro=registro)
            f=x.foto or (x.fotos_extra[0] if x.fotos_extra else None)
            repasos[x.ruta_fuente]=ahora.isoformat()
            if f:
                ready[x.ruta_fuente]={"archivo":f["archivo"],"licencia":f["licencia"],"autor":f["autor"]}
                candidatas[x.ruta_fuente]=ready[x.ruta_fuente]
            else:
                candidatas.pop(x.ruta_fuente,None)
            resultados.append({"ruta":x.ruta_fuente,"foto":bool(f),"aviso":" / ".join(avisos)[:250]})
    activos={x.ruta_fuente for x in arts}
    ready={k:v for k,v in ready.items() if k in activos}
    candidatas={k:v for k,v in candidatas.items() if k in activos}
    repasos={k:v for k,v in repasos.items() if k in activos}
    info={"generado":ahora.isoformat(),"recientes":len(arts),"revisadas":len(resultados),"ready":ready,
          "candidatas":candidatas,"repasos":repasos,"resultados":resultados}
    a.estado.parent.mkdir(parents=True,exist_ok=True)
    tmp=a.estado.with_suffix(".tmp"); tmp.write_text(json.dumps(info,ensure_ascii=False,indent=2)); tmp.replace(a.estado)
    if any(candidatas_antes.get(r["ruta"]) != candidatas.get(r["ruta"]) for r in resultados):
        a.marca.touch()
    print(f"Vega: {len(resultados)} noticias revisadas, {len(ready)}/{len(arts)} con fotografía acreditada preparada (pendiente de validación global al publicar)")
    return 0
if __name__=="__main__":
    raise SystemExit(main())

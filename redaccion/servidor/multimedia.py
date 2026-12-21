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
    ready=dict(anterior.get("ready") or {})
    resultados=[]
    # Por turnos se investigan primero los artículos recientes sin fotografía.
    arts.sort(key=lambda x:x.ruta_fuente in ready)
    build._LIMITE_RED=time.monotonic()+65
    build._RESTANTES_RED=40
    with tempfile.TemporaryDirectory(prefix="newtimes-media-") as tmp:
        for x in arts[:a.max]:
            avisos=[]
            build.preparar_foto(x,Path(tmp),RAIZ/".cache"/"img",avisos)
            f=x.foto
            if f:
                ready[x.ruta_fuente]={"archivo":f["archivo"],"licencia":f["licencia"],"autor":f["autor"]}
            resultados.append({"ruta":x.ruta_fuente,"foto":bool(f),"aviso":" / ".join(avisos)[:250]})
    activos={x.ruta_fuente for x in arts}
    ready={k:v for k,v in ready.items() if k in activos}
    info={"generado":ahora.isoformat(),"recientes":len(arts),"revisadas":len(resultados),"ready":ready,"resultados":resultados}
    a.estado.parent.mkdir(parents=True,exist_ok=True)
    tmp=a.estado.with_suffix(".tmp"); tmp.write_text(json.dumps(info,ensure_ascii=False,indent=2)); tmp.replace(a.estado)
    if any((anterior.get("ready") or {}).get(k)!=v for k,v in ready.items()):
        a.marca.touch()
    print(f"Vega: {len(resultados)} noticias revisadas, {len(ready)}/{len(arts)} con fotografía acreditada preparada")
    return 0
if __name__=="__main__":
    raise SystemExit(main())

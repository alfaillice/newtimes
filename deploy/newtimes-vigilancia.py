#!/usr/bin/env python3
"""Dirección operativa: supervisión de disponibilidad y huecos de publicación."""
import json,subprocess,urllib.request
from datetime import datetime,timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
import yaml
TZ=ZoneInfo("Europe/Madrid")
ROOT=Path("/srv/newtimes/redactor/content")
STATE=Path("/var/lib/newtimes-vigilancia/estado.json")
SERVICIOS={"es":"newtimes-redactor.service","en":"newtimes-redactor-en.service","web":"newtimes-actualizar.service"}
def activo(unidad):
    return subprocess.run(["/usr/bin/systemctl","show",unidad,"-p","ActiveState","--value"],capture_output=True,text=True,timeout=10).stdout.strip() in {"active","activating","reloading"}
def lanzar(clave,anterior,ahora):
    if activo(SERVICIOS[clave]):return False
    if clave=="es" and activo("newtimes-recuperacion-es.service"):return False
    ultimo=anterior.get(clave)
    if ultimo and ahora-datetime.fromisoformat(ultimo)<timedelta(minutes=30):return False
    r=subprocess.run(["/usr/bin/systemctl","start","--no-block",SERVICIOS[clave]],capture_output=True,text=True,timeout=15)
    if r.returncode==0:
        anterior[clave]=ahora.isoformat();return True
    return False
def reciente(ed,ahora):
    fechas=[]
    for dia in (ahora.date(),(ahora-timedelta(days=1)).date()):
        for p in (ROOT/ed/dia.strftime("%Y/%m/%d")).glob("*.md"):
            try:
                marca=p.read_text().split("\n---",1)[0][3:]; m=yaml.safe_load(marca)
                if m.get("seccion") in {"curiosidades","curiosities","loterias","lotteries"}:continue
                f=datetime.fromisoformat(str(m["fecha"]))
                if f.tzinfo and f<=ahora: fechas.append(f)
            except (OSError,ValueError,TypeError,KeyError,yaml.YAMLError):continue
    return max(fechas,default=None)
def comprobar():
    ahora=datetime.now(TZ)
    try: viejo=json.loads(STATE.read_text())
    except (OSError,ValueError):viejo={}
    lanzados=viejo.get("lanzados") or {}; datos={"generado":ahora.isoformat(),"lanzados":lanzados,"ediciones":{}}
    for ed in ("es","en"):
        f=reciente(ed,ahora); edad=(ahora-f).total_seconds()/60 if f else None
        recup=edad is None or edad>90
        datos["ediciones"][ed]={"ultima":f.isoformat() if f else None,"silencio_min":edad,"recuperacion":lanzar(ed,lanzados,ahora) if recup else False}
    for ruta in ("https://newtimes.news/","https://newtimes.news/en/"):
        try:
            with urllib.request.urlopen(urllib.request.Request(ruta,headers={"User-Agent":"NewTimesBot/1.0"}),timeout=10) as r:
                if r.status!=200:raise OSError(str(r.status))
        except OSError:
            datos["reparar_web"]=lanzar("web",lanzados,ahora);break
    else:datos["web"]="HTTP 200 ambas ediciones"
    STATE.parent.mkdir(parents=True,exist_ok=True)
    tmp=STATE.with_suffix(".tmp");tmp.write_text(json.dumps(datos,ensure_ascii=False));tmp.replace(STATE)
    print(json.dumps(datos,ensure_ascii=False))
if __name__=="__main__":comprobar()

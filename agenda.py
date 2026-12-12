"""«Será noticia» y el comprobador de la Lotería de Navidad: páginas propias, fuera del flujo de noticias."""
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent
MESES_CORTOS = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def _ics_texto(t: str) -> str:
    return t.replace("\\", "\\\\").replace(";", "\;").replace(",", "\\,").replace("\n", "\\n")


def _ics(ev: dict, url: str, tz) -> str:
    dia = ev["fecha"]
    if ev.get("hora"):
        h, m = map(int, ev["hora"].split(":"))
        ini = datetime(dia.year, dia.month, dia.day, h, m, tzinfo=tz).astimezone(timezone.utc)
        cuando = [f"DTSTART:{ini:%Y%m%dT%H%M%SZ}", f"DTEND:{ini + timedelta(hours=1):%Y%m%dT%H%M%SZ}"]
    else:
        cuando = [f"DTSTART;VALUE=DATE:{dia:%Y%m%d}", f"DTEND;VALUE=DATE:{dia + timedelta(days=1):%Y%m%d}"]
    lineas = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//NewTimes.news//Sera noticia//ES", "BEGIN:VEVENT",
              f"UID:{ev['id']}@newtimes.news", f"DTSTAMP:{dia:%Y%m%d}T000000Z", *cuando,
              f"SUMMARY:{_ics_texto(ev['titulo'])}", f"DESCRIPTION:{_ics_texto(ev['decide'])}", f"URL:{url}",
              "END:VEVENT", "END:VCALENDAR"]
    return "\r\n".join(lineas) + "\r\n"


def cargar(hoy: date) -> dict:
    datos = yaml.safe_load((RAIZ / "config/agenda.yaml").read_text(encoding="utf-8"))
    eventos = sorted(datos["eventos"], key=lambda e: (e["fecha"], e.get("hora") or ""))
    for e in eventos:
        e["dias"] = (e["fecha"] - hoy).days
        e["mes"] = MESES_CORTOS[e["fecha"].month - 1]
    return {"revisado": datos["revisado"], "proximos": [e for e in eventos if e["dias"] >= 0],
            "pasados": [e for e in reversed(eventos) if e["dias"] < 0][:10]}


def construir(c, base_ctx):
    agenda = cargar(c.ahora.date())
    for e in agenda["proximos"]:
        c.escribir(f"/sera-noticia/{e['id']}.ics", _ics(e, c.cfg["url"] + "/sera-noticia/#" + e["id"], c.tz), sitemap=False)
    c.escribir("/sera-noticia/", c.render("es/sera-noticia.html", **base_ctx, agenda=agenda, seccion_actual="sera-noticia"),
               prioridad="0.7", lastmod=agenda["revisado"])
    c.escribir("/loteria-navidad/", c.render("es/loteria.html", **base_ctx), prioridad="0.7")

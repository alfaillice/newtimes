"""Lector de resultados de SELAE (redaccion/servidor/selae.py) con páginas guardadas el 13/12/2026."""
import sys
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "redaccion" / "servidor"))
import selae  # noqa: E402

D = RAIZ / "tests" / "selae"


def _leer(nombre, id_juego):
    return selae.leer((D / f"m-{nombre}.html").read_text(encoding="utf-8"), id_juego)


def test_euromillones():
    r = _leer("euromillones", "EMIL")
    assert r["fecha"] == "2026-12-11"
    assert r["combinacion"] == [22, 25, 32, 37, 39]
    assert r["extras"] == [{"etiqueta": "Estrellas", "valores": [3, 4]}]
    assert r["destacados"][0] == {"etiqueta": "Millón", "valor": "JFG74726"}
    assert len(r["premios"]) == 13 and r["premios"][1] == {"categoria": "2 (5+1)", "acertantes": 4, "premio": 246297.05}
    assert r["bote"] == 17000000


def test_primitiva_y_eurodreams():
    r = _leer("primitiva", "LAPR")
    assert r["combinacion"] == [6, 32, 36, 37, 42, 45]
    assert [e["etiqueta"] for e in r["extras"]] == ["Complementario", "Reintegro"]
    assert r["destacados"][0]["valor"] == "8153095"
    e = _leer("eurodreams", "EDMS")
    assert e["fecha"] == "2026-12-10" and e["extras"][0]["valores"] == [4]


def test_loteria_nacional():
    r = _leer("loteria-nacional", "LNAC")
    assert r["fecha"] == "2026-12-12"
    assert r["destacados"][0] == {"etiqueta": "Primer premio", "valor": "79.584"}
    assert any(d["etiqueta"] == "Reintegros" and d["valor"] == "2 · 4 · 9" for d in r["destacados"])
    assert r["premios"][0]["premio"] == 60000.0 and r["premios"][0]["acertantes"] is None


def test_sorteo_pendiente_no_se_publica():
    assert _leer("bonoloto", "BONO") is None
    assert _leer("elgordo", "ELGR") is None


def test_validacion_rechaza_combinaciones_raras():
    r = _leer("euromillones", "EMIL")
    r["combinacion"] = [22, 25, 32, 37, 99]
    assert not selae.valido(r)


def test_ultimo_sorteo():
    dias = {"2": "22:00", "5": "22:00"}
    tz = selae.TZ
    assert str(selae.ultimo_sorteo(dias, datetime(2026, 12, 12, 18, 0, tzinfo=tz))) == "2026-12-11"
    assert str(selae.ultimo_sorteo(dias, datetime(2026, 12, 11, 21, 0, tzinfo=tz))) == "2026-12-08"


def test_quintuple_lototurf_y_nino():
    q = _leer("quintupleplus", "QUPL")
    assert q["combinacion"] == [4, 5, 1, 5, 2] and q["extras"][0] == {"etiqueta": "Plus", "valores": [4]}
    assert _leer("lototurf", "LOTU") is None  # pendiente el 13/12 por la noche
    n = _leer("loteria-nino", "NINO")
    assert n["fecha"] == "2026-01-06" and n["destacados"][0] == {"etiqueta": "Primer premio", "valor": "06.703"}


def test_quiniela_y_quinigol():
    q = _leer("quiniela", "LAQU")
    assert q["fecha"] == "2026-12-13" and len(q["partidos"]) == 15 and q.get("provisional")
    assert q["partidos"][0] == {"n": "1", "local": "Levante", "visitante": "Alavés", "marcador": "3-3",
                                "final": True, "estado": "Fin.", "signo": "X"}
    g = _leer("quinigol", "QGOL")
    assert len(g["partidos"]) == 6 and g["partidos"][1]["signo"] == "0-M"

def test_excepcion_loteria_navidad():
    dias = {"4":"21:30","6":"14:30","2026-12-19":None}
    assert str(selae.ultimo_sorteo(dias,datetime(2026,12,19,19,0,tzinfo=selae.TZ))) == "2026-12-17"

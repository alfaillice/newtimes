"""Lector de resultados de la Lotería de Navidad (redaccion/servidor/loteria.py) y páginas de servicio."""
import sys
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "redaccion" / "servidor"))
sys.path.insert(0, str(RAIZ))
import loteria  # noqa: E402
import especiales  # noqa: E402

MUESTRA = [{"primerPremio": {"decimo": "79432", "prize": 40000000},
            "segundoPremio": {"decimo": "70048"},
            "tercerosPremios": [{"decimo": "90693"}],
            "cuartosPremios": [{"decimo": "11840"}, {"decimo": "61327"}],
            "quintosPremios": [{"decimo": "04536", "prize": 6000}, {"numero": 41474}],
            "extraccionesDeCincoCifras": [{"decimo": "00123"}, {"decimo": "79432"}],
            "reintegros": [{"decimo": "2"}], "centenas": [{"decimo": "79400"}]}]


def test_leer_reparte_por_premio():
    r = loteria.leer(MUESTRA)
    assert r["primero"] == "79432" and r["segundo"] == "70048" and r["tercero"] == "90693"
    assert r["cuartos"] == ["11840", "61327"]
    assert r["quintos"] == ["04536", "41474"]          # el importe 6000 no se toma por un número
    assert r["pedrea"] == ["00123"]                     # el Gordo no cuenta también como pedrea; centenas fuera


def test_mezclar_nunca_pierde_datos():
    a = {"primero": "79432", "cuartos": ["11840", "61327"], "pedrea": ["00001"]}
    b = {"primero": "", "cuartos": ["11840"], "pedrea": ["00002"]}
    m = loteria.mezclar(a, b)
    assert m["primero"] == "79432" and m["cuartos"] == ["11840", "61327"] and m["pedrea"] == ["00001", "00002"]


def test_completo():
    r = {"primero": "1", "segundo": "2", "tercero": "3", "cuartos": ["a", "b"], "quintos": list("12345678"),
         "pedrea": [f"{i:05d}" for i in range(1794)]}
    assert loteria.completo(r)
    r["pedrea"] = r["pedrea"][:-1]
    assert not loteria.completo(r)


def test_config_y_aviso_portada():
    datos = especiales.cargar_loteria()
    assert datos["premios_decimo"]["primero"] == 400000
    from datetime import datetime
    from zoneinfo import ZoneInfo
    tz = ZoneInfo("Europe/Madrid")
    sorteo = date.fromisoformat(str(datos["fecha"]))
    antes = especiales.estado_loteria(datos, datetime(sorteo.year, sorteo.month, sorteo.day - 10, 12, tzinfo=tz))
    assert antes and "Faltan 10 días" in antes["texto"]
    assert especiales.estado_loteria(datos, datetime(sorteo.year, 6, 1, tzinfo=tz)) is None


def test_euros():
    assert especiales.euros(400000) == "400.000 €"
    assert especiales.euros(960) == "960 €"
    assert especiales.euros(12.5) == "12,50 €"


def test_lee_pagina_combinacionganadora_durante_el_sorteo():
    """Página guardada el 22/12/2026 a las 10:00: aún sin Gordo y con tres quintos."""
    html = (RAIZ / "tests" / "selae" / "navidad-en-curso.html").read_text(encoding="utf-8")
    r = loteria.leer_html(html)
    assert r["primero"] == "" and r["quintos"] == ["46081", "80438", "94529"]
    assert r["pedrea"] == [] and r["cuartos"] == []

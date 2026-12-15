"""Histórico del buscador de sorteos anteriores (redaccion/servidor/loterias_historico.py, selae.py, once.py)."""
import json
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "redaccion" / "servidor"))
import loterias_historico as h  # noqa: E402

SERV = RAIZ / "redaccion" / "servidor"


def test_guardar_y_publicar(tmp_path):
    carpeta, web = tmp_path / "hist", tmp_path / "web"
    (web / "loterias").mkdir(parents=True)
    r = {"id": "EMIL", "fecha": "2026-12-11", "combinacion": [22, 25, 32, 37, 39]}
    assert h.guardar(carpeta, "EMIL", "Euromillones", "2026-12-11", r)
    assert not h.guardar(carpeta, "EMIL", "Euromillones", "2026-12-11", r)  # sin cambios
    h.guardar(carpeta, "EMIL", "Euromillones", "2027-01-02", dict(r, fecha="2027-01-02"))
    assert not h.guardar(carpeta, "../x", "Malo", "2026-12-11", r)
    assert not h.guardar(carpeta, "EMIL", "Euromillones", "", r)
    h.publicar(carpeta, web)
    ind = json.loads((web / "loterias/historico/indice.json").read_text())
    assert ind["juegos"] == [{"clave": "EMIL", "nombre": "Euromillones", "fechas": ["2027-01-02", "2026-12-11"]}]
    d = json.loads((web / "loterias/historico/EMIL-2026.json").read_text())
    assert d["sorteos"]["2026-12-11"]["combinacion"] == [22, 25, 32, 37, 39]


def test_clave_once():
    assert h.clave_once("Cupón Diario") == "ONCE-cupon-diario"
    assert h.clave_once("Sueldazo Fin de Semana") == "ONCE-sueldazo-fin-de-semana"


def test_selae_y_once_guardan(tmp_path):
    web, hist = tmp_path / "web", tmp_path / "hist"
    (web / "loterias").mkdir(parents=True)
    subprocess.run([sys.executable, SERV / "selae.py", "--salida", web, "--cache", tmp_path / "s.json",
                    "--historico", hist, "--archivo", f"EMIL={RAIZ / 'tests/selae/m-euromillones.html'}"], check=True)
    subprocess.run([sys.executable, SERV / "once.py", "--salida", web, "--cache", tmp_path / "o.json",
                    "--historico", hist, "--archivo", RAIZ / "tests/once-muestra.xml"], check=True)
    ind = json.loads((web / "loterias/historico/indice.json").read_text())
    claves = {j["clave"]: j for j in ind["juegos"]}
    assert claves["EMIL"]["fechas"] == ["2026-12-11"]
    assert any(c.startswith("ONCE-") for c in claves)

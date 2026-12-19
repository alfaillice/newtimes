"""Curiosidades desde el canal propio: sin red ni API (se sustituyen las llamadas)."""
import importlib.util
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "redaccion" / "servidor"))
spec = importlib.util.spec_from_file_location("curiosidades", RAIZ / "redaccion" / "servidor" / "curiosidades.py")
cur = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cur)

AHORA = datetime.now(timezone.utc)


def video(vid, dias=3, titulo="La torre que nadie terminó"):
    return {"artista": "Newtimes Files", "canal": "https://www.youtube.com/@newtimesfiles", "id": vid,
            "titulo": titulo, "publicado": AHORA - timedelta(days=dias), "descripcion": "Descripción de prueba",
            "url": f"https://www.youtube.com/watch?v={vid}"}


class PromptsPropioTest(unittest.TestCase):
    def test_el_prompt_pide_insertar_el_video_del_canal_y_no_su_guion(self):
        agente = {"nombre": "José Asensio", "estilo": "Divulgación clara."}
        _, usuario = cur.prompts(agente, "tema", [], [], AHORA, video("abcdefghijk"))
        self.assertIn('"abcdefghijk"', usuario)
        self.assertIn("solo aporta el enfoque", usuario)

    def test_sin_video_propio_el_prompt_no_cambia(self):
        agente = {"nombre": "José Asensio", "estilo": "Divulgación clara."}
        _, usuario = cur.prompts(agente, "tema", [], [], AHORA)
        self.assertNotIn("VÍDEO PROPIO", usuario)


class CandidatasCanalTest(unittest.TestCase):
    def setUp(self):
        self.orig = (cur.R.videos_canal, cur.buscar_fuentes_video, cur.R._videos_publicados, cur.insertable)
        cur.R.videos_canal = lambda canal, modo="normales": [video("aaaaaaaaaaa"), video("bbbbbbbbbbb", dias=10), video("ccccccccccc", dias=200)]
        cur.R._videos_publicados = lambda: {"bbbbbbbbbbb"}
        cur.buscar_fuentes_video = lambda v: {"tema": "hecho", "fuentes": [{"medio": "BOE", "url": "https://www.boe.es/x"}]}
        cur.insertable = lambda vid: True

    def tearDown(self):
        cur.R.videos_canal, cur.buscar_fuentes_video, cur.R._videos_publicados, cur.insertable = self.orig

    def test_prioriza_solo_shorts(self):
        modos = []
        cur.R.videos_canal = lambda canal, modo: modos.append(modo) or []
        cur.candidatas_canal(1)
        self.assertEqual(modos, ["shorts"])

    def test_todos_los_videos_sin_publicar_sin_limite_de_fecha(self):
        candidatas = cur.candidatas_canal(5)
        self.assertEqual([c["video"]["id"] for c in candidatas], ["aaaaaaaaaaa", "ccccccccccc"])
        self.assertEqual(candidatas[0]["categoria"], "historia")

    def test_video_sin_fuentes_no_da_candidata(self):
        cur.buscar_fuentes_video = lambda v: {"tema": "", "fuentes": []}
        self.assertEqual(cur.candidatas_canal(5), [])


class VideosCanalTest(unittest.TestCase):
    """videos_canal: quita los Shorts (el RSS no los marca) y conserva los vídeos normales."""

    RSS = b"""<?xml version="1.0"?>
<feed xmlns="http://www.w3.org/2005/Atom" xmlns:yt="http://www.youtube.com/xml/schemas/2015" xmlns:media="http://search.yahoo.com/mrss/">
<entry><yt:videoId>longvideo001</yt:videoId><title>Normal</title><published>2026-12-05T22:00:00+00:00</published>
<link href="https://www.youtube.com/watch?v=longvideo001"/><media:group><media:description>d</media:description></media:group></entry>
<entry><yt:videoId>shortvideo01</yt:videoId><title>Short</title><published>2026-12-05T21:00:00+00:00</published>
<link href="https://www.youtube.com/watch?v=shortvideo01"/><media:group><media:description>d</media:description></media:group></entry>
</feed>"""

    def test_quita_shorts(self):
        orig = (cur.R.descargar, cur.R._es_short)
        try:
            cur.R.descargar = lambda url, limite=0: self.RSS
            cur.R._es_short = lambda vid: vid == "shortvideo01"
            videos = cur.R.videos_canal({"nombre": "Newtimes Files", "canal": "x", "canal_id": "UC"})
        finally:
            cur.R.descargar, cur.R._es_short = orig
        self.assertEqual([v["id"] for v in videos], ["longvideo001"])

    def test_solo_shorts_confirmados(self):
        orig = (cur.R.descargar, cur.R._tipo_short)
        try:
            cur.R.descargar = lambda url, limite=0: self.RSS
            cur.R._tipo_short = lambda vid: True if vid == "shortvideo01" else None
            videos = cur.R.videos_canal({"nombre": "Newtimes Files", "canal": "x", "canal_id": "UC"}, modo="shorts")
        finally:
            cur.R.descargar, cur.R._tipo_short = orig
        self.assertEqual([v["id"] for v in videos], ["shortvideo01"])

    def test_cupos_independientes_por_dia(self):
        from tempfile import TemporaryDirectory
        from unittest import mock
        ahora = datetime.now(cur.R.TZ)
        with TemporaryDirectory() as tmp:
            root = Path(tmp); dia = root / "content/es" / ahora.strftime("%Y/%m/%d"); dia.mkdir(parents=True)
            for i, datos in enumerate(["seccion: curiosidades\norigen_curiosidad: short-newtimesfiles", "seccion: curiosidades\norigen_curiosidad: propia", "seccion: loterias"]):
                (dia / f"{i}.md").write_text(f"---\n{datos}\n---\n")
            with mock.patch.object(cur.R, "RAIZ", root):
                self.assertEqual(cur.cobertura_independiente_hoy(ahora), {"canal": 1, "propia": 1, "loterias": 1})

    def test_temporizador_heredado_prioriza_canal_y_propia_sin_saturar(self):
        from unittest import mock
        with mock.patch.object(sys, "argv", ["curiosidades.py", "--max", "0", "--canal", "10", "--prueba"]), \
             mock.patch.object(cur, "cobertura_independiente_hoy", return_value={"canal":0,"propia":0,"loterias":0}), \
             mock.patch.object(cur, "candidatas_canal", return_value=[{"tema":"Short"}]) as canal, \
             mock.patch.object(cur, "buscar_candidatas", return_value=[{"tema":"Propia"}]) as propia, \
             mock.patch.object(cur, "_escribir_pares", return_value=[]) as escribir, \
             mock.patch.object(cur.R, "informar_gasto"), \
             mock.patch.object(cur, "buscar_loterias_diaria", return_value=[]) as loteria:
            cur.main()
        canal.assert_called_once()
        propia.assert_called_once()
        loteria.assert_called_once()
        self.assertEqual([x.args[1] for x in escribir.call_args_list], [1,1])



if __name__ == "__main__":
    unittest.main()


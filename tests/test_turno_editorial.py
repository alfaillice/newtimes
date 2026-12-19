"""El cupo editorial limita publicaciones, no intentos de investigación."""
import sys
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "redaccion" / "servidor"))
import redactor as r


class TurnoTests(unittest.TestCase):
    def setUp(self):
        self.items = [{"url": f"https://www.abc.es/tema-{n}.html", "publicada": datetime.now(r.TZ).isoformat()} for n in range(8)]
        self.agentes = {"espana": {"slug": "agente"}}

    def tema(self, n):
        return {"tema": str(n), "seccion": "espana", "items": [self.items[n]]}

    def test_descartes_buscan_reservas_y_respetan_cupo(self):
        with mock.patch.object(r, "recientes", return_value=[]), mock.patch.object(r, "elegir_temas", side_effect=[[self.tema(0), self.tema(1)], [self.tema(2), self.tema(3)]]) as elegir, mock.patch.object(r, "redactar", side_effect=[None, None, "uno.md", "dos.md"]) as redactar, mock.patch.object(r, "guardar_descartes") as guardar:
            n, hechas = r.redactar_turno(self.items, ["espana"], self.agentes, "", 2, {})
        self.assertEqual((n, hechas), (4, [("agente", "uno.md"), ("agente", "dos.md")]))
        self.assertEqual(redactar.call_count, 4)
        self.assertEqual(guardar.call_count, 2)
        self.assertEqual(elegir.call_args.kwargs["excluidos"], ("0", "1"))
        self.assertEqual(elegir.call_args.args[0], self.items[2:])

    def test_limite_de_rondas_sin_publicar(self):
        with mock.patch.object(r, "recientes", return_value=[]), mock.patch.object(r, "elegir_temas", side_effect=[[self.tema(0)], [self.tema(1)], [self.tema(2)]]) as elegir, mock.patch.object(r, "redactar", return_value=None):
            n, hechas = r.redactar_turno(self.items, ["espana"], self.agentes, "", 1, {}, prueba=True)
        self.assertEqual((n, hechas), (3, []))
        self.assertEqual(elegir.call_count, 3)

    def test_no_investigar_mas_al_cumplir_cupo(self):
        with mock.patch.object(r, "recientes", return_value=[]), mock.patch.object(r, "elegir_temas", return_value=[self.tema(0), self.tema(1)]) as elegir, mock.patch.object(r, "redactar", return_value="uno.md") as redactar:
            n, hechas = r.redactar_turno(self.items, ["espana"], self.agentes, "", 1, {}, prueba=True)
        self.assertEqual((n, hechas), (1, [("agente", "uno.md")]))
        self.assertEqual(elegir.call_count, 1)
        self.assertEqual(redactar.call_count, 1)

    def test_publicacion_inmediata_por_pieza(self):
        with mock.patch.object(r,"recientes",return_value=[]), mock.patch.object(r,"elegir_temas",return_value=[self.tema(0),self.tema(1)]), mock.patch.object(r,"vigentes_al_publicar",side_effect=lambda x:x), mock.patch.object(r,"_publicar") as publicar:
            def escribir(t,*a):
                if t["tema"]=="1":
                    publicar.assert_called_once_with([("agente","0.md")],[],"")
                return t["tema"]+".md"
            with mock.patch.object(r,"redactar",side_effect=escribir):
                n,hechas=r.redactar_turno(self.items,["espana"],self.agentes,"",2,{},publicar_ahora=True)
        self.assertEqual(len(hechas),2)
        self.assertEqual(publicar.call_count,2)

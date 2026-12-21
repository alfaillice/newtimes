import unittest
from types import SimpleNamespace
import tempfile
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import control_medios as CM
import control_editorial as CE
import vinetas


class ControlMedios(unittest.TestCase):
    def test_palacio_rusia_no_es_westminster(self):
        art = SimpleNamespace(titulo="Reino Unido sufre ciberataques", entradilla="Westminster", etiquetas=[])
        sol = {"buscar": ["Palace of Westminster"], "alt": "Palacio de Westminster"}
        img = {"archivo_commons": "File:Menshikovsky Palace in Oranienbaum.jpg", "descripcion_commons": "Russian palace"}
        self.assertFalse(CM.correspondencia(art, sol, img)[0])

    def test_universidad_no_es_retrato(self):
        art = SimpleNamespace(titulo="Universidad Pablo Olavide", entradilla="", etiquetas=[])
        sol = {"buscar": ["Pablo Olavide university building"], "alt": "Edificio de la Universidad Pablo Olavide"}
        img = {"archivo_commons": "File:Mayor and rector Pablo Olavide.jpg", "descripcion_commons": "Mayor and rector"}
        self.assertFalse(CM.correspondencia(art, sol, img)[0])

    def test_licencia(self):
        self.assertFalse(CM.evidencia_licencia({"url": "https://example.com/f.jpg", "licencia": "cc-by", "autor": "Fulano"}))
        f = {"autor": "A / Wikimedia Commons", "licencia": "cc-by", "fuente": "https://commons.wikimedia.org/wiki/File:A.jpg",
             "licencia_url": "https://creativecommons.org/licenses/by/4.0/"}
        self.assertTrue(CM.evidencia_licencia(f, commons_api=True))
        self.assertFalse(CM.evidencia_licencia({**f, "licencia_url": ""}, commons_api=True))

    def test_huella_y_short(self):
        self.assertTrue(CM.repetida({"archivo": "B", "huella": 1025}, {"A"}, [1024]))
        self.assertFalse(CM.short_acreditado({"creditos": ["Foto: autor"]}))
        self.assertFalse(CM.short_acreditado({"medios": [{"archivo": "A", "autor": "A", "licencia": "CC BY", "sha256": "a"*64}]}))
        self.assertTrue(CM.short_acreditado({"sha256_video": "a"*64, "audio": {"modelo":"piper","licencia":"CC0","fuente":"https://example.org/modelo","sha256_modelo":"a"*64}, "medios": [{"archivo": "vineta:a", "autor": "NewTimes.news", "licencia": "ilustración propia", "sha256": "a"*64, "ilustracion": True}]}))

    def test_vineta_rechaza_nan(self):
        self.assertFalse(vinetas.validar([{"t":"rect", "p":[0,0,float("nan"),10],"c":"#000000"}]*3))


class GuardiaFotografica(unittest.TestCase):
    def foto(self, ruta, inversa=False):
        from PIL import Image
        im = Image.new("RGB", (90, 80))
        im.putdata([(x * 2 if not inversa else 255 - x * 2, 20, 90)
                    for y in range(80) for x in range(90)])
        im.save(ruta)
        return {"archivo": ruta.name, "original": ruta}

    def test_recurso_provisional_y_motivo_ajeno(self):
        art = SimpleNamespace(titulo="Rescate marítimo en Lugo", entradilla="Búsqueda en costa de Lugo", etiquetas=[])
        img = {"alt": "Gran Vía de Madrid", "pie": "Fotografía de recurso provisional; no corresponde al hecho narrado."}
        self.assertTrue(CM.recurso_generico(img))
        self.assertFalse(CM.correspondencia_documentada(art, img))
        self.assertFalse(CM.correspondencia_documentada(art, {"alt": "Edificio Berlaymont en Bruselas"}))
        self.assertTrue(CM.correspondencia_documentada(art, {"alt": "Rescate marítimo en costa de Lugo"}))
        unrelated = {"buscar": ["Berlaymont building Brussels"], "alt": "Berlaymont Brussels"}
        commons = {"archivo_commons": "File:Berlaymont building Brussels.jpg", "descripcion_commons": "Berlaymont building Brussels"}
        self.assertFalse(CM.correspondencia(art, unrelated, commons)[0])

    def test_registro_incluye_alias_copia_y_variantes(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            f = self.foto(root / "1.png")
            distinta = self.foto(root / "2.png", inversa=True)
            reg = CM.RegistroFotos()
            self.assertTrue(reg.admitir(f))
            copia = root / "copia.png"
            copia.write_bytes(f["original"].read_bytes())
            self.assertFalse(reg.admitir({"archivo": "otro", "original": copia}))
            variante = root / "variante.jpg"
            with Image.open(f["original"]) as im:
                im.resize((45, 40)).save(variante)
            self.assertFalse(reg.admitir({"archivo": "variante", "original": variante}))
            self.assertTrue(reg.admitir(distinta))
            self.assertFalse(reg.admitir({"archivo": "sin-original"}))

    def test_duplicado_reintenta_siguiente_candidata(self):
        from unittest.mock import patch
        import build
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            f = self.foto(root / "1.png")
            otra = self.foto(root / "2.png", inversa=True)
            reg = CM.RegistroFotos()
            self.assertTrue(reg.admitir(f))
            art = SimpleNamespace(ruta_fuente="en/x.md", edicion="en")
            with patch.object(build, "resolver_commons", side_effect=[
                    {"archivo_commons": "File:1.png"}, {"archivo_commons": "File:2.png"}]) as resolver, \
                 patch.object(build, "_descargar_y_optimizar", side_effect=[f, otra]):
                avisos = []
                salida = build._preparar_imagen(art, {"buscar": ["Lugo rescue"]}, root, root, avisos, registro=reg)
            self.assertEqual(salida, otra)
            self.assertIn("File:1.png", resolver.call_args_list[1].args[3])
            self.assertTrue(any("repetida" in a for a in avisos))

    def test_auditoria_publica_excluye_lateral_y_detecta_recurso(self):
        from redaccion.auditoria_fotos import revisar
        base = "https://newtimes.news"
        html = '<figure class="articulo__foto"><img src="/img/n/abc-1200.jpg"><figcaption>Fotografía de recurso provisional</figcaption></figure>'
        lateral = '<aside><img src="/img/n/abc-640.jpg"></aside>'
        resultado = revisar([(base+"/a", html), (base+"/en/b", html.replace("1200", "640")), (base+"/c", lateral)])
        self.assertEqual(len(resultado["repetidas"]), 1)
        self.assertEqual(resultado["genericas"], [base+"/a", base+"/en/b"])
        self.assertEqual(resultado["sin_foto"], [base+"/c"])

    def test_constructor_comparte_control_entre_ediciones(self):
        from unittest.mock import patch
        from datetime import datetime, timedelta, timezone
        import build
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            foto = self.foto(root / "1.png")
            ahora = datetime.now(timezone.utc)
            es = SimpleNamespace(ruta_fuente="es/x.md", fecha=ahora-timedelta(minutes=1), foto=None, fotos_extra=[], video=None, short=None)
            en = SimpleNamespace(ruta_fuente="en/y.md", fecha=ahora, foto=None, fotos_extra=[], video=None, short=None)
            c = build.Constructor.__new__(build.Constructor)
            c.salida, c.avisos, c.registro_fotos, c.medios_preparados = root, [], CM.RegistroFotos(), set()
            def preparar(a, salida, cache, avisos, registro):
                a.foto = foto if registro.admitir(foto) else None
            with patch.object(build, "preparar_foto", side_effect=preparar), \
                 patch.object(build, "asegurar_foto"), patch.object(build, "generar_og", return_value=""):
                c.preparar_medios([es, en])
                c.preparar_medios([es, en])
            self.assertIsNone(es.foto)
            self.assertEqual(en.foto, foto)
            self.assertEqual(c.medios_preparados, {"es/x.md", "en/y.md"})


class ControlFuentes(unittest.TestCase):
    def test_sindicado_y_url(self):
        texto = "Reuters — " + " ".join("palabra"+str(i) for i in range(60))
        f = [{"url": "https://medio1.com/n/1", "texto": texto}, {"url": "https://medio2.com/n/2", "texto": texto}]
        self.assertEqual(len(CE.clusters(f, lambda u: u.split("/")[2])), 1)
        self.assertEqual(CE.canonica("https://www.example.org/x?utm_source=a#b"), "https://example.org/x")
        self.assertFalse(CE.url_publica("https://1.2.3.4/x"))

    def test_evidencias_y_medio_propio(self):
        f = [{"url": "https://uno.es/a", "texto": "El museo abre una sala nueva hoy."},
             {"url": "https://dos.es/b", "texto": "El nuevo espacio expositivo abre hoy.", "medio_propio": True}]
        d = {"titulo": "El museo abre una sala", "cuerpo": "La ampliación permite mostrar colecciones hasta ahora almacenadas."}
        resp = {"problemas": [], "fuentes": [{"id": 1, "rol": "hecho", "evidencia": "El museo abre una sala nueva hoy"},
                                           {"id": 2, "rol": "hecho", "evidencia": "El nuevo espacio expositivo abre hoy"}],
                "aporte": {"tipo": "contexto", "fragmento": d["cuerpo"]}}
        c = CE.evaluar_verificacion(d, f, resp, lambda u: u.split("/")[2], set())
        self.assertEqual(c["grupos"], 1)
        self.assertTrue(c["problemas"])


if __name__ == "__main__":
    unittest.main()

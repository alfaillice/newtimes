import sys
import unittest
from pathlib import Path
from datetime import datetime
from unittest import mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"redaccion"/"servidor"))
import redactor as R
import portadas as P
import control_editorial as CE

class Portadas(unittest.TestCase):
    def setUp(self):
        self.ahora=datetime.now(R.TZ).isoformat()
        self.url="https://okdiario.com/espana/trenes-madrid-andalucia-21435715"
        self.html=f'<h2><a href="{self.url}">Interrumpida la circulación de trenes entre Madrid y Andalucía</a></h2><h2><a href="https://okdiario.com/opinion/editorial-222222">Un editorial de opinión que no debe seleccionarse</a></h2>'
        self.f={**P.extraer(self.html,"okdiario.com",self.ahora)[0],"publicada":self.ahora,"publicada_verificada":True,"texto":"La circulación de trenes está interrumpida por una falta de tensión en el tramo indicado."}
        self.d={"titulo":"Interrumpida la circulación de trenes","entradilla":"Una avería afecta al servicio.","seccion":"sociedad","actualidad_estricta":True,"cuerpo":"Según publica OKDiario, la avería afecta al trayecto entre ambas regiones. La interrupción del servicio obliga a reorganizar el viaje."}
        self.resp={"problemas":[],"fuentes":[{"id":1,"rol":"hecho","evidencia":"La circulación de trenes está interrumpida","agencia":""}],"aporte":{"tipo":"consecuencias","fragmento":"La interrupción del servicio obliga a reorganizar el viaje"}}
    def test_portada_real(self):
        self.assertEqual(len(P.extraer(self.html,"okdiario.com",self.ahora)),1)
        self.assertTrue(CE.portada_valida(self.f,R.dominio))
        self.assertEqual(CE.evaluar_verificacion(self.d,[self.f],self.resp,R.dominio,[],2)["modo_corroboracion"],"portada_atribuida")
        c=CE.evaluar_verificacion(self.d,[self.f],self.resp,R.dominio,[],2)
        self.assertFalse(c["problemas"])
        self.assertTrue(R.evidencia_vigente([self.f],c))
    def test_sin_atribucion_o_sensible_no(self):
        # Prensa confidencial (16/12): la portada ordinaria vale sin nombrar el medio en el cuerpo...
        sin_nombre={**self.d,"cuerpo":self.d["cuerpo"].replace("OKDiario","el periódico")}
        self.assertEqual(CE.evaluar_verificacion(sin_nombre,[self.f],self.resp,R.dominio,[],2)["modo_corroboracion"],"portada_atribuida")
        # ...con la atribución expresa de la V2 (PRENSA_CONFIDENCIAL=False) seguiría haciendo falta nombrarlo.
        with mock.patch.object(CE,"PRENSA_CONFIDENCIAL",False):
            self.assertTrue(CE.evaluar_verificacion(sin_nombre,[self.f],self.resp,R.dominio,[],2)["problemas"])
        # Un asunto sensible nunca entra por esta vía.
        for d in [{**self.d,"titulo":"Un juez investiga presunto fraude"}]:
            self.assertTrue(CE.evaluar_verificacion(d,[self.f],self.resp,R.dominio,[],2)["problemas"])
        sin={**self.f,"portada":None}
        self.assertTrue(CE.evaluar_verificacion(self.d,[sin],self.resp,R.dominio,[],2)["problemas"])
    def test_reserva_ok(self):
        item={**self.f, "seccion":"sociedad"}
        with mock.patch.object(R,"cobertura_hoy",return_value=0):
            t=R.reserva_portada_ok([item],[],["sociedad"],[])
            self.assertEqual(t["items"][0]["url"],self.url)
            self.assertIsNone(R.reserva_portada_ok([item],[(datetime.now(R.TZ),"sociedad",item["titulo"])],["sociedad"],[]))
            self.assertIsNone(R.reserva_portada_ok([{**item,"titulo":"Un estudio del hospital sobre diagnósticos"}],[],["sociedad"],[]))
    def test_limite(self):
        x=[{**self.f,"id":n,"url":self.url+str(n)} for n in range(10)]
        self.assertEqual(len(R.limitar_seleccion(x)),5)
    def test_portada_elmundo(self):
        h='<a href="https://www.elmundo.es/economia/2026/12/19/6b26af43e85ece725b8b45ab.html"><h2>Interrumpida la circulación entre Madrid y Andalucía</h2></a>'
        self.assertEqual(len(P.extraer(h,"elmundo.es",self.ahora)),1)

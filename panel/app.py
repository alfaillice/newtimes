#!/usr/bin/env python3
"""Panel de supervisión de NewTimes.news. Lo sirve nginx en /supervision/.
Inicio de sesión propio y tres roles (usuarios.PERMISOS): Supervisor, Redactor y Fotógrafo."""
import html
import os
import sys
import traceback
from email.parser import BytesParser
from email.policy import HTTP
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import noticias as N  # noqa: E402
import usuarios as U  # noqa: E402

PUERTO = int(os.environ.get("NEWTIMES_PANEL_PUERTO", "3002"))
SEGURA = os.environ.get("NEWTIMES_PANEL_HTTP") != "1"  # solo se desactiva en las pruebas locales
COOKIE = "nt_panel"
MAX_PETICION = 14 * 1024 * 1024
e = lambda v: html.escape(str(v if v is not None else ""), quote=True)  # noqa: E731

ESTILO = """*{box-sizing:border-box}body{font-family:system-ui,sans-serif;margin:0;color:#1b1b1b;background:#fff}
nav{background:#14284B;color:#fff;display:flex;flex-wrap:wrap;gap:4px 18px;align-items:center;padding:10px 24px}
nav a{color:#fff;text-decoration:none;padding:4px 0;border-bottom:2px solid transparent}nav a[aria-current]{border-color:#fff}
nav .yo{margin-left:auto;font-size:13px;opacity:.85}nav form{margin:0}
main{padding:20px 24px;max-width:1200px}h1{font-size:22px;margin:0 0 12px}h2{font-size:17px;margin:26px 0 8px}a{color:#0b4f8a}
.msg,.err{padding:10px;margin:10px 0;border:1px solid #9c9;background:#eef6ee;white-space:pre-wrap;word-break:break-word}
.err{background:#fbeeee;border-color:#c99}.tabla{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:13px}th,td{border-bottom:1px solid #ddd;padding:6px 8px;text-align:left;vertical-align:top}
th{background:#f4f4f4}.filtros{display:flex;gap:12px;flex-wrap:wrap;margin:14px 0}
form.ed{max-width:860px}form.ed label{display:block;margin:12px 0 4px;font-weight:600}
input,textarea,select{font:inherit;padding:7px;border:1px solid #bbb;border-radius:4px;max-width:100%}
form.ed input:not([type=checkbox]),form.ed textarea,form.ed select{width:100%}
label.casilla{font-weight:400!important}fieldset{border:1px solid #ddd;border-radius:6px;margin:18px 0;padding:6px 14px 14px}
legend{font-weight:700;padding:0 6px}small{color:#555}
button{padding:8px 14px;font:inherit;cursor:pointer;border:1px solid #14284B;background:#14284B;color:#fff;border-radius:4px}
button.sec{background:#fff;color:#14284B}button.peligro{background:#fbeeee;color:#8a1b1b;border-color:#c99}
.rejilla{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:16px}
.ficha{border:1px solid #ddd;border-radius:6px;padding:10px;font-size:13px}.ficha img{width:100%;height:150px;object-fit:cover}
.ficha input,.ficha select{width:100%;margin:3px 0}.entrar{max-width:340px;margin:60px auto}"""


class Prohibido(Exception):
    pass


def aviso(texto, tipo):
    return f'<p class="{tipo}">{e(texto)}</p>' if texto else ""


def pagina(titulo, cuerpo, u=None, csrf="", activa=""):
    menu = ""
    if u:
        enlaces = [("", "Noticias", "listar"), ("revision", "Revisión", "revisar"), ("nuevo", "Nuevo artículo", "crear"),
                   ("medios", "Medios", "medios"), ("usuarios", "Usuarios", "usuarios")]
        menu = "<nav><strong>NewTimes · Panel</strong>" + "".join(
            f'<a href="/supervision/{r}"' + (' aria-current="page"' if r == activa else "") + f">{t}</a>"
            for r, t, p in enlaces if U.puede(u, p))
        menu += (f'<span class="yo">{e(u.get("nombre"))} · {e(U.ROLES[u["rol"]])}</span>'
                 '<a href="/supervision/cuenta">Mi cuenta</a>'
                 f'<form method="post" action="/supervision/salir">{oculto("csrf", csrf)}<button>Salir</button></form></nav>')
    return ('<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="robots" content="noindex, nofollow">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>{e(titulo)} · NewTimes.news</title><style>{ESTILO}</style></head><body>{menu}<main>{cuerpo}</main></body></html>")


def oculto(nombre, valor):
    return f'<input type="hidden" name="{nombre}" value="{e(valor)}">'


def campo(etiqueta, nombre, valor="", tipo="text", extra=""):
    return f'<label for="{nombre}">{etiqueta}</label><input id="{nombre}" type="{tipo}" name="{nombre}" value="{e(valor)}" {extra}>'


def area(etiqueta, nombre, valor="", filas=3):
    return f'<label for="{nombre}">{etiqueta}</label><textarea id="{nombre}" name="{nombre}" rows="{filas}">{e(valor)}</textarea>'


def desplegable(etiqueta, nombre, opciones, actual=""):
    cuerpo = "".join(f'<option value="{e(v)}"' + (" selected" if v == actual else "") + f">{e(t)}</option>" for v, t in opciones)
    return (f'<label for="{nombre}">{etiqueta}</label>' if etiqueta else "") + f'<select id="{nombre}" name="{nombre}">{cuerpo}</select>'


def destinos(actual, solo=None):
    nombres = {"es": "Edición España", "en": "English edition"}
    grupos = ""
    for ed, lista in N.secciones().items():
        if solo and ed != solo:
            continue
        grupos += f'<optgroup label="{nombres.get(ed, ed)}">' + "".join(
            f'<option value="{ed}:{e(s)}"' + (" selected" if f"{ed}:{s}" == actual else "") + f">{ed.upper()} · {e(n)}</option>"
            for s, n in lista) + "</optgroup>"
    return f'<label for="destino">Edición y sección</label><select id="destino" name="destino" required>{grupos}</select>'


def campos_medios(meta):
    im = meta.get("imagen") or {}
    buscar = "\n".join(str(x) for x in im.get("buscar") or []) if isinstance(im.get("buscar"), list) else ""
    biblioteca = [("", "— ninguna —")] + [(m["archivo"], f'{m["archivo"].rsplit("/", 1)[1]} · {m.get("autor", "")}')
                                          for m in N.lista_medios()]
    v = meta.get("video")
    v = v if isinstance(v, dict) else {"id": v or ""}
    actual = next((f"{t}: {im[k] if k != 'buscar' else ', '.join(map(str, im[k]))}" for k, t in
                   (("archivo", "Archivo subido"), ("url", "URL"), ("commons", "Commons"), ("buscar", "Búsqueda")) if im.get(k)),
                  "sin imagen")
    return ("<fieldset><legend>Imagen principal</legend>"
            f"<p>Actual: <strong>{e(actual)}</strong><br><small>Para cambiarla usa un solo origen.</small></p>"
            '<label for="subida">Subir un archivo (JPG, PNG o WebP, máximo 12 MB)</label>'
            '<input id="subida" type="file" name="subida" accept="image/jpeg,image/png,image/webp">'
            + campo("Autor de la imagen (subida o URL)", "autor")
            + desplegable("Licencia de la imagen (subida o URL)", "licencia", list(N.LICENCIAS.items()), "propia")
            + campo("Dirección donde figura la licencia (si no es foto propia ni kit de prensa)", "fuente", "", "url")
            + '<label class="casilla"><input type="checkbox" name="derechos" value="1"> Confirmo que tengo derecho a publicar el archivo que subo</label>'
            + desplegable("O elegir de la biblioteca", "biblioteca", biblioteca, str(im.get("archivo") or ""))
            + area("O buscar en Wikimedia Commons (una búsqueda por línea)", "buscar", buscar, 2)
            + campo("O archivo exacto de Commons (empieza por File:)", "commons", im.get("commons", ""))
            + campo("O URL directa de una imagen (https; exige autor y licencia arriba)", "url", im.get("url", ""))
            + campo("Texto alternativo (qué se ve)", "alt", im.get("alt", ""))
            + campo("Pie de foto", "pie", im.get("pie", ""))
            + "</fieldset><fieldset><legend>Más imágenes y vídeo</legend>"
            + area("Imágenes adicionales (máximo 4, una por línea: subidas/…, File:Nombre.jpg o buscar: términos)",
                   "extras", N.lineas_extras(meta.get("imagenes")), 3)
            + campo("Vídeo de YouTube (dirección o identificador)", "video", v.get("id", ""))
            + campo("Canal que publica el vídeo", "video_autor", v.get("autor", ""))
            + campo("Título del vídeo", "video_titulo", v.get("titulo", ""))
            + "</fieldset>")


def formulario_articulo(u, csrf, meta, cuerpo, id_=""):
    nuevo = not id_
    if nuevo:
        cat = u.get("categoria") or "espana"
        sec = destinos(meta.get("destino") or f"es:{cat}")
    elif meta.get("propio"):
        ed = id_.split("/")[0]
        sec = destinos(f"{ed}:{meta.get('seccion')}", ed)
    else:
        sec = f"<p>Sección: <strong>{e(meta.get('seccion'))}</strong> · Firma: <strong>{e(meta.get('agente'))}</strong></p>"
    fuentes = meta.get("fuentes")
    if isinstance(fuentes, list):
        fuentes = "\n".join(" | ".join(str(x[k]) for k in ("medio", "titulo", "url") if x.get(k)) for x in fuentes)
    etiquetas = meta.get("etiquetas") or ""
    destacado = ""
    if nuevo and U.puede(u, "editar"):
        destacado = ('<label class="casilla"><input type="checkbox" name="destacado" value="1"'
                     + (" checked" if meta.get("destacado") else "") + "> Destacar en el carrusel de portada</label>")
    return (f'<form class="ed" method="post" enctype="multipart/form-data" action="/supervision/{"crear" if nuevo else "guardar"}">'
            + oculto("csrf", csrf) + (oculto("id", id_) if id_ else "") + sec
            + campo("Titular (máximo 140 caracteres)", "titulo", meta.get("titulo", ""), extra='maxlength="140" required')
            + area("Entradilla (máximo 320 caracteres)", "entradilla", meta.get("entradilla", ""))
            + area("Cuerpo (párrafos separados por una línea en blanco; ## para ladillos)", "cuerpo", cuerpo, 22)
            + "<p><small>Con 300 palabras o más, un artículo propio se indexa y lleva anuncios.</small></p>"
            + ((campo("Lugar (opcional)", "lugar", meta.get("lugar", ""))
                + campo("Etiquetas separadas por comas", "etiquetas", etiquetas)) if nuevo else "")
            + area("Fuentes" + (" (opcionales)" if nuevo or meta.get("propio") else "") + ": una por línea, Medio | Título | https://…",
                   "fuentes", fuentes or "", 3)
            + destacado + campos_medios(meta)
            + f'<p><button type="submit">{"Publicar artículo" if nuevo else "Guardar y publicar"}</button></p></form>')


def pagina_listado(u, filas):
    editar, medios = U.puede(u, "editar"), U.puede(u, "medios")
    cuerpo = ["<h1>Noticias</h1>",
              f"<p>Total: <strong>{len(filas)}</strong> · Indexables: <strong>{sum(f['indexable'] for f in filas)}</strong>"
              f" · Con avisos: <strong>{sum(bool(f['avisos']) for f in filas)}</strong></p>",
              '<div class="filtros"><input id="buscar" placeholder="Buscar" size="40"><select id="ed">'
              '<option value="">Todas las ediciones</option><option value="es">ES</option><option value="en">EN</option></select>'
              '<label><input type="checkbox" id="solo"> Solo con avisos</label>'
              '<label><input type="checkbox" id="propios"> Solo artículos propios</label></div>'
              '<div class="tabla"><table><thead><tr><th>Fecha</th><th>Ed.</th><th>Sección</th><th>Titular</th><th>Firma</th>'
              '<th>Palabras</th><th>Medios</th><th>Imágenes</th><th>Indexable</th><th>Avisos</th></tr></thead><tbody id="cuerpo">']
    for f in filas:
        datos = e(f"{f['ed']} {f['seccion']} {f['titulo']} {f['firma']}".lower())
        titulo = e(f["titulo"])
        if editar or medios:
            titulo = f'<a href="/supervision/{"editar" if editar else "fotos"}?id={quote(f["id"])}">{titulo}</a>'
        cuerpo.append(f'<tr data-ed="{e(f["ed"])}" data-aviso="{int(bool(f["avisos"]))}" data-propio="{int(f["propio"])}" data-texto="{datos}">'
                      f"<td>{e(f['fecha'])}</td><td>{e(f['ed'].upper())}</td><td>{e(f['seccion'])}</td>"
                      f'<td>{titulo} · <a href="{e(f["url"])}" target="_blank" rel="noopener">ver</a></td>'
                      f"<td>{e(f['firma'])}{' (propio)' if f['propio'] else ''}</td><td>{f['palabras']}</td><td>{f['medios']}</td>"
                      f"<td>{f['imagenes']}</td><td>{'Sí' if f['indexable'] else 'No'}</td><td>{e('; '.join(f['avisos']) or '—')}</td></tr>")
    cuerpo.append("</tbody></table></div><script>const $=i=>document.getElementById(i);"
                  "function filtrar(){const t=$('buscar').value.toLowerCase(),ed=$('ed').value;"
                  "document.querySelectorAll('#cuerpo tr').forEach(r=>{const d=r.dataset;"
                  "r.style.display=(!t||d.texto.includes(t))&&(!ed||d.ed===ed)&&(!$('solo').checked||d.aviso==='1')"
                  "&&(!$('propios').checked||d.propio==='1')?'':'none';});}"
                  "['buscar','ed','solo','propios'].forEach(i=>$(i).addEventListener('input',filtrar));</script>")
    return "".join(cuerpo)


def pagina_revision(csrf, filas):
    """Cola de la revisión editorial humana (config/revision.yaml)."""
    retenidas = [f for f in filas if f["nivel"] == "retener" and not f["caducada"]]
    cuerpo = ["<h1>Revisión editorial</h1>",
              f"<p><strong>{len(retenidas)}</strong> retenidas sin publicar · <strong>{len(filas) - len(retenidas)}</strong> publicadas "
              "pendientes de revisar. Las retenidas no salen a la web hasta que las apruebes; las demás ya están publicadas "
              "y, si las rechazas, se retiran. Las reglas están en <code>config/revision.yaml</code>.</p>"]
    if not filas:
        cuerpo.append("<p>No hay nada pendiente.</p>")
    for f in filas:
        estado = ("Retenida (caducada, no se publicará)" if f["caducada"] else "Retenida, sin publicar") if f["nivel"] == "retener" \
            else "Publicada, revisar"
        ver = (f'<a href="{e(f["url"])}" target="_blank" rel="noopener">ver en la web</a> · ' if f["nivel"] != "retener" else "")
        cuerpo.append(
            f'<fieldset><legend>{e(estado)} · {e(f["fecha"])} · {e(f["ed"].upper())} · {e(f["seccion"])}</legend>'
            f'<p><strong>{e(f["titulo"])}</strong><br><small>{e(f["entradilla"])}</small></p>'
            f'<p><small>Motivo: {e("; ".join(f["motivos"]))} · Firma: {e(f["firma"])}</small></p>'
            f'<p>{ver}<a href="/supervision/editar?id={quote(f["id"])}">abrir y corregir el texto</a></p>'
            f'<form method="post" action="/supervision/revisar" style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">'
            f'{oculto("csrf", csrf)}{oculto("id", f["id"])}<input name="nota" placeholder="Nota (opcional)" size="40">'
            '<button name="decision" value="aprobada">Aprobar</button>'
            '<button class="peligro" name="decision" value="rechazada">Rechazar</button></form></fieldset>')
    return "".join(cuerpo)


def pagina_medios(u, csrf):
    c = ["<h1>Medios</h1><p><small>Para cambiar las fotos o el vídeo de un artículo, ábrelo desde Noticias.</small></p>",
         '<form class="ed" method="post" enctype="multipart/form-data" action="/supervision/subir">', oculto("csrf", csrf),
         '<fieldset><legend>Subir imagen</legend><input type="file" name="subida" accept="image/jpeg,image/png,image/webp" required>',
         campo("Autor", "autor", extra="required"), desplegable("Licencia", "licencia", list(N.LICENCIAS.items()), "propia"),
         campo("Dirección donde figura la licencia (si no es foto propia ni kit de prensa)", "fuente", "", "url"),
         campo("Texto alternativo", "alt"), campo("Pie de foto", "pie"),
         '<label class="casilla"><input type="checkbox" name="derechos" value="1" required> Confirmo que tengo derecho a publicarla. '
         'No se admiten fotos de medios ni de agencias.</label><p><button>Subir</button></p></fieldset></form><div class="rejilla">']
    for m in N.lista_medios():
        a = m["archivo"]
        c.append(f'<div class="ficha"><img src="/supervision/medio?f={quote(a)}" alt="{e(m.get("alt"))}" loading="lazy">'
                 f"<p><code>{e(a)}</code></p>"
                 f'<form method="post" action="/supervision/medio-guardar">{oculto("csrf", csrf)}{oculto("archivo", a)}'
                 f'<input name="autor" value="{e(m.get("autor"))}" aria-label="Autor" placeholder="Autor">'
                 + desplegable("", "licencia", list(N.LICENCIAS.items()), m.get("licencia"))
                 + f'<input name="fuente" value="{e(m.get("fuente"))}" placeholder="Fuente (https)">'
                 f'<input name="alt" value="{e(m.get("alt"))}" placeholder="Texto alternativo">'
                 f'<input name="pie" value="{e(m.get("pie"))}" placeholder="Pie de foto"><button class="sec">Guardar ficha</button></form>')
        if U.puede(u, "editar"):
            c.append(f'<form method="post" action="/supervision/medio-borrar" onsubmit="return confirm(\'¿Borrar la imagen?\')">'
                     f'{oculto("csrf", csrf)}{oculto("archivo", a)}<button class="peligro">Borrar</button></form>')
        c.append("</div>")
    c.append("</div>")
    return "".join(c)


def categorias():
    return [("", "— sin categoría —")] + N.secciones()["es"]


def campos_usuario(d):
    return (campo("Nombre y apellidos (firma de sus artículos)", "nombre", d.get("nombre", ""), extra="required")
            + desplegable("Rol", "rol", list(U.ROLES.items()), d.get("rol", "redactor"))
            + desplegable("Categoría habitual", "categoria", categorias(), d.get("categoria", ""))
            + campo("Cargo", "cargo", d.get("cargo", ""))
            + area("Quién es (se publica al pie de sus artículos)", "bio", d.get("bio", ""))
            + campo("Correo electrónico (no se publica)", "email", d.get("email", ""), "email"))


def pagina_usuarios(csrf):
    nombres = dict(N.secciones()["es"])
    filas = "".join(
        f'<tr><td><a href="/supervision/usuario?u={quote(k)}">{e(k)}</a></td><td>{e(d.get("nombre"))}</td>'
        f'<td>{e(U.ROLES.get(d["rol"]))}</td><td>{e(nombres.get(d.get("categoria"), "—"))}</td><td>{e(d.get("cargo"))}</td>'
        f'<td>Persona</td><td>{"Activo" if d.get("activo", True) else "Desactivado"}</td></tr>'
        for k, d in sorted(U.cargar().items()))
    filas += "".join(
        f'<tr><td><a href="/supervision/agente?a={quote(k)}">{e(k)}</a></td><td>{e(a["nombre"])}</td><td>Redactor</td>'
        f'<td>{e(nombres.get(a.get("es", {}).get("seccion"), "—"))}</td><td></td><td>Agente de IA</td><td>Activo en el servidor</td></tr>'
        for k, a in N.agentes().items())
    return ('<h1>Usuarios</h1><div class="tabla"><table><thead><tr><th>Usuario</th><th>Nombre</th><th>Rol</th><th>Categoría</th>'
            f'<th>Cargo</th><th>Tipo</th><th>Estado</th></tr></thead><tbody>{filas}</tbody></table></div>'
            f'<h2>Crear usuario</h2><form class="ed" method="post" action="/supervision/usuario-crear">{oculto("csrf", csrf)}'
            + campo("Usuario (para entrar)", "usuario", extra='required autocomplete="off"')
            + campo(f"Contraseña (mínimo {U.MIN_CLAVE} caracteres)", "clave", "", "password", 'required autocomplete="new-password"')
            + campos_usuario({})
            + "<p><small>Supervisor: acceso total. Redactor: crea y publica artículos. Fotógrafo: sube y cambia imágenes y vídeos.</small></p>"
            "<p><button>Crear usuario</button></p></form>")


class Handler(BaseHTTPRequestHandler):
    server_version = "NTPanel"
    sys_version = ""
    timeout = 60

    def log_message(self, *args):
        pass

    # ------------------------------------------------------------ utilidades

    def _responder(self, codigo, cuerpo, tipo="text/html; charset=utf-8", cabeceras=()):
        datos = cuerpo if isinstance(cuerpo, bytes) else cuerpo.encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(datos)))
        self.send_header("X-Robots-Tag", "noindex, nofollow")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "same-origin")
        self.send_header("Strict-Transport-Security", "max-age=31536000")
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; "
                         "form-action 'self'; frame-ancestors 'none'; base-uri 'none'")
        for k, v in cabeceras:
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(datos)

    def _redirigir(self, destino, ok="", err="", cabeceras=()):
        if ok or err:
            destino += ("&" if "?" in destino else "?") + ("ok=" + quote(ok) if ok else "err=" + quote(err[:900]))
        self._responder(303, "", cabeceras=[("Location", destino), *cabeceras])

    def _token(self):
        c = SimpleCookie()
        try:
            c.load(self.headers.get("Cookie", ""))
        except Exception:  # noqa: BLE001
            return ""
        return c[COOKIE].value if COOKIE in c else ""

    def _cookie(self, valor, edad):
        return ("Set-Cookie", f"{COOKIE}={valor}; Path=/supervision/; HttpOnly; SameSite=Strict; Max-Age={edad}"
                + ("; Secure" if SEGURA else ""))

    def _ip(self):
        return self.headers.get("X-Real-IP") or self.client_address[0]

    def _ruta(self):
        url = urlparse(self.path)
        p = unquote(url.path)
        if p.startswith("/supervision"):
            p = p[len("/supervision"):]
        return p.strip("/"), {k: v[0] for k, v in parse_qs(url.query).items()}

    def _formulario(self):
        try:
            largo = int(self.headers.get("Content-Length", "0") or 0)
        except ValueError:
            largo = -1
        if largo < 0 or largo > MAX_PETICION:
            raise N.Error("la petición es demasiado grande (máximo 12 MB por imagen)")
        crudo = self.rfile.read(largo)
        tipo = self.headers.get("Content-Type", "")
        if not tipo.startswith("multipart/form-data"):
            return {k: v[0] for k, v in parse_qs(crudo.decode("utf-8", "replace"), keep_blank_values=True).items()}, {}
        msg = BytesParser(policy=HTTP).parsebytes(b"Content-Type: " + tipo.encode("latin-1") + b"\r\n\r\n" + crudo)
        campos, archivos = {}, {}
        for parte in msg.iter_parts():
            nombre = parte.get_param("name", header="content-disposition")
            datos = parte.get_payload(decode=True) or b""
            if parte.get_filename() is not None:
                if datos:
                    archivos[nombre] = (parte.get_filename(), datos)
            else:
                campos[nombre] = datos.decode("utf-8", "replace")
        return campos, archivos

    @staticmethod
    def _exigir(u, permiso):
        if not U.puede(u, permiso):
            raise Prohibido()

    # ------------------------------------------------------------ GET

    def do_GET(self):
        p, q = self._ruta()
        s, u = U.sesion(self._token())
        if not u:
            if p != "entrar":
                return self._redirigir("/supervision/entrar")
            cuerpo = ('<div class="entrar"><h1>NewTimes.news · Panel</h1>' + aviso(q.get("err"), "err")
                      + '<form class="ed" method="post" action="/supervision/entrar">'
                      + campo("Usuario", "usuario", extra='required autocomplete="username"')
                      + campo("Contraseña", "clave", "", "password", 'required autocomplete="current-password"')
                      + "<p><button>Entrar</button></p></form></div>")
            return self._responder(200, pagina("Entrar", cuerpo))
        csrf = s["csrf"]
        mensajes = aviso(q.get("ok"), "msg") + aviso(q.get("err"), "err")

        def ver(titulo, cuerpo, activa=""):
            self._responder(200, pagina(titulo, mensajes + cuerpo, u, csrf, activa))

        try:
            if p in ("", "entrar"):
                self._exigir(u, "listar")
                ver("Noticias", pagina_listado(u, N.listar()))
            elif p == "revision":
                self._exigir(u, "revisar")
                ver("Revisión", pagina_revision(csrf, N.cola_revision()), "revision")
            elif p == "nuevo":
                self._exigir(u, "crear")
                N.listar()
                ver("Nuevo artículo", "<h1>Nuevo artículo</h1>" + f"<p>Firma: <strong>{e(u.get('nombre'))}</strong></p>"
                    + formulario_articulo(u, csrf, {}, ""), "nuevo")
            elif p == "editar":
                self._exigir(u, "editar")
                meta, cuerpo = N.abrir(q.get("id", ""))
                ver("Editar", "<h1>Editar noticia</h1>" + formulario_articulo(u, csrf, meta, cuerpo, q["id"])
                    + f'<form method="post" action="/supervision/eliminar" onsubmit="return confirm(\'¿Retirar esta noticia de la web?\')">'
                      f'{oculto("csrf", csrf)}{oculto("id", q["id"])}<button class="peligro">Retirar noticia</button></form>')
            elif p == "fotos":
                self._exigir(u, "medios")
                meta, _ = N.abrir(q.get("id", ""))
                ver("Medios del artículo", f"<h1>Medios del artículo</h1><p><strong>{e(meta.get('titulo'))}</strong></p>"
                    f'<form class="ed" method="post" enctype="multipart/form-data" action="/supervision/fotos">'
                    f'{oculto("csrf", csrf)}{oculto("id", q["id"])}{campos_medios(meta)}<p><button>Guardar y publicar</button></p></form>')
            elif p == "medios":
                self._exigir(u, "medios")
                N.listar()
                ver("Medios", pagina_medios(u, csrf), "medios")
            elif p == "medio":
                self._exigir(u, "listar")
                ruta, _ = N.ficha_de(q.get("f", ""))
                self._responder(200, ruta.read_bytes(), "image/png" if ruta.suffix == ".png" else "image/jpeg")
            elif p == "usuarios":
                self._exigir(u, "usuarios")
                ver("Usuarios", pagina_usuarios(csrf), "usuarios")
            elif p == "usuario":
                self._exigir(u, "usuarios")
                nombre = q.get("u", "")
                d = U.cargar().get(nombre)
                if not d:
                    raise N.Error("el usuario no existe")
                activo = ('<label class="casilla"><input type="checkbox" name="activo" value="1"'
                          + (" checked" if d.get("activo", True) else "") + "> Usuario activo</label>")
                ver("Usuario", f'<h1>Usuario {e(nombre)}</h1><form class="ed" method="post" action="/supervision/usuario-guardar">'
                    + oculto("csrf", csrf) + oculto("usuario", nombre) + campos_usuario(d)
                    + campo("Nueva contraseña (vacía para no cambiarla)", "clave", "", "password", 'autocomplete="new-password"')
                    + activo + "<p><button>Guardar</button></p></form>"
                    + f'<form method="post" action="/supervision/usuario-borrar" onsubmit="return confirm(\'¿Borrar el usuario?\')">'
                      f'{oculto("csrf", csrf)}{oculto("usuario", nombre)}<button class="peligro">Borrar usuario</button></form>', "usuarios")
            elif p == "agente":
                self._exigir(u, "usuarios")
                a = N.agentes().get(q.get("a", ""))
                if not a:
                    raise N.Error("el agente no existe")
                ver("Agente", f'<h1>Agente de IA · {e(a["nombre"])}</h1><p>Rol: <strong>Redactor</strong>. Sección: '
                    f'<strong>{e(a.get("es", {}).get("seccion"))}</strong> (fija, porque sus noticias publicadas llevan esa firma). '
                    "No tiene contraseña: trabaja desde el servidor.</p>"
                    f'<form class="ed" method="post" action="/supervision/agente-guardar">{oculto("csrf", csrf)}{oculto("slug", a["slug"])}'
                    + campo("Nombre", "nombre", a["nombre"], extra="required")
                    + area("Quién es (edición España, se publica en Equipo)", "bio_es", a.get("es", {}).get("bio", ""))
                    + area("Quién es (edición inglesa)", "bio_en", a.get("en", {}).get("bio", ""))
                    + "<p><button>Guardar</button></p></form>", "usuarios")
            elif p == "cuenta":
                ver("Mi cuenta", f'<h1>Mi cuenta</h1><form class="ed" method="post" action="/supervision/cuenta">{oculto("csrf", csrf)}'
                    + campo("Contraseña actual", "actual", "", "password", 'required autocomplete="current-password"')
                    + campo(f"Contraseña nueva (mínimo {U.MIN_CLAVE} caracteres)", "nueva", "", "password",
                            'required autocomplete="new-password"')
                    + "<p><button>Cambiar contraseña</button></p></form>")
            else:
                self._responder(404, pagina("No encontrado", "<h1>No encontrado</h1>", u, csrf))
        except Prohibido:
            self._responder(403, pagina("Sin permiso", "<h1>Tu rol no tiene acceso a esta página</h1>", u, csrf))
        except (N.Error, U.ErrorUsuario) as ex:
            ver("Error", aviso(str(ex), "err"))
        except Exception:  # noqa: BLE001
            traceback.print_exc()
            self._responder(500, pagina("Error", "<h1>Error interno del panel</h1>", u, csrf))

    # ------------------------------------------------------------ POST

    def do_POST(self):
        p, _ = self._ruta()
        volver = "/supervision/"
        try:
            origen = self.headers.get("Origin")
            if origen and urlparse(origen).netloc != self.headers.get("Host"):
                raise Prohibido()
            if p == "entrar":
                f, _ = self._formulario()
                try:
                    token = U.entrar(f.get("usuario", "").strip().lower(), f.get("clave", ""), self._ip())
                except U.ErrorUsuario as ex:
                    return self._redirigir("/supervision/entrar", err=str(ex))
                return self._redirigir("/supervision/", cabeceras=[self._cookie(token, U.DURACION_SESION)])
            s, u = U.sesion(self._token())
            if not u:
                return self._redirigir("/supervision/entrar", err="La sesión ha caducado. Vuelve a entrar.")
            f, archivos = self._formulario()
            if f.get("csrf") != s["csrf"]:
                raise Prohibido()
            id_ = f.get("id", "")
            if p == "salir":
                U.salir(self._token())
                return self._redirigir("/supervision/entrar", cabeceras=[self._cookie("", 0)])
            if p == "crear":
                self._exigir(u, "crear")
                try:
                    return self._redirigir("/supervision/nuevo", ok=N.crear(u, f, archivos))
                except N.Error as ex:
                    # Se devuelve el formulario relleno para no perder lo escrito
                    borrador = {k: f.get(k, "") for k in ("titulo", "entradilla", "destino", "lugar", "etiquetas", "fuentes", "destacado")}
                    return self._responder(200, pagina("Nuevo artículo", aviso(f"No se ha publicado: {ex}", "err")
                                           + "<h1>Nuevo artículo</h1>" + formulario_articulo(u, s["csrf"], borrador, f.get("cuerpo", "")),
                                           u, s["csrf"], "nuevo"))
            if p == "guardar":
                self._exigir(u, "editar")
                volver = "/supervision/editar?id=" + quote(id_)
                return self._redirigir(volver, ok=N.editar(id_, u, f, archivos))
            if p == "fotos":
                self._exigir(u, "medios")
                volver = "/supervision/fotos?id=" + quote(id_)
                return self._redirigir(volver, ok=N.editar_solo_medios(id_, u, f, archivos))
            if p == "revisar":
                self._exigir(u, "revisar")
                volver = "/supervision/revision"
                return self._redirigir(volver, ok=N.decidir_revision(id_, f.get("decision", ""), u, f.get("nota", "")))
            if p == "eliminar":
                self._exigir(u, "retirar")
                return self._redirigir(volver, ok=N.retirar(id_, u))
            if p in ("subir", "medio-guardar", "medio-borrar"):
                self._exigir(u, "medios")
                volver = "/supervision/medios"
                if p == "subir":
                    if "subida" not in archivos:
                        raise N.Error("no has elegido ningún archivo")
                    nombre, datos = archivos["subida"]
                    return self._redirigir(volver, ok=N.subir(datos, nombre, f, u["usuario"]))
                if p == "medio-guardar":
                    return self._redirigir(volver, ok=N.editar_medio(f.get("archivo", ""), f, u["usuario"]))
                self._exigir(u, "editar")
                return self._redirigir(volver, ok=N.borrar_medio(f.get("archivo", ""), u["usuario"]))
            if p.startswith("usuario-"):
                self._exigir(u, "usuarios")
                volver = "/supervision/usuarios"
                nombre = f.get("usuario", "")
                if p == "usuario-crear":
                    U.crear(nombre, f.get("clave", ""), f.get("rol", ""), f)
                    return self._redirigir(volver, ok="Usuario creado.")
                if p == "usuario-guardar":
                    volver = "/supervision/usuario?u=" + quote(nombre)
                    U.modificar(nombre, f.get("rol", ""), bool(f.get("activo")), f, f.get("clave", ""))
                    return self._redirigir(volver, ok="Usuario guardado.")
                if p == "usuario-borrar":
                    if nombre == u["usuario"]:
                        raise U.ErrorUsuario("No puedes borrar tu propio usuario.")
                    U.borrar(nombre)
                    return self._redirigir(volver, ok="Usuario borrado.")
            if p == "agente-guardar":
                self._exigir(u, "usuarios")
                volver = "/supervision/agente?a=" + quote(f.get("slug", ""))
                return self._redirigir(volver, ok=N.editar_agente(f.get("slug", ""), f, u))
            if p == "cuenta":
                volver = "/supervision/cuenta"
                U.cambiar_clave(self._token(), f.get("actual", ""), f.get("nueva", ""))
                return self._redirigir(volver, ok="Contraseña cambiada.")
            self._responder(404, pagina("No encontrado", "<h1>No encontrado</h1>"))
        except Prohibido:
            self._responder(403, pagina("Sin permiso", "<h1>Acción no permitida</h1>"))
        except (N.Error, U.ErrorUsuario) as ex:
            self._redirigir(volver, err=str(ex))
        except Exception:  # noqa: BLE001
            traceback.print_exc()
            self._responder(500, pagina("Error", "<h1>Error interno del panel</h1>"))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--migrar-htpasswd"]:
        print("Supervisores migrados:", ", ".join(U.migrar_htpasswd(sys.argv[2], sys.argv[3])) or "ninguno")
    else:
        ThreadingHTTPServer(("127.0.0.1", PUERTO), Handler).serve_forever()

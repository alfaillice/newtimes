"""Usuarios, contraseñas y sesiones del panel de supervisión.
El archivo de usuarios vive solo en el servidor (NEWTIMES_PANEL_DATOS), nunca en el repositorio."""
import hashlib
import hmac
import json
import os
import re
import secrets
import subprocess
import threading
import time
from pathlib import Path

DATOS = Path(os.environ.get("NEWTIMES_PANEL_DATOS", "/srv/newtimes/supervision"))
ARCHIVO = DATOS / "usuarios.json"
ROLES = {"supervisor": "Supervisor", "redactor": "Redactor", "fotografo": "Fotógrafo"}
PERMISOS = {
    "supervisor": {"listar", "crear", "editar", "retirar", "medios", "usuarios", "revisar"},
    "redactor": {"listar", "crear"},
    "fotografo": {"listar", "medios"},
}
USUARIO_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{2,31}$")
MIN_CLAVE = 10
DURACION_SESION = 12 * 3600
_cerrojo = threading.RLock()
_sesiones: dict = {}
_fallos: dict = {}


class ErrorUsuario(Exception):
    pass


def cargar() -> dict:
    try:
        return json.loads(ARCHIVO.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}


def guardar(datos: dict) -> None:
    ARCHIVO.parent.mkdir(parents=True, exist_ok=True)
    tmp = ARCHIVO.with_suffix(".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=1)
    os.replace(tmp, ARCHIVO)


def cifrar(clave: str) -> str:
    sal = secrets.token_bytes(16)
    h = hashlib.scrypt(clave.encode(), salt=sal, n=2 ** 14, r=8, p=1)
    return f"scrypt${sal.hex()}${h.hex()}"


def comprobar(clave: str, guardada: str) -> bool:
    """Admite scrypt y los formatos del antiguo htpasswd (apr1, bcrypt, sha-crypt)."""
    if not guardada:
        return False
    if guardada.startswith("scrypt$"):
        _, sal, h = guardada.split("$")
        nuevo = hashlib.scrypt(clave.encode(), salt=bytes.fromhex(sal), n=2 ** 14, r=8, p=1)
        return hmac.compare_digest(nuevo.hex(), h)
    if guardada.startswith("$apr1$"):
        r = subprocess.run(["openssl", "passwd", "-apr1", "-salt", guardada.split("$")[2], "-stdin"],
                           input=clave + "\n", capture_output=True, text=True, timeout=10)
        return r.returncode == 0 and hmac.compare_digest(r.stdout.strip(), guardada)
    if guardada.startswith(("$2", "$5$", "$6$")):
        import crypt
        return hmac.compare_digest(crypt.crypt(clave, guardada) or "", guardada)
    return False


_SENUELO = cifrar(secrets.token_hex(16))


def entrar(usuario: str, clave: str, ip: str) -> str:
    ahora = time.time()
    with _cerrojo:
        for k in (f"ip:{ip}", f"u:{usuario}"):
            _fallos[k] = [t for t in _fallos.get(k, []) if ahora - t < 600]
        if len(_fallos[f"ip:{ip}"]) >= 10 or len(_fallos[f"u:{usuario}"]) >= 8:
            raise ErrorUsuario("Demasiados intentos fallidos. Espera diez minutos.")
        datos = cargar()
        u = datos.get(usuario)
        ok = comprobar(clave, u["clave"] if u else _SENUELO)
        if not u or not ok or not u.get("activo", True):
            _fallos[f"ip:{ip}"].append(ahora)
            _fallos[f"u:{usuario}"].append(ahora)
            raise ErrorUsuario("Usuario o contraseña incorrectos.")
        if not u["clave"].startswith("scrypt$"):
            u["clave"] = cifrar(clave)
            guardar(datos)
        token = secrets.token_urlsafe(32)
        _sesiones[token] = {"usuario": usuario, "csrf": secrets.token_urlsafe(24), "hasta": ahora + DURACION_SESION,
                            "marca": u.get("marca", 0)}
        return token


def sesion(token: str):
    """(sesión, usuario) si el token vale; el rol y el estado se leen en cada petición."""
    with _cerrojo:
        s = _sesiones.get(token or "")
        if not s or s["hasta"] < time.time():
            _sesiones.pop(token or "", None)
            return None, None
        u = cargar().get(s["usuario"])
        if not u or not u.get("activo", True) or u.get("marca", 0) != s["marca"]:
            _sesiones.pop(token, None)
            return None, None
        return s, {**u, "usuario": s["usuario"]}


def salir(token: str) -> None:
    with _cerrojo:
        _sesiones.pop(token or "", None)


def puede(u: dict, permiso: str) -> bool:
    return permiso in PERMISOS.get(u.get("rol"), set())


def _validar_clave(clave: str) -> str:
    if len(clave) < MIN_CLAVE:
        raise ErrorUsuario(f"La contraseña debe tener al menos {MIN_CLAVE} caracteres.")
    return cifrar(clave)


def _supervisores(datos: dict) -> int:
    return sum(1 for u in datos.values() if u["rol"] == "supervisor" and u.get("activo", True) and u.get("clave"))


CAMPOS_PERFIL = ("nombre", "categoria", "cargo", "bio", "email")


def crear(usuario: str, clave: str, rol: str, perfil: dict) -> None:
    usuario = usuario.strip().lower()
    if not USUARIO_RE.match(usuario):
        raise ErrorUsuario("Nombre de usuario no válido: de 3 a 32 caracteres, minúsculas, números, punto o guion.")
    if rol not in ROLES:
        raise ErrorUsuario("Rol no válido.")
    if not perfil.get("nombre", "").strip():
        raise ErrorUsuario("El nombre es obligatorio.")
    with _cerrojo:
        datos = cargar()
        if usuario in datos:
            raise ErrorUsuario("Ese usuario ya existe.")
        datos[usuario] = {"clave": _validar_clave(clave), "rol": rol, "activo": True, "marca": 0,
                          **{k: perfil.get(k, "").strip() for k in CAMPOS_PERFIL}}
        guardar(datos)


def modificar(usuario: str, rol: str, activo: bool, perfil: dict, clave: str = "") -> None:
    if rol not in ROLES:
        raise ErrorUsuario("Rol no válido.")
    if not perfil.get("nombre", "").strip():
        raise ErrorUsuario("El nombre es obligatorio.")
    with _cerrojo:
        datos = cargar()
        if usuario not in datos:
            raise ErrorUsuario("El usuario no existe.")
        u = datos[usuario]
        u.update({k: perfil.get(k, "").strip() for k in CAMPOS_PERFIL})
        if rol != u["rol"] or activo != u.get("activo", True):
            u["marca"] = u.get("marca", 0) + 1
        u["rol"], u["activo"] = rol, activo
        if clave:
            u["clave"] = _validar_clave(clave)
            u["marca"] = u.get("marca", 0) + 1
        if not _supervisores(datos):
            raise ErrorUsuario("Tiene que quedar al menos un Supervisor activo.")
        guardar(datos)


def cambiar_clave(token: str, actual: str, nueva: str) -> None:
    with _cerrojo:
        s, u = sesion(token)
        if not s:
            raise ErrorUsuario("La sesión ha caducado.")
        if not comprobar(actual, u["clave"]):
            raise ErrorUsuario("La contraseña actual no es correcta.")
        datos = cargar()
        d = datos[s["usuario"]]
        d["clave"] = _validar_clave(nueva)
        d["marca"] = d.get("marca", 0) + 1
        s["marca"] = d["marca"]
        guardar(datos)


def borrar(usuario: str) -> None:
    with _cerrojo:
        datos = cargar()
        if datos.pop(usuario, None) is None:
            raise ErrorUsuario("El usuario no existe.")
        if not _supervisores(datos):
            raise ErrorUsuario("Tiene que quedar al menos un Supervisor activo.")
        guardar(datos)


def migrar_htpasswd(ruta: str, nombre: str) -> list:
    """Crea los Supervisores a partir del htpasswd anterior, conservando su contraseña."""
    with _cerrojo:
        datos = cargar()
        creados = []
        for linea in Path(ruta).read_text().splitlines():
            if ":" not in linea or linea.startswith("#"):
                continue
            usuario, h = linea.strip().split(":", 1)
            if usuario not in datos:
                datos[usuario] = {"clave": h, "rol": "supervisor", "activo": True, "marca": 0, "nombre": nombre,
                                  "categoria": "espana", "cargo": "", "bio": "", "email": ""}
                creados.append(usuario)
        guardar(datos)
        return creados

"""Cliente de inferencia económico. No contiene rutas hacia proveedores de pago."""
import json
import os
import sqlite3
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from dataclasses import dataclass

OPENROUTER = "https://openrouter.ai/api/v1/chat/completions"


class ErrorMotor(Exception):
    def __init__(self, mensaje, permanente=False):
        super().__init__(mensaje)
        self.permanente = permanente


@dataclass(frozen=True)
class Resultado:
    texto: str
    proveedor: str
    modelo: str
    entrada: int
    salida: int
    coste: float | None
    coste_confirmado: bool


def _entero(nombre, defecto, minimo, maximo):
    try:
        n = int(os.environ.get(nombre, str(defecto)))
    except ValueError as exc:
        raise ErrorMotor(f"Configuración inválida: {nombre}", True) from exc
    if not minimo <= n <= maximo:
        raise ErrorMotor(f"Configuración fuera de rango: {nombre}", True)
    return n


def _modelo_gratis():
    modelo = os.environ.get("NEWTIMES_OPENROUTER_MODELO", "openrouter/free").strip()
    if not (modelo == "openrouter/free" or modelo.endswith(":free")):
        raise ErrorMotor("Modelo OpenRouter de pago o no autorizado; usar openrouter/free o :free", True)
    return modelo


def _local():
    url = os.environ.get("NEWTIMES_OLLAMA_URL", "").strip().rstrip("/")
    if not url:
        return None
    # El acceso a un PC remoto se realiza mediante un túnel privado que
    # termina en loopback del VPS; no se abre Ollama a Internet.
    p = urllib.parse.urlsplit(url)
    try:
        puerto = p.port
    except ValueError as exc:
        raise ErrorMotor("Puerto Ollama inválido", True) from exc
    if p.scheme != "http" or p.hostname != "127.0.0.1" or not puerto or p.username or p.password or p.query or p.fragment or p.path not in ("", "/v1"):
        raise ErrorMotor("Ollama requiere http://127.0.0.1:PUERTO (túnel privado)", True)
    return url.removesuffix("/v1") + "/v1/chat/completions"


def disponible():
    """Comprueba configuración, no disponibilidad real de la inferencia."""
    return bool(os.environ.get("OPENROUTER_API_KEY") or os.environ.get("NEWTIMES_OLLAMA_URL"))


def _db(estado):
    estado = Path(estado)
    estado.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(estado / "cuota-ia.sqlite3", timeout=10)
    con.execute("CREATE TABLE IF NOT EXISTS intentos (dia TEXT, instante INTEGER, uso TEXT)")
    con.execute("CREATE INDEX IF NOT EXISTS intentos_dia ON intentos(dia, instante)")
    con.execute("CREATE TABLE IF NOT EXISTS pausa (id INTEGER PRIMARY KEY CHECK(id=1), hasta INTEGER)")
    return con


def _reservar(estado, uso):
    # UTC, coherente con el día de cuota del proveedor; registrar incluso peticiones fallidas.
    ahora = datetime.now(timezone.utc)
    dia, instante = ahora.date().isoformat(), int(ahora.timestamp())
    tope = _entero("NEWTIMES_OPENROUTER_LIMITE_DIARIO", 50, 1, 1000)
    minuto = _entero("NEWTIMES_OPENROUTER_LIMITE_MINUTO", 15, 1, 20)
    try:
        with _db(estado) as con:
            con.execute("BEGIN IMMEDIATE")
            if con.execute("SELECT 1 FROM pausa WHERE hasta > ?", (instante,)).fetchone():
                raise ErrorMotor("OpenRouter en espera tras error de cuota")
            total = con.execute("SELECT count(*) FROM intentos WHERE dia=?", (dia,)).fetchone()[0]
            recientes = con.execute("SELECT count(*) FROM intentos WHERE instante > ?", (instante-60,)).fetchone()[0]
            propios = con.execute("SELECT count(*) FROM intentos WHERE dia=? AND uso=?", (dia, uso)).fetchone()[0]
            # Reserva al menos el 35% para cada edición si ambas lo necesitan,
            # y acota tareas auxiliares. Cuota común siempre prevalece.
            max_propio = max(1, tope * (55 if uso in ("es", "en") else 10) // 100)
            if total >= tope or propios >= max_propio or recientes >= minuto:
                raise ErrorMotor(f"Cuota OpenRouter agotada/reservada ({uso}, {total}/{tope})")
            con.execute("INSERT INTO intentos VALUES (?,?,?)", (dia, instante, uso))
            con.execute("DELETE FROM intentos WHERE dia < date(?, '-7 days')", (dia,))
    except sqlite3.Error as exc:
        raise ErrorMotor("No se pudo reservar cuota; no se realiza inferencia") from exc


def _pausar(estado, segundos=180):
    try:
        with _db(estado) as con:
            con.execute("INSERT OR REPLACE INTO pausa VALUES (1,?)",
                        (int(datetime.now(timezone.utc).timestamp()) + segundos,))
    except sqlite3.Error:
        pass


class SinRedirecciones(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ErrorMotor("Redirección de IA rechazada", True)


def _peticion(url, cuerpo, clave=None):
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if clave:
        headers["Authorization"] = "Bearer " + clave
    req = urllib.request.Request(url, data=json.dumps(cuerpo).encode(), headers=headers)
    # No enviar la clave a otro host mediante una redirección; loopback sin proxy.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), SinRedirecciones())
    try:
        with opener.open(req, timeout=100) as r:
            return json.loads(r.read(2_000_000))
    except urllib.error.HTTPError as exc:
        # El cuerpo de error puede contener datos privados. No se registra.
        error = ErrorMotor(f"HTTP {exc.code}", exc.code in (400,401,402,403,404,422))
        error.codigo = exc.code
        raise error from exc
    except (OSError, ValueError) as exc:
        raise ErrorMotor(f"IA inaccesible o respuesta ilegible ({type(exc).__name__})") from exc


def _respuesta(resp, proveedor, modelo):
    try:
        uso = resp.get("usage") or {}
        entrada, salida = int(uso.get("prompt_tokens") or 0), int(uso.get("completion_tokens") or 0)
        if entrada < 0 or salida < 0:
            raise ValueError("contadores negativos")
        coste = float(uso["cost"]) if proveedor == "openrouter" and "cost" in uso else (0.0 if proveedor == "ollama" else None)
        if proveedor == "openrouter" and coste is not None and coste != 0:
            raise ErrorMotor("OpenRouter informó un cobro inesperado; inferencia bloqueada", True)
        choice = resp["choices"][0]
        if choice.get("finish_reason") != "stop":
            raise ErrorMotor("Respuesta de IA incompleta: no se acepta para publicación")
        texto = choice["message"]["content"]
        if not isinstance(texto, str) or not texto.strip():
            raise ValueError("sin texto")
        return Resultado(texto, proveedor, str(resp.get("model") or modelo),
                         entrada, salida, coste, coste is not None)
    except (KeyError, TypeError, IndexError, ValueError, AttributeError) as exc:
        raise ErrorMotor("Respuesta de IA sin texto o metadatos válidos") from exc


def generar(sistema, usuario, max_tokens, estado, uso="es"):
    """OpenRouter gratuito primero; Ollama opcional. Nunca activa Anthropic ni otros pagos."""
    preferencia = os.environ.get("NEWTIMES_IA_PROVEEDOR", "openrouter")
    if preferencia not in ("openrouter", "ollama"):
        raise ErrorMotor("NEWTIMES_IA_PROVEEDOR debe ser openrouter u ollama", True)
    max_tokens = min(int(max_tokens), _entero("NEWTIMES_IA_MAX_SALIDA", 6144, 1024, 8192))
    mensajes = [{"role": "system", "content": sistema}, {"role": "user", "content": usuario}]
    base = {"messages": mensajes, "max_tokens": max_tokens, "temperature": 0.1, "stream": False}
    error = None
    if uso not in ("es", "en"):
        uso = "aux"
    if preferencia == "openrouter" and os.environ.get("OPENROUTER_API_KEY"):
        modelo = _modelo_gratis()  # validar antes de reservar o enviar
        try:
            _reservar(estado, uso)
            resp = _peticion(OPENROUTER, {**base, "model": modelo, "usage": {"include": True}},
                             os.environ["OPENROUTER_API_KEY"])
            return _respuesta(resp, "openrouter", modelo)
        except ErrorMotor as exc:
            error = exc
            if getattr(exc, "codigo", None) == 429:
                _pausar(estado)
            if exc.permanente and getattr(exc, "codigo", None) is None:
                # Un cargo inesperado o una redirección no se disimula.
                _pausar(estado, 86400)
                raise
    local = _local()
    if local:
        modelo = os.environ.get("NEWTIMES_OLLAMA_MODELO", "qwen3.5:9b-q4_K_M").strip()
        if not modelo or modelo.endswith(":cloud") or "-cloud" in modelo:
            raise ErrorMotor("Modelo Ollama local obligatorio", True)
        return _respuesta(_peticion(local, {**base, "model": modelo}), "ollama", modelo)
    if error:
        raise error
    raise ErrorMotor("Falta configuración de OpenRouter gratuito u Ollama local", True)

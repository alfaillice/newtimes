"""Datos elaborados por NewTimes: gráficos, tablas comparativas, cronologías y cálculos.

Una noticia puede llevar en su front matter una lista `datos:` con bloques de cuatro tipos. Todos
exigen una `fuente` de un organismo oficial (config/organismos_oficiales.yaml): BOE, INE, AEMET,
NASA, Eurostat, Banco de España y otros organismos públicos. Las cifras de los cálculos no las
escribe el agente: las calcula este módulo a partir de los valores de la fuente, y si el agente
indica un `esperado` que no cuadra, la noticia no pasa `build.py --check`.

Los bloques se colocan donde el cuerpo tenga una línea `[[datos:N]]` (N empieza en 1); los que no
tengan marca van antes del apartado «Claves» (o al final). Todo se dibuja en el servidor (SVG y
HTML sin JavaScript), así que se indexa, se lee con lector de pantalla y no pesa.

Formato (ver redaccion/GUIA.md, apartado 9):

    datos:
      - tipo: grafico            # grafico | tabla | cronologia | calculo
        forma: lineas            # lineas | barras
        titulo: "La inflación en el último año"
        unidad: "%"
        categorias: [nov-25, dic-25, ...]
        series:
          - {nombre: IPC general, valores: [3.0, 2.9, ...]}
        fuente: {organismo: INE, url: "https://www.ine.es/...", fecha: 2026-12-15}
      - tipo: tabla
        titulo: ...
        columnas: [Mes, España, Zona euro]
        filas: [[sep-26, 5.0, 3.8], ...]
        diferencia: {columnas: [2, 3], titulo: "Diferencia (puntos)"}   # opcional, la calcula NewTimes
        unidad: "%"
        fuente: {...}
      - tipo: cronologia
        titulo: ...
        entradas: [{fecha: "septiembre de 2026", texto: "..."}]
        fuente: {...}
      - tipo: calculo
        titulo: ...
        operacion: media          # media | variacion | diferencia | proporcion | aplicar_porcentaje
        valores: [2.9, 2.3, ...]  # media; variacion/diferencia: [a, b]; proporcion: [parte, total];
                                  # aplicar_porcentaje: [base, porcentaje]
        decimales: 1
        unidad: "%"
        esperado: 3.5             # opcional: la cifra que da el texto; se comprueba
        explicacion: "..."        # una frase: qué significa el resultado
        fuente: {...}
"""
from __future__ import annotations

import html
import math
import re
from datetime import date
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlparse

import yaml

RAIZ = Path(__file__).resolve().parent
TIPOS = ("grafico", "tabla", "cronologia", "calculo")
OPERACIONES = ("media", "variacion", "diferencia", "proporcion", "aplicar_porcentaje")
MARCA_RE = re.compile(r"<p>\[\[datos:(\d+)\]\]</p>")
MAX_BLOQUES = 6
e = lambda v: html.escape(str(v if v is not None else ""), quote=True)  # noqa: E731

TEXTOS = {
    "es": {"elaboracion": "Elaboración: NewTimes.news con datos de", "calculo": "Cálculo NewTimes",
           "grafico": "Gráfico NewTimes", "tabla": "Tabla NewTimes", "cronologia": "Cronología NewTimes",
           "fecha": "Datos publicados el", "media": "Media de {n} valores", "variacion": "Variación de {a} a {b}",
           "diferencia": "Diferencia entre {a} y {b}", "proporcion": "{a} sobre {b}",
           "aplicar_porcentaje": "{a} con un {b} % más", "puntos": "puntos", "resumen": "Datos del gráfico"},
    "en": {"elaboracion": "NewTimes.news analysis of data from", "calculo": "NewTimes calculation",
           "grafico": "NewTimes chart", "tabla": "NewTimes table", "cronologia": "NewTimes timeline",
           "fecha": "Data published on", "media": "Average of {n} values", "variacion": "Change from {a} to {b}",
           "diferencia": "Difference between {a} and {b}", "proporcion": "{a} out of {b}",
           "aplicar_porcentaje": "{a} plus {b}%", "puntos": "points", "resumen": "Chart data"},
}


# ------------------------------------------------------------------ organismos oficiales

@lru_cache(maxsize=2)
def organismos(raiz: str = str(RAIZ)) -> list[dict]:
    datos = yaml.safe_load((Path(raiz) / "config/organismos_oficiales.yaml").read_text(encoding="utf-8")) or {}
    return [{**o, "prioritario": grupo == "prioritarios"} for grupo in ("prioritarios", "otros") for o in datos.get(grupo) or []]


def organismo_de(url: str, raiz: str = str(RAIZ)) -> dict | None:
    """El organismo oficial al que pertenece una URL, o None. 'ec.europa.eu/eurostat' casa por ruta."""
    p = urlparse(str(url or ""))
    if p.scheme != "https" or not p.hostname:
        return None
    host, ruta = p.hostname.lower(), (p.path or "/").lower()
    for o in organismos(raiz):
        for d in o["dominios"]:
            dom, _, pref = d.partition("/")
            if (host == dom or host.endswith("." + dom)) and ruta.startswith("/" + pref if pref else "/"):
                return o
    return None


def es_oficial(url: str, raiz: str = str(RAIZ)) -> bool:
    return organismo_de(url, raiz) is not None


# ------------------------------------------------------------------ números

def num(v) -> float:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise ValueError(f"'{v}' no es un número (usa punto decimal en el YAML: 4.9)")
    return float(v)


def formato(v: float, decimales: int = 1, edicion: str = "es") -> str:
    """4.95 -> '4,9' (es) o '4.9' (en); miles con punto en español."""
    if v is None:
        return "—"
    txt = f"{v:,.{decimales}f}"
    if edicion == "es":
        txt = txt.replace(",", "\x00").replace(".", ",").replace("\x00", ".")
        if re.fullmatch(r"-?\d\.\d{3}(,\d+)?", txt):   # RAE: sin punto en números de cuatro cifras
            txt = txt.replace(".", "", 1)
    return txt


def calcular(b: dict) -> dict:
    """Resultado de un bloque 'calculo'. Devuelve {valor, extra}."""
    op, vals = b["operacion"], [num(v) for v in b["valores"]]
    if op == "media":
        if not vals:
            raise ValueError("'media' necesita al menos un valor")
        return {"valor": sum(vals) / len(vals), "extra": None}
    if len(vals) != 2:
        raise ValueError(f"'{op}' necesita exactamente dos valores")
    a, c = vals
    if op == "diferencia":
        return {"valor": a - c, "extra": None}
    if op == "variacion":
        if a == 0:
            raise ValueError("'variacion' no admite un valor inicial 0")
        return {"valor": (c - a) / abs(a) * 100, "extra": c - a}
    if op == "proporcion":
        if c == 0:
            raise ValueError("'proporcion' no admite un total 0")
        return {"valor": a / c * 100, "extra": None}
    return {"valor": a * (1 + c / 100), "extra": a * c / 100}   # aplicar_porcentaje


# ------------------------------------------------------------------ validación

def validar(bloques, raiz: str = str(RAIZ)) -> list[dict]:
    """Comprueba la lista `datos:` y devuelve los bloques normalizados. Lanza ValueError."""
    if bloques in (None, []):
        return []
    if not isinstance(bloques, list) or len(bloques) > MAX_BLOQUES:
        raise ValueError(f"'datos' debe ser una lista de hasta {MAX_BLOQUES} bloques")
    salida = []
    for i, b in enumerate(bloques, 1):
        donde = f"datos {i}"
        if not isinstance(b, dict) or b.get("tipo") not in TIPOS:
            raise ValueError(f"{donde}: 'tipo' debe ser uno de {', '.join(TIPOS)}")
        if not str(b.get("titulo") or "").strip():
            raise ValueError(f"{donde}: falta 'titulo'")
        f = b.get("fuente")
        if not isinstance(f, dict) or not f.get("url") or not f.get("organismo"):
            raise ValueError(f"{donde}: falta 'fuente' con 'organismo' y 'url'")
        org = organismo_de(f["url"], raiz)
        if not org:
            raise ValueError(f"{donde}: la fuente {f['url']} no es de un organismo oficial "
                             "(config/organismos_oficiales.yaml); los datos propios solo salen de organismos oficiales")
        b = {**b, "fuente": {**f, "prioritario": org["prioritario"]}}
        t = b["tipo"]
        if t == "grafico":
            if b.get("forma", "lineas") not in ("lineas", "barras"):
                raise ValueError(f"{donde}: 'forma' debe ser lineas o barras")
            cats, series = b.get("categorias") or [], b.get("series") or []
            if not (2 <= len(cats) <= 40) or not (1 <= len(series) <= 4):
                raise ValueError(f"{donde}: el gráfico necesita de 2 a 40 categorías y de 1 a 4 series")
            for s in series:
                if not s.get("nombre") or len(s.get("valores") or []) != len(cats):
                    raise ValueError(f"{donde}: cada serie necesita 'nombre' y un valor por categoría ({len(cats)})")
                [num(v) for v in s["valores"] if v is not None]
        elif t == "tabla":
            cols, filas = b.get("columnas") or [], b.get("filas") or []
            if len(cols) < 2 or not filas or len(filas) > 30 or any(len(f_) != len(cols) for f_ in filas):
                raise ValueError(f"{donde}: la tabla necesita columnas (2 o más) y hasta 30 filas del mismo ancho")
            dif = b.get("diferencia")
            if dif:
                c1, c2 = dif.get("columnas") or [0, 0]
                if not (2 <= c1 <= len(cols) and 2 <= c2 <= len(cols)):
                    raise ValueError(f"{donde}: 'diferencia.columnas' son números de columna de 2 a {len(cols)}")
                for f_ in filas:
                    num(f_[c1 - 1]), num(f_[c2 - 1])
        elif t == "cronologia":
            ent = b.get("entradas") or []
            if not (2 <= len(ent) <= 15) or any(not x.get("fecha") or not x.get("texto") for x in ent):
                raise ValueError(f"{donde}: la cronología necesita de 2 a 15 entradas con 'fecha' y 'texto'")
        else:
            if b.get("operacion") not in OPERACIONES:
                raise ValueError(f"{donde}: 'operacion' debe ser una de {', '.join(OPERACIONES)}")
            r = calcular(b)
            dec = int(b.get("decimales", 1))
            if b.get("esperado") is not None and round(r["valor"], dec) != round(num(b["esperado"]), dec):
                raise ValueError(f"{donde}: el cálculo da {r['valor']:.{dec + 2}f} y el texto dice {b['esperado']}; "
                                 "corrige la cifra del texto (la calcula NewTimes)")
            b["resultado"] = r
        salida.append(b)
    return salida


def fuentes_oficiales(bloques: list[dict]) -> list[dict]:
    """Fuentes de los bloques, para añadirlas al apartado «Fuentes de esta noticia» (sin repetir)."""
    vistas, res = set(), []
    for b in bloques:
        f = b["fuente"]
        if f["url"] not in vistas:
            vistas.add(f["url"])
            res.append({"medio": f["organismo"], "titulo": f.get("titulo") or b["titulo"], "url": f["url"]})
    return res


# ------------------------------------------------------------------ dibujo

def _pie(b: dict, ed: str) -> str:
    T, f = TEXTOS[ed], b["fuente"]
    fecha = f.get("fecha")
    if isinstance(fecha, date):
        fecha = f"{fecha:%d/%m/%Y}"
    partes = [f'{T["elaboracion"]} <a href="{e(f["url"])}" rel="noopener">{e(f["organismo"])}</a>.']
    if fecha:
        partes.append(f'{T["fecha"]} {e(fecha)}.')
    if b.get("nota"):
        partes.append(e(b["nota"]))
    return '<figcaption class="dn__pie">' + " ".join(partes) + "</figcaption>"


def _cabecera(b: dict, ed: str) -> str:
    return (f'<span class="dn__marca">{e(TEXTOS[ed][b["tipo"]])}</span>'
            f'<span class="dn__titulo" role="heading" aria-level="3">{e(b["titulo"])}</span>')


def _escala(minimo: float, maximo: float) -> tuple[float, float, float]:
    """Límites y paso 'redondos' del eje Y."""
    if minimo == maximo:
        minimo, maximo = minimo - 1, maximo + 1
    bruto = (maximo - minimo) / 4
    mag = 10 ** math.floor(math.log10(bruto))
    paso = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= bruto)
    bajo = math.floor(minimo / paso) * paso
    alto = math.ceil(maximo / paso) * paso
    return bajo, alto, paso


def _grafico(b: dict, ed: str) -> str:
    W, H, IZ, DE, AR, AB = 640, 300, 44, 64, 16, 34
    cats, series, dec = b["categorias"], b["series"], int(b.get("decimales", 1))
    unidad = b.get("unidad", "")
    valores = [num(v) for s in series for v in s["valores"] if v is not None]
    barras = b.get("forma") == "barras"
    lo, hi, paso = _escala(min(valores + ([0] if barras else [])), max(valores + ([0] if barras else [])))
    ancho, alto = W - IZ - DE, H - AR - AB
    y = lambda v: AR + alto - (v - lo) / (hi - lo) * alto  # noqa: E731
    n = len(cats)
    banda = ancho / n
    x = lambda i: IZ + banda * (i + 0.5)  # noqa: E731
    out = [f'<svg class="dn__svg" viewBox="0 0 {W} {H}" role="img" aria-labelledby="dn-t-{id(b)}">'
           f'<title id="dn-t-{id(b)}">{e(b["titulo"])}</title>']
    v = lo
    while v <= hi + paso / 1000:
        out.append(f'<line class="dn__rejilla" x1="{IZ}" x2="{W - DE}" y1="{y(v):.1f}" y2="{y(v):.1f}"/>'
                   f'<text class="dn__eje" x="{IZ - 6}" y="{y(v) + 4:.1f}" text-anchor="end">{e(formato(v, 1 if paso < 1 else 0, ed))}{e(unidad)}</text>')
        v += paso
    salto = max(1, round(n / 8))
    for i, c in enumerate(cats):
        if i % salto == 0 or i == n - 1:
            out.append(f'<text class="dn__eje" x="{x(i):.1f}" y="{H - 12}" text-anchor="middle">{e(c)}</text>')
    if barras:
        ancho_b = banda * 0.8 / len(series)
        for k, s in enumerate(series):
            for i, val in enumerate(s["valores"]):
                if val is None:
                    continue
                x0 = IZ + banda * i + banda * 0.1 + ancho_b * k
                y0, y1 = sorted((y(num(val)), y(max(lo, 0))))
                out.append(f'<rect class="dn__s{k + 1}" x="{x0:.1f}" y="{y0:.1f}" width="{ancho_b - 1:.1f}" height="{max(y1 - y0, 1):.1f}" rx="2"/>')
    else:
        finales = []
        for k, s in enumerate(series):
            puntos = [(x(i), y(num(val))) for i, val in enumerate(s["valores"]) if val is not None]
            out.append(f'<polyline class="dn__l{k + 1}" fill="none" points="' + " ".join(f"{a:.1f},{c:.1f}" for a, c in puntos) + '"/>')
            ux, uy = puntos[-1]
            out.append(f'<circle class="dn__p{k + 1}" cx="{ux:.1f}" cy="{uy:.1f}" r="4"/>')
            valor = next(v for v in reversed(s["valores"]) if v is not None)
            finales.append([uy, k, ux, valor])
        # Etiquetas del último valor a la derecha de cada línea, separadas para que no se pisen
        finales.sort()
        for j in range(1, len(finales)):
            finales[j][0] = max(finales[j][0], finales[j - 1][0] + 15)
        for ly, k, ux, valor in finales:
            out.append(f'<text class="dn__valor dn__t{k + 1}" x="{ux + 9:.1f}" y="{ly + 4:.1f}" text-anchor="start">'
                       f'{e(formato(num(valor), dec, ed))}{e(unidad)}</text>')
    out.append("</svg>")
    leyenda = ('<ul class="dn__leyenda">' + "".join(f'<li><span class="dn__clave dn__s{k + 1}"></span>{e(s["nombre"])}</li>'
                                                   for k, s in enumerate(series)) + "</ul>") if len(series) > 1 or barras else ""
    # Los mismos datos en una tabla plegada: accesibles y legibles para buscadores
    tabla = _tabla_html([""] + [s["nombre"] for s in series],
                        [[c] + [s["valores"][i] for s in series] for i, c in enumerate(cats)], dec, unidad, ed)
    return (f'<figure class="dn dn--grafico">{_cabecera(b, ed)}{leyenda}{"".join(out)}'
            f'<details class="dn__datos"><summary>{e(TEXTOS[ed]["resumen"])}</summary>{tabla}</details>{_pie(b, ed)}</figure>')


def _celda(v, dec, unidad, ed) -> str:
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return f'<td class="dn__num">{e(formato(float(v), dec, ed))}{e(unidad)}</td>'
    return f"<td>{e(v if v is not None else '—')}</td>"


def _tabla_html(columnas, filas, dec, unidad, ed) -> str:
    cab = "".join(f'<th scope="col">{e(c)}</th>' for c in columnas)
    cuerpo = "".join("<tr>" + f'<th scope="row">{e(f_[0])}</th>' + "".join(_celda(v, dec, unidad, ed) for v in f_[1:]) + "</tr>"
                     for f_ in filas)
    return f'<div class="dn__tabla"><table><thead><tr>{cab}</tr></thead><tbody>{cuerpo}</tbody></table></div>'


def _tabla(b: dict, ed: str) -> str:
    cols, filas, dec = list(b["columnas"]), [list(f_) for f_ in b["filas"]], int(b.get("decimales", 1))
    dif = b.get("diferencia")
    if dif:
        c1, c2 = dif["columnas"]
        cols.append(dif.get("titulo") or f'{TEXTOS[ed]["diferencia"].format(a=cols[c1 - 1], b=cols[c2 - 1])} ({TEXTOS[ed]["puntos"]})')
        for f_ in filas:
            d = num(f_[c1 - 1]) - num(f_[c2 - 1])
            f_.append(f"{'+' if d > 0 else ''}{formato(d, dec, ed)}")
    return (f'<figure class="dn dn--tabla">{_cabecera(b, ed)}'
            f'{_tabla_html(cols, filas, dec, b.get("unidad", ""), ed)}{_pie(b, ed)}</figure>')


def _cronologia(b: dict, ed: str) -> str:
    items = "".join(f'<li><span class="dn__cuando">{e(x["fecha"])}</span><span class="dn__que">{e(x["texto"])}</span></li>'
                    for x in b["entradas"])
    return f'<figure class="dn dn--cronologia">{_cabecera(b, ed)}<ol class="dn__linea">{items}</ol>{_pie(b, ed)}</figure>'


def _calculo(b: dict, ed: str) -> str:
    T, r, dec = TEXTOS[ed], b["resultado"], int(b.get("decimales", 1))
    op, vals = b["operacion"], [num(v) for v in b["valores"]]
    unidad = b.get("unidad", "")
    if op == "media":
        como = T["media"].format(n=len(vals)) + ": " + " + ".join(formato(v, dec, ed) for v in vals) + f" ÷ {len(vals)}"
        grande = f"{formato(r['valor'], dec, ed)}{unidad}"
    elif op == "variacion":
        como = T["variacion"].format(a=formato(vals[0], dec, ed) + unidad, b=formato(vals[1], dec, ed) + unidad)
        grande = f"{'+' if r['valor'] > 0 else ''}{formato(r['valor'], dec, ed)} %"
    elif op == "diferencia":
        como = T["diferencia"].format(a=formato(vals[0], dec, ed) + unidad, b=formato(vals[1], dec, ed) + unidad)
        grande = f"{'+' if r['valor'] > 0 else ''}{formato(r['valor'], dec, ed)} {b.get('unidad_resultado') or T['puntos']}"
    elif op == "proporcion":
        como = T["proporcion"].format(a=formato(vals[0], dec, ed), b=formato(vals[1], dec, ed))
        grande = f"{formato(r['valor'], dec, ed)} %"
    else:
        como = T["aplicar_porcentaje"].format(a=formato(vals[0], 2, ed) + unidad, b=formato(vals[1], dec, ed))
        grande = f"{formato(r['valor'], 2, ed)}{unidad}"
    expl = f'<span class="dn__explicacion">{e(b["explicacion"])}</span>' if b.get("explicacion") else ""
    return (f'<figure class="dn dn--calculo">{_cabecera(b, ed)}<span class="dn__resultado">{e(grande)}</span>'
            f'<span class="dn__como">{e(como)}</span>{expl}{_pie(b, ed)}</figure>')


DIBUJO = {"grafico": _grafico, "tabla": _tabla, "cronologia": _cronologia, "calculo": _calculo}


def dibujar(b: dict, ed: str = "es") -> str:
    return DIBUJO[b["tipo"]](b, ed if ed in TEXTOS else "es")


def insertar(cuerpo_html: str, bloques: list[dict], ed: str = "es") -> str:
    """Coloca cada bloque en su marca [[datos:N]]; los que no tienen marca, antes de «Claves» o al final.
    Las marcas sin bloque se quitan."""
    if not bloques and "[[datos:" not in cuerpo_html:
        return cuerpo_html
    usados = set()

    def poner(m):
        i = int(m.group(1))
        if 1 <= i <= len(bloques) and i not in usados:
            usados.add(i)
            return dibujar(bloques[i - 1], ed)
        return ""
    salida = MARCA_RE.sub(poner, cuerpo_html)
    resto = "".join(dibujar(b, ed) for i, b in enumerate(bloques, 1) if i not in usados)
    if not resto:
        return salida
    claves = re.search(r'<h2[^>]*>\s*(Claves|Key points)\s*</h2>', salida)
    if claves:
        return salida[:claves.start()] + resto + "\n" + salida[claves.start():]
    return salida + "\n" + resto

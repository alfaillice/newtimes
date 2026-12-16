#!/usr/bin/env python3
"""Dibujos con IA para las viñetas de NewTimes.news (vinetas.py).

build.py apunta en VINETAS_DIR/pendientes.json las noticias que se han quedado sin foto con licencia
acreditada y se ilustran con una viñeta. Este programa pide a Claude (el modelo del redactor, Haiku)
un dibujo de formas simples para cada una (JSON: rectángulos, elipses, polígonos, líneas y como mucho
un signo corto), lo valida y lo guarda en VINETAS_DIR/<clave>.json. En la siguiente construcción la
viñeta lleva ese dibujo en vez del pictograma de la sección. Sin Git: los dibujos viven fuera del
repositorio, como los vídeos.

Reglas del dibujo: objetos, lugares, símbolos y siluetas genéricas; nunca caras ni caricaturas de
personas reales, ni logotipos, banderas de partidos o texto inventado; tono informativo y respetuoso
(sin humor en sucesos, muertes o tragedias).

Coste: ~2.000 tokens de salida por dibujo (menos de 0,01 € con Haiku). Uso:
  python3 redaccion/servidor/vinetas_ia.py [--max 30] [--prueba "Titular"]
"""
import argparse
import json
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "redaccion" / "servidor"))
import vinetas  # noqa: E402

SISTEMA = (
    "Eres el ilustrador de NewTimes.news. Dibujas la viñeta de una noticia con formas geométricas simples, en "
    "estilo cómic plano (colores planos y vivos; el contorno negro lo pone el programa). El lienzo mide 400 de "
    "ancho por 300 de alto (origen arriba a la izquierda) y el fondo ya está pintado: dibuja solo la escena "
    "central, ocupando la mayor parte del lienzo, con un objeto o lugar reconocible que resuma el hecho "
    "(un edificio, un objeto, un vehículo, un mapa, un gráfico, un símbolo, siluetas genéricas de personas). "
    "Prohibido: caras, retratos o caricaturas de personas reales; logotipos y marcas; banderas o símbolos de "
    "partidos; armas apuntando a personas; sangre; texto (como mucho un número o signo de hasta 4 caracteres "
    "con el tipo 'texto'). En sucesos, muertes, guerras o tragedias el dibujo es sobrio y simbólico, nunca "
    "humorístico. Formas permitidas (entre 6 y 40): "
    '{"t":"rect","p":[x1,y1,x2,y2],"c":"#rrggbb"}, {"t":"elipse","p":[x1,y1,x2,y2],"c":"#rrggbb"}, '
    '{"t":"poligono","p":[[x,y],[x,y],[x,y],...],"c":"#rrggbb"}, {"t":"linea","p":[[x,y],[x,y],...],"g":6,"c":"#rrggbb"}, '
    '{"t":"texto","p":[x,y],"texto":"?","tam":60,"c":"#rrggbb"}. Se pintan en orden: primero lo de detrás. '
    'Devuelve solo JSON: {"descripcion":"qué se ve, en una frase corta en el idioma de la noticia","formas":[...]}'
)


def pedir(titulo: str, entradilla: str, seccion: str, edicion: str) -> dict | None:
    import redactor
    usuario = (f"Edición: {edicion}\nSección: {seccion}\nTitular: {titulo}\nEntradilla: {entradilla}\n\n"
               "Dibuja la escena de esta noticia.")
    try:
        datos = redactor.extraer_json(redactor.claude(SISTEMA, usuario, max_tokens=12000))
    except Exception as e:  # noqa: BLE001
        print(f"  IA no disponible ({e})")
        return None
    formas = datos.get("formas")
    if not vinetas.validar(formas):
        print("  dibujo descartado: formato no válido")
        return None
    return {"descripcion": str(datos.get("descripcion") or "")[:160], "formas": formas}


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--max", type=int, default=30)
    p.add_argument("--prueba", help="titular de prueba: dibuja en /tmp/vineta-prueba.jpg y no guarda nada")
    args = p.parse_args()
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("Falta ANTHROPIC_API_KEY")
        return 1
    if args.prueba:
        d = pedir(args.prueba, "", "España", "es")
        if d:
            vinetas.dibujar(args.prueba, "España", "espana", "#c8102e", "", d["formas"]).save("/tmp/vineta-prueba.jpg")
            print("Hecho: /tmp/vineta-prueba.jpg ·", d["descripcion"])
        return 0 if d else 1
    cola = vinetas.VINETAS_DIR / "pendientes.json"
    pendientes = json.loads(cola.read_text(encoding="utf-8")) if cola.exists() else {}
    # Las más recientes primero (las que se ven en portada)
    orden = sorted(pendientes.items(), key=lambda kv: kv[1].get("fecha", ""), reverse=True)
    hechos = fallos = 0
    for clave, n in orden:
        if hechos >= args.max:
            break
        destino = vinetas.VINETAS_DIR / f"{clave}.json"
        if destino.exists():
            pendientes.pop(clave, None)
            continue
        print(f"Viñeta: {n.get('titulo')}")
        d = pedir(n.get("titulo", ""), n.get("entradilla", ""), n.get("seccion", ""), n.get("edicion", "es"))
        if d is None:
            fallos += 1
            if fallos >= 3:
                break
            continue
        destino.write_text(json.dumps({**d, "ruta": n.get("ruta")}, ensure_ascii=False), encoding="utf-8")
        pendientes.pop(clave, None)
        hechos += 1
    # Se vuelve a leer la cola por si build.py ha apuntado otras mientras tanto
    actual = json.loads(cola.read_text(encoding="utf-8")) if cola.exists() else {}
    for clave in list(actual):
        if (vinetas.VINETAS_DIR / f"{clave}.json").exists():
            actual.pop(clave)
    cola.write_text(json.dumps(actual, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"{hechos} dibujos nuevos; quedan {len(actual)} en la cola")
    return 0


if __name__ == "__main__":
    sys.exit(main())

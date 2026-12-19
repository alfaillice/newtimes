#!/usr/bin/env python3
"""Migración explícita de NewTimes a un diario Git LOCAL (sin GitHub al publicar).

No se ejecuta en cron, Actions ni en actualizar.sh. Simulación por defecto.
La rama local conserva todo el historial y permite auditar/revertir sin red.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
from pathlib import Path

BASE = Path("/srv/newtimes")
DIARIO = BASE / "editorial.git"
MARCA = BASE / ".editorial-local"
ORIGENES = {"git@github.com:alfaillice/newtimes.git", "https://github.com/alfaillice/newtimes.git",
            "https://github.com/alfaillice/newtimes"}
UNIDADES = (
    "newtimes-actualizar", "newtimes-redactor", "newtimes-redactor-en", "newtimes-encargos",
    "newtimes-ampliar", "newtimes-titulares", "newtimes-salud", "newtimes-salud-api",
    "newtimes-editor-multimedia", "newtimes-vinetas", "newtimes-shorts", "newtimes-curiosidades",
    "newtimes-vigilancia", "newtimes-recuperacion-es",
)


def run(*args, cwd=None):
    r = subprocess.run(args, cwd=cwd, text=True, capture_output=True, timeout=180, check=True)
    return r.stdout.strip()


def git(path, *args):
    return run("git", "-C", str(path), *args)


def exigir(cond, mensaje):
    if not cond:
        raise RuntimeError(mensaje)


def revisar_clon(path, sha):
    exigir(path.is_dir() and git(path, "rev-parse", "--show-toplevel") == str(path),
           f"copia inválida: {path.name}")
    exigir(git(path, "symbolic-ref", "--short", "HEAD") == "main", f"rama diferente: {path.name}")
    exigir(not git(path, "status", "--porcelain"), f"copia no limpia: {path.name}")
    exigir(git(path, "rev-parse", "HEAD") == sha, f"revisión no coincide: {path.name}")
    exigir(git(path, "remote", "get-url", "origin") in ORIGENES,
           f"origen no reconocido: {path.name}")
    exigir(git(path, "remote", "get-url", "--push", "origin") in ORIGENES,
           f"origen de escritura no reconocido: {path.name}")
    # Rechaza pushurl explícito: cambiar solo url no lo reemplazaría.
    r = subprocess.run(["git", "-C", str(path), "config", "--get-all", "remote.origin.pushurl"],
                       capture_output=True, text=True, check=False)
    exigir(r.returncode == 1, f"pushurl explícito o error de configuración: {path.name}")
    exigir(git(path, "ls-remote", "origin", "refs/heads/main").split()[0] == sha,
           f"GitHub ha cambiado desde la revisión autorizada: {path.name}")
    pendientes = path / "redaccion/encargos/pendientes"
    exigir(not any(x.is_file() and not x.name.startswith(".") for x in pendientes.glob("**/*")),
           f"cola de encargos no vacía: {path.name}")


def revisar_unidades(panel):
    unidades = [f"{n}.{t}" for n in UNIDADES for t in ("service", "timer")]
    unidades += ["newtimes-actualizar.path", panel]
    for u in unidades:
        # Algunas unidades opcionales no están instaladas; esto no acredita ausencia
        # de cron u otros escritores, que debe verificar expresamente el operador.
        estado = run("systemctl", "show", u, "-p", "LoadState", "-p", "ActiveState")
        if "LoadState=not-found" not in estado:
            exigir("ActiveState=inactive" in estado, f"unidad no detenida: {u}")


def crear_diario(repo, diario, sha):
    exigir(not diario.exists(), "el diario local ya existe; no sobrescribir")
    run("git", "clone", "--bare", "--no-hardlinks", str(repo), str(diario))
    git(diario, "config", "receive.denyNonFastForwards", "true")
    git(diario, "config", "receive.denyDeletes", "true")
    # El diario es autocontenido, no tiene un remoto de respaldo automático.
    if "origin" in git(diario, "remote").splitlines():
        git(diario, "remote", "remove", "origin")
    exigir(git(diario, "rev-parse", "refs/heads/main") == sha, "diario sembrado con SHA distinto")
    git(diario, "fsck", "--full")


def conectar(copias, diario, marca):
    originales = {c: git(c, "remote", "get-url", "origin") for c in copias}
    cambiadas = []
    try:
        for c in copias:
            git(c, "remote", "set-url", "origin", str(diario))
            cambiadas.append(c)
            exigir(git(c, "remote", "get-url", "--push", "origin") == str(diario),
                   f"escritura no local: {c.name}")
        # Marca exclusiva: si falla, se revierten los remotos; jamás los commits.
        # Publicación de la marca completa, sin dejar una marca parcial si falla.
        temporal = marca.with_name(marca.name + ".preparando")
        with temporal.open("x", encoding="utf-8") as f:
            f.write(str(diario) + "\n")
            f.flush()
            os.fsync(f.fileno())
        try:
            os.link(temporal, marca)
        finally:
            temporal.unlink(missing_ok=True)
    except Exception:
        for c in reversed(cambiadas):
            git(c, "remote", "set-url", "origin", originales[c])
        raise


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sha", required=True, help="HEAD de código exacto, con CI y render verificados")
    ap.add_argument("--clon-panel", type=Path, required=True, help="ruta real del clon configurado en el panel")
    ap.add_argument("--servicio-panel", required=True, help="nombre real de la unidad systemd del panel")
    ap.add_argument("--backup", type=Path, required=True, help="directorio de respaldo previamente verificado")
    ap.add_argument("--aplicar", action="store_true")
    ap.add_argument("--claude-y-escritores-pausados", action="store_true")
    ap.add_argument("--cola-y-backup-verificados", action="store_true")
    args = ap.parse_args()
    exigir(re.fullmatch(r"[a-f0-9]{40}", args.sha), "SHA no válido")
    exigir(re.fullmatch(r"newtimes[-a-z0-9]*\.service", args.servicio_panel), "unidad de panel no válida")
    panel = args.clon_panel.resolve()
    exigir(panel.is_relative_to(BASE) and panel not in (BASE / "repo", BASE / "redactor"), "clon panel no válido")
    exigir(not MARCA.exists() and not DIARIO.exists(), "ya existe una migración o diario: revisar a mano")
    copias = [BASE / "repo", BASE / "redactor", panel]
    for c in copias:
        revisar_clon(c, args.sha)
    revisar_unidades(args.servicio_panel)
    exigir((BASE / ".ultima-construccion").read_text().strip() == args.sha, "render de producción no coincide")
    exigir(args.backup.is_dir(), "directorio de respaldo inexistente")
    exigir(os.access(args.backup, os.W_OK), "directorio de respaldo no escribible")
    if not args.aplicar:
        print("Preflight correcto; no se ha cambiado ningún remoto. Verificar CI, HTTP, colas, tareas externas y respaldo.")
        return
    exigir(args.claude_y_escritores_pausados and args.cola_y_backup_verificados,
           "faltan confirmaciones explícitas de pausa y cola/backup")
    # Verificación de nuevo justo antes de escribir.
    revisar_unidades(args.servicio_panel)
    copia = args.backup / f"newtimes-antes-local-{args.sha}.bundle"
    exigir(not copia.exists(), "el respaldo ya existe; no sobrescribir")
    git(copias[0], "bundle", "create", str(copia), "--all")
    git(copias[0], "bundle", "verify", str(copia))
    crear_diario(copias[0], DIARIO, args.sha)
    conectar(copias, DIARIO, MARCA)
    print("Origen editorial local configurado. No se han iniciado unidades ni cambiado config/autonomia.yaml.")
    print("Verificar panel, actualizar, redactores, multimedia y HTTP antes de reactivar tareas.")


if __name__ == "__main__":
    main()

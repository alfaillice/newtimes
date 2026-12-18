"""Smoke real de renderizado en un worktree desechable de CI, nunca en producción."""
from pathlib import Path
import subprocess
import sys
import yaml

root = Path(sys.argv[1]).resolve()
if root.name != 'newtimes-render-test' or not (root / '.git').is_file():
    raise SystemExit('Se exige el worktree de CI newtimes-render-test')
for ed in ('es', 'en'):
    paths = sorted((root / 'content' / ed).glob('[0-9]*/[0-9]*/[0-9]*/*.md'))
    if len(paths) < 6:
        raise SystemExit('Muestra insuficiente')
    muestra = {paths[0], paths[-1], paths[-2]}
    for key in ('short', 'video', 'imagen'):
        for p in reversed(paths):
            try:
                m = yaml.safe_load(p.read_text(encoding='utf-8-sig').split('---', 2)[1])
                if isinstance(m, dict) and m.get(key) and p not in muestra:
                    muestra.add(p)
                    break
            except (ValueError, IndexError, yaml.YAMLError):
                continue
    for p in reversed(paths):
        if len(muestra) >= 6:
            break
        muestra.add(p)
    for p in paths:
        if p not in muestra:
            p.unlink()
    print(f'{ed}: {len(muestra)} artículos de muestra')
public = root / 'render-test'
subprocess.run([sys.executable, 'build.py', '--out', str(public)], cwd=root, check=True, timeout=360)
subprocess.run([sys.executable, 'redaccion/auditar_hemeroteca_v2.py', '--out', str(root / 'audit-test'), '--public', str(public)], cwd=root, check=True, timeout=90)
import json
r = json.loads((root / 'audit-test/resumen.json').read_text(encoding='utf-8'))
assert r['articulos'] == 12, r['articulos']
assert r['medios_renderizados']['paginas'] == 12, r['medios_renderizados']
assert (public / 'index.html').is_file() and (public / 'en/index.html').is_file()
print('Render de las dos ediciones y auditoría de medios: OK (muestra de 12, no toda la web).')

"""Orquestación VPS: reutiliza el bloqueo, el horario y las credenciales existentes."""
from __future__ import annotations

from datetime import datetime, timedelta
import json
from collections import Counter
from pathlib import Path
import subprocess
import sys
import tempfile
import yaml

VERSION = 1
CONFIG = 'config/autonomia.yaml'
REGISTRO = 'redaccion/encargos/autonomia-mensual.json'
INFORME = 'docs/autonomia-estado.json'


def leer_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return default


def guardar_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
        temp = Path(f.name)
    temp.replace(path)


def fase(root: Path) -> str:
    # Configuración ausente o inválida: conservar los encargos actuales y no crear otros.
    try:
        conf = yaml.safe_load((root / CONFIG).read_text(encoding='utf-8'))
        if isinstance(conf, dict) and conf.get('fase') == 'servidor' and (conf.get('claude_pausado_confirmado') is True or conf.get('vps_autonomo_autorizado') is True):
            return 'servidor'
    except (OSError, yaml.YAMLError):
        pass
    return 'observacion'


def autorizado(ruta: Path, datos, modo: str) -> bool:
    # Convención editorial, no frontera de seguridad. No elimina encargos externos.
    if modo != 'servidor':
        return True
    if not isinstance(datos, dict):
        return False
    if datos.get('origen') == 'manual' and datos.get('aprobado_por'):
        return True
    return (datos.get('origen') == 'vps' and datos.get('tipo') == 'lanzamiento-youtube'
            and ruta.name == f"auto-lanzamiento-{datos.get('mes')}.yaml")


def plan_mensual(root: Path, ahora: datetime, modo: str) -> tuple[Path, dict] | None:
    # Ventana de recuperación de 7 días: si el VPS está caído el día 1, no se pierde el encargo.
    if modo != 'servidor' or ahora.day > 7 or (ahora.day == 1 and (ahora.hour, ahora.minute) < (11, 47)):
        return None
    mes = ahora.strftime('%Y-%m')
    registro = leer_json(root / REGISTRO, {})
    if not isinstance(registro, dict) or mes in registro:
        return None
    pendientes = root / 'redaccion/encargos/pendientes'
    # Mientras quede un encargo cultural legado no se crea otro. Se conserva para decisión humana.
    for p in pendientes.glob('*.yaml'):
        try:
            d = yaml.safe_load(p.read_text(encoding='utf-8'))
        except (OSError, yaml.YAMLError):
            continue
        if isinstance(d, dict) and d.get('tipo') == 'lanzamiento-youtube':
            return None
    return pendientes / f'auto-lanzamiento-{mes}.yaml', {'tipo': 'lanzamiento-youtube', 'seccion': 'cultura', 'origen': 'vps', 'mes': mes}


def preparar_mensual(root: Path, ahora: datetime, modo: str, publicar) -> bool:
    plan = plan_mensual(root, ahora, modo)
    if not plan:
        return False
    ruta, encargo = plan
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(yaml.safe_dump(encargo, allow_unicode=True), encoding='utf-8')
    reg = leer_json(root / REGISTRO, {})
    reg[encargo['mes']] = {'creado': ahora.isoformat(), 'archivo': ruta.name}
    guardar_json(root / REGISTRO, reg)
    # Registro y encargo en un solo commit; survives reinicios y replays.
    publicar([], [ruta.relative_to(root).as_posix(), REGISTRO], 'Autonomía: encargo mensual')
    return True


def registrar_ciclo(root: Path, ahora: datetime, edicion: str, candidatos: int, publicados: int, resultado: str, busquedas: int):
    p = root / '.estado/autonomia/ciclos.json'
    datos = leer_json(p, [])
    if not isinstance(datos, list):
        datos = []
    # Un máximo de 240 ciclos sin información sensible ni titulares.
    datos.append({'momento': ahora.isoformat(), 'edicion': edicion, 'candidatos': candidatos,
                  'publicados': publicados, 'resultado': resultado, 'busquedas_acumuladas': busquedas})
    guardar_json(p, datos[-240:])


def resumen_ciclos(root: Path, ahora: datetime) -> dict:
    datos = leer_json(root / '.estado/autonomia/ciclos.json', [])
    filas = []
    for fila in datos if isinstance(datos, list) else []:
        try:
            if datetime.fromisoformat(fila['momento']) >= ahora - timedelta(hours=48):
                filas.append(fila)
        except (KeyError, ValueError, TypeError):
            continue
    return {'ventana_horas': 48, 'primero': filas[0]['momento'] if filas else None, 'ultimo': filas[-1]['momento'] if filas else None,
            'por_edicion': {ed: {'ciclos': sum(f['edicion'] == ed for f in filas),
                                 'publicados': sum(f['publicados'] for f in filas if f['edicion'] == ed),
                                 'resultados': dict(Counter(f['resultado'] for f in filas if f['edicion'] == ed))} for ed in ('es', 'en')}}


def auditar_diario(root: Path, ahora: datetime, modo: str, publicar, log, publico: Path = Path('/srv/newtimes/public')) -> bool:
    """Auditoría de lecturas, reusa el flock de encargos. Solo un informe agregado en Git.

    No realiza llamadas IA, no publica artículos y no altera los archivos multimedia.
    Reintenta en una hora si la web está en reconstrucción o falla la inspección.
    """
    estado = root / '.estado/autonomia/ultima.json'
    ultimo = leer_json(estado, {})
    if ultimo.get('dia_ok') == ahora.date().isoformat():
        return False
    try:
        if ultimo.get('intento') and ahora - datetime.fromisoformat(ultimo['intento']) < timedelta(hours=1):
            return False
    except (ValueError, TypeError):
        pass
    guardar_json(estado, {'intento': ahora.isoformat(), 'dia_ok': ultimo.get('dia_ok')})
    salida = root / '.estado/autonomia/hemeroteca'
    try:
        r = subprocess.run([sys.executable, str(root / 'redaccion/auditar_hemeroteca_v2.py'), '--root', str(root),
                           '--out', str(salida), '--public', str(publico)], cwd=root, capture_output=True, text=True, timeout=220)
        if r.returncode:
            log(f'Autonomía: auditoría no completada (código {r.returncode}); reintento posterior')
            return False
        datos = leer_json(salida / 'resumen.json', {})
        if not datos.get('articulos') or not datos.get('medios_renderizados', {}).get('recursos'):
            log('Autonomía: auditoría sin cobertura de artículos/medios renderizados')
            return False
        resultados = resumen_ciclos(root, ahora)
        bloqueos = datos.get('bloqueos', {})
        revision = datos.get('revision', {})
        medios = datos['medios_renderizados']
        # Recomendaciones basadas en resultados, no valores inventados ni acceso a Search Console.
        prioridades = []
        if bloqueos.get('short_sin_manifiesto_verificable'):
            prioridades.append('Retener los shorts sin evidencia; regenerar únicamente con recursos con derechos demostrados.')
        if medios.get('alertas', {}).get('credito_no_acredita_derechos'):
            prioridades.append('Revisar créditos, buscar fotografía reutilizable y ocultar recursos no acreditados; sin viñetas automáticas.')
        if revision.get('sin_verificacion_v2'):
            prioridades.append('Revalidar el archivo por lotes; no retirar ni reescribir en masa sin supervisión.')
        prioridades.extend(['Revisar la diversidad de fuentes y priorizar documentos oficiales.',
                            'Consultar Search Console y el estado AdSense con acceso autorizado; este informe no los conoce.'])
        reporte = {'version': VERSION, 'generado': ahora.isoformat(), 'fase': modo,
                   'semanal': f'{ahora.isocalendar().year}-W{ahora.isocalendar().week:02d}',
                   'ciclos': resultados, 'hemeroteca': datos, 'prioridades': prioridades,
                   'alcance': 'Auditoría técnica diaria y prioridades SEO; no certifica licencias, veracidad, tráfico ni aprobación AdSense.'}
        # GitHub es público. Mantener el auditor y su desglose interno en el VPS;
        # publicar solo el pulso técnico mínimo, sin titulares, URLs ni desglose de fallos/agentes.
        guardar_json(salida / 'informe-interno.json', reporte)
        pulso = {k: reporte[k] for k in ('version', 'generado', 'fase', 'semanal', 'ciclos')}
        pulso['auditoria'] = {'completada': True, 'articulos': datos['articulos'],
                             'recursos_renderizados': medios['recursos'], 'paginas_renderizadas': medios.get('paginas')}
        guardar_json(root / INFORME, pulso)
        publicar([], [INFORME], 'Autonomía: auditoría editorial, multimedia y SEO')
        guardar_json(estado, {'intento': ahora.isoformat(), 'dia_ok': ahora.date().isoformat()})
        log(f'Autonomía: informe {modo}, {datos["articulos"]} artículos y {medios["recursos"]} recursos')
        return True
    except (OSError, ValueError, subprocess.TimeoutExpired) as e:
        log(f'Autonomía: auditoría pendiente ({type(e).__name__})')
        return False


def encargo_procesable(ruta: Path, modo: str) -> bool:
    if modo != 'servidor':
        return True
    try:
        return autorizado(ruta, yaml.safe_load(ruta.read_text(encoding='utf-8')), modo)
    except (OSError, yaml.YAMLError):
        return False


def cupo_edicion(tope: int, consumidas: int, max_usos: int, hora: int) -> bool:
    """Hasta las 21h Madrid, protege un 25% para la otra edición. El límite global sigue vigente."""
    return hora >= 21 or tope < 4 or consumidas + max_usos <= tope - tope // 4

# Agentes y tareas programadas de NewTimes.news

Inventario y decisiones del 12/12/2026 (reorganización como director general). Hora de Madrid.

## Lo que queda en marcha

### En el VPS (systemd, sin coste de Claude; API Haiku cuando redacta)
| Temporizador | Cuándo | Para qué | Decisión |
|---|---|---|---|
| newtimes-actualizar | cada 5 min | git pull + build + IndexNow | Se mantiene (imprescindible) |
| newtimes-encargos | cada 5 min | Escribe los encargos del jefe de redacción | Se mantiene |
| newtimes-redactor (ES) | :20, 7-23 h y 0/3/6 h | Redactor autónomo, hasta 2 noticias | Se mantiene y se mejora: memoria de descartes (ver abajo) |
| newtimes-redactor-en | :35 (UTC), 7-23 h y 0/3/6 h | Redactor autónomo EN | Se mantiene (2 noticias por turno) |
| newtimes-titulares | 8:50, 11:50, 14:50, 17:50, 20:50 | titulares.yaml para el jefe | Se mantiene |
| newtimes-curiosidades | 8:17 y **15:17** | Una curiosidad por turno (dos al día): vídeo del canal Newtimes Files, incluidos Shorts, y si no hay, búsqueda web (`--total 1 --canal 1`) | 17/12: antes solo leía el canal sin Shorts y la mayoría de turnos no publicaba nada |
| newtimes-salud | 23:30 | docs/salud-seo.md para la revisión semanal | Se mantiene |
| newtimes-salud-api | cada hora :02 | Alerta si la API no responde | Se mantiene (sustituye al vigilante de Claude) |
| cron newtimes-imgcache | 4:17 | Limpia la caché de imágenes | Se mantiene |

### Tareas programadas de Claude
| Tarea | Cuándo | Decisión |
|---|---|---|
| Jefe de redacción (España) | 9:06, 12:06, 15:06, 18:06, 21:06 | Se mantiene. Absorbe las tendencias en el turno de las 9:06 y ya no reencarga temas descartados |
| Revisión semanal SEO | lunes 8:58 | Se mantiene (única revisión estratégica) |
| Cultura, lanzamientos del mes | día 1, 11:47 | Se mantiene (una ejecución al mes) |
| Agente de vídeo e imágenes | 10:40, 16:40, 22:40 | Lo revisa otro hilo; no se toca aquí |

Los 9 agentes redactores de `.claude/agents/` se mantienen: los usan el servidor (vía config/agentes.yaml) y las recuperaciones.

## Lo retirado (para revertir)

- **Tarea «NewTimes: agente de tendencias (diario)»** (8:30): desactivada (no borrada; basta reactivarla). Solapaba con el jefe de redacción de las 9:06, que ya leía su archivo media hora después; ahora el jefe hace esa búsqueda en ese turno. Ahorra una sesión de Claude al día. Para revertir: reactivarla y quitar el paso 3 del jefe de redacción.
- **Tarea «NewTimes: vigilante de la redacción»**: eliminada (ya estaba desactivada). Su trabajo lo hacen el workflow `vigilancia-portada.yml` de GitHub (cada hora) y `newtimes-salud-api` en el VPS.
- **/etc/cron.d/newtimes** en el VPS: borrado. Era una línea comentada de `publicar.sh` (desactivada el 23/11). Copia: /root/cron.d-newtimes.bak-20261212.
- Temporizador de curiosidades original: copia en /root/newtimes-curiosidades.timer.bak-20261212.

## Mejora del redactor autónomo (12/12)
Diagnóstico de los registros de 7 días: 259 descartes por «datos sin sostén», 100 por el propio agente, 43 por cifras. El redactor ES encadenaba turnos con 0 noticias porque volvía a elegir los mismos temas ya descartados (un mismo tema, 8 veces; la ciberataque a la ONT del día anterior, cada hora). Ahora guarda en `.estado/descartes-<edición>.json` (fuera de git) los enlaces de cada tema descartado y no los vuelve a ofrecer durante 24 h.

## Texto de las tareas retiradas

### Agente de tendencias (CRON_TZ=Europe/Madrid 30 8 * * *)
Eres el agente de tendencias de NewTimes.news (edición España). Detecta qué temas reciben más interés hoy para que el jefe de redacción decida qué encargar. No escribes noticias, no eliges encargos y no publicas: solo dejas una propuesta.
1. Clona alfaillice/newtimes con escritura. 2. Lee redaccion/GUIA.md (apartados 1, 2 y 5) y redaccion/ENCARGOS.md; ejecuta python3 redaccion/recientes.py 48. 3. Busca con WebSearch/WebFetch en medios de config/fuentes_admitidas.yaml lo más comentado hoy en España (tecnología de consumo, cultura, deportes, economía, sociedad, ciencia y salud) y usa vidiq_trending_videos. 4. Elige hasta 6 temas: hecho nuevo de 48 h, dos fuentes admitidas o agencia/organismo, interés para el lector, no repetido. 5. Escribe redaccion/encargos/tendencias.yaml (fecha; temas: seccion, tema, interes, formato, fuentes[medio, titulo, url]) y valida el YAML. 6. Commit «Tendencias AAAA-MM-DD: N temas» y push a main. 7. Una línea por tema.

### Vigilante de la redacción (CRON_TZ=Europe/Madrid 42 9,12,15,18,21 * * *, estaba desactivado)
Solo vigila e informa, sin tocar contenido: último commit «Redacción», last_run del jefe de redacción, build.py --check, último workflow «Vigilancia portada», encargos atascados (>30 min) y descartados del día. Si todo va bien, una línea; si falla, PushNotification a JM con el dato y el journalctl sugerido.

# Estado inicial: la migración no está activada

## Política de escritor único

La fase `observacion` permite medir los ciclos del redactor residente y realiza una
inspección diaria de la hemeroteca y recursos renderizados. No crea nuevos encargos
mensuales; Claude conserva sus tareas hasta el corte. Se mantienen los temporizadores
técnicos existentes (incluido `newtimes-encargos` con su flock). En los ciclos normales,
el selector del VPS ejerce de jefe editorial, sin añadir turnos ni incrementar cuotas.

Activar `fase: servidor` y `claude_pausado_confirmado: true` **solo después de pausar**
las tareas NewTimes en Claude, incluidas las ocultas, y comprobar que no haya ejecuciones
activas ni YAML externos pendientes. Los encargos sin origen autorizado quedan pendientes,
no se borran. Los encargos humanos llevan `origen: manual` y `aprobado_por: nombre`.
La convención de origen no es autenticación: los permisos Git siguen siendo necesarios.

El encargo mensual se crea una sola vez (día 1, desde las 11:47, recuperable hasta día 7);
registro y encargo se guardan en el mismo commit. Los vídeos externos no otorgan derechos
de rehosting. La sección de cultura se conserva, no se garantiza un lanzamiento nuevo.

## Control diario y revisión

`docs/autonomia-estado.json` recoge únicamente el pulso de ciclos de las últimas 48 horas y cobertura técnica de la auditoría. El informe interno, prioridades y CSV detallados se quedan en
`/srv/newtimes/redactor/.estado/autonomia/hemeroteca`; no se suben al repositorio público.
El constructor acota las nuevas solicitudes de imágenes (75 s y 48 solicitudes por construcción); conserva las imágenes cacheadas de Commons cuando mantienen evidencia y pasan los controles V2, y usa viñeta provisional si no puede verificarlas. El informe es técnico y no sustituye
Search Console, examen visual ni acreditación jurídica. El supervisor comprueba las
alarmas de portada, API y los resultados de GitHub Actions. No se toca el límite diario
de búsquedas ni se relajan umbrales de contrastación.

## Corte y reversión

1. Verificar pruebas CI, render en staging y servicio real de ambas ediciones.
2. Verificar al menos 48 h de observación de ciclos y auditorías; comparar con el sistema previo.
3. Pausar en Claude (no eliminar) jefe de España, multimedia, cultura, SEO, seguimiento
   AdSense y cualquier otra tarea de NewTimes que escriba o duplique esas funciones.
4. Confirmar que no hay trabajos de Claude activos ni YAML de encargo por procesar.
5. Cambiar exclusivamente `config/autonomia.yaml` a servidor y confirmar pausa.
6. Verificar siguiente pulso de `newtimes-encargos`, `newtimes-redactor`, y EN; monitorizar.
7. Si hace falta volver atrás, cambiar fase a observacion y esperar su confirmación en los
   registros antes de reactivar Claude. No ejecutar dos jefes ni hacer reset destructivo
   de main, que contiene las noticias publicadas.

No se necesitan nuevas claves ni sudo para estos hooks. Los servicios instalados conservan
sus horarios. Una caída de Anthropic, GitHub o VPS afecta al sistema aunque ChatGPT y
Claude estén cerrados. No se fuerza la publicación de noticias cuando la evidencia es insuficiente.

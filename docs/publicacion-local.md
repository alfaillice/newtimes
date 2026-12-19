# Publicación editorial exclusivamente local — fase 1 (no activada)

El diario de publicaciones será `/srv/newtimes/editorial.git`, una base Git local
sin acceso de red. Se conserva Markdown, el historial y las verificaciones
existentes. Los clones de redacción, supervisión y construcción envían/leen
directamente del disco. GitHub queda como fuente de versiones técnicas, no como
requisito de publicación. No se cambia `config/autonomia.yaml`.

Esta primera fase **no implementa render incremental**: se solicita el render
existente por evento y se conserva el temporizador como recuperación. Se
prioriza el material supervisado reciente en el presupuesto de preparación
multimedia, sin cambiar la portada ni eximir derechos o duplicados. Vega invalida estados de preparación al cambiar el medio, incluye correcciones recientes de hemeroteca y reparte su cuota entre ES y EN; el render reserva también presupuesto de red para cada edición. El panel
informa de guardado y comprueba la huella exacta del Markdown público, la imagen
principal y el número de fotos adicionales. Los vídeos y el resto de páginas
siguen sujetos a sus controles normales. Las fotos externas deben documentar
los derechos de uso; no se inventa acreditación de una foto manual.

## Antes de cualquier activación

- Fusionar el código **solo tras** CI, render aislado y autorización del SHA.
  No activar con la PR abierta. Verificar el HEAD efectivo de producción, del
  redactor y del clon de supervisión. No usar GitHub como prueba de despliegue.
- Identificar las unidades efectivamente instaladas (incluido panel, wrapper
  `/usr/local/sbin/newtimes-run-redactor`, vigilancia, recuperación ES, tareas cron y todos los
  escritores exteriores). Verificar que sus configuraciones usan los clones
  previstos y este código, sin imprimir credenciales.
- Confirmación explícita de Jose de que todas las tareas Claude, incluidas las
  ocultas, están pausadas y no están ejecutándose. Inspeccionar bloqueos,
  procesos y encargos; no borrar pendientes. No basta ausencia de commits.
- Hacer copia independiente, comprobada, de los repositorios, configuración
  técnica, medios locales, vídeos, viñetas y ficheros de estado que no están
  en Git. No incluir credenciales en ningún registro ni en el repositorio.
- Detener ordenadamente solo los temporizadores/servicios de NewTimes y
  el panel, verificar que no queda ninguna ejecución. El sitio estático sigue
  disponible. No matar procesos que estén escribiendo.
- Ejecutar, como usuario autorizado de NewTimes, el preflight
  `python3 deploy/preparar_editorial_local.py --sha <SHA> --clon-panel <CLON_REAL> --servicio-panel <UNIDAD_REAL> --backup <DIRECTORIO_VERIFICADO>`.
  La simulación no escribe. Ante cualquier fallo, detenerse sin resetear main.
- Solo con todo verificado y explícitamente autorizado, repetir con
  `--aplicar --claude-y-escritores-pausados --cola-y-backup-verificados`.
  Valida las tres copias, siembra el diario local, crea respaldo Git y
  cambia únicamente sus remotos. No arranca unidades.

## Verificación y operación

1. Confirmar el SHA del diario, producción y clones, limpieza, remotos de
   lectura/escritura locales, instalación del wrapper y servicio de panel.
   No activar servicios antiguos contradictorios.
2. Arrancar solo actualizar y panel, comprobar ambas ediciones. Hacer una
   corrección real y autorizada con imagen acreditada, comprobar su revisión
   y recurso HTTP exactos. Comprobar portadas, anuncios y noindex.
3. Reactivar serialmente redactor ES/EN, encargos, multimedia, viñetas y shorts
   respetando sus bloqueos y cuotas; verificar ciclos y registros reales.
   No forzar publicación de prueba ni duplicar procesos.
4. Si hay fallo material, conservar diario y cambios, mantener el último
   render válido y volver a observación. **No cambiar los remotos otra vez
   automáticamente**: podría perder publicaciones nuevas. Comparar y respaldar
   historiales y reconciliar revisiones primero.
5. Montar copia automatizada asíncrona fuera del servidor y comprobar
   recuperación, incluyendo los ficheros no versionados. Un bundle solo no
   es un respaldo de todos los servicios. No subir noticias nuevas a GitHub.
6. Las versiones técnicas futuras requieren procedimiento independiente:
   revisión aislada, aplicar únicamente archivos de código/configuración
   autorizados en una rama de integración local; nunca sobreescribir contenido,
   medios ni colas con una actualización de GitHub. Revisar todas las rutas
   modificadas, pruebas, SHA desplegado y recuperación. Este procedimiento de
   actualización técnica independiente aún debe validarse en el VPS.

No se considera finalizada la migración hasta contar con evidencia real de las
dos ediciones, varias publicaciones, auditorías y colas limpias. La fase 2
será render incremental con índices de dependencias y pruebas de portadas,
secciones, feeds, sitemap y deduplicación. No se promete latencia de segundos
hasta medirla en producción. La auditoría no garantiza AdSense.

### Incidencia material detectada en CI inicial
La primera revisión de la PR generó 12 páginas de muestra (6 ES y 6 EN),
pero la auditoría solo encontró recursos multimedia en dos. El control de
render falló. Se observaron URL sin evidencia y búsquedas sin resultado
acreditable. No se rebaja la aserción, ni se añaden derechos ficticios, ni
se fuerza una nueva publicación para conseguir un verde. Se requiere
resolver las imágenes afectadas con evidencia y validar en producción.

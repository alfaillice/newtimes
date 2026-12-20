# Motor editorial económico: fase de programación, sin activar producción

## Aprobación y alcance

Jose aprobó el 20/12/2026 continuar con OpenRouter reduciendo costes, sustituir
las búsquedas de pago por RSS/portadas, reutilizar la investigación ES/EN,
permitir IA local y vigilar la publicación real. Se mantiene la revisión de
hechos, fuentes, actualidad, corroboración, riesgos, derechos y supervisión.
No se cambia `config/autonomia.yaml`, no se resetea main y no se interviene en
otros servidores.

Esta revisión **no es el corte del diario local**. Ese corte está preparado en
el PR #38 (la CI de render inicial falló): resolver la auditoría multimedia,
integrar los cambios sin perder contenido ni estado, comprobar los SHA
exactos de las dos ramas, CI y render, y seguir su preflight. Mientras no se
verifica, los procesos anteriores pueden seguir utilizando GitHub para los
datos: no se afirma que la publicación directa esté desplegada. Tampoco se
desactiva la vigilancia externa hasta probar la local. La alerta antigua de
GitHub que leía docs/estado-api.md deja de ser un indicador válido del nuevo
motor; consultar .estado/estado-api.md y logs en el VPS.

## Entorno del VPS (nunca subir claves a GitHub ni compartirlas en chats)

Editar la configuración con el administrador de NewTimes, sin imprimirla;
conservar respaldos fuera del repositorio. Ajustar solo después de certificar
la revisión y el procedimiento de despliegue. Ejemplo sin clave:

    NEWTIMES_IA_PROVEEDOR=openrouter
    NEWTIMES_OPENROUTER_MODELO=openrouter/free
    NEWTIMES_OPENROUTER_LIMITE_DIARIO=50
    NEWTIMES_OPENROUTER_LIMITE_MINUTO=15
    NEWTIMES_IA_MAX_SALIDA=6144
    NEWTIMES_MAX_TITULARES_MODELO=60

La clave OPENROUTER_API_KEY debe ser exclusiva de NewTimes y gestionarse en
/etc/newtimes/redactor.env (root y grupo newtimes, 0640). Solo se admiten
modelos terminados en :free u openrouter/free. No hay fallback a modelos de
pago ni llamadas directas a Anthropic. Para una cuenta que confirme el cupo
ampliado de OpenRouter, elevar el límite a un máximo de 1000 al día. No
hacer compras ni recargas automáticamente. La cuota local suma peticiones
fallidas y exitosas de ambos idiomas y auxiliares en UTC; no es una garantía
de disponibilidad ni mide otros clientes de esa misma cuenta. Se reserva
capacidad entre las ediciones; tras un HTTP 429 se aplica una pausa común.
El límite de salida nunca reduce las exigencias de veracidad: se rechaza una
respuesta incompleta. El router libre puede variar de modelo: antes del
corte, comparar modelos gratuitos concretos y fijar uno que pase el control
editorial ES/EN con una muestra representativa. Un fallo de motor detiene el
turno en lugar de consumir más cuota sin resultados.

La telemetría `.estado/costes/YYYY-MM-DD.jsonl` registra tokens, proveedor,
modelo y el coste declarado por el proveedor (no calcula precios antiguos).
Un coste no comunicado queda como desconocido; no se garantiza cero
contable sin cotejar OpenRouter Activity. El coste local de API es cero, no
el de electricidad/hardware. Los diagnósticos no guardan claves ni prompts.

## Ollama local opcional

En un equipo de Jose, instalar Ollama y un modelo de pesos locales apto para
redacción y verificación bilingüe. Candidato de evaluación:
qwen3.5:9b-q4_K_M. No instalar ni abrir Ollama desde este cambio. Conectar
por túnel privado cuya boca en el VPS esté en 127.0.0.1 (nunca exponer su
puerto al público). Tras probar inferencia, tiempos, calidad, disponibilidad
y autorización del administrador, configurar:

    NEWTIMES_OLLAMA_URL=http://127.0.0.1:11434
    NEWTIMES_OLLAMA_MODELO=qwen3.5:9b-q4_K_M

Con OpenRouter como principal, la alternativa se usa ante indisponibilidad
de la ruta gratuita. NEWTIMES_IA_PROVEEDOR=ollama permite probar el modo
local exclusivamente. No se configura ningún servidor por defecto.

## Reutilización y búsqueda

- Se conserva el catálogo local de titulares de ambas ediciones y la
  evidencia leída/fecha original compartida durante 20 minutos (SQLite
  excluida de Git). No se acepta una URL que no se haya observado en una
  fuente admitida. Se vuelven a aplicar ventana temporal y corroboración.
- Los candidatos se filtran por vínculos canónicos y titulares normalizados
  antes de pedir selección; se conservan todas las fuentes para contrastar.
- Se intenta reutilizar una noticia ya investigada en el otro idioma dentro
  del cupo del turno. Se conserva el control independiente de la redacción
  nueva; no se reutiliza el veredicto editorial ciegamente. No se promete
  deduplicación semántica perfecta ni una sola llamada de modelo.
- Agenda y curiosidades usan el catálogo observado en vez de pedir
  búsquedas de pago. Si no existen evidencias suficientes, se retiene el
  tema. Los temas históricos podrían requerir ampliar RSS/archivos oficiales
  verificables; no se relajan los mínimos ni se inventan enlaces.
- Los shorts siguen teniendo el recurso extractivo y se identifica
  correctamente si el guion es IA o extractivo. No se cambia el cupo de
  viñetas ni las reglas de licencia.

## Observación y validación real

La vigilancia compara la última noticia local con las fechas y enlaces del
RSS real y de la portada de ambas ediciones; distingue web estancada de
sequía editorial, detecta público adelantado al clon (posibles otros
escritores) y devuelve error si no puede confirmar. No inicia trabajos por
defecto. La recuperación automática exige diario local certificado y
NEWTIMES_VIGILANCIA_RECUPERAR=1 expresamente tras el corte seguro. No
activar durante observación ni si la cola y escritores no están verificados.
Para instalar el nuevo script en /usr/local/sbin debe verificarse el
procedimiento de despliegue y el SHA; no instalarlo solo por fusionar una PR.

Validar primero CI y render aislado, sin publicar pruebas en producción.
Después confirmar HEAD y estado real del VPS, cuenta/quota gratuita,
control de coste y logs de ES/EN, actualizar, vigilancia, encargos, imágenes,
viñetas, shorts, agenda y curiosidades. Comparar publicaciones nuevas
visibles con las fuentes, auditorías y cola real. No declarar resuelto el
paro sin registros y varias publicaciones válidas. No activar modo servidor
sin confirmación explícita de Jose de todas las tareas externas pausadas
(incluidas ocultas) y cola limpia. No hay garantía de AdSense.

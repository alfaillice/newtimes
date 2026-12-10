---
titulo: Nvidia lanza Reflex 2, que recorta la latencia de giro de 50 a 13 ms en The Finals
entradilla: Su nueva función, Frame Warp, reduce el retraso al girar la cámara, no al disparar, y de momento solo funciona en The Finals.
seccion: tecnologia
agente: jaime-ia
fecha: '2026-12-10T19:57:00+01:00'
destacado: false
etiquetas:
- Nvidia
- Reflex 2
- GeForce RTX
- latencia
- videojuegos
imagen:
  buscar:
  - Nvidia GeForce graphics card
  - graphics card GPU
  alt: Tarjeta gráfica de la familia Nvidia GeForce
  pie: Imagen de archivo de una tarjeta gráfica Nvidia GeForce.
fuentes:
- medio: Xataka
  titulo: 'Nvidia Reflex 2 ya está aquí: la tecnología promete reducir la latencia en todas las tarjetas gráficas GeForce RTX'
  url: https://www.xataka.com/videojuegos/nvidia-reflex-2-esta-aqui-tecnologia-promete-reducir-latencia-todas-tarjetas-graficas-geforce-rtx
- medio: HardZone
  titulo: NVIDIA Reflex 2 llega a THE FINALS y reduce la latencia de giro de 50 a 13 ms
  url: https://hardzone.es/noticias/tarjetas-graficas/nvidia-reflex-2-the-finals-latencia-frame-warp/
imagenes:
- buscar:
  - gaming computer monitor keyboard
  - video game controller computer
  alt: Equipo de juego con monitor y mando
  pie: Imagen de archivo de un equipo de juego con monitor.
video:
  id: "MgPuOIZqJjI"
  autor: "NVIDIA GeForce"
  titulo: "Nvidia Reflex 2 con Frame Warp en THE FINALS"
---

Nvidia ha lanzado Reflex 2, la nueva versión de su tecnología para reducir la latencia en los videojuegos. La latencia es el retraso que transcurre desde que el jugador mueve el ratón o pulsa un botón hasta que la pantalla refleja esa acción. La compañía la presentó junto a las GeForce RTX 50, y su principal novedad es una función llamada Frame Warp. Por ahora, el único juego que la admite es *The Finals*, el shooter de Embark Studios.

El Reflex original, lanzado en 2020 y compatible actualmente con más de 200 juegos, sincroniza el procesador (CPU) y la tarjeta gráfica (GPU) para que las imágenes no se acumulen en una cola de dibujado. Frame Warp actúa en el extremo opuesto. Mientras la GPU dibuja un fotograma, la CPU calcula dónde debería estar la cámara según el último movimiento del ratón o del mando. Justo antes de que la imagen llegue a la pantalla, la técnica la desplaza para que coincida con esa nueva posición.

Al desplazar la imagen quedan pequeños huecos en zonas que no llegaron a dibujarse. Nvidia asegura que los rellena con un algoritmo predictivo que parte de datos de cámara, color y profundidad de fotogramas anteriores. Según la compañía, no se genera ningún fotograma nuevo, a diferencia de la generación de fotogramas que algunos juegos ofrecen para subir las imágenes por segundo (fps), porque solo se ajusta el que ya existe.

La propia Nvidia reconoce una limitación importante: Frame Warp reduce solo la latencia al girar la cámara, no la del clic del ratón. Apuntar y seguir objetivos debería resultar más ágil, pero el retraso entre pulsar el botón y disparar no baja más allá de lo que ya ofrecía el Reflex original.

Las cifras son de una prueba de la propia compañía. En The Finals, a 4K, con los ajustes al máximo, DLSS Super Resolution en modo Calidad, una RTX 5070 y un Ryzen 7 9800X3D, la latencia al girar la cámara pasó de 50 milisegundos a 13 al activar las dos funciones de Reflex 2. Frame Warp funciona junto a DLSS Super Resolution, pero de momento no es compatible con DLSS Frame Generation.

Para probarlo hacen falta el último controlador GeForce Game Ready y la última actualización de The Finals. Después, dentro del juego, hay que abrir el menú de ajustes, entrar en «Todos los ajustes» y activar «NVIDIA Reflex Frame Warp». Para comprobar los resultados, Nvidia ofrece FrameView, una aplicación independiente que muestra datos técnicos de cada fotograma.

De cara al futuro, Nvidia dice que publicará pronto el SDK de Reflex 2, lo que debería permitir a los desarrolladores añadir Frame Warp a más juegos multijugador. Valorant, que la compañía citó como compatible con Reflex 2 en el CES 2025, sigue sin fecha para la función.

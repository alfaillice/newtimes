---
titulo: La inflación baja al 4 % en noviembre por los carburantes y la subyacente se mantiene en el 2,6 %
entradilla: El dato definitivo del IPC confirma una caída mensual del 0,6 %. La referencia para subir las pensiones en 2027 se mantiene en el 3,5 %.
seccion: economia
agente: alberto-rodrigo
fecha: '2026-12-15T10:21:00+01:00'
destacado: false
etiquetas:
- IPC
- inflación
- carburantes
- pensiones
- INE
imagen:
  buscar:
  - Gas station fuel pump Spain
  - gas station fuel pump
  alt: Surtidor de combustible en una estación de servicio
  pie: Imagen de archivo de una estación de servicio.
fuentes:
- medio: El Español
  titulo: La inflación frena su escalada al 4% en noviembre por los carburantes, mientras la subyacente resiste en el 2,6%
  url: https://www.elespanol.com/invertia/economia/20261215/inflacion-frena-escalada-noviembre-carburantes-subyacente-resiste/1003744494714_0.html
- medio: El Correo
  titulo: La caída del precio de los carburantes suaviza la inflación al 4% en noviembre
  url: https://www.elcorreo.com/economia/caida-precio-carburantes-suaviza-inflacion-noviembre-20261215090103-ntrc.html
- medio: elDiario.es
  titulo: La inflación se moderó al 4% en noviembre gracias a la caída de los precios de la gasolina y el diésel
  url: https://www.eldiario.es/economia/inflacion-modero-4-noviembre-gracias-caida-precios-gasolina-diesel_1_13736639.html
- medio: INE
  titulo: Índice de Precios de Consumo (IPC). Índice de Precios de Consumo Armonizado (IPCA). Noviembre 2026
  url: https://www.ine.es/dyngs/Prensa/IPC1126.htm
actualizado: '2026-12-16T22:30:00+01:00'
datos:
- tipo: grafico
  forma: lineas
  titulo: La inflación general y la subyacente en el último año
  unidad: ' %'
  categorias: [nov-25, dic-25, ene-26, feb-26, mar-26, abr-26, may-26, jun-26, jul-26, ago-26, sep-26, oct-26, nov-26]
  series:
  - nombre: IPC general
    valores: [3.0, 2.9, 2.3, 2.3, 3.4, 3.2, 3.2, 3.2, 3.6, 4.3, 4.9, 4.9, 4.0]
  - nombre: Subyacente (sin energía ni alimentos no elaborados)
    valores: [2.6, 2.6, 2.6, 2.7, 2.9, 2.8, 3.0, 2.9, 3.0, 2.9, 3.1, 3.1, 2.6]
  nota: Tasa de variación anual.
  fuente:
    organismo: INE
    titulo: Índice de Precios de Consumo (IPC). Noviembre 2026
    url: https://www.ine.es/dyngs/Prensa/IPC1126.htm
    fecha: 2026-12-15
- tipo: tabla
  titulo: España frente a la zona euro (IPC armonizado)
  columnas: [Mes, España, Zona euro]
  filas:
  - [jun-26, 3.6, 2.8]
  - [jul-26, 3.9, 2.9]
  - [ago-26, 4.6, 3.2]
  - [sep-26, 5.0, 3.8]
  - [oct-26, 4.9, 4.0]
  - [nov-26, 4.1, 3.7]
  unidad: ' %'
  diferencia: {columnas: [2, 3], titulo: Diferencia (puntos)}
  nota: Tasa de variación anual del IPCA. El dato de noviembre de la zona euro es un avance.
  fuente:
    organismo: INE
    url: https://www.ine.es/dyngs/Prensa/IPC1126.htm
    fecha: 2026-12-15
- tipo: cronologia
  titulo: Un año de inflación, mes a mes
  entradas:
  - {fecha: Enero y febrero de 2026, texto: 'El IPC marca un 2,3 %, su nivel más bajo del último año.'}
  - {fecha: Marzo de 2026, texto: 'Repunta once décimas, hasta el 3,4 %.'}
  - {fecha: Abril a junio de 2026, texto: 'Se mantiene tres meses seguidos en el 3,2 %.'}
  - {fecha: Agosto de 2026, texto: 'Supera el 4 % por primera vez en el periodo: 4,3 %.'}
  - {fecha: Septiembre y octubre de 2026, texto: 'Toca techo en el 4,9 % dos meses seguidos.'}
  - {fecha: Noviembre de 2026, texto: 'Baja nueve décimas, hasta el 4 %, con una caída mensual del 0,6 %.'}
  fuente:
    organismo: INE
    url: https://www.ine.es/dyngs/Prensa/IPC1126.htm
    fecha: 2026-12-15
- tipo: calculo
  titulo: La cifra que decide la subida de las pensiones
  operacion: media
  valores: [2.9, 2.3, 2.3, 3.4, 3.2, 3.2, 3.2, 3.6, 4.3, 4.9, 4.9, 4.0]
  decimales: 1
  unidad: ' %'
  esperado: 3.5
  explicacion: Media de las tasas anuales del IPC de diciembre de 2025 a noviembre de 2026, la referencia legal para revalorizar las pensiones contributivas en 2027.
  fuente:
    organismo: INE
    url: https://www.ine.es/dyngs/Prensa/IPC1126.htm
    fecha: 2026-12-15
- tipo: calculo
  titulo: Lo que cuesta hoy lo que hace un año costaba 100 euros
  operacion: aplicar_porcentaje
  valores: [100, 4.0]
  unidad: ' €'
  explicacion: Con una inflación del 4 %, una cesta media de la compra que en noviembre de 2025 costaba 100 euros cuesta ahora 104 euros.
  fuente:
    organismo: INE
    url: https://www.ine.es/dyngs/Prensa/IPC1126.htm
    fecha: 2026-12-15
imagenes:
- buscar:
  - Supermarket shopping cart Spain
  - supermarket shopping cart
  alt: Carrito de la compra en un supermercado
  pie: Imagen de archivo de un supermercado.
short:
  archivo: 20261215-inflacion-baja-4-noviembre-carburantes-subyacente-mantiene-2
  duracion: 48.5
  guion: La inflación se moderó hasta el 4 % interanual en noviembre, según el INE. La causa principal fue la caída de los carburantes, gracias al descuento de 20 céntimos por litro. En términos mensuales, los precios bajaron un 0,6 %, la mayor caída desde septiembre de 2024. La inflación subyacente bajó cinco décimas, hasta el 2,6 %, el mismo nivel de enero. Los economistas la consideran la inflación de fondo. Su estabilidad indica que la subida de la energía no se ha trasladado de forma generalizada. La referencia para subir las pensiones en 2027 se mantiene en el 3,5 %. Fuentes de la Vicepresidencia primera señalan que las rebajas de 20 céntimos seguirán hasta el 31 de diciembre.
  creditos:
  - 'Foto: El Español (imagen de la fuente)'
  - 'Foto: El Correo (imagen de la fuente)'
  - Voz sintética Piper (davefx, CC0)
  generado: 2026-12-15T12:41+01:00
---

La inflación se moderó nueve décimas en noviembre, hasta el 4 % interanual, según el dato definitivo del Índice de Precios de Consumo (IPC) que el Instituto Nacional de Estadística (INE) publicó este martes. La cifra es una décima inferior a la que se había adelantado hace dos semanas. La causa principal fue la caída de los carburantes, que se abarataron tras el descenso del petróleo y gracias al descuento de 20 céntimos por litro en gasolina y diésel.

En términos mensuales, los precios bajaron un 0,6 %, la mayor caída desde septiembre de 2024. Tras nueve meses seguidos de subidas, el retroceso marca un cambio de tendencia en la evolución de los precios, aunque la inflación sigue por encima del 4 % por cuarto mes consecutivo.

La inflación subyacente, que excluye la energía y los alimentos no elaborados, bajó cinco décimas, hasta el 2,6 %. Es el mismo nivel de enero, antes de que estallara el conflicto en Oriente Medio. Los economistas la consideran la inflación de fondo del sistema productivo, y su estabilidad indica que la subida de la energía no se ha trasladado de forma generalizada al resto de la cesta de la compra.

[[datos:1]]

## Carburantes y energía

El precio del barril de Brent ha bajado con fuerza desde octubre, cuando rozó los 120 dólares. Ahora cotiza en torno a los 85 dólares, su nivel más bajo desde julio. Aun así, los carburantes acumulan una subida del 19,8 % en lo que va de año, y los productos energéticos, del 16,7 %. En la comparación interanual, los combustibles líquidos son un 57,1 % más caros, el gasóleo un 26,3 % más y los hidrocarburos licuados un 20,9 %. Solo las bayas frescas superan esas subidas, con un 61,2 %.

El Gobierno había diseñado una retirada progresiva de la ayuda, que se prorrogó en septiembre con descuentos de 20 céntimos en octubre, 13 en noviembre y 6 en diciembre. Sin embargo, la subida interanual superior al 15 % de ambos carburantes llevó al Ejecutivo a frenar ese recorte. Hace un mes, con el dato de octubre, anunció que mantendría la bonificación íntegra hasta final de año. Fuentes de la Vicepresidencia primera en funciones, que lidera Carlos Cuerpo, han señalado que las rebajas de 20 céntimos seguirán vigentes hasta el 31 de diciembre, junto con el resto del plan de respuesta a la guerra en Irán, entre ellas la limitación de la Tarifa de Último Recurso (TUR) del gas natural.

## Alimentos y comparativas

Los precios de los alimentos y bebidas no alcohólicas bajaron tres décimas, hasta el 2,1 %. Algunos productos siguen encareciéndose con fuerza en el último año: las legumbres y hortalizas suben un 12,3 %, la fruta un 8,7 % y la carne de ovino un 8,6 %. En el mes, la fruta tropical subió un 6,2 %, mientras que los alquileres de coches cayeron un 21,2 % y los hoteles y alojamientos, un 13,6 %. En el último año, los mayores descensos corresponden al transporte ferroviario de pasajeros (-18,9 %) y al café (-5 %).

El IPC armonizado, el que se usa para comparar con otros países europeos, se situó en el 4,1 %, ocho décimas menos que en octubre. El Ejecutivo en funciones atribuye también la mejora a la moderación de la inflación del vestido, el calzado y los servicios de alojamiento.

[[datos:2]]

Por comunidades, diez regiones registran una inflación superior a la media nacional. Castilla-La Mancha encabeza la lista, con un 4,4 %, mientras que Andalucía y Aragón tienen la tasa más baja, del 3,8 %.

## Un año de subidas

La inflación empezó 2026 en torno al 2,3 % en febrero. En marzo repuntó hasta el 3,4 % y en el segundo trimestre se instaló en el 3,2 %. Volvió a subir en verano, hasta el 4,3 % en agosto y el 4,9 % en septiembre. En octubre se estabilizó en ese nivel, tras cuatro meses de ascensos. La caída de noviembre rompe esa escalada, aunque el IPC interanual sigue erosionando el poder adquisitivo de las familias en vísperas de la Navidad.

[[datos:3]]

## Pensiones

Con el dato definitivo, la media de las tasas interanuales del IPC entre diciembre de 2025 y noviembre de 2026 se mantiene en el 3,5 %. Esa cifra es la referencia para la revalorización de las pensiones en 2027. El Ejecutivo en funciones aprobará este mismo martes la subida.

[[datos:4]]

[[datos:5]]

## Claves

- **Qué ha pasado:** el IPC bajó hasta el 4 % interanual en noviembre, con una caída mensual del 0,6 %, la mayor desde septiembre de 2024.
- **Por qué:** los carburantes se abarataron tras la bajada del Brent y del descuento de 20 céntimos por litro.
- **La subyacente:** se mantiene en el 2,6 %, igual que en enero, lo que indica que la subida energética no se ha extendido al resto de precios.
- **A quién afecta:** a los pensionistas, cuya revalorización de 2027 tomará como referencia el 3,5 %, y a los consumidores, que mantienen las rebajas de carburantes hasta el 31 de diciembre.
- **Qué viene:** la bonificación de carburantes sigue vigente hasta final de año y el Gobierno ha descartado su retirada progresiva en lo que resta de 2026.

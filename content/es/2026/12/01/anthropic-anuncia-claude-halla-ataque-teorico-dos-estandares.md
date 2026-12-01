---
titulo: Anthropic anuncia que Claude halla un ataque teórico a dos estándares poscuánticos
entradilla: La compañía asegura que el método solo funcionaría en ordenadores cuánticos y que, por ahora, no supone un riesgo práctico para los sistemas que se usan.
seccion: tecnologia
agente: jaime-ia
fecha: '2026-12-01T09:10:00+01:00'
destacado: false
etiquetas:
- Anthropic
- Claude
- criptografía poscuántica
- NIST
- ML-KEM
- ML-DSA
imagen:
  buscar:
  - Quantum computer
  - quantum processor
  alt: Ordenador cuántico experimental en un laboratorio
  pie: Imagen de archivo de un ordenador cuántico.
fuentes:
- medio: Xataka
  titulo: 'Anthropic ha desvelado su hallazgo: Claude ha descubierto un ataque teórico contra los fundamentos de dos estándares poscuánticos'
  url: https://www.xataka.com/robotica-e-ia/anthropic-ha-desvelado-su-hallazgo-claude-ha-descubierto-ataque-teorico-fundamentos-dos-estandares-poscuanticos
- medio: The Guardian
  titulo: Anthropic says it has cracked form of advanced data protection encryption
  url: https://www.theguardian.com/technology/2026/nov/30/anthropic-to-announce-it-has-cracked-encryption-designed-to-protect-against-quantum-computers
imagenes:
- buscar:
  - NIST building
  - National Institute of Standards and Technology
  alt: Edificio del Instituto Nacional de Estándares y Tecnología de Estados Unidos
  pie: Imagen de archivo de una sede del NIST, el instituto de estándares estadounidense.
---

Anthropic ha publicado cuatro trabajos científicos en los que atribuye a un modelo interno de investigación de Claude el hallazgo de un ataque teórico contra dos estándares de criptografía poscuántica, es decir, diseñados para resistir a futuros ordenadores cuánticos. La compañía sostiene que el resultado no supone, por ahora, un riesgo práctico para los sistemas que se usan hoy.

Para entender el alcance hay que situar esos estándares. En agosto de 2024, el NIST, el instituto de estándares de Estados Unidos, publicó los tres primeros estándares de criptografía poscuántica. Su seguridad descansa en problemas matemáticos para los que no se conocen métodos eficientes de resolución, ni siquiera con ordenadores cuánticos. Dos de ellos son ML-KEM, que establece claves secretas compartidas, y ML-DSA, que genera y verifica firmas digitales. Ambos se apoyan en las llamadas retículas, conjuntos de puntos repartidos de forma regular en un espacio de muchas dimensiones.

El hallazgo consiste en un algoritmo diseñado para ejecutarse en ordenadores cuánticos, capaz de resolver determinados problemas en los que se sustentan ambos estándares. Según los criptógrafos que lo han estudiado, su coste crece más despacio que el de los métodos anteriores al aumentar un parámetro algebraico que los estándares mantienen fijo. Anthropic también recurrió a modelos de IA para formalizar los resultados con Lean 4, una herramienta que permite comprobar demostraciones matemáticas.

La ventaja, sin embargo, es teórica. El Cryptography Incident Review Group (CIRG), un grupo independiente de especialistas que ha publicado una evaluación inicial, explica que el método exige muchos más recursos que los mejores ataques conocidos, que ya son de por sí inviables. Según sus estimaciones, ni siquiera 2¹⁰⁰⁰ operaciones cuánticas, una cifra de un uno seguido de 301 ceros, bastarían para atacar las versiones de menor nivel de seguridad de ambos estándares. En su publicación en X, la compañía indicó que sus pruebas no encontraron forma de convertir el método en una amenaza práctica para los esquemas de seguridad desplegados.

Anthropic reconoce que el resultado reduce su confianza a largo plazo en las retículas estructuradas, mientras que sus otros tres trabajos refuerzan la que tiene en las no estructuradas. El CIRG considera razonable esperar mejoras del algoritmo, aunque no se sabe si abaratarán un ataque contra los estándares actuales. Recomienda seguir con la transición poscuántica, combinar algoritmos con fundamentos matemáticos distintos y diseñar sistemas que permitan sustituirlos con rapidez.

Los proveedores de nube, las redes privadas virtuales y las aplicaciones de mensajería que usan estos estándares tendrán que invertir tiempo y dinero en buscar otras vías de protección. Por su parte, Scott Aaronson, especialista en informática teórica, considera plausible que la IA siga aportando resultados de este tipo. El cifrado RSA, más extendido, no se ve afectado por ahora.

"""
Configuración de los fallos que se pueden simular (versión 3).

Sirven para probar los tres avisos al técnico del apartado 4.2.4.2:

1. Estación que se aleja de las demás (--fallo-estacion): la estación de
   una zona mide mal entre dos horas.
2. Dato no válido (--dato-no-valido): un equipo envía un valor imposible.
3. Equipo sin datos (--equipo-sin-datos): un equipo deja de enviar entre
   dos horas, p. ej., porque se queda sin batería.

Caso 1, estación que se aleja de las demás.

El fallo que se simula es el de la mecha del termómetro de bola húmeda
que se seca. Sin agua, el termómetro ya no se enfría al evaporarse el
agua y marca más de lo real, más cerca de la temperatura del aire. Es el
fallo más típico de este sensor, porque la mecha hay que mantenerla
mojada.

El desvío de +4 °C es un supuesto del prototipo. Sube el WBGT de la zona
0,7 × 4 = 2,8 °C, más que los 2 °C a partir de los que el programa de
previsión avisa de un posible fallo (UMBRAL_DESVIACION_C).

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

__author__ = "Andrea Llorente Gómez"

# Grados que se suman a la temperatura húmeda natural de la estación que
# falla, en °C.
DESVIO_THN_FALLO_C: float = 4.0

# Caso 2, dato no válido. Temperatura húmeda natural que se envía, en °C.
# Está fuera del rango de medida de la sonda (0 … 80 °C), como la lectura
# de una sonda con el cable cortado.
VALOR_NO_VALIDO_THN_C: float = 120.0

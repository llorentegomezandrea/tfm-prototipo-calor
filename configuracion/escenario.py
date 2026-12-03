"""
Configuración del modo escenario.

Contiene:

- Los días del Mad Cool de 2026 que reproduce el prototipo en el modo
  escenario.
- La hora a la que termina la simulación.
- Los días de montaje anteriores al festival, con los que se entrena el
  primer modelo de previsión (versión 2).

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

from datetime import date, time, timedelta

__author__ = "Andrea Llorente Gómez"


# =============================================================================
# Días del festival (capítulo 1)
# =============================================================================

# Primer y último día del Mad Cool de 2026, ambos incluidos.
FECHA_INICIO: date = date(2026, 7, 8)
FECHA_FIN: date = date(2026, 7, 11)

# La simulación empieza a las 00:00 del primer día y termina a esta hora
# del día siguiente al último. Los conciertos del último día acaban de
# madrugada: el último, hacia las 01:55 del 12 de julio.
HORA_FIN_SIMULACION: time = time(3, 0)


# =============================================================================
# Días de montaje (apartado 4.2.4.2)
# =============================================================================

# Las estaciones WBGT se instalan al empezar el montaje, y el primer modelo
# de previsión se entrena con las medidas de esos días. El TFM no fija
# cuántos son: 10 días es un supuesto del prototipo, como otros datos del
# promotor ficticio. Con 10 días hay unas 240 parejas de previsión y WBGT
# medido (10 días × 24 horas).
DIAS_MONTAJE: int = 10

# Primer día de montaje, del 28/06/2026. El montaje dura hasta el día
# anterior al festival, incluido.
FECHA_INICIO_MONTAJE: date = FECHA_INICIO - timedelta(days=DIAS_MONTAJE)

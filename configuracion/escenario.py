"""
Configuración del modo escenario.

Contiene:

- Los días del Mad Cool de 2026 que reproduce el prototipo en el modo
  escenario.
- La hora a la que termina la simulación.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

from datetime import date, time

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

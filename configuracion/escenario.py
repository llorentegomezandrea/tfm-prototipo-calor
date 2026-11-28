"""
Configuración del modo escenario.

Contiene los días del Mad Cool de 2026 que reproduce el prototipo en el
modo escenario.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

from datetime import date

__author__ = "Andrea Llorente Gómez"


# =============================================================================
# Días del festival (capítulo 1)
# =============================================================================

# Primer y último día del Mad Cool de 2026, ambos incluidos.
FECHA_INICIO: date = date(2026, 7, 8)
FECHA_FIN: date = date(2026, 7, 11)

"""
Variación al azar de las medidas de los sensores.

Un sensor real nunca da exactamente el valor verdadero: cada medida se
desvía un poco, dentro de la precisión que indica su ficha técnica. Este
archivo añade esa pequeña variación a las medidas simuladas, para que se
parezcan a las reales y para que cada estación dé valores algo distintos.

La variación es uniforme: cualquier valor entre −precisión y +precisión
tiene la misma probabilidad, así que nunca sale del margen de la ficha.

Ejemplo: con una precisión de ±0,3 °C, una temperatura de globo de
52,00 °C puede quedar en cualquier valor entre 51,70 y 52,30 °C.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import random

from configuracion.dispositivos import SEMILLA_VARIACION

__author__ = "Andrea Llorente Gómez"


# =============================================================================
# Generador de números al azar
# =============================================================================

def crear_generador_al_azar() -> random.Random:
    """Crea el generador de números al azar, con la semilla fija.

    Con la misma semilla, el generador da siempre la misma serie de
    números, así que cada ejecución del simulador da las mismas medidas.
    """
    return random.Random(SEMILLA_VARIACION)


# =============================================================================
# Variación de una medida
# =============================================================================

def variar_medida(
    valor: float, precision: float, generador: random.Random,
) -> float:
    """Desvía una medida al azar, dentro de la precisión del sensor.

    Args:
        valor: medida sin variación.
        precision: precisión del sensor, en las mismas unidades.
        generador: generador de números al azar.

    Returns:
        La medida con su variación.
    """
    return valor + generador.uniform(-precision, precision)

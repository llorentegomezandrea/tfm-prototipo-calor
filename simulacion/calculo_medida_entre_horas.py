"""
Cálculo de una medida entre dos horas conocidas.

Open-Meteo da una medida por hora, pero las estaciones WBGT envían datos
cada 10 minutos. Este archivo calcula la medida en los instantes que hay
entre dos horas, a partir de la hora anterior y la siguiente. Supone que
la medida cambia en línea recta entre las dos (interpolación lineal).

Ejemplo: Open-Meteo da 34 °C a las 14:00 y 36 °C a las 15:00. Para las
14:10, 14:20, 14:30, 14:40 y 14:50 calcula 34,3, 34,7, 35, 35,3 y
35,7 °C.

Sirve para cualquier medida: temperatura, humedad, viento, radiación o
presión.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

from bisect import bisect_right
from datetime import datetime

__author__ = "Andrea Llorente Gómez"


# =============================================================================
# Cálculo
# =============================================================================

def calcular_medida_entre_horas(
    horas: list[datetime], medidas: list[float], instante: datetime,
) -> float:
    """Calcula la medida en un instante a partir de las dos horas cercanas.

    Args:
        horas: horas con medida conocida, ordenadas de menor a mayor.
        medidas: medida conocida en cada hora, en el mismo orden.
        instante: momento en el que se quiere la medida.

    Returns:
        La medida en el instante pedido.

    Raises:
        ValueError: si el instante está fuera de las horas conocidas.
    """
    if not horas[0] <= instante <= horas[-1]:
        raise ValueError(f"No hay medidas conocidas para las {instante}")

    # Posición de la última hora conocida que no es posterior al instante.
    anterior = bisect_right(horas, instante) - 1
    if anterior == len(horas) - 1:
        return medidas[anterior]

    siguiente = anterior + 1
    fraccion_transcurrida = (instante - horas[anterior]) / (
        horas[siguiente] - horas[anterior]
    )
    return medidas[anterior] + fraccion_transcurrida * (
        medidas[siguiente] - medidas[anterior]
    )

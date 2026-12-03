"""
Corrección de la previsión con lo medido.

Cada hora, el programa compara el WBGT que daba la fórmula del modelo
para la última hora con el que ha medido la estación de la zona, y suma
la diferencia a las horas siguientes, cada vez menos (apartado 4.2.4.2 del
TFM). Si se midió menos de lo previsto, la corrección resta. Contiene:

- La diferencia entre lo medido y lo previsto.
- La parte de esa diferencia que se suma a cada hora siguiente.

Ejemplo: a las 16:00 la fórmula daba 27,0 °C y se midieron 28,0 °C. La
diferencia es +1,0 °C, así que se suma +1,0 °C a las 17:00, +0,5 °C a las
18:00 y nada después.

Se compara con lo que daba la fórmula, sin la corrección anterior, para
que cada corrección dependa solo de la última hora medida y no se
acumulen unas sobre otras.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

from configuracion.prevision import DECIMALES_WBGT, FACTORES_CORRECCION

__author__ = "Andrea Llorente Gómez"


def calcular_diferencia(wbgt_medido: float, wbgt_formula: float) -> float:
    """Diferencia entre lo medido y lo que daba la fórmula, en °C.

    Es positiva si se midió más de lo previsto.
    """
    return round(wbgt_medido - wbgt_formula, DECIMALES_WBGT)


def calcular_correccion(diferencia: float | None, horizonte: int) -> float:
    """Corrección que se suma a una hora siguiente, en °C.

    Args:
        diferencia: la diferencia de la última hora medida, o None si no
            se pudo medir (en ese caso no se corrige).
        horizonte: cuántas horas por delante está la hora prevista (1 es
            la hora siguiente).

    Returns:
        La parte de la diferencia que corresponde a esa hora.
    """
    if diferencia is None or horizonte > len(FACTORES_CORRECCION):
        return 0.0
    return round(
        diferencia * FACTORES_CORRECCION[horizonte - 1], DECIMALES_WBGT,
    )

"""
Detección de fallos con la diferencia entre lo medido y lo previsto.

La misma comparación de la corrección sirve para detectar problemas
(apartado 4.2.4.2 del TFM):

- Si el WBGT de una zona se aleja de lo previsto mucho más que el de las
  demás, lo más probable es que falle su estación.
- Si se alejan todas las zonas a la vez, lo que falla es la previsión, y
  el nivel previsto es menos fiable.

En la versión 2 solo se detecta y se publica; los avisos al técnico y al
director llegan con las alarmas de la versión 3. Contiene:

- La ficha con el resultado de la comprobación.
- La comprobación de cada hora.

Ejemplo, con un umbral de 2 °C: si las diferencias son +0,3 °C en siete
zonas y +3,1 °C en Z4, Z4 se aleja 2,8 °C de lo normal (la mediana,
+0,3 °C) y puede fallar su estación. Si todas están por encima de +2 °C,
la previsión es menos fiable.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

from dataclasses import dataclass
from statistics import median

from configuracion.prevision import UMBRAL_DESVIACION_C
from configuracion.recinto import ZONAS

__author__ = "Andrea Llorente Gómez"

# Zonas con diferencia que hacen falta para comparar unas con otras.
ZONAS_MINIMAS_PARA_COMPARAR: int = 3


@dataclass(frozen=True)
class ResultadoComprobacion:
    """Resultado de comparar lo medido con lo previsto en una hora.

    Atributos:
        prevision_menos_fiable: True si todas las zonas se alejan de lo
            previsto más que el umbral.
        zonas_posible_fallo: zonas que se alejan mucho más que las demás.
    """

    prevision_menos_fiable: bool
    zonas_posible_fallo: tuple[str, ...]


def comprobar_diferencias(
    diferencias: dict[str, float],
) -> ResultadoComprobacion:
    """Compara las diferencias de todas las zonas en una hora.

    Args:
        diferencias: la diferencia entre lo medido y lo previsto de cada
            zona que se pudo medir.

    Returns:
        Si la previsión es menos fiable y qué zonas pueden fallar.
    """
    if len(diferencias) < ZONAS_MINIMAS_PARA_COMPARAR:
        return ResultadoComprobacion(False, ())

    normal = median(diferencias.values())
    posibles_fallos = tuple(
        codigo for codigo, diferencia in diferencias.items()
        if abs(diferencia - normal) > UMBRAL_DESVIACION_C
    )
    todas_se_alejan = len(diferencias) == len(ZONAS) and all(
        abs(diferencia) > UMBRAL_DESVIACION_C
        for diferencia in diferencias.values()
    )
    return ResultadoComprobacion(todas_se_alejan, posibles_fallos)

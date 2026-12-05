"""
Fallo simulado de una estación WBGT (versión 3).

Hace que la estación de una zona mida mal entre dos horas, para
probar el aviso al técnico por «posible fallo de estación». Se simula la
mecha seca del termómetro de bola húmeda: su temperatura húmeda natural
sube DESVIO_THN_FALLO_C grados (configuracion/fallo_estacion.py).

Ejemplo: con el fallo en Z3 desde las 15:00 del 09/07/2026, la estación
de Z3 envía a partir de esa hora una THN 4 °C más alta. Su WBGT sube
2,8 °C y se aleja de las otras siete zonas.

El desvío se suma después de la variación al azar de los sensores, así
que las medidas de las demás estaciones no cambian.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import logging
from dataclasses import replace
from datetime import datetime

from configuracion.fallo_estacion import DESVIO_THN_FALLO_C
from simulacion.estaciones_wbgt.medidas_estaciones_wbgt import MedidasEstacion

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger(__name__)


def aplicar_fallo_estacion(
    medidas: list[MedidasEstacion],
    codigo_zona: str,
    desde: datetime,
    hasta: datetime | None = None,
) -> list[MedidasEstacion]:
    """Desvía la THN de la estación de una zona entre dos horas.

    Args:
        medidas: las medidas de todas las estaciones.
        codigo_zona: zona de la estación que falla, p. ej., «Z3».
        desde: hora (de Madrid) a partir de la que falla, incluida.
        hasta: hora a la que se arregla (ya mide bien), o None si no se
            arregla. Sirve para ver cómo se apaga sola la alarma.

    Returns:
        Las mismas medidas, con las de esa estación desviadas entre esas
        horas.
    """
    cambiadas = 0
    resultado = []
    for medida in medidas:
        en_fallo = medida.hora >= desde and (
            hasta is None or medida.hora < hasta
        )
        if medida.zona.codigo == codigo_zona and en_fallo:
            medida = replace(
                medida,
                temperatura_humeda_natural_c=round(
                    medida.temperatura_humeda_natural_c + DESVIO_THN_FALLO_C,
                    2,
                ),
            )
            cambiadas += 1
        resultado.append(medida)
    registro.warning(
        "Fallo simulado: la THN de %s sube %s °C desde el %s%s "
        "(%d medidas cambiadas)",
        codigo_zona,
        f"{DESVIO_THN_FALLO_C:.1f}".replace(".", ","),
        desde.strftime("%d/%m/%Y %H:%M"),
        f" hasta el {hasta.strftime('%d/%m/%Y %H:%M')}" if hasta else "",
        cambiadas,
    )
    return resultado

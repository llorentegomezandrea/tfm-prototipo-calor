"""
Dato no válido simulado (versión 3).

Hace que el sensor de temperatura húmeda natural de una zona envíe, en un
solo instante, un valor fuera de su rango de medida
(VALOR_NO_VALIDO_THN_C, configuracion/fallo_estacion.py), como la lectura
de una sonda con el cable cortado. Sirve para probar el aviso al técnico
por «dato no válido» y que ese valor no cambie el nivel de la zona.

Ejemplo: con el dato no válido en Z5 a las 20:00 del 09/07/2026, Z5-THN
envía 120 °C a esa hora, y a las 20:10 vuelve a enviar su valor normal.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import logging
from dataclasses import replace
from datetime import datetime

from configuracion.fallo_estacion import VALOR_NO_VALIDO_THN_C
from simulacion.estaciones_wbgt.medidas_estaciones_wbgt import MedidasEstacion

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger(__name__)


def aplicar_dato_no_valido(
    medidas: list[MedidasEstacion],
    codigo_zona: str,
    instante: datetime,
) -> list[MedidasEstacion]:
    """Cambia la THN de una zona en un instante por un valor no válido.

    Args:
        medidas: las medidas de todas las estaciones.
        codigo_zona: zona del sensor, p. ej., «Z5».
        instante: hora (de Madrid) de la medida que se cambia. Tiene que
            ser un instante de envío de las estaciones (cada 10 minutos).

    Returns:
        Las mismas medidas, con esa cambiada.
    """
    resultado = []
    cambiadas = 0
    for medida in medidas:
        if medida.zona.codigo == codigo_zona and medida.hora == instante:
            medida = replace(
                medida, temperatura_humeda_natural_c=VALOR_NO_VALIDO_THN_C,
            )
            cambiadas += 1
        resultado.append(medida)
    if cambiadas == 0:
        registro.warning(
            "Dato no válido: no hay medida de %s el %s. Usa una hora de "
            "envío de las estaciones (minutos 00, 10, 20…)",
            codigo_zona, instante.strftime("%d/%m/%Y %H:%M"),
        )
    else:
        registro.warning(
            "Dato no válido simulado: %s-THN envía %s °C el %s",
            codigo_zona,
            f"{VALOR_NO_VALIDO_THN_C:.1f}".replace(".", ","),
            instante.strftime("%d/%m/%Y %H:%M"),
        )
    return resultado

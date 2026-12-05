"""
Equipo sin datos simulado (versión 3).

Quita los mensajes de un equipo de una estación entre dos horas, como si
se hubiera quedado sin batería o sin cobertura. Sirve para probar el aviso
al técnico por «equipo sin datos»: ThingsBoard lo marca como inactivo si
no envía nada durante el tiempo de inactividad (apartado 4.2.4).

Ejemplo: con Z6-TG sin datos de 18:00 a 19:30 del 09/07/2026, el globo de
Z6 no envía nada en ese rato y a las 19:30 vuelve a enviar.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import json
import logging
from datetime import datetime

from simulacion.envio_mqtt.mensaje_mqtt import MensajeMqtt

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger(__name__)


def nombre_del_equipo(mensaje: MensajeMqtt) -> str | None:
    """Devuelve el nombre del equipo de un mensaje de estación (p. ej.,
    «Z6-TG»), o None si es un mensaje de cámara."""
    try:
        return json.loads(mensaje.contenido)["deviceInfo"]["deviceName"]
    except (KeyError, TypeError, json.JSONDecodeError):
        return None


def quitar_mensajes_equipo(
    mensajes: list[MensajeMqtt],
    equipo: str,
    desde: datetime,
    hasta: datetime,
) -> list[MensajeMqtt]:
    """Quita los mensajes de un equipo entre dos horas.

    Args:
        mensajes: todos los mensajes de la simulación.
        equipo: nombre del equipo, p. ej., «Z6-TG».
        desde: hora (de Madrid) desde la que no envía, incluida.
        hasta: hora a la que vuelve a enviar, no incluida.

    Returns:
        Los mensajes sin los de ese equipo en ese rato.
    """
    resultado = [
        mensaje for mensaje in mensajes
        if not (
            desde <= mensaje.hora < hasta
            and nombre_del_equipo(mensaje) == equipo
        )
    ]
    registro.warning(
        "Equipo sin datos simulado: %s no envía del %s al %s "
        "(%d mensajes quitados)",
        equipo,
        desde.strftime("%d/%m/%Y %H:%M"),
        hasta.strftime("%d/%m/%Y %H:%M"),
        len(mensajes) - len(resultado),
    )
    return resultado

"""
Creación de los mensajes de las cámaras.

Convierte cada recuento en el mensaje que envía la cámara, con su propio
tema. Es el formato propio del diseño: el nombre de la cámara, las
personas contadas y la hora.

Ejemplo: la cámara Z1-CAM1 a las 22:30 del 08/07/2026 publica en
«camaras/Z1-CAM1/recuento»:

    {"camera": "Z1-CAM1", "count": 500, "time": "2026-07-08T20:30:00Z"}

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import json

from configuracion.dispositivos import CAMPO_CAMARA, CAMPO_HORA, CAMPO_RECUENTO
from configuracion.mqtt import TEMA_CAMARAS
from simulacion.camaras.recuento_camaras import RecuentoCamara
from simulacion.envio_mqtt.mensaje_mqtt import MensajeMqtt, hora_en_utc

__author__ = "Andrea Llorente Gómez"


# =============================================================================
# Mensajes de las cámaras
# =============================================================================

def crear_mensaje_camara(recuento: RecuentoCamara) -> MensajeMqtt:
    """Crea el mensaje de una cámara en un instante."""
    contenido = {
        CAMPO_CAMARA: recuento.camara,
        CAMPO_RECUENTO: recuento.personas,
        CAMPO_HORA: hora_en_utc(recuento.hora),
    }
    return MensajeMqtt(
        hora=recuento.hora,
        tema=TEMA_CAMARAS.format(camara=recuento.camara),
        contenido=json.dumps(contenido, ensure_ascii=False),
    )


def crear_mensajes_camaras(
    recuentos: list[RecuentoCamara],
) -> list[MensajeMqtt]:
    """Crea el mensaje de cada recuento."""
    return [crear_mensaje_camara(recuento) for recuento in recuentos]

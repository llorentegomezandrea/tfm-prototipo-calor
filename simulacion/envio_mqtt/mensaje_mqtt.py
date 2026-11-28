"""
Ficha de un mensaje MQTT.

Define la forma común de todos los mensajes que envía el simulador, sean
de las estaciones o de las cámaras. Contiene:

- La ficha MensajeMqtt: hora simulada, tema y contenido.
- El formato de la hora que va dentro de los mensajes, en UTC.

Ejemplo de mensaje de una cámara:

    hora:      08/07/2026 22:30 (Madrid)
    tema:      camaras/Z1-CAM1/recuento
    contenido: {"camera": "Z1-CAM1", "count": 500,
                "time": "2026-07-08T20:30:00Z"}

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

from dataclasses import dataclass
from datetime import UTC, datetime

__author__ = "Andrea Llorente Gómez"


# =============================================================================
# Ficha del mensaje
# =============================================================================

@dataclass(frozen=True)
class MensajeMqtt:
    """Un mensaje listo para publicar en Mosquitto.

    Atributos:
        hora: instante simulado al que corresponde, en hora local. Sirve
            para enviar los mensajes en orden y a su ritmo.
        tema: tema MQTT en el que se publica.
        contenido: el mensaje en texto JSON.
    """

    hora: datetime
    tema: str
    contenido: str


# =============================================================================
# Hora dentro de los mensajes
# =============================================================================

def hora_en_utc(hora: datetime) -> str:
    """Escribe una hora en UTC, como la escriben ChirpStack y las cámaras.

    Por ejemplo, las 22:30 del 08/07/2026 en Madrid pasan a ser
    «2026-07-08T20:30:00Z». La «Z» final indica que la hora es UTC.
    """
    texto = hora.astimezone(UTC).isoformat(timespec="seconds")
    return texto.replace("+00:00", "Z")

"""
Creación de los mensajes de las estaciones WBGT.

Convierte las medidas de cada estación en los mensajes que publicaría
ChirpStack para cada uno de sus tres equipos, con el mismo tema y la misma
forma. Contiene:

- Qué valores envía cada equipo.
- La ficha de cada valor, como la escribe el decodificador de Decentlab.
- El mensaje completo de un equipo, con su tema.

Ejemplo: el globo de la zona Z1 (Z1-TG) a las 15:00 del 08/07/2026 publica
en «application/fb55c19f-…/device/0000000000000102/event/up»:

    {"time": "2026-07-08T13:00:00Z",
     "deviceInfo": {"applicationId": "fb55c19f-…",
                    "applicationName": "Estaciones WBGT",
                    "deviceName": "Z1-TG",
                    "devEui": "0000000000000102"},
     "object": {"temperature": {"displayName": "Temperature",
                                "unit": "°C", "value": 53.11},
                "battery_voltage": {"displayName": "Battery voltage",
                                    "unit": "V", "value": 3.17}}}

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import json

from configuracion.dispositivos import (
    EQUIPOS_ESTACION,
    GLOBO,
    HUMEDAD_RELATIVA,
    METEOROLOGICO,
    RADIACION_SOLAR,
    TEMPERATURA,
    TEMPERATURA_AIRE,
    TEMPERATURA_HUMEDA,
    TENSION_BATERIA,
    TENSION_BATERIA_V,
    VELOCIDAD_VIENTO,
    Campo,
    Equipo,
    dev_eui,
    nombre_equipo,
)
from configuracion.mqtt import (
    ID_APLICACION_CHIRPSTACK,
    NOMBRE_APLICACION_CHIRPSTACK,
    TEMA_ESTACIONES,
)
from simulacion.envio_mqtt.mensaje_mqtt import MensajeMqtt, hora_en_utc
from simulacion.estaciones_wbgt.medidas_estaciones_wbgt import MedidasEstacion

__author__ = "Andrea Llorente Gómez"


# Decimales con los que se envía cada valor.
DECIMALES: int = 2


# =============================================================================
# Valores de cada equipo
# =============================================================================

def lecturas_del_equipo(
    equipo: Equipo, medida: MedidasEstacion,
) -> list[tuple[Campo, float]]:
    """Devuelve los valores que envía un equipo, cada uno con su campo.

    Por ejemplo, el globo envía su temperatura y la tensión de su batería.
    """
    if equipo == TEMPERATURA_HUMEDA:
        return [
            (TEMPERATURA, medida.temperatura_humeda_natural_c),
            (TENSION_BATERIA, TENSION_BATERIA_V),
        ]
    if equipo == GLOBO:
        return [
            (TEMPERATURA, medida.temperatura_globo_c),
            (TENSION_BATERIA, TENSION_BATERIA_V),
        ]
    if equipo == METEOROLOGICO:
        return [
            (RADIACION_SOLAR, medida.radiacion_solar_w_m2),
            (VELOCIDAD_VIENTO, medida.velocidad_viento_m_s),
            (TEMPERATURA_AIRE, medida.temperatura_aire_c),
            (HUMEDAD_RELATIVA, medida.humedad_relativa_pct),
            (TENSION_BATERIA, TENSION_BATERIA_V),
        ]
    raise ValueError(f"Equipo desconocido: {equipo.codigo}")


def valor_decodificado(campo: Campo, valor: float) -> dict:
    """Escribe un valor con la ficha del decodificador de Decentlab.

    Por ejemplo: {"displayName": "Temperature", "unit": "°C",
    "value": 53.11}.
    """
    return {
        "displayName": campo.nombre_visible,
        "unit": campo.unidad,
        "value": round(valor, DECIMALES),
    }


# =============================================================================
# Mensaje de un equipo
# =============================================================================

def crear_mensaje_equipo(
    equipo: Equipo, medida: MedidasEstacion,
) -> MensajeMqtt:
    """Crea el mensaje de un equipo de una estación en un instante."""
    eui = dev_eui(medida.zona, equipo)
    contenido = {
        "time": hora_en_utc(medida.hora),
        "deviceInfo": {
            "applicationId": ID_APLICACION_CHIRPSTACK,
            "applicationName": NOMBRE_APLICACION_CHIRPSTACK,
            "deviceName": nombre_equipo(medida.zona, equipo),
            "devEui": eui,
        },
        "object": {
            campo.clave: valor_decodificado(campo, valor)
            for campo, valor in lecturas_del_equipo(equipo, medida)
        },
    }
    return MensajeMqtt(
        hora=medida.hora,
        tema=TEMA_ESTACIONES.format(
            id_aplicacion=ID_APLICACION_CHIRPSTACK, dev_eui=eui,
        ),
        contenido=json.dumps(contenido, ensure_ascii=False),
    )


def crear_mensajes_estaciones(
    medidas: list[MedidasEstacion],
) -> list[MensajeMqtt]:
    """Crea los mensajes de los tres equipos de cada estación e instante."""
    return [
        crear_mensaje_equipo(equipo, medida)
        for medida in medidas
        for equipo in EQUIPOS_ESTACION
    ]

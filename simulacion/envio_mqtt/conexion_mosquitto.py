"""
Conexión con Mosquitto.

Se conecta a Mosquitto con la biblioteca paho-mqtt, publica los mensajes
y se desconecta. Contiene:

- La conexión, con espera hasta que Mosquitto la acepta.
- Los avisos cuando se pierde la conexión y cuando vuelve.
- La publicación de cada mensaje con calidad de servicio 1.
- La desconexión, después de esperar a que Mosquitto confirme todos los
  mensajes.

Si la conexión se pierde, paho-mqtt reintenta conectarse solo, esperando
cada vez más (1 s, 2 s, 4 s… hasta 30 s).

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import logging
import threading
import time

import paho.mqtt.client as mqtt
from paho.mqtt.enums import CallbackAPIVersion

from configuracion.mqtt import (
    CALIDAD_SERVICIO,
    ESPERA_ANTES_DE_DESCONECTAR_S,
    ESPERA_MAXIMA_RECONEXION_S,
    ESPERA_MINIMA_RECONEXION_S,
    ID_CLIENTE_MQTT,
    PUERTO_MQTT,
    SERVIDOR_MQTT,
    TIEMPO_MAXIMO_CONEXION_S,
)
from simulacion.envio_mqtt.mensaje_mqtt import MensajeMqtt

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger(__name__)


# =============================================================================
# Conexión
# =============================================================================

class ConexionMosquitto:
    """Conexión del simulador con Mosquitto."""

    def __init__(self) -> None:
        self._cliente = mqtt.Client(
            CallbackAPIVersion.VERSION2, client_id=ID_CLIENTE_MQTT,
        )
        self._cliente.on_connect = self._al_conectar
        self._cliente.on_disconnect = self._al_desconectar
        self._cliente.reconnect_delay_set(
            min_delay=ESPERA_MINIMA_RECONEXION_S,
            max_delay=ESPERA_MAXIMA_RECONEXION_S,
        )
        self._conectado = threading.Event()
        self._pendientes: list[mqtt.MQTTMessageInfo] = []

    # --- Avisos de paho-mqtt -----------------------------------------------

    def _al_conectar(self, cliente, datos, indicadores, codigo,
                     propiedades) -> None:
        """paho-mqtt la llama cuando Mosquitto responde a la conexión."""
        if codigo.is_failure:
            registro.error("Mosquitto rechazó la conexión: %s", codigo)
            return
        registro.info(
            "Conectado a Mosquitto en %s:%d", SERVIDOR_MQTT, PUERTO_MQTT,
        )
        self._conectado.set()

    def _al_desconectar(self, cliente, datos, indicadores, codigo,
                        propiedades) -> None:
        """paho-mqtt la llama cuando se cierra o se pierde la conexión."""
        self._conectado.clear()
        if codigo.is_failure:
            registro.warning(
                "Se ha perdido la conexión con Mosquitto (%s). "
                "Reintentando…", codigo,
            )

    # --- Uso -----------------------------------------------------------------

    def conectar(self) -> None:
        """Se conecta a Mosquitto y espera a que acepte la conexión.

        Raises:
            ConnectionError: si Mosquitto no responde a tiempo.
        """
        registro.info(
            "Conectando con Mosquitto en %s:%d…", SERVIDOR_MQTT, PUERTO_MQTT,
        )
        try:
            self._cliente.connect(SERVIDOR_MQTT, PUERTO_MQTT)
        except OSError as error:
            raise ConnectionError(
                f"No se puede conectar con Mosquitto en {SERVIDOR_MQTT}:"
                f"{PUERTO_MQTT}. ¿Está arrancado Docker? ({error})"
            ) from error
        self._cliente.loop_start()
        if not self._conectado.wait(TIEMPO_MAXIMO_CONEXION_S):
            self._cliente.loop_stop()
            raise ConnectionError(
                f"Mosquitto no ha respondido en {TIEMPO_MAXIMO_CONEXION_S} s"
            )

    def publicar(self, mensaje: MensajeMqtt) -> None:
        """Publica un mensaje en su tema, con calidad de servicio 1."""
        self._pendientes.append(self._cliente.publish(
            mensaje.tema, mensaje.contenido, qos=CALIDAD_SERVICIO,
        ))

    def desconectar(self) -> None:
        """Espera a que Mosquitto confirme todos los mensajes y se desconecta.

        Después de la última confirmación espera un poco más, para que
        Mosquitto termine de repartir los últimos mensajes.
        """
        for publicacion in self._pendientes:
            publicacion.wait_for_publish()
        time.sleep(ESPERA_ANTES_DE_DESCONECTAR_S)
        self._cliente.disconnect()
        self._cliente.loop_stop()
        registro.info("Desconectado de Mosquitto")

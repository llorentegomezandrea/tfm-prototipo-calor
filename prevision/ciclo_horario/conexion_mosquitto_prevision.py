"""
Conexión del programa de previsión con Mosquitto.

El programa de previsión se suscribe a los temas de las estaciones WBGT,
para recibir sus medidas, y publica en Mosquitto la previsión de cada
zona (apartado 4.2.4.2 del TFM: «lo publica en el broker»). Contiene:

- La conexión, con reconexión automática si se pierde.
- La suscripción a los mensajes de todas las estaciones.
- El paso de cada mensaje al receptor de medidas y el aviso de cada hora
  completa por una cola, para que el ciclo se haga en el programa
  principal y no en el hilo de paho-mqtt.
- La publicación de la previsión.

Ejemplo de tema al que se suscribe, con «+» para cualquier equipo:
«application/fb55c19f-…/device/+/event/up».

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import logging
import queue
import threading

import paho.mqtt.client as mqtt
from paho.mqtt.enums import CallbackAPIVersion

from configuracion.mqtt import (
    CALIDAD_SERVICIO,
    ESPERA_MAXIMA_RECONEXION_S,
    ESPERA_MINIMA_RECONEXION_S,
    ID_APLICACION_CHIRPSTACK,
    PUERTO_MQTT,
    SERVIDOR_MQTT,
    TEMA_ESTACIONES,
    TIEMPO_MAXIMO_CONEXION_S,
)
from configuracion.prevision import ID_CLIENTE_MQTT_PREVISION
from prevision.ciclo_horario.recepcion_medidas_estaciones import (
    ReceptorMedidasEstaciones,
)

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger(__name__)

# Comodín de MQTT para un nivel del tema: cualquier DevEUI.
CUALQUIER_EQUIPO: str = "+"


class ConexionMosquittoPrevision:
    """Conexión del programa de previsión con Mosquitto."""

    def __init__(
        self, receptor: ReceptorMedidasEstaciones,
        horas_completas: queue.Queue,
    ) -> None:
        """Prepara la conexión.

        Args:
            receptor: el receptor que junta las medidas.
            horas_completas: cola en la que se dejan las horas en punto
                completas, para que el programa principal haga su ciclo.
        """
        self._receptor = receptor
        self._horas_completas = horas_completas
        self._tema_estaciones = TEMA_ESTACIONES.format(
            id_aplicacion=ID_APLICACION_CHIRPSTACK,
            dev_eui=CUALQUIER_EQUIPO,
        )
        self._cliente = mqtt.Client(
            CallbackAPIVersion.VERSION2,
            client_id=ID_CLIENTE_MQTT_PREVISION,
        )
        self._cliente.on_connect = self._al_conectar
        self._cliente.on_disconnect = self._al_desconectar
        self._cliente.on_message = self._al_recibir
        self._cliente.reconnect_delay_set(
            min_delay=ESPERA_MINIMA_RECONEXION_S,
            max_delay=ESPERA_MAXIMA_RECONEXION_S,
        )
        self._conectado = threading.Event()

    # --- Avisos de paho-mqtt -----------------------------------------------

    def _al_conectar(self, cliente, datos, indicadores, codigo,
                     propiedades) -> None:
        """Al conectarse (también al reconectarse), se suscribe."""
        if codigo.is_failure:
            registro.error("Mosquitto rechazó la conexión: %s", codigo)
            return
        cliente.subscribe(self._tema_estaciones, qos=CALIDAD_SERVICIO)
        registro.info(
            "Conectado a Mosquitto en %s:%d y suscrito a %s",
            SERVIDOR_MQTT, PUERTO_MQTT, self._tema_estaciones,
        )
        self._conectado.set()

    def _al_desconectar(self, cliente, datos, indicadores, codigo,
                        propiedades) -> None:
        """Avisa si se pierde la conexión; paho-mqtt reintenta solo."""
        self._conectado.clear()
        if codigo.is_failure:
            registro.warning(
                "Se ha perdido la conexión con Mosquitto (%s). "
                "Reintentando…", codigo,
            )

    def _al_recibir(self, cliente, datos, mensaje) -> None:
        """Pasa cada mensaje al receptor y deja en la cola las horas."""
        texto = mensaje.payload.decode("utf-8", errors="replace")
        for hora in self._receptor.procesar_mensaje(texto):
            self._horas_completas.put(hora)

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

    def publicar(self, tema: str, texto: str) -> None:
        """Publica un mensaje, con calidad de servicio 1."""
        self._cliente.publish(tema, texto, qos=CALIDAD_SERVICIO)

    def desconectar(self) -> None:
        """Se desconecta de Mosquitto."""
        self._cliente.disconnect()
        self._cliente.loop_stop()
        registro.info("Desconectado de Mosquitto")

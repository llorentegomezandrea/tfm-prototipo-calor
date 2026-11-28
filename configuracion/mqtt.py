"""
Configuración de MQTT.

Contiene:

- La dirección y el puerto de Mosquitto.
- La aplicación de ChirpStack a la que pertenecen las estaciones.
- Los temas MQTT de las estaciones y de las cámaras.
- Cómo se envían los mensajes: calidad de servicio, reconexión y
  velocidad de la simulación.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

__author__ = "Andrea Llorente Gómez"


# =============================================================================
# Conexión con Mosquitto (paso 1 del prototipo)
# =============================================================================

# Mosquitto corre en un contenedor Docker. En el Mac se accede por el
# puerto 1884, porque el 1883 lo usa ThingsBoard.
SERVIDOR_MQTT: str = "localhost"
PUERTO_MQTT: int = 1884


# =============================================================================
# Aplicación de ChirpStack
# =============================================================================

# En el diseño, ChirpStack asigna este identificador al crear la
# aplicación de las estaciones. En el prototipo no hay ChirpStack, así que
# es un valor fijo inventado con el mismo formato.
ID_APLICACION_CHIRPSTACK: str = "fb55c19f-18b2-4409-b803-9f6e01395611"
NOMBRE_APLICACION_CHIRPSTACK: str = "Estaciones WBGT"


# =============================================================================
# Temas MQTT (paso 2 del prototipo)
# =============================================================================

# Plantillas de los temas. Los huecos entre llaves se rellenan con los
# datos de cada mensaje.
#
# Las estaciones usan el mismo tema que ChirpStack v4 para los mensajes de
# subida, p. ej.,
# «application/fb55c19f-…/device/0000000000000102/event/up».
TEMA_ESTACIONES: str = (
    "application/{id_aplicacion}/device/{dev_eui}/event/up"
)

# Las cámaras usan un tema propio por cámara, p. ej.,
# «camaras/Z1-CAM1/recuento».
TEMA_CAMARAS: str = "camaras/{camara}/recuento"


# =============================================================================
# Envío de los mensajes
# =============================================================================

# Nombre con el que el simulador se identifica ante Mosquitto.
ID_CLIENTE_MQTT: str = "simulador-tfm-calor"

# Calidad de servicio (QoS) 1: Mosquitto confirma cada mensaje y, si la
# confirmación no llega, el mensaje se reenvía.
CALIDAD_SERVICIO: int = 1

# Segundos que se espera la conexión con Mosquitto al empezar.
TIEMPO_MAXIMO_CONEXION_S: int = 10

# Segundos que se espera, después de que Mosquitto confirme el último
# mensaje, antes de desconectarse. Es un margen para que Mosquitto termine
# de repartir los últimos mensajes a quien esté suscrito: en las pruebas,
# sin él, se perdían los mensajes del último instante.
ESPERA_ANTES_DE_DESCONECTAR_S: float = 2.0

# Si se pierde la conexión, se reintenta tras 1 s, y cada vez se espera
# el doble, hasta un máximo de 30 s.
ESPERA_MINIMA_RECONEXION_S: int = 1
ESPERA_MAXIMA_RECONEXION_S: int = 30

# Cuántas veces más rápido que en la realidad pasa el tiempo simulado.
# Con 60, un minuto simulado dura un segundo real, y la simulación entera
# (unos 4 días), unos 100 minutos.
VELOCIDAD_POR_DEFECTO: int = 60

# Velocidad máxima, para no enviar miles de mensajes por segundo y
# saturar Mosquitto o ThingsBoard. Con 600, la simulación entera dura
# unos 10 minutos.
VELOCIDAD_MAXIMA: int = 600

"""
Envío de los mensajes a Mosquitto.

Convierte las medidas y los recuentos en mensajes MQTT y los publica en
Mosquitto, como harían ChirpStack y las cámaras. Contiene:

- mensaje_mqtt.py, con la ficha común de los mensajes.
- creacion_mensajes_estaciones.py, con los mensajes de cada equipo de las
  estaciones, en el formato de ChirpStack.
- creacion_mensajes_camaras.py, con los mensajes de las cámaras.
- conexion_mosquitto.py, que se conecta, publica y se desconecta.
- envio_a_velocidad_simulada.py, que envía los mensajes en orden y al
  ritmo elegido.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

__author__ = "Andrea Llorente Gómez"

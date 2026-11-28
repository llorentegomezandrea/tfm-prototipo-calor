"""
Paquete del simulador de estaciones WBGT y cámaras.

Genera las medidas de las ocho estaciones WBGT y las 20 cámaras del
recinto. Después las publica en Mosquitto, como harían ChirpStack y las
cámaras reales. Contiene:

- ejecutar_simulacion.py, el programa principal.
- datos_meteorologicos/, de dónde sale el tiempo.
- herramientas_tiempo/, cálculos generales con horas e instantes.
- estaciones_wbgt/, todo lo de las estaciones.
- camaras/, todo lo de las cámaras.
- envio_mqtt/, los mensajes y su envío a Mosquitto.
- terminal/, lo que se ve en la pantalla.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

__author__ = "Andrea Llorente Gómez"

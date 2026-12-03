"""
Ciclo de cada hora del programa de previsión.

Cada vez que llegan las medidas de las estaciones de una hora en punto, el
programa de previsión hace un ciclo (apartado 4.2.4.2 del TFM). Contiene:

- recepcion_medidas_estaciones.py, con la lectura de los mensajes de las
  estaciones y el aviso de cada hora en punto completa.
- conexion_mosquitto_prevision.py, con la conexión con Mosquitto para
  recibir las medidas y publicar la previsión.
- correccion_con_lo_medido.py, con la corrección de cada hora.
- densidad_prevista.py, con la densidad estimada con el horario.
- nivel_previsto.py, con el nivel de cada hora según la Tabla 3.
- deteccion_fallos.py, con la comparación entre zonas para detectar una
  estación que falla o una previsión menos fiable.
- reentrenamiento_nocturno.py, con el reentrenamiento de cada noche.
- publicacion_prevision.py, con el mensaje de la previsión y el registro
  de todo lo previsto en un CSV.
- ciclo_de_cada_hora.py, que junta los pasos anteriores en orden.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

__author__ = "Andrea Llorente Gómez"

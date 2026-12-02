"""
Configuración de ThingsBoard.

Lo que se configura en ThingsBoard, guardado en el repositorio. Contiene:

- README.md, con la configuración que se hace en la interfaz web.
- conversores/, con el código de los conversores de la integración MQTT.
- campos_calculados/, con el código de los campos calculados de las
  cámaras y de las zonas.
- paneles/, con el panel del director (JSON para importar) y la imagen
  de su plano.
- cliente_api_thingsboard.py, que hace las peticiones a la API REST.
- configuracion_zonas.py, que crea las zonas, sus relaciones y sus
  atributos.
- borrado_datos_simulados.py, que borra los datos simulados para repetir
  una simulación.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

__author__ = "Andrea Llorente Gómez"

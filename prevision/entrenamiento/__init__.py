"""
Entrenamiento del modelo de previsión.

Prepara los datos con los que aprende el modelo de cada zona y lo entrena
(apartado 4.2.4.2 del TFM). Contiene:

- wbgt_medido_por_hora.py, con el WBGT medido de cada hora en cada zona,
  la media de las medidas de esa hora, igual que en ThingsBoard.
- wbgt_medido_montaje.py, con las medidas simuladas de las estaciones
  durante los días de montaje.
- parejas_prevision.py, con las parejas de cada hora (previsión y WBGT
  medido) y sus archivos CSV, uno por zona.
- modelo_regresion_zona.py, con el modelo de regresión lineal múltiple de
  cada zona, su error y su archivo JSON.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

__author__ = "Andrea Llorente Gómez"

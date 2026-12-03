"""
Programa de previsión del nivel de alerta (versión 2).

Calcula el WBGT y el nivel de alerta previstos de cada zona para las
24 horas siguientes (apartado 4.2.4.2 del TFM). Contiene:

- entrenar_modelo_inicial.py, el programa que entrena el primer modelo de
  cada zona con los días de montaje.
- datos_prevision/, con la descarga de la previsión de Open-Meteo hecha el
  día anterior.
- entrenamiento/, con el WBGT medido de cada hora, las parejas de
  previsión y WBGT medido, y el modelo de regresión de cada zona.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

__author__ = "Andrea Llorente Gómez"

"""
Análisis de las alarmas de una simulación completa (versión 3).

Trabaja con los datos que guarda ThingsBoard en las zonas y en el activo
«Recinto», para el apartado 4.3.5 del TFM. Contiene:

- periodo_festival.py, con la hora de inicio y de fin del festival
  simulado.
- estados_alarmas.py, que reproduce cuándo está encendida cada alarma de
  nivel, con histéresis y sin ella.
- lectura_series_zonas.py, que lee el CSV con los datos descargados de
  ThingsBoard.
- grafico_cronograma_alarmas.py, con las alarmas encendidas en cada zona
  durante todo el festival.
- grafico_ejemplo_histeresis.py, con un ejemplo real de la histéresis.

Los gráficos usan el estilo de los de la previsión
(prevision/analisis/estilo_graficos_prevision.py).

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

__author__ = "Andrea Llorente Gómez"

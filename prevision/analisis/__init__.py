"""
Análisis de los resultados de la previsión.

Compara lo previsto con lo medido en una simulación completa, para el
apartado 4.3.5 del TFM. Contiene:

- lectura_previsiones_emitidas.py, que lee el CSV de lo previsto y añade a
  cada previsión el WBGT que se midió después.
- calculo_errores_prevision.py, con los errores y los aciertos de nivel.
- tablas_resultados_prevision.py, que guarda cada resultado en un CSV.
- estilo_graficos_prevision.py, con el tamaño, los colores y el título
  comunes de los gráficos.
- graficos_resultados_prevision.py, con los gráficos generales (las ocho
  zonas juntas).
- graficos_por_zona_prevision.py, con el WBGT medido y previsto de cada
  zona.
- diferencias_medido_formula.py, que saca del CSV la diferencia entre lo
  medido y la fórmula con la que se detectan los fallos (versión 3).
- grafico_deteccion_fallos.py, con los avisos de «previsión menos
  fiable» y de «posible fallo de estación» de todo el festival.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

__author__ = "Andrea Llorente Gómez"

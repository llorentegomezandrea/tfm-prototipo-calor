"""
Configuración del modelo de Liljegren.

Contiene los parámetros fijos que necesita el modelo de Liljegren, que
calcula la temperatura húmeda natural y la de globo a partir de los datos
meteorológicos. El modelo se aplica con la biblioteca lwbgt.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

__author__ = "Andrea Llorente Gómez"


# =============================================================================
# Parámetros del modelo
# =============================================================================

# Tipo de terreno: 0 es terreno abierto y 1, ciudad con edificios. Las
# estaciones están en la explanada del recinto, sin edificios alrededor
# que frenen el viento, así que se usa terreno abierto.
TERRENO_URBANO: int = 0

# Altura a la que se mide el viento en los datos meteorológicos, en m.
# El modelo la usa para calcular el viento a la altura del sensor.
ALTURA_MEDIDA_VIENTO_M: float = 10.0

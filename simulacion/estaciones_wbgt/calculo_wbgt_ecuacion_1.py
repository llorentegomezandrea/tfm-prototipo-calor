"""
Cálculo del WBGT al aire libre con la ecuación (1) del TFM.

Es la ecuación de la norma UNE-EN ISO 7243 para el WBGT al sol:

    WBGT = 0,7 × THN + 0,2 × TG + 0,1 × TA

En el prototipo solo se usa para comprobar resultados. En el sistema, el
WBGT lo calcula ThingsBoard a partir de lo que envían las estaciones.

Ejemplo: con THN 20,74 °C, TG 53,36 °C y TA 37,0 °C da 28,89 °C.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

__author__ = "Andrea Llorente Gómez"


# =============================================================================
# Pesos de la ecuación (1)
# =============================================================================

PESO_TEMPERATURA_HUMEDA: float = 0.7
PESO_GLOBO: float = 0.2
PESO_AIRE: float = 0.1


# =============================================================================
# Cálculo
# =============================================================================

def calcular_wbgt_ecuacion_1(
    temperatura_humeda_natural_c: float,
    temperatura_globo_c: float,
    temperatura_aire_c: float,
) -> float:
    """Calcula el WBGT al aire libre, en °C, con la ecuación (1)."""
    return (
        PESO_TEMPERATURA_HUMEDA * temperatura_humeda_natural_c
        + PESO_GLOBO * temperatura_globo_c
        + PESO_AIRE * temperatura_aire_c
    )

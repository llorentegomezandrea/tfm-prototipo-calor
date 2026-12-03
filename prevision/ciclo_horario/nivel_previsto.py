"""
Nivel de alerta previsto de cada hora.

El programa calcula el nivel de cada hora igual que el actual (apartado
4.2.4.2 del TFM): según la Tabla 3 con el WBGT, y un nivel más si la
densidad es alta, hasta el rojo (apartado 4.1.2). Es la misma regla que el
campo calculado «Nivel de alerta actual» de ThingsBoard. Contiene:

- El código del nivel (0 verde, 1 amarillo, 2 naranja, 3 rojo).
- El nombre del nivel.

Ejemplo: con 26,4 °C el nivel es amarillo (código 1); si además la
densidad prevista es de 3,5 personas/m², sube a naranja (código 2).

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

from configuracion.camaras import DENSIDAD_ALTA
from configuracion.prevision import DECIMALES_WBGT, NIVELES, UMBRALES_WBGT_C

__author__ = "Andrea Llorente Gómez"

# Código del nivel más alto (rojo).
NIVEL_MAXIMO: int = len(NIVELES) - 1


def calcular_nivel_codigo(wbgt_c: float, densidad: float) -> int:
    """Código del nivel con un WBGT y una densidad.

    Args:
        wbgt_c: WBGT, en °C. Se redondea a 2 decimales antes de comparar,
            como en ThingsBoard.
        densidad: densidad, en personas/m².

    Returns:
        0 verde, 1 amarillo, 2 naranja o 3 rojo.
    """
    wbgt = round(wbgt_c, DECIMALES_WBGT)
    codigo = sum(1 for umbral in UMBRALES_WBGT_C if wbgt >= umbral)
    if densidad >= DENSIDAD_ALTA:
        codigo = min(codigo + 1, NIVEL_MAXIMO)
    return codigo


def nombre_nivel(codigo: int) -> str:
    """Nombre del nivel, p. ej., «Amarillo»."""
    return NIVELES[codigo]

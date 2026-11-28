"""
Generación de instantes separados por un intervalo.

Crea la lista de instantes en los que el simulador genera datos, desde un
inicio hasta un fin y separados siempre por el mismo intervalo.

Ejemplo: de las 00:00 a las 00:30 cada 10 minutos da 00:00, 00:10, 00:20
y 00:30.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

from datetime import datetime, timedelta

__author__ = "Andrea Llorente Gómez"


# =============================================================================
# Generación
# =============================================================================

def generar_instantes(
    inicio: datetime, fin: datetime, intervalo: timedelta,
) -> list[datetime]:
    """Genera los instantes entre el inicio y el fin, ambos incluidos.

    Args:
        inicio: primer instante.
        fin: último instante posible.
        intervalo: tiempo entre dos instantes seguidos.

    Returns:
        La lista de instantes, ordenada de menor a mayor.
    """
    instantes = []
    instante = inicio
    while instante <= fin:
        instantes.append(instante)
        instante += intervalo
    return instantes

"""
Generación de instantes separados por un intervalo.

Crea la lista de instantes en los que el simulador genera datos. Contiene:

- La lista de instantes entre un inicio y un fin, separados siempre por el
  mismo intervalo.
- La lista de instantes de toda la simulación, del 08/07/2026 a las 00:00
  al 12/07/2026 a las 03:00, con el intervalo que se pida.

Ejemplo: de las 00:00 a las 00:30 cada 10 minutos da 00:00, 00:10, 00:20
y 00:30.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from configuracion.escenario import (
    FECHA_FIN,
    FECHA_INICIO,
    HORA_FIN_SIMULACION,
)
from configuracion.recinto import ZONA_HORARIA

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


# =============================================================================
# Instantes de toda la simulación
# =============================================================================

def instantes_de_la_simulacion(intervalo: timedelta) -> list[datetime]:
    """Genera los instantes de toda la simulación, en hora de Madrid.

    Van desde las 00:00 del primer día simulado hasta la hora de fin del
    día siguiente al último, ambos incluidos.

    Args:
        intervalo: tiempo entre dos instantes seguidos, p. ej., 10 minutos
            para las estaciones o 1 minuto para las cámaras.
    """
    zona = ZoneInfo(ZONA_HORARIA)
    inicio = datetime.combine(FECHA_INICIO, time(0, 0), zona)
    fin = datetime.combine(
        FECHA_FIN + timedelta(days=1), HORA_FIN_SIMULACION, zona,
    )
    return generar_instantes(inicio, fin, intervalo)

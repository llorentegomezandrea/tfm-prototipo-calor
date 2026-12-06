"""
Periodo del festival simulado.

La simulación empieza a las 00:00 del primer día del festival y termina a
las 03:00 del día siguiente al último (configuracion/escenario.py). Los
programas que leen datos de ThingsBoard piden los de ese periodo.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from configuracion.escenario import (
    FECHA_FIN,
    FECHA_INICIO,
    HORA_FIN_SIMULACION,
)
from configuracion.recinto import ZONA_HORARIA

__author__ = "Andrea Llorente Gómez"

MILISEGUNDOS_POR_SEGUNDO: int = 1000


def inicio_y_fin_festival() -> tuple[datetime, datetime]:
    """Primera y última hora de la simulación, en hora de Madrid."""
    zona_horaria = ZoneInfo(ZONA_HORARIA)
    inicio = datetime.combine(
        FECHA_INICIO, datetime.min.time(), zona_horaria,
    )
    fin = datetime.combine(
        FECHA_FIN + timedelta(days=1), HORA_FIN_SIMULACION, zona_horaria,
    )
    return inicio, fin


def en_milisegundos(hora: datetime) -> int:
    """Hora en milisegundos desde 1970, como la pide ThingsBoard."""
    return int(hora.timestamp() * MILISEGUNDOS_POR_SEGUNDO)

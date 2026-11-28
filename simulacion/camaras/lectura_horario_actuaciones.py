"""
Lectura del horario de actuaciones del Mad Cool de 2026.

Lee el archivo datos/horario_actuaciones_mad_cool_2026.csv, con una fila
por concierto, y convierte cada fila en una ficha con su inicio y su fin
como fechas y horas de Madrid.

Los conciertos que empiezan o terminan después de medianoche pertenecen
al día del festival en que empezó la jornada. Por ejemplo, Florence + The
Machine toca el jueves 9 a las 00:30, que en el calendario son las 00:30
del viernes 10.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import csv
import logging
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from configuracion.recinto import ZONA_HORARIA

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger(__name__)


# =============================================================================
# Archivo del horario
# =============================================================================

# Raíz del repositorio, dos carpetas por encima de la de este archivo.
RAIZ_REPOSITORIO: Path = Path(__file__).resolve().parents[2]

RUTA_HORARIO: Path = (
    RAIZ_REPOSITORIO / "datos" / "horario_actuaciones_mad_cool_2026.csv"
)

# Las horas anteriores a esta son de madrugada, es decir, del día de
# calendario siguiente al de la jornada del festival.
HORA_LIMITE_MADRUGADA: time = time(12, 0)


# =============================================================================
# Ficha de un concierto
# =============================================================================

@dataclass(frozen=True)
class Concierto:
    """Un concierto del horario.

    Atributos:
        dia: día de la jornada del festival, aunque acabe de madrugada.
        escenario: número del escenario, del 1 al 5.
        artista: nombre del artista.
        inicio: fecha y hora de inicio, en hora de Madrid.
        fin: fecha y hora de fin, en hora de Madrid.
    """

    dia: date
    escenario: int
    artista: str
    inicio: datetime
    fin: datetime


# =============================================================================
# Lectura
# =============================================================================

def convertir_hora(dia: date, texto: str) -> datetime:
    """Convierte una hora del horario en fecha y hora de Madrid.

    Por ejemplo, para el día 09/07/2026, «22:45» son las 22:45 del 9 y
    «00:30» son las 00:30 del 10.
    """
    hora = time.fromisoformat(texto)
    dia_calendario = dia
    if hora < HORA_LIMITE_MADRUGADA:
        dia_calendario = dia + timedelta(days=1)
    return datetime.combine(dia_calendario, hora, ZoneInfo(ZONA_HORARIA))


def leer_horario_actuaciones() -> list[Concierto]:
    """Lee el horario de actuaciones y devuelve una ficha por concierto."""
    with RUTA_HORARIO.open(encoding="utf-8", newline="") as archivo:
        filas = list(csv.DictReader(archivo))

    conciertos = []
    for fila in filas:
        dia = date.fromisoformat(fila["dia"])
        conciertos.append(Concierto(
            dia=dia,
            escenario=int(fila["escenario"]),
            artista=fila["artista"],
            inicio=convertir_hora(dia, fila["inicio"]),
            fin=convertir_hora(dia, fila["fin"]),
        ))

    registro.info(
        "Horario leído de %s: %d conciertos en %d días",
        RUTA_HORARIO.relative_to(RAIZ_REPOSITORIO),
        len(conciertos),
        len({concierto.dia for concierto in conciertos}),
    )
    for concierto in conciertos:
        registro.debug(
            "Escenario %d  %s – %s  %s",
            concierto.escenario,
            concierto.inicio.strftime("%d/%m/%Y %H:%M"),
            concierto.fin.strftime("%d/%m/%Y %H:%M"),
            concierto.artista,
        )
    return conciertos

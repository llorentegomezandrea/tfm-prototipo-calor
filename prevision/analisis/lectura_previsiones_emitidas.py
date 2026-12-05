"""
Lectura de lo previsto en una simulación y de lo medido después.

Lee el CSV que guarda el programa de previsión
(registros/previsiones_emitidas_<fecha>.csv) y prepara cada previsión para
compararla con lo que pasó. Contiene:

- La ficha de una previsión evaluada.
- La lectura del CSV y la búsqueda del WBGT medido en la hora prevista.

El WBGT medido de una hora está en el propio CSV: es el «WBGT medido» del
cálculo que se hace a esa hora (la media de la hora que termina en ella).
Ejemplo: lo previsto el 08/07 a las 12:00 para las 13:00 se compara con
el WBGT medido que tiene el cálculo de las 13:00.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import csv
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from configuracion.prevision import HORA_REENTRENAMIENTO
from configuracion.recinto import ZONA_HORARIA

__author__ = "Andrea Llorente Gómez"


# =============================================================================
# Constantes
# =============================================================================

# Formato de las horas en el CSV, p. ej., «08/07/2026 13:00».
FORMATO_HORA_CSV: str = "%d/%m/%Y %H:%M"

# Texto con el que el CSV guarda un valor verdadero.
TEXTO_VERDADERO: str = "True"

# Los cálculos de cada día, desde las 05:00 hasta las 04:00 del día
# siguiente, usan el modelo reentrenado ese día a las 05:00.
DESFASE_MODELO: timedelta = timedelta(
    hours=HORA_REENTRENAMIENTO.hour, minutes=HORA_REENTRENAMIENTO.minute,
)


# =============================================================================
# Ficha de una previsión evaluada
# =============================================================================

@dataclass(frozen=True)
class PrevisionEvaluada:
    """Una previsión de una zona para una hora, con lo que se midió después.

    Atributos:
        zona: código de la zona, p. ej., «Z1».
        hora_calculo: hora a la que se hizo la previsión.
        hora_prevista: hora para la que se prevé.
        horizonte: horas de antelación (de 1 a 24).
        wbgt_formula_c: WBGT de la fórmula del modelo, sin corrección.
        wbgt_previsto_c: WBGT previsto, con la corrección de cada hora.
        wbgt_persistencia_c: WBGT medido a la hora del cálculo. Es la
            previsión más simple posible («seguirá igual que ahora») y
            sirve de referencia para ver si el modelo aporta algo.
        wbgt_medido_c: WBGT medido en la hora prevista.
        menos_fiable: si el cálculo avisó de «previsión menos fiable».
        dia_modelo: día del reentrenamiento del modelo usado, o None si es
            el modelo inicial (el de los días de montaje).
    """

    zona: str
    hora_calculo: datetime
    hora_prevista: datetime
    horizonte: int
    wbgt_formula_c: float
    wbgt_previsto_c: float
    wbgt_persistencia_c: float | None
    wbgt_medido_c: float
    menos_fiable: bool
    dia_modelo: date | None


# =============================================================================
# Lectura
# =============================================================================

def leer_filas(ruta: Path) -> list[dict[str, str]]:
    """Lee todas las filas del CSV de lo previsto."""
    with ruta.open(encoding="utf-8", newline="") as archivo:
        return list(csv.DictReader(archivo))


def leer_hora(texto: str) -> datetime:
    """Convierte una hora del CSV (hora de Madrid) en fecha y hora."""
    return datetime.strptime(texto, FORMATO_HORA_CSV).replace(
        tzinfo=ZoneInfo(ZONA_HORARIA),
    )


def wbgt_medido_por_zona_y_hora(
    filas: list[dict[str, str]],
) -> dict[tuple[str, datetime], float]:
    """Saca el WBGT medido de cada zona en cada hora de cálculo."""
    medidos = {}
    for fila in filas:
        if fila["wbgt_medido_calculo"]:
            clave = (fila["zona"], leer_hora(fila["hora_calculo"]))
            medidos[clave] = float(fila["wbgt_medido_calculo"])
    return medidos


def dia_del_modelo(hora_calculo: datetime, primer_dia: date) -> date | None:
    """Día del reentrenamiento del modelo usado en un cálculo.

    Returns:
        None si el cálculo es anterior al primer reentrenamiento.
    """
    dia = (hora_calculo - DESFASE_MODELO).date()
    return dia if dia >= primer_dia else None


def leer_previsiones_evaluadas(ruta: Path) -> list[PrevisionEvaluada]:
    """Lee lo previsto y le añade lo medido en cada hora prevista.

    Solo devuelve las previsiones de horas en las que hay WBGT medido (las
    horas posteriores al final de la simulación se quedan fuera).
    """
    filas = leer_filas(ruta)
    medidos = wbgt_medido_por_zona_y_hora(filas)
    primer_dia = min(leer_hora(fila["hora_calculo"]) for fila in filas).date()
    previsiones = []
    for fila in filas:
        zona = fila["zona"]
        hora_calculo = leer_hora(fila["hora_calculo"])
        hora_prevista = leer_hora(fila["hora_prevista"])
        medido = medidos.get((zona, hora_prevista))
        if medido is None:
            continue
        previsiones.append(PrevisionEvaluada(
            zona=zona,
            hora_calculo=hora_calculo,
            hora_prevista=hora_prevista,
            horizonte=int(fila["horizonte"]),
            wbgt_formula_c=float(fila["wbgt_formula"]),
            wbgt_previsto_c=float(fila["wbgt_previsto"]),
            wbgt_persistencia_c=medidos.get((zona, hora_calculo)),
            wbgt_medido_c=medido,
            menos_fiable=fila["prevision_menos_fiable"] == TEXTO_VERDADERO,
            dia_modelo=dia_del_modelo(hora_calculo, primer_dia),
        ))
    return previsiones

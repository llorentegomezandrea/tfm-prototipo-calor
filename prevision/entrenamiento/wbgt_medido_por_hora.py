"""
WBGT medido de cada hora en cada zona.

La estación WBGT de cada zona envía una medida cada 10 minutos. Para
compararla con la previsión, que es una por hora, hace falta un solo valor
por hora: la media de las medidas de la hora que termina a esa hora. Es la
misma media de la última hora con la que ThingsBoard calcula el nivel
actual (apartado 4.1.1 del TFM). Contiene:

- La ficha con el WBGT de una medida.
- El cálculo de la media de cada hora en cada zona.

Ejemplo: el WBGT medido «de las 16:00» es la media de las medidas de las
15:10, 15:20, 15:30, 15:40, 15:50 y 16:00. Se empareja con la previsión
para las 16:00, cuya radiación es también la media de 15:00 a 16:00.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import logging
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger(__name__)


# =============================================================================
# Constantes
# =============================================================================

# Duración del periodo de la media, como en ThingsBoard.
UNA_HORA: timedelta = timedelta(hours=1)

# Medidas que debe tener una hora para calcular su media. Con una medida
# cada 10 minutos son 6; se admite que falten 2. Si faltan 3, ThingsBoard
# ya marca la estación como inactiva (30 minutos sin datos, apartado
# 4.2.4.2), y esa hora no se usa para aprender.
MEDIDAS_MINIMAS_POR_HORA: int = 4

# Decimales del WBGT medio, los mismos que en ThingsBoard.
DECIMALES_WBGT: int = 2


# =============================================================================
# Ficha de una medida
# =============================================================================

@dataclass(frozen=True)
class MedidaWbgt:
    """WBGT de una estación en un instante.

    Atributos:
        codigo_zona: código de la zona, de «Z1» a «Z8».
        hora: instante de la medida, en hora local.
        wbgt_c: WBGT calculado con la ecuación (1), en °C.
    """

    codigo_zona: str
    hora: datetime
    wbgt_c: float


# =============================================================================
# Media de cada hora
# =============================================================================

def hora_de_la_media(instante: datetime) -> datetime:
    """Devuelve la hora en punto a la que pertenece una medida.

    Una medida pertenece a la hora que termina en la siguiente hora en
    punto, o en ella misma si ya es en punto. Por ejemplo, las de las
    15:10 y las 16:00 pertenecen a la de las 16:00.
    """
    en_punto = instante.replace(minute=0, second=0, microsecond=0)
    return en_punto if en_punto == instante else en_punto + UNA_HORA


def calcular_wbgt_medio_por_hora(
    medidas: list[MedidaWbgt],
) -> dict[str, dict[datetime, float]]:
    """Calcula el WBGT medido de cada hora en cada zona.

    Args:
        medidas: el WBGT de cada medida de las estaciones.

    Returns:
        Para cada zona, el WBGT medio de cada hora, con la hora en punto
        como clave. Las horas con menos medidas de las necesarias no se
        incluyen.
    """
    grupos: dict[str, dict[datetime, list[float]]] = defaultdict(
        lambda: defaultdict(list),
    )
    for medida in medidas:
        hora = hora_de_la_media(medida.hora)
        grupos[medida.codigo_zona][hora].append(medida.wbgt_c)

    resultado: dict[str, dict[datetime, float]] = {}
    for codigo_zona, horas in grupos.items():
        resultado[codigo_zona] = {}
        incompletas = 0
        for hora, valores in sorted(horas.items()):
            if len(valores) < MEDIDAS_MINIMAS_POR_HORA:
                incompletas += 1
                continue
            media = sum(valores) / len(valores)
            resultado[codigo_zona][hora] = round(media, DECIMALES_WBGT)
        if incompletas:
            registro.debug(
                "%s: %d horas con menos de %d medidas, descartadas",
                codigo_zona, incompletas, MEDIDAS_MINIMAS_POR_HORA,
            )
    return resultado

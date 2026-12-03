"""
Descarga de la previsión meteorológica hecha el día anterior.

Obtiene, para cada hora del montaje y del festival, lo que Open-Meteo
preveía para esa hora 24 horas antes. Es la previsión que el modo
escenario usa en lugar de la de AEMET (apartado 3.3 del TFM): la de AEMET
no se guarda, así que no se puede saber qué preveía en julio de 2026.
Contiene:

- La descarga de la API de previsiones anteriores de Open-Meteo
  («Previous Runs»), con las variables terminadas en «_previous_day1».
- Una copia local en la carpeta «datos», para no depender de internet y
  para que el entrenamiento dé siempre el mismo resultado.
- La lectura de la previsión de cada hora, en hora de Madrid.

Ejemplo: la temperatura de las 16:00 del 02/07/2026 es la que Open-Meteo
preveía para esa hora el 01/07/2026 a las 16:00.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import logging
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path

import requests

from configuracion.escenario import FECHA_FIN, FECHA_INICIO_MONTAJE
from configuracion.recinto import LATITUD_RECINTO, LONGITUD_RECINTO
from simulacion.datos_meteorologicos.descarga_open_meteo import (
    DIA_DE_MARGEN,
    FORMATO_HORAS,
    RAIZ_REPOSITORIO,
    TIEMPO_MAXIMO_ESPERA_S,
    VARIABLE_HUMEDAD,
    VARIABLE_RADIACION,
    VARIABLE_TEMPERATURA,
    VARIABLE_VIENTO,
    cargar_copia_local,
    guardar_copia_local,
)
from simulacion.datos_meteorologicos.preparacion_datos_meteorologicos import (
    FORMATO_FECHA_HORA,
    leer_horas,
)

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger(__name__)


# =============================================================================
# API de previsiones anteriores de Open-Meteo
# =============================================================================

# Dirección de la API. Guarda las previsiones que se hicieron cada día; la
# mayoría de los modelos, desde enero de 2024.
URL_PREVISIONES_ANTERIORES: str = (
    "https://previous-runs-api.open-meteo.com/v1/forecast"
)

# Terminación de las variables para pedir el valor previsto 24 horas antes
# de cada hora («previous_day1»).
SUFIJO_DIA_ANTERIOR: str = "_previous_day1"

# Variables de la previsión: las mismas que usa el modelo de previsión, que
# son las del apartado 4.2.4.2 (temperatura, humedad y viento de AEMET, y
# radiación solar de Open-Meteo). La presión no se usa.
VARIABLES_PREVISION: tuple[str, ...] = (
    VARIABLE_TEMPERATURA,
    VARIABLE_HUMEDAD,
    VARIABLE_VIENTO,
    VARIABLE_RADIACION,
)

# El programa de previsión calcula hasta 24 horas por delante. La última
# hora del festival es a las 03:00 del día siguiente al último, así que
# hace falta la previsión hasta dos días después del último día.
DIAS_DESPUES_DEL_FESTIVAL: timedelta = timedelta(days=2)


# =============================================================================
# Copia local
# =============================================================================

RUTA_COPIA_LOCAL_PREVISIONES: Path = (
    RAIZ_REPOSITORIO / "datos" / "previsiones_dia_anterior_mad_cool_2026.json"
)


# =============================================================================
# Ficha de la previsión de una hora
# =============================================================================

@dataclass(frozen=True)
class PrevisionHora:
    """Previsión meteorológica para una hora, hecha el día anterior.

    Atributos:
        hora: hora para la que se hizo la previsión, en hora local.
        temperatura_aire_c: temperatura del aire a 2 m, en °C.
        humedad_relativa_pct: humedad relativa a 2 m, en %.
        velocidad_viento_m_s: velocidad del viento a 10 m, en m/s.
        radiacion_solar_w_m2: radiación solar media de la hora anterior,
            en W/m². Por ejemplo, la de las 16:00 es la media de 15:00 a
            16:00.
    """

    hora: datetime
    temperatura_aire_c: float
    humedad_relativa_pct: float
    velocidad_viento_m_s: float
    radiacion_solar_w_m2: float


# =============================================================================
# Descarga
# =============================================================================

def descargar_previsiones(inicio: date, fin: date) -> dict:
    """Descarga de Open-Meteo la previsión del día anterior de cada hora.

    Args:
        inicio: primer día que se descarga.
        fin: último día que se descarga, incluido.

    Returns:
        La respuesta de Open-Meteo, tal como llega.
    """
    variables = [variable + SUFIJO_DIA_ANTERIOR
                 for variable in VARIABLES_PREVISION]
    parametros = {
        "latitude": LATITUD_RECINTO,
        "longitude": LONGITUD_RECINTO,
        "start_date": inicio.isoformat(),
        "end_date": fin.isoformat(),
        "hourly": ",".join(variables),
        "wind_speed_unit": "ms",
        "timeformat": FORMATO_HORAS,
    }
    registro.info(
        "Descargando de Open-Meteo la previsión del día anterior, del %s "
        "al %s", inicio, fin,
    )
    respuesta = requests.get(
        URL_PREVISIONES_ANTERIORES,
        params=parametros,
        timeout=TIEMPO_MAXIMO_ESPERA_S,
    )
    registro.debug("Dirección pedida: %s", respuesta.url)
    respuesta.raise_for_status()
    return respuesta.json()


def obtener_previsiones(forzar_descarga: bool = False) -> dict:
    """Devuelve la previsión del día anterior, de la copia o de Open-Meteo.

    Cubre del primer día de montaje a dos días después del último día del
    festival, con un día de margen por cada lado, como los datos
    históricos del simulador.

    Args:
        forzar_descarga: si es True, descarga aunque exista la copia.

    Returns:
        La previsión, tal como la da Open-Meteo.
    """
    ruta = RUTA_COPIA_LOCAL_PREVISIONES
    if ruta.exists() and not forzar_descarga:
        return cargar_copia_local(ruta)
    datos = descargar_previsiones(
        FECHA_INICIO_MONTAJE - DIA_DE_MARGEN,
        FECHA_FIN + DIAS_DESPUES_DEL_FESTIVAL + DIA_DE_MARGEN,
    )
    guardar_copia_local(datos, ruta)
    return datos


# =============================================================================
# Lectura
# =============================================================================

def leer_previsiones(datos: dict) -> dict[datetime, PrevisionHora]:
    """Convierte la respuesta de Open-Meteo en una previsión por hora.

    Las horas a las que les falta algún valor se descartan y se avisa,
    porque el modelo necesita las cuatro variables.

    Args:
        datos: la respuesta de Open-Meteo, tal como llega.

    Returns:
        La previsión de cada hora, con la hora de Madrid como clave.
    """
    horario = datos["hourly"]
    horas = leer_horas(horario["time"])
    columnas = [horario[variable + SUFIJO_DIA_ANTERIOR]
                for variable in VARIABLES_PREVISION]

    previsiones = {}
    descartadas = []
    for posicion, hora in enumerate(horas):
        valores = [columna[posicion] for columna in columnas]
        if any(valor is None for valor in valores):
            descartadas.append(hora)
            continue
        previsiones[hora] = PrevisionHora(hora, *valores)

    if descartadas:
        registro.warning(
            "%d horas sin previsión completa, descartadas (la primera, "
            "%s)", len(descartadas),
            descartadas[0].strftime(FORMATO_FECHA_HORA),
        )
    registro.info("Previsión del día anterior de %d horas", len(previsiones))
    return previsiones

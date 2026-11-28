"""
Descarga de los datos meteorológicos de Open-Meteo.

Obtiene el tiempo que hizo cada hora en el recinto durante los días del
Mad Cool de 2026. Contiene:

- La descarga de los datos horarios de la API de datos históricos de
  Open-Meteo, con las horas en tiempo universal (UTC).
- Una copia local de esos datos en la carpeta «datos», para no depender
  de internet y para que la simulación dé siempre el mismo resultado.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import json
import logging
from datetime import date, timedelta
from pathlib import Path

import requests

from configuracion.escenario import FECHA_FIN, FECHA_INICIO
from configuracion.recinto import LATITUD_RECINTO, LONGITUD_RECINTO

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger(__name__)


# =============================================================================
# API de Open-Meteo
# =============================================================================

# Dirección de la API de datos históricos de Open-Meteo.
URL_OPEN_METEO: str = "https://archive-api.open-meteo.com/v1/archive"

# Segundos que se espera la respuesta antes de dar la descarga por fallida.
TIEMPO_MAXIMO_ESPERA_S: int = 30

# Las horas se piden como segundos desde el 1 de enero de 1970 en tiempo
# universal (formato «unixtime»), y el programa las pasa a hora de Madrid.
# Se hace así porque, al pedirlas ya en hora de Madrid, Open-Meteo aplicó
# una hora de diferencia con el tiempo universal en lugar de dos, que es
# la que corresponde en verano. Su documentación recomienda este formato
# cuando hay horario de verano.
FORMATO_HORAS: str = "unixtime"

# Nombres de las variables en Open-Meteo. Todas son horarias.
VARIABLE_TEMPERATURA: str = "temperature_2m"        # °C, a 2 m
VARIABLE_HUMEDAD: str = "relative_humidity_2m"      # %, a 2 m
VARIABLE_VIENTO: str = "wind_speed_10m"             # m/s, a 10 m
VARIABLE_RADIACION: str = "shortwave_radiation"     # W/m²
VARIABLE_PRESION: str = "surface_pressure"          # hPa

VARIABLES: tuple[str, ...] = (
    VARIABLE_TEMPERATURA,
    VARIABLE_HUMEDAD,
    VARIABLE_VIENTO,
    VARIABLE_RADIACION,
    VARIABLE_PRESION,
)


# =============================================================================
# Copia local
# =============================================================================

# Raíz del repositorio. Este archivo está en
# tfm-prototipo-calor/simulacion/datos_meteorologicos/, así que la raíz
# está dos carpetas por encima de la suya (parents[2]).
RAIZ_REPOSITORIO: Path = Path(__file__).resolve().parents[2]

# Archivo donde se guardan los datos descargados, en la carpeta «datos»
# de la raíz del repositorio.
RUTA_COPIA_LOCAL: Path = (
    RAIZ_REPOSITORIO / "datos" / "open_meteo_mad_cool_2026.json"
)


# =============================================================================
# Descarga
# =============================================================================

def descargar_datos_horarios(inicio: date, fin: date) -> dict:
    """Descarga de Open-Meteo los datos horarios del recinto.

    Args:
        inicio: primer día que se descarga.
        fin: último día que se descarga, incluido.

    Returns:
        La respuesta de Open-Meteo, tal como llega.
    """
    parametros = {
        "latitude": LATITUD_RECINTO,
        "longitude": LONGITUD_RECINTO,
        "start_date": inicio.isoformat(),
        "end_date": fin.isoformat(),
        "hourly": ",".join(VARIABLES),
        "wind_speed_unit": "ms",
        "timeformat": FORMATO_HORAS,
    }
    registro.info("Descargando de Open-Meteo del %s al %s", inicio, fin)
    respuesta = requests.get(
        URL_OPEN_METEO, params=parametros, timeout=TIEMPO_MAXIMO_ESPERA_S,
    )
    registro.debug("Dirección pedida: %s", respuesta.url)
    respuesta.raise_for_status()
    return respuesta.json()


# =============================================================================
# Copia local
# =============================================================================

def guardar_copia_local(datos: dict, ruta: Path) -> None:
    """Guarda los datos descargados en un archivo JSON."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(
        json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8",
    )
    registro.info(
        "Copia local guardada en %s", ruta.relative_to(RAIZ_REPOSITORIO),
    )


def cargar_copia_local(ruta: Path) -> dict:
    """Lee los datos guardados en la copia local."""
    registro.info(
        "Leyendo la copia local %s", ruta.relative_to(RAIZ_REPOSITORIO),
    )
    return json.loads(ruta.read_text(encoding="utf-8"))


# =============================================================================
# Obtención de los datos
# =============================================================================

def obtener_datos_horarios(forzar_descarga: bool = False) -> dict:
    """Devuelve los datos horarios, de la copia local o de Open-Meteo.

    Si ya existe la copia local, la usa. Si no existe, o si se pide
    forzar la descarga, los descarga y guarda una copia nueva.

    Se descarga un día más por cada lado. Las fechas de Open-Meteo van en
    tiempo universal, dos horas por detrás de la hora de Madrid en verano.
    Sin el día anterior faltarían las primeras horas del primer día, y sin
    el siguiente, las últimas del último.

    Args:
        forzar_descarga: si es True, descarga aunque exista la copia.

    Returns:
        Los datos horarios, tal como los da Open-Meteo.
    """
    if RUTA_COPIA_LOCAL.exists() and not forzar_descarga:
        return cargar_copia_local(RUTA_COPIA_LOCAL)

    un_dia = timedelta(days=1)
    datos = descargar_datos_horarios(FECHA_INICIO - un_dia, FECHA_FIN + un_dia)
    guardar_copia_local(datos, RUTA_COPIA_LOCAL)
    return datos

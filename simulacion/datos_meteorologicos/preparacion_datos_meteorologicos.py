"""
Preparación de los datos meteorológicos para el simulador.

Convierte los datos horarios de Open-Meteo en los datos que necesita el
simulador. Contiene:

- La ficha con el tiempo en un instante.
- La comprobación de que no falta ningún valor.
- El paso de los datos de cada hora a datos con la frecuencia de envío de
  las estaciones WBGT (cada 10 minutos).

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from configuracion.dispositivos import INTERVALO_ESTACIONES
from configuracion.escenario import FECHA_FIN, FECHA_INICIO
from configuracion.recinto import ZONA_HORARIA
from simulacion.datos_meteorologicos.descarga_open_meteo import (
    VARIABLE_HUMEDAD,
    VARIABLE_PRESION,
    VARIABLE_RADIACION,
    VARIABLE_TEMPERATURA,
    VARIABLE_VIENTO,
    VARIABLES,
)
from simulacion.herramientas_tiempo.calculo_medida_entre_horas import (
    calcular_medida_entre_horas,
)
from simulacion.herramientas_tiempo.generacion_instantes import (
    generar_instantes,
)

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger(__name__)

# Formato de fecha y hora en los mensajes, p. ej., «08/07/2026 14:00».
FORMATO_FECHA_HORA: str = "%d/%m/%Y %H:%M"


# =============================================================================
# Radiación solar
# =============================================================================

# Open-Meteo da la radiación como la media de la hora anterior. Por
# ejemplo, el valor de las 14:00 es la media de 13:00 a 14:00. Por eso
# ese valor se sitúa a mitad de esa hora, a las 13:30.
# Comprobado con los datos del 8 de julio: así, la curva de radiación
# queda centrada en el mediodía solar del recinto (hacia las 14:20).
DESFASE_RADIACION: timedelta = timedelta(minutes=30)


# =============================================================================
# Ficha del tiempo en un instante
# =============================================================================

@dataclass(frozen=True)
class DatosMeteorologicos:
    """Tiempo en el recinto en un instante concreto.

    Atributos:
        hora: instante de los datos, en hora local.
        temperatura_aire_c: temperatura del aire, en °C.
        humedad_relativa_pct: humedad relativa, en %.
        velocidad_viento_m_s: velocidad del viento a 10 m, en m/s.
        radiacion_solar_w_m2: radiación solar, en W/m².
        presion_hpa: presión atmosférica, en hPa.
    """

    hora: datetime
    temperatura_aire_c: float
    humedad_relativa_pct: float
    velocidad_viento_m_s: float
    radiacion_solar_w_m2: float
    presion_hpa: float


# =============================================================================
# Lectura y comprobación de los datos horarios
# =============================================================================

def leer_horas(segundos_desde_1970: list[int]) -> list[datetime]:
    """Convierte las horas de Open-Meteo en horas de Madrid.

    Open-Meteo da cada hora como los segundos pasados desde el 1 de enero
    de 1970 en tiempo universal. Por ejemplo, 1783512000 son las 12:00
    UTC del 8 de julio de 2026, que en Madrid son las 14:00.
    """
    zona = ZoneInfo(ZONA_HORARIA)
    return [datetime.fromtimestamp(segundos, tz=zona)
            for segundos in segundos_desde_1970]


def comprobar_valores(nombre: str, valores: list[float | None]) -> None:
    """Comprueba que a una variable no le falta ningún valor.

    Raises:
        ValueError: si falta algún valor.
    """
    if any(valor is None for valor in valores):
        raise ValueError(f"Faltan valores de {nombre} en Open-Meteo")


# =============================================================================
# Paso a la frecuencia de las estaciones
# =============================================================================

def instantes_simulados() -> list[datetime]:
    """Devuelve los instantes en los que envían datos las estaciones.

    Van desde las 00:00 del primer día simulado hasta el último instante
    del último día (las 23:50, con envíos cada 10 minutos).
    """
    zona = ZoneInfo(ZONA_HORARIA)
    inicio = datetime.combine(FECHA_INICIO, datetime.min.time(), zona)
    dia_siguiente_al_fin = datetime.combine(
        FECHA_FIN + timedelta(days=1), datetime.min.time(), zona,
    )
    fin = dia_siguiente_al_fin - INTERVALO_ESTACIONES
    return generar_instantes(inicio, fin, INTERVALO_ESTACIONES)


def preparar_datos_meteorologicos(
    datos_horarios: dict,
) -> list[DatosMeteorologicos]:
    """Pasa los datos horarios de Open-Meteo a la frecuencia de envío.

    Args:
        datos_horarios: la respuesta de Open-Meteo, tal como llega.

    Returns:
        Una ficha con el tiempo en cada instante simulado.
    """
    horario = datos_horarios["hourly"]
    for variable in VARIABLES:
        comprobar_valores(variable, horario[variable])
    registro.debug("No falta ningún valor en los datos de Open-Meteo")

    horas = leer_horas(horario["time"])
    horas_radiacion = [hora - DESFASE_RADIACION for hora in horas]

    datos = [
        DatosMeteorologicos(
            hora=instante,
            temperatura_aire_c=calcular_medida_entre_horas(
                horas, horario[VARIABLE_TEMPERATURA], instante),
            humedad_relativa_pct=calcular_medida_entre_horas(
                horas, horario[VARIABLE_HUMEDAD], instante),
            velocidad_viento_m_s=calcular_medida_entre_horas(
                horas, horario[VARIABLE_VIENTO], instante),
            radiacion_solar_w_m2=calcular_medida_entre_horas(
                horas_radiacion, horario[VARIABLE_RADIACION], instante),
            presion_hpa=calcular_medida_entre_horas(
                horas, horario[VARIABLE_PRESION], instante),
        )
        for instante in instantes_simulados()
    ]

    registro.info(
        "%d instantes, del %s al %s",
        len(datos),
        datos[0].hora.strftime(FORMATO_FECHA_HORA),
        datos[-1].hora.strftime(FORMATO_FECHA_HORA),
    )
    for dato in datos:
        registro.debug(
            "%s  aire %.1f °C  humedad %.0f %%  viento %.1f m/s  "
            "radiación %.0f W/m²  presión %.1f hPa",
            dato.hora.strftime(FORMATO_FECHA_HORA),
            dato.temperatura_aire_c,
            dato.humedad_relativa_pct,
            dato.velocidad_viento_m_s,
            dato.radiacion_solar_w_m2,
            dato.presion_hpa,
        )
    return datos

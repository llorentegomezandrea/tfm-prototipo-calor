"""
Cálculo de las temperaturas de la estación WBGT con el modelo de Liljegren.

A partir del tiempo en un instante (temperatura del aire, humedad, viento,
radiación y presión), calcula las dos temperaturas que miden los sensores
de la estación y que Open-Meteo no da:

- La temperatura húmeda natural (THN).
- La temperatura de globo (TG).

Usa el modelo de Liljegren et al. (2008) con la biblioteca lwbgt.

Ejemplo: el 08/07/2026 a las 15:00, con 37,0 °C, 14 % de humedad,
1,6 m/s de viento y 925 W/m², da THN 20,7 °C y TG 53,4 °C.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import logging
from dataclasses import dataclass
from datetime import datetime

import lwbgt

from configuracion.modelo_liljegren import (
    ALTURA_MEDIDA_VIENTO_M,
    DIFERENCIA_TEMPERATURA_VERTICAL_C,
    MINUTOS_PROMEDIO_DATOS,
    TERRENO_URBANO,
)
from configuracion.recinto import LATITUD_RECINTO, LONGITUD_RECINTO
from simulacion.datos_meteorologicos.preparacion_datos_meteorologicos import (
    FORMATO_FECHA_HORA,
    DatosMeteorologicos,
)
from simulacion.estaciones_wbgt.calculo_wbgt_ecuacion_1 import (
    calcular_wbgt_ecuacion_1,
)

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger(__name__)


# =============================================================================
# Ficha de las temperaturas calculadas
# =============================================================================

# lwbgt devuelve 0 en «status» cuando el cálculo ha ido bien.
CALCULO_CORRECTO: int = 0

# Segundos que tiene una hora, para pasar el desfase horario a horas.
SEGUNDOS_POR_HORA: int = 3600


@dataclass(frozen=True)
class TemperaturasLiljegren:
    """Temperaturas calculadas con Liljegren en un instante.

    Atributos:
        hora: instante del cálculo, en hora local.
        temperatura_humeda_natural_c: temperatura húmeda natural, en °C.
        temperatura_globo_c: temperatura de globo, en °C.
        velocidad_viento_2m_m_s: velocidad del viento a 2 m de altura,
            en m/s, que el modelo calcula a partir de la de 10 m. Es la
            que mediría el equipo meteorológico de la estación.
        wbgt_c: WBGT que calcula lwbgt, en °C. Solo se usa para comprobar
            que coincide con la ecuación (1) del TFM.
    """

    hora: datetime
    temperatura_humeda_natural_c: float
    temperatura_globo_c: float
    velocidad_viento_2m_m_s: float
    wbgt_c: float


# =============================================================================
# Cálculo en un instante
# =============================================================================

def desfase_horario_en_horas(hora: datetime) -> int:
    """Devuelve cuántas horas va la hora local por delante de UTC.

    Por ejemplo, en Madrid en verano devuelve 2.
    """
    return int(hora.utcoffset().total_seconds() // SEGUNDOS_POR_HORA)


def calcular_temperaturas_liljegren(
    dato: DatosMeteorologicos,
) -> TemperaturasLiljegren:
    """Calcula THN y TG en un instante con el modelo de Liljegren.

    Args:
        dato: el tiempo en ese instante.

    Returns:
        Las temperaturas calculadas.

    Raises:
        ValueError: si lwbgt no puede hacer el cálculo.
    """
    entrada = lwbgt.Input(
        year=dato.hora.year,
        month=dato.hora.month,
        day=dato.hora.day,
        hour=dato.hora.hour,
        minute=dato.hora.minute,
        gmt_offset_hours=desfase_horario_en_horas(dato.hora),
        averaging_minutes=MINUTOS_PROMEDIO_DATOS,
        urban=TERRENO_URBANO,
        latitude_deg_north=LATITUD_RECINTO,
        longitude_deg_east=LONGITUD_RECINTO,
        solar_w_m2=dato.radiacion_solar_w_m2,
        pressure_hpa=dato.presion_hpa,
        air_temperature_c=dato.temperatura_aire_c,
        relative_humidity_percent=dato.humedad_relativa_pct,
        wind_speed_m_s=dato.velocidad_viento_m_s,
        wind_height_m=ALTURA_MEDIDA_VIENTO_M,
        vertical_temperature_difference_c=DIFERENCIA_TEMPERATURA_VERTICAL_C,
    )
    resultado = lwbgt.calculate(entrada)
    if resultado.status != CALCULO_CORRECTO:
        raise ValueError(
            f"lwbgt no pudo calcular las temperaturas de las "
            f"{dato.hora.strftime(FORMATO_FECHA_HORA)} "
            f"(código {resultado.status})"
        )

    return TemperaturasLiljegren(
        hora=dato.hora,
        temperatura_humeda_natural_c=resultado.natural_wet_bulb_c,
        temperatura_globo_c=resultado.globe_temperature_c,
        velocidad_viento_2m_m_s=resultado.estimated_wind_speed_m_s,
        wbgt_c=resultado.wbgt_c,
    )


# =============================================================================
# Cálculo en todos los instantes
# =============================================================================

def calcular_temperaturas_todos_los_instantes(
    datos: list[DatosMeteorologicos],
) -> list[TemperaturasLiljegren]:
    """Calcula THN y TG en cada instante simulado.

    Como todas las zonas tienen el mismo tiempo, se calcula una sola vez
    por instante. La variación de cada sensor se añade después.
    """
    temperaturas = [calcular_temperaturas_liljegren(dato) for dato in datos]

    maxima_globo = max(temperaturas, key=lambda t: t.temperatura_globo_c)
    registro.info(
        "Temperaturas calculadas en %d instantes; globo máximo %.1f °C "
        "el %s",
        len(temperaturas),
        maxima_globo.temperatura_globo_c,
        maxima_globo.hora.strftime(FORMATO_FECHA_HORA),
    )
    for dato, temperatura in zip(datos, temperaturas):
        registro.debug(
            "%s  THN %.2f °C  TG %.2f °C  WBGT lwbgt %.2f °C  "
            "WBGT ecuación (1) %.2f °C",
            temperatura.hora.strftime(FORMATO_FECHA_HORA),
            temperatura.temperatura_humeda_natural_c,
            temperatura.temperatura_globo_c,
            temperatura.wbgt_c,
            calcular_wbgt_ecuacion_1(
                temperatura.temperatura_humeda_natural_c,
                temperatura.temperatura_globo_c,
                dato.temperatura_aire_c,
            ),
        )
    return temperaturas

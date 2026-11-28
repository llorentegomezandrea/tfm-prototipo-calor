"""
Resumen de comprobación del simulador.

Muestra en la terminal unos pocos resultados de ejemplo, para comprobar a
simple vista que el simulador da valores con sentido. Contiene:

- El resumen de los datos meteorológicos: la celda de Open-Meteo usada y
  el tiempo entre las 14:00 y las 15:00 del primer día.
- El resumen de las estaciones: las medidas de las ocho estaciones a las
  15:00 del primer día, con su WBGT según la ecuación (1) del TFM.
- El resumen de las cámaras: la densidad más alta de cada zona a las
  22:30 del primer día, durante el concierto de Foo Fighters.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import logging
from datetime import datetime
from zoneinfo import ZoneInfo

from configuracion.camaras import DENSIDAD_ALTA
from configuracion.recinto import (
    SUPERFICIE_AREA_MEDIDA_M2,
    ZONA_HORARIA,
    ZONAS,
)
from simulacion.camaras.recuento_camaras import RecuentoCamara
from simulacion.datos_meteorologicos.preparacion_datos_meteorologicos import (
    FORMATO_FECHA_HORA,
    DatosMeteorologicos,
)
from simulacion.estaciones_wbgt.calculo_wbgt_ecuacion_1 import (
    calcular_wbgt_ecuacion_1,
)
from simulacion.estaciones_wbgt.medidas_estaciones_wbgt import MedidasEstacion

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger(__name__)


# =============================================================================
# Instantes que se muestran
# =============================================================================

# Del primer día, de las 14:00 a las 15:00: posiciones 84 a 90, porque
# 14 horas × 6 envíos por hora = 84.
PRIMER_INSTANTE_RESUMEN: int = 84
ULTIMO_INSTANTE_RESUMEN: int = 90

# Instante de las medidas de las estaciones: las 15:00 del primer día.
INSTANTE_RESUMEN_ESTACIONES: int = 90

# Instante del resumen de las cámaras: el concierto de Foo Fighters.
INSTANTE_RESUMEN_CAMARAS: datetime = datetime(
    2026, 7, 8, 22, 30, tzinfo=ZoneInfo(ZONA_HORARIA),
)


# =============================================================================
# Resumen de los datos meteorológicos
# =============================================================================

def mostrar_resumen_datos_meteorologicos(
    datos_horarios: dict, datos: list[DatosMeteorologicos],
) -> None:
    """Muestra la celda de Open-Meteo usada y el tiempo de 14:00 a 15:00."""
    registro.info(
        "Celda de Open-Meteo: latitud %s, longitud %s, altitud %s m",
        datos_horarios["latitude"],
        datos_horarios["longitude"],
        datos_horarios["elevation"],
    )
    registro.info("Ejemplo de datos meteorológicos del primer día:")
    for dato in datos[PRIMER_INSTANTE_RESUMEN:ULTIMO_INSTANTE_RESUMEN + 1]:
        registro.info(
            "%s  aire %.1f °C  humedad %.0f %%  viento %.1f m/s  "
            "radiación %.0f W/m²  presión %.1f hPa",
            dato.hora.strftime(FORMATO_FECHA_HORA),
            dato.temperatura_aire_c,
            dato.humedad_relativa_pct,
            dato.velocidad_viento_m_s,
            dato.radiacion_solar_w_m2,
            dato.presion_hpa,
        )


# =============================================================================
# Resumen de las estaciones
# =============================================================================

def mostrar_resumen_estaciones(
    medidas: list[MedidasEstacion], numero_estaciones: int,
) -> None:
    """Muestra las medidas de todas las estaciones en un mismo instante."""
    primera = INSTANTE_RESUMEN_ESTACIONES * numero_estaciones
    medidas_instante = medidas[primera:primera + numero_estaciones]
    registro.info(
        "Medidas de las estaciones el %s:",
        medidas_instante[0].hora.strftime(FORMATO_FECHA_HORA),
    )
    for medida in medidas_instante:
        registro.info(
            "%s  THN %.2f °C  TG %.2f °C  TA %.2f °C  →  WBGT %.2f °C",
            medida.zona.codigo,
            medida.temperatura_humeda_natural_c,
            medida.temperatura_globo_c,
            medida.temperatura_aire_c,
            calcular_wbgt_ecuacion_1(
                medida.temperatura_humeda_natural_c,
                medida.temperatura_globo_c,
                medida.temperatura_aire_c,
            ),
        )


# =============================================================================
# Resumen de las cámaras
# =============================================================================

def mostrar_resumen_camaras(recuentos: list[RecuentoCamara]) -> None:
    """Muestra la densidad más alta de cada zona en un mismo instante.

    Como en el criterio de alerta (apartado 4.2.1), la densidad de la zona
    es la de su cámara con más personas.
    """
    recuentos_instante = [
        recuento for recuento in recuentos
        if recuento.hora == INSTANTE_RESUMEN_CAMARAS
    ]
    registro.info(
        "Densidad de cada zona el %s:",
        INSTANTE_RESUMEN_CAMARAS.strftime(FORMATO_FECHA_HORA),
    )
    for zona in ZONAS:
        maximo = max(
            recuento.personas for recuento in recuentos_instante
            if recuento.zona == zona
        )
        densidad = maximo / SUPERFICIE_AREA_MEDIDA_M2
        aviso = "  (densidad alta)" if densidad >= DENSIDAD_ALTA else ""
        registro.info(
            "%s  máximo %3d personas  →  %.2f personas/m²%s",
            zona.codigo,
            maximo,
            densidad,
            aviso,
        )

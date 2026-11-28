"""
Medidas de las estaciones WBGT.

Junta, para cada estación y cada instante, todo lo que envían sus tres
equipos. Contiene:

- La ficha con las medidas de una estación en un instante.
- La creación de esas fichas para las ocho estaciones, con la variación
  al azar de cada sensor de temperatura.

Todas las estaciones parten del mismo tiempo de Open-Meteo, porque no se
inventan diferencias entre zonas. Lo que cambia de una a otra es la
variación de sus sensores.

Ejemplo: a las 15:00 del 08/07/2026, la temperatura de globo calculada
es 53,36 °C; la estación de Z1 puede enviar 53,51 °C y la de Z2, 53,12 °C.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import logging
from dataclasses import dataclass
from datetime import datetime

from configuracion.dispositivos import (
    PRECISION_AIRE_C,
    PRECISION_GLOBO_C,
    PRECISION_TEMPERATURA_HUMEDA_C,
)
from configuracion.recinto import ZONAS, Zona
from simulacion.datos_meteorologicos.preparacion_datos_meteorologicos import (
    DatosMeteorologicos,
)
from simulacion.estaciones_wbgt.calculo_temperaturas_liljegren import (
    TemperaturasLiljegren,
)
from simulacion.estaciones_wbgt.variacion_medidas_sensores import (
    crear_generador_al_azar,
    variar_medida,
)

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger(__name__)


# =============================================================================
# Ficha de las medidas de una estación
# =============================================================================

@dataclass(frozen=True)
class MedidasEstacion:
    """Lo que envían los tres equipos de una estación en un instante.

    Atributos:
        zona: zona de la estación.
        hora: instante de las medidas, en hora local.
        temperatura_humeda_natural_c: THN del sensor húmedo, en °C.
        temperatura_globo_c: TG del globo, en °C.
        temperatura_aire_c: TA del equipo meteorológico, en °C.
        humedad_relativa_pct: humedad relativa, en %.
        velocidad_viento_m_s: velocidad del viento a la altura del equipo
            (2 m), en m/s.
        radiacion_solar_w_m2: radiación solar, en W/m².
    """

    zona: Zona
    hora: datetime
    temperatura_humeda_natural_c: float
    temperatura_globo_c: float
    temperatura_aire_c: float
    humedad_relativa_pct: float
    velocidad_viento_m_s: float
    radiacion_solar_w_m2: float


# =============================================================================
# Creación de las medidas
# =============================================================================

def generar_medidas_estaciones(
    datos: list[DatosMeteorologicos],
    temperaturas: list[TemperaturasLiljegren],
) -> list[MedidasEstacion]:
    """Crea las medidas de las ocho estaciones en cada instante.

    Las temperaturas llevan la variación al azar de su sensor. La humedad,
    el viento y la radiación se envían tal cual, porque no se ha
    comprobado la precisión de esos sensores. El viento es el que el
    modelo de Liljegren calcula a 2 m, la altura del equipo, y no el de
    10 m de Open-Meteo.

    Args:
        datos: el tiempo en cada instante.
        temperaturas: THN y TG calculadas en cada instante, en el mismo
            orden que los datos.

    Returns:
        Una ficha por estación e instante, ordenadas por instante y zona.
    """
    generador = crear_generador_al_azar()
    medidas = [
        MedidasEstacion(
            zona=zona,
            hora=dato.hora,
            temperatura_humeda_natural_c=variar_medida(
                temperatura.temperatura_humeda_natural_c,
                PRECISION_TEMPERATURA_HUMEDA_C,
                generador,
            ),
            temperatura_globo_c=variar_medida(
                temperatura.temperatura_globo_c,
                PRECISION_GLOBO_C,
                generador,
            ),
            temperatura_aire_c=variar_medida(
                dato.temperatura_aire_c,
                PRECISION_AIRE_C,
                generador,
            ),
            humedad_relativa_pct=dato.humedad_relativa_pct,
            velocidad_viento_m_s=temperatura.velocidad_viento_2m_m_s,
            radiacion_solar_w_m2=dato.radiacion_solar_w_m2,
        )
        for dato, temperatura in zip(datos, temperaturas)
        for zona in ZONAS
    ]
    registro.info(
        "%d medidas: %d estaciones × %d instantes",
        len(medidas),
        len(ZONAS),
        len(datos),
    )
    return medidas

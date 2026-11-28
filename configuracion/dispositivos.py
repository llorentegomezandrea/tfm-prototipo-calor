"""
Configuración de los dispositivos.

Contiene:

- Los tres equipos de cada estación WBGT y sus nombres.
- El DevEUI de cada equipo, que lo identifica en la red LoRaWAN.
- Los nombres de las cámaras.
- Cada cuánto envían datos las estaciones y las cámaras.
- La precisión de los sensores, la semilla de su variación al azar y la
  tensión de la batería.
- Los campos que envía cada equipo, con los mismos nombres y unidades
  que los decodificadores de Decentlab.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

from dataclasses import dataclass
from datetime import timedelta

from configuracion.recinto import Zona

__author__ = "Andrea Llorente Gómez"


# =============================================================================
# Campos de los mensajes de las estaciones
# =============================================================================

@dataclass(frozen=True)
class Campo:
    """Valor que envía un equipo, como lo devuelve su decodificador.

    Atributos:
        clave: nombre del campo dentro de «object».
        nombre_visible: nombre del campo en «displayName».
        unidad: unidad del valor en «unit».
    """

    clave: str
    nombre_visible: str
    unidad: str


# Nombres y unidades copiados de los decodificadores oficiales de
# Decentlab, para que los mensajes simulados sean iguales a los reales.
# Fuente: https://github.com/decentlab/decentlab-decoders (archivos
# DL-DLR2-008, DL-BLG y DL-ATM41G2).
TEMPERATURA = Campo("temperature", "Temperature", "°C")
TEMPERATURA_AIRE = Campo("air_temperature", "Air temperature", "°C")
HUMEDAD_RELATIVA = Campo("relative_humidity", "Relative humidity", "%")
VELOCIDAD_VIENTO = Campo("wind_speed", "Wind speed", "m⋅s⁻¹")
RADIACION_SOLAR = Campo("solar_radiation", "Solar radiation", "W⋅m⁻²")
TENSION_BATERIA = Campo("battery_voltage", "Battery voltage", "V")


# =============================================================================
# Equipos de la estación WBGT (apartado 4.2.2.1)
# =============================================================================

@dataclass(frozen=True)
class Equipo:
    """Uno de los tres equipos de una estación WBGT.

    Atributos:
        numero: número del equipo, del 1 al 3. Se usa en el DevEUI.
        codigo: código corto del equipo, que va en su nombre.
        modelo: modelo comercial del equipo.
        campos: valores que envía el equipo en cada mensaje.
    """

    numero: int
    codigo: str
    modelo: str
    campos: tuple[Campo, ...]


# El sensor de temperatura húmeda natural y el globo envían los dos su
# medida como «temperature». ThingsBoard sabe cuál es cuál por el equipo
# que la envía.
TEMPERATURA_HUMEDA = Equipo(
    1, "THN", "DL-DLR2-008", (TEMPERATURA, TENSION_BATERIA),
)
GLOBO = Equipo(
    2, "TG", "DL-BLG", (TEMPERATURA, TENSION_BATERIA),
)
METEOROLOGICO = Equipo(
    3, "ATM", "DL-ATM41G2",
    (
        RADIACION_SOLAR,
        VELOCIDAD_VIENTO,
        TEMPERATURA_AIRE,
        HUMEDAD_RELATIVA,
        TENSION_BATERIA,
    ),
)

EQUIPOS_ESTACION: tuple[Equipo, ...] = (
    TEMPERATURA_HUMEDA,
    GLOBO,
    METEOROLOGICO,
)


def nombre_equipo(zona: Zona, equipo: Equipo) -> str:
    """Devuelve el nombre de un equipo de la estación, p. ej., «Z1-TG»."""
    return f"{zona.codigo}-{equipo.codigo}"


def dev_eui(zona: Zona, equipo: Equipo) -> str:
    """Devuelve el DevEUI inventado de un equipo de la estación.

    En la realidad lo asigna el fabricante. En el prototipo se forma con
    16 cifras hexadecimales, de las que las cuatro últimas son la zona y
    el equipo. Por ejemplo, Z1-TG tiene el DevEUI «0000000000000102».
    """
    return f"{zona.numero:014d}{equipo.numero:02d}"


# =============================================================================
# Cámaras
# =============================================================================

def nombres_camaras(zona: Zona) -> list[str]:
    """Devuelve los nombres de las cámaras de una zona, p. ej., «Z1-CAM1»."""
    return [
        f"{zona.codigo}-CAM{numero}"
        for numero in range(1, zona.numero_camaras + 1)
    ]


# Campos del mensaje de cada cámara (formato propio del diseño).
CAMPO_CAMARA: str = "camera"
CAMPO_RECUENTO: str = "count"
CAMPO_HORA: str = "time"


# =============================================================================
# Frecuencia de envío
# =============================================================================

# Cada cuánto envía datos cada estación WBGT (apartado 4.2.2.1).
INTERVALO_ESTACIONES: timedelta = timedelta(minutes=10)

# Cada cuánto envía su recuento cada cámara.
INTERVALO_CAMARAS: timedelta = timedelta(minutes=1)


# =============================================================================
# Precisión de los sensores (apartado 4.2.2.1)
# =============================================================================

# Precisión de cada medida, en °C. Las medidas simuladas se mueven al azar
# dentro de este margen, como lo harían las de los equipos reales.
PRECISION_TEMPERATURA_HUMEDA_C: float = 0.15
PRECISION_GLOBO_C: float = 0.3
PRECISION_AIRE_C: float = 0.2

# Tensión de la batería que envían los equipos de la estación, en V. No
# hay un valor medido; se usa el del ejemplo del decodificador oficial
# del DL-BLG (3,168 V), redondeado.
TENSION_BATERIA_V: float = 3.17

# Número de partida de los números al azar (semilla). Con la misma
# semilla salen siempre los mismos números, así que cada ejecución da las
# mismas medidas y los resultados se pueden repetir.
SEMILLA_VARIACION: int = 2026

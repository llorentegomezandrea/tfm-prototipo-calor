"""
Rango válido de cada temperatura de las estaciones WBGT (versión 3).

Una medida fuera del rango de medida de su sensor no puede ser real: es
un dato no válido (apartado 4.2.4.2 del TFM). En ese caso:

- ThingsBoard enciende la alarma «Dato no válido» del equipo y avisa al
  técnico.
- El campo calculado del nivel y el programa de previsión no usan esa
  medida, para que un valor imposible no cambie el nivel.

Los rangos son los de medida de las fichas de los sensores:

- Temperatura húmeda natural: 0 … 80 °C, sonda DMA122 de LSI LASTEM
  (ficha BLT_06987).
- Temperatura de globo: −5 … 95 °C, DL-BLG de Decentlab (ficha).
- Temperatura del aire: −50 … 60 °C, DL-ATM41G2 de Decentlab (ficha).

Tienen que ser los mismos que los del campo «Nivel de alerta actual»
(thingsboard/campos_calculados/nivel_alerta_actual.tbel).

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

from dataclasses import dataclass

__author__ = "Andrea Llorente Gómez"


@dataclass(frozen=True)
class RangoValido:
    """Rango de medida de un sensor, con los dos extremos incluidos.

    Attributes:
        perfil: perfil (tipo) del equipo en ThingsBoard.
        clave: clave de ThingsBoard con la temperatura.
        minimo_c: valor más bajo que puede medir, en °C.
        maximo_c: valor más alto que puede medir, en °C.
    """

    perfil: str
    clave: str
    minimo_c: float
    maximo_c: float

    def contiene(self, valor_c: float) -> bool:
        """Dice si un valor está dentro del rango."""
        return self.minimo_c <= valor_c <= self.maximo_c


RANGO_THN: RangoValido = RangoValido(
    "Sensor de temperatura húmeda natural",
    "temperatura_humeda_natural", 0.0, 80.0,
)
RANGO_TG: RangoValido = RangoValido(
    "Sensor de temperatura de globo", "temperatura_globo", -5.0, 95.0,
)
RANGO_TA: RangoValido = RangoValido(
    "Equipo meteorológico", "temperatura_aire", -50.0, 60.0,
)
RANGOS_VALIDOS: tuple[RangoValido, ...] = (RANGO_THN, RANGO_TG, RANGO_TA)

"""
Densidad de público prevista con el horario de actuaciones.

Como no se puede medir cuánta gente habrá en cada zona, se estima con el
horario de actuaciones (apartado 4.1.1 del TFM). Se usan las mismas reglas
que el programa de simulación: sin público con el festival cerrado, más
gente delante de un escenario durante un concierto y en los accesos al
entrar y al salir. Contiene:

- La preparación de las jornadas y los conciertos de cada zona.
- La densidad prevista de una zona en una hora: la más alta de los
  instantes de esa hora (lado prudente).

Ejemplo: la hora de las 23:00 del 08/07/2026 en Z1 va de 22:10 a 23:00 y
toca Foo Fighters, cabeza de cartel, así que su densidad prevista es de
3,5 personas/m², densidad alta.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

from datetime import datetime

from configuracion.prevision import INTERVALO_DENSIDAD
from configuracion.recinto import ZONAS
from prevision.entrenamiento.wbgt_medido_por_hora import UNA_HORA
from simulacion.camaras.calculo_densidad_esperada import (
    calcular_jornadas,
    conciertos_de_la_zona,
    densidad_esperada,
)
from simulacion.camaras.lectura_horario_actuaciones import (
    leer_horario_actuaciones,
)

__author__ = "Andrea Llorente Gómez"


class DensidadPrevista:
    """Calcula la densidad prevista de cada zona con el horario."""

    def __init__(self) -> None:
        conciertos = leer_horario_actuaciones()
        self._jornadas = calcular_jornadas(conciertos)
        self._zonas = {zona.codigo: zona for zona in ZONAS}
        self._conciertos = {
            zona.codigo: conciertos_de_la_zona(zona, conciertos)
            for zona in ZONAS
        }

    def densidad(self, codigo_zona: str, hora: datetime) -> float:
        """Densidad prevista de una zona en la hora que termina a esa hora.

        Es la más alta de los instantes de esa hora, cada 10 minutos. Por
        ejemplo, para las 23:00, de 22:10 a 23:00.

        Returns:
            La densidad prevista, en personas/m².
        """
        instante = hora - UNA_HORA + INTERVALO_DENSIDAD
        densidades = []
        while instante <= hora:
            densidades.append(densidad_esperada(
                self._zonas[codigo_zona], instante, self._jornadas,
                self._conciertos[codigo_zona],
            ))
            instante += INTERVALO_DENSIDAD
        return max(densidades)

"""
Diferencia entre lo medido y la fórmula en cada hora (detección de fallos).

Saca del CSV de lo previsto, para cada hora de cálculo y cada zona, los
mismos valores con los que el programa de previsión detecta los fallos
(apartado 4.2.4.2 del TFM):

- La diferencia entre el WBGT medido en la última hora y lo que daba la
  fórmula para esa hora. En el CSV es la corrección de la hora siguiente
  (antelación de 1 hora) dividida entre su factor.
- Su distancia a lo normal, es decir, a la mediana de las diferencias de
  todas las zonas en esa hora. Si una zona se aleja más de 2 °C de lo
  normal, puede fallar su estación.
- Los dos avisos que dio el programa en esa hora: «previsión menos
  fiable» y «posible fallo de estación».

Ejemplo: a las 16:00 del 09/07, con la THN de Z3 estropeada, las zonas
tienen una diferencia de unos −2,9 °C y Z3 de −0,1 °C. Lo normal es
−2,9 °C, así que Z3 está a +2,8 °C de lo normal y puede fallar.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from statistics import median

from configuracion.prevision import FACTORES_CORRECCION
from prevision.analisis.lectura_previsiones_emitidas import (
    TEXTO_VERDADERO,
    leer_hora,
)
from prevision.ciclo_horario.deteccion_fallos import (
    ZONAS_MINIMAS_PARA_COMPARAR,
)

__author__ = "Andrea Llorente Gómez"

# Antelación de la fila que guarda la corrección completa (la hora
# siguiente al cálculo).
HORIZONTE_SIGUIENTE: str = "1"


# =============================================================================
# Diferencia de cada zona en cada hora
# =============================================================================

@dataclass(frozen=True)
class DiferenciaHora:
    """Lo que comprobó el programa de previsión en una zona y una hora.

    Atributos:
        hora: hora del cálculo (la hora medida termina en ella).
        zona: código de la zona, de «Z1» a «Z8».
        diferencia_c: WBGT medido menos el de la fórmula, en °C, o None si
            no hubo WBGT medido válido.
        distancia_normal_c: diferencia menos la mediana de las diferencias
            de todas las zonas, en °C, o None si no se pudo comparar.
        menos_fiable: True si el programa avisó de «previsión menos
            fiable» en esa hora.
        posible_fallo: True si el programa avisó de un posible fallo de la
            estación de esa zona.
    """

    hora: datetime
    zona: str
    diferencia_c: float | None
    distancia_normal_c: float | None
    menos_fiable: bool
    posible_fallo: bool


def diferencia_de_la_fila(fila: dict[str, str]) -> float | None:
    """Diferencia entre lo medido y la fórmula de una fila del CSV.

    Returns:
        None si en esa hora no hubo WBGT medido válido.
    """
    if not fila["wbgt_medido_calculo"]:
        return None
    return round(float(fila["correccion"]) / FACTORES_CORRECCION[0], 2)


def distancias_a_lo_normal(
    diferencias: dict[str, float | None],
) -> dict[str, float | None]:
    """Distancia de la diferencia de cada zona a la mediana de todas.

    Como el programa de previsión, solo compara si hay al menos tres zonas
    con diferencia.
    """
    validas = [d for d in diferencias.values() if d is not None]
    if len(validas) < ZONAS_MINIMAS_PARA_COMPARAR:
        return dict.fromkeys(diferencias)
    normal = median(validas)
    return {
        zona: None if diferencia is None else round(diferencia - normal, 2)
        for zona, diferencia in diferencias.items()
    }


def leer_diferencias(filas: list[dict[str, str]]) -> list[DiferenciaHora]:
    """Diferencias de todas las zonas en todas las horas de cálculo.

    Args:
        filas: las filas del CSV de lo previsto.

    Returns:
        Una diferencia por zona y hora de cálculo, ordenadas por hora.
    """
    por_hora: dict[str, list[dict[str, str]]] = defaultdict(list)
    for fila in filas:
        if fila["horizonte"] == HORIZONTE_SIGUIENTE:
            por_hora[fila["hora_calculo"]].append(fila)

    resultado = []
    for texto_hora, filas_hora in por_hora.items():
        diferencias = {
            fila["zona"]: diferencia_de_la_fila(fila) for fila in filas_hora
        }
        distancias = distancias_a_lo_normal(diferencias)
        for fila in filas_hora:
            resultado.append(DiferenciaHora(
                hora=leer_hora(texto_hora),
                zona=fila["zona"],
                diferencia_c=diferencias[fila["zona"]],
                distancia_normal_c=distancias[fila["zona"]],
                menos_fiable=(
                    fila["prevision_menos_fiable"] == TEXTO_VERDADERO
                ),
                posible_fallo=(
                    fila["posible_fallo_estacion"] == TEXTO_VERDADERO
                ),
            ))
    return sorted(resultado, key=lambda d: (d.hora, d.zona))

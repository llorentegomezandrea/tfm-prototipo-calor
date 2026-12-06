"""
Cuándo está encendida una alarma de nivel, con histéresis y sin ella.

Reproduce, cálculo a cálculo, lo que hacen las reglas de alarma de
ThingsBoard (thingsboard/configuracion_alarmas.py) con el nivel de una
zona (nivel_codigo) y el nivel para apagar (nivel_codigo_para_apagar,
con los umbrales 0,5 °C más bajos):

- La alarma salta cuando el nivel llega a su nivel mínimo (p. ej., 3 para
  «Nivel rojo»).
- Con histéresis, se apaga cuando el nivel para apagar baja de ese
  mínimo. Es lo que hace el prototipo.
- Sin histéresis, se apagaría en cuanto el nivel baja del mínimo.

Ejemplo con «Nivel rojo» y el WBGT medio 31,2 → 30,8 → 30,4 °C: sin
histéresis se apaga con 30,8 °C; con histéresis sigue encendida con
30,8 °C y se apaga con 30,4 °C.

También junta los cálculos seguidos con el mismo valor en tramos de
tiempo, para dibujarlos.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

from datetime import datetime, timedelta
from typing import TypeVar

__author__ = "Andrea Llorente Gómez"

# Tipo del valor de un tramo (un nivel o un sí o un no).
Valor = TypeVar("Valor", int, bool)


def alarma_encendida(
    niveles: list[int],
    niveles_para_apagar: list[int],
    nivel_minimo: int,
    con_histeresis: bool = True,
) -> list[bool]:
    """Si la alarma está encendida después de cada cálculo.

    Args:
        niveles: nivel de la zona en cada cálculo (0 a 3), en orden.
        niveles_para_apagar: nivel para apagar en cada cálculo.
        nivel_minimo: nivel con el que salta la alarma.
        con_histeresis: False para apagarla en cuanto el nivel baja.

    Returns:
        Un valor por cálculo: True si la alarma está encendida.
    """
    encendida = False
    estados = []
    for nivel, para_apagar in zip(
        niveles, niveles_para_apagar, strict=True,
    ):
        if nivel >= nivel_minimo:
            encendida = True
        elif encendida:
            nivel_para_comparar = para_apagar if con_histeresis else nivel
            encendida = nivel_para_comparar >= nivel_minimo
        estados.append(encendida)
    return estados


def contar_avisos(estados: list[bool]) -> int:
    """Veces que la alarma salta, es decir, avisos que se envían."""
    avisos = 0
    anterior = False
    for encendida in estados:
        if encendida and not anterior:
            avisos += 1
        anterior = encendida
    return avisos


def tramos(
    horas: list[datetime],
    valores: list[Valor],
    duracion_maxima: timedelta,
) -> list[tuple[datetime, datetime, Valor]]:
    """Tramos de tiempo seguidos con el mismo valor, para dibujarlos.

    Cada valor dura hasta el siguiente cálculo, pero como mucho
    duracion_maxima, para no rellenar los huecos sin datos.

    Ejemplo: horas 12:00, 12:10 y 12:20 con valores 2, 2 y 3, y 10 minutos
    como máximo, dan los tramos (12:00, 12:20, 2) y (12:20, 12:30, 3).

    Returns:
        Una lista de (inicio, fin, valor), en orden de tiempo.
    """
    resultado: list[tuple[datetime, datetime, Valor]] = []
    pares = zip(horas, valores, strict=True)
    for posicion, (hora, valor) in enumerate(pares):
        fin = hora + duracion_maxima
        if posicion + 1 < len(horas):
            fin = min(fin, horas[posicion + 1])
        sigue_igual = (
            resultado and resultado[-1][2] == valor
            and resultado[-1][1] == hora
        )
        if sigue_igual:
            resultado[-1] = (resultado[-1][0], fin, valor)
        else:
            resultado.append((hora, fin, valor))
    return resultado

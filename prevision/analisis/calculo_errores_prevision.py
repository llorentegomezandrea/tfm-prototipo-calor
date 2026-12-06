"""
Cálculo de los errores de la previsión.

Compara cada previsión con el WBGT medido después y resume los errores de
varias formas, para el apartado 4.3.5 del TFM. Contiene:

- Los tres métodos que se comparan: la previsión con la corrección de cada
  hora, la fórmula sola (sin corrección) y la persistencia («seguirá igual
  que ahora»), que es la referencia más simple.
- El resumen de una lista de errores: error medio absoluto, raíz del error
  cuadrático medio, sesgo y porcentaje de horas con el nivel acertado.
- Los errores según la antelación, según el modelo de cada día, según la
  hora del día, según la zona y según el aviso de «previsión menos fiable».
- Las horas del festival con las que había aprendido el modelo de cada día.
- La tabla de niveles previstos frente a niveles medidos.

El nivel que se compara es solo el del calor (Tabla 3: 25, 28 y 31 °C),
porque el CSV no guarda la densidad medida.

Ejemplo: si a las 12:00 se prevén 30,1 °C para las 13:00 y se miden
31,4 °C, el error es −1,3 °C (se queda corto) y el nivel falla (naranja
previsto, rojo medido).

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import math
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import date, datetime, time

from configuracion.prevision import (
    HORA_REENTRENAMIENTO,
    NIVELES,
    UMBRALES_WBGT_C,
)
from prevision.analisis.lectura_previsiones_emitidas import PrevisionEvaluada

__author__ = "Andrea Llorente Gómez"


# =============================================================================
# Métodos que se comparan
# =============================================================================

CON_CORRECCION: str = "con_correccion"
SIN_CORRECCION: str = "sin_correccion"
PERSISTENCIA: str = "persistencia"

# WBGT que da cada método para una previsión.
WBGT_DE_CADA_METODO: dict[str, Callable[[PrevisionEvaluada], float]] = {
    CON_CORRECCION: lambda prevision: prevision.wbgt_previsto_c,
    SIN_CORRECCION: lambda prevision: prevision.wbgt_formula_c,
    PERSISTENCIA: lambda prevision: prevision.wbgt_persistencia_c,
}

# Decimales de los resultados.
DECIMALES_ERROR: int = 2
DECIMALES_PORCENTAJE: int = 1


# =============================================================================
# Nivel por calor
# =============================================================================

def nivel_por_calor(wbgt_c: float) -> int:
    """Nivel de la Tabla 3 solo por el WBGT: 0 verde … 3 rojo.

    El WBGT se redondea a 2 decimales, igual que en ThingsBoard.
    """
    wbgt_redondeado = round(wbgt_c, 2)
    return sum(1 for umbral in UMBRALES_WBGT_C if wbgt_redondeado >= umbral)


# =============================================================================
# Resumen de una lista de previsiones
# =============================================================================

@dataclass(frozen=True)
class ResumenErrores:
    """Resumen de los errores de un grupo de previsiones.

    Atributos:
        numero: cuántas previsiones hay en el grupo.
        error_medio_c: error medio absoluto (MAE), en °C.
        raiz_error_cuadratico_c: raíz del error cuadrático medio (RMSE).
        sesgo_c: media del error con su signo. Positivo: se pasa;
            negativo: se queda corto.
        acierto_nivel_pct: porcentaje de previsiones con el nivel por
            calor acertado.
    """

    numero: int
    error_medio_c: float
    raiz_error_cuadratico_c: float
    sesgo_c: float
    acierto_nivel_pct: float


def solo_comparables(
    previsiones: Iterable[PrevisionEvaluada],
) -> list[PrevisionEvaluada]:
    """Deja las previsiones que tienen los tres métodos.

    La persistencia no existe en el primer cálculo, que se hace antes de
    tener ninguna medida. Así los tres métodos se comparan con las mismas
    horas.
    """
    return [p for p in previsiones if p.wbgt_persistencia_c is not None]


def resumir(
    previsiones: list[PrevisionEvaluada], metodo: str,
) -> ResumenErrores:
    """Resume los errores de un método en un grupo de previsiones."""
    wbgt_metodo = WBGT_DE_CADA_METODO[metodo]
    errores = [wbgt_metodo(p) - p.wbgt_medido_c for p in previsiones]
    aciertos = sum(
        1 for p in previsiones
        if nivel_por_calor(wbgt_metodo(p)) == nivel_por_calor(p.wbgt_medido_c)
    )
    numero = len(errores)
    return ResumenErrores(
        numero=numero,
        error_medio_c=round(
            sum(abs(e) for e in errores) / numero, DECIMALES_ERROR,
        ),
        raiz_error_cuadratico_c=round(
            math.sqrt(sum(e * e for e in errores) / numero), DECIMALES_ERROR,
        ),
        sesgo_c=round(sum(errores) / numero, DECIMALES_ERROR),
        acierto_nivel_pct=round(
            100 * aciertos / numero, DECIMALES_PORCENTAJE,
        ),
    )


# =============================================================================
# Errores agrupados
# =============================================================================

def errores_por_horizonte(
    previsiones: list[PrevisionEvaluada], metodos: Iterable[str],
) -> dict[str, dict[int, ResumenErrores]]:
    """Errores de cada método según las horas de antelación (1 a 24)."""
    horizontes = sorted({p.horizonte for p in previsiones})
    return {
        metodo: {
            horizonte: resumir(
                [p for p in previsiones if p.horizonte == horizonte], metodo,
            )
            for horizonte in horizontes
        }
        for metodo in metodos
    }


def errores_por_dia_modelo(
    previsiones: list[PrevisionEvaluada],
    horizontes: Iterable[int],
    metodo: str,
) -> dict[date, dict[int, ResumenErrores]]:
    """Errores del modelo de cada día, a varias horas de antelación.

    Deja fuera los cálculos hechos con el modelo inicial, que son solo las
    primeras horas de la simulación.
    """
    dias = sorted({p.dia_modelo for p in previsiones if p.dia_modelo})
    resultado = {}
    for dia in dias:
        del_dia = [p for p in previsiones if p.dia_modelo == dia]
        resultado[dia] = {
            horizonte: resumir(
                [p for p in del_dia if p.horizonte == horizonte], metodo,
            )
            for horizonte in horizontes
            if any(p.horizonte == horizonte for p in del_dia)
        }
    return resultado


def errores_por_hora_del_dia(
    previsiones: list[PrevisionEvaluada], metodo: str,
) -> dict[int, ResumenErrores]:
    """Errores de un método según la hora del día prevista (0 a 23)."""
    return {
        hora: resumir(
            [p for p in previsiones if p.hora_prevista.hour == hora], metodo,
        )
        for hora in range(24)
    }


def errores_por_zona(
    previsiones: list[PrevisionEvaluada], metodo: str,
) -> dict[str, ResumenErrores]:
    """Errores de un método en cada zona, con todas las antelaciones."""
    zonas = sorted({p.zona for p in previsiones},
                   key=lambda zona: int(zona.removeprefix("Z")))
    return {
        zona: resumir([p for p in previsiones if p.zona == zona], metodo)
        for zona in zonas
    }


def horas_del_festival_aprendidas(
    previsiones: list[PrevisionEvaluada], dias: Iterable[date],
) -> dict[date, int]:
    """Horas del festival con WBGT medido que tenía el modelo de cada día.

    Son las horas medidas hasta el reentrenamiento de ese día, incluida la
    de las 05:00. Se suman a las 240 horas del montaje (10 días × 24).
    Ejemplo: el modelo del 08/07 aprendió con 5 horas (de 01:00 a 05:00).
    """
    horas_medidas = sorted({p.hora_prevista for p in previsiones})
    zona_horaria = horas_medidas[0].tzinfo
    resultado = {}
    for dia in dias:
        reentrenamiento = datetime.combine(
            dia, time(HORA_REENTRENAMIENTO.hour, HORA_REENTRENAMIENTO.minute),
            zona_horaria,
        )
        resultado[dia] = sum(1 for h in horas_medidas if h <= reentrenamiento)
    return resultado


def errores_segun_aviso(
    previsiones: list[PrevisionEvaluada],
    horizonte_maximo: int,
    metodo: str,
) -> dict[bool, ResumenErrores]:
    """Errores con y sin el aviso de «previsión menos fiable».

    Solo cuenta las primeras horas (hasta horizonte_maximo), que son las
    que el director mira cuando ve el aviso.
    """
    cercanas = [p for p in previsiones if p.horizonte <= horizonte_maximo]
    return {
        aviso: resumir(
            [p for p in cercanas if p.menos_fiable == aviso], metodo
        )
        for aviso in (False, True)
    }


def matriz_niveles(
    previsiones: list[PrevisionEvaluada], horizonte: int, metodo: str,
) -> list[list[int]]:
    """Cuenta los niveles previstos frente a los medidos.

    Returns:
        Una fila por nivel medido y una columna por nivel previsto (de
        verde a rojo). Lo que está fuera de la diagonal son fallos: por
        encima, falsas alarmas (se prevé más de lo que hay); por debajo,
        avisos que faltan (se prevé menos).
    """
    wbgt_metodo = WBGT_DE_CADA_METODO[metodo]
    matriz = [[0] * len(NIVELES) for _ in NIVELES]
    for p in previsiones:
        if p.horizonte != horizonte:
            continue
        medido = nivel_por_calor(p.wbgt_medido_c)
        previsto = nivel_por_calor(wbgt_metodo(p))
        matriz[medido][previsto] += 1
    return matriz

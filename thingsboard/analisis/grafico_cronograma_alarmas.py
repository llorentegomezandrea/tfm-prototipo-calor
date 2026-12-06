"""
Gráfico de las alarmas encendidas durante todo el festival.

Una fila por zona, de Z1 a Z8, con el color de la alarma de nivel más alta
que tenía encendida en cada momento (amarillo, naranja o rojo), con la
histéresis del prototipo. Debajo de cada barra, una franja morada cuando
estaba encendida «Posible fallo de estación». Arriba, una fila más para el
activo «Recinto», con «Previsión menos fiable».

Sirve para ver de un vistazo cuándo le llegaron avisos al director y al
técnico (apartado 4.3.5 del TFM).

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

from datetime import datetime, timedelta
from pathlib import Path

import matplotlib.dates as mdates
from matplotlib.axes import Axes
from matplotlib.patches import Patch

from configuracion.alarmas import (
    CLAVE_POSIBLE_FALLO,
    CLAVE_PREVISION_MENOS_FIABLE,
    REGLAS_ALARMA_NIVEL,
)
from configuracion.plataforma_thingsboard import ACTIVO_RECINTO
from configuracion.recinto import ZONAS
from prevision.analisis.estilo_graficos_prevision import (
    AZUL_MEDIO_FIGURAS,
    COLOR_TEXTO,
    COLORES_UMBRALES,
    MORADO_FIGURAS,
    eje_de_dias,
    guardar,
    nueva_figura,
    poner_titulo,
)
from thingsboard.analisis.estados_alarmas import alarma_encendida, tramos
from thingsboard.analisis.lectura_series_zonas import (
    Series,
    niveles_emparejados,
    serie_si_no,
)
from thingsboard.analisis.periodo_festival import inicio_y_fin_festival

__author__ = "Andrea Llorente Gómez"

ALTO_FIGURA_PULGADAS: float = 3.9

# Los niveles se calculan cada 10 minutos y los avisos de la previsión,
# cada hora. Un valor dura como mucho esto, para no rellenar huecos.
DURACION_MAXIMA_NIVEL: timedelta = timedelta(minutes=20)
DURACION_MAXIMA_AVISO_PREVISION: timedelta = timedelta(hours=2)

# Alto de las barras dentro de cada fila (la fila mide 1).
ALTO_BARRA_NIVEL: float = 0.62
ALTO_BARRA_FALLO: float = 0.2
SEPARACION_BARRA_FALLO: float = 0.05

NOMBRES_ALARMAS: tuple[str, ...] = (
    "Alarma amarilla", "Alarma naranja", "Alarma roja",
)


# =============================================================================
# Datos de cada fila
# =============================================================================

def nivel_de_alarma(series: Series, zona: str) -> tuple[list[datetime],
                                                        list[int]]:
    """Alarma de nivel más alta encendida en cada cálculo de una zona.

    Returns:
        Las horas de los cálculos y, en cada una, 0 (ninguna), 1
        (amarillo), 2 (naranja) o 3 (rojo).
    """
    horas, niveles, para_apagar = niveles_emparejados(series, zona)
    resultado = [0] * len(horas)
    for regla in REGLAS_ALARMA_NIVEL:
        estados = alarma_encendida(niveles, para_apagar, regla.nivel_minimo)
        resultado = [
            max(actual, regla.nivel_minimo) if encendida else actual
            for actual, encendida in zip(resultado, estados, strict=True)
        ]
    return horas, resultado


def barras(
    eje: Axes,
    tramos_fila: list[tuple[datetime, datetime, object]],
    centro_y: float,
    alto: float,
    color_de_valor: dict,
) -> None:
    """Dibuja una barra por tramo, con el color de su valor."""
    for inicio, fin, valor in tramos_fila:
        if valor not in color_de_valor:
            continue
        izquierda = mdates.date2num(inicio)
        eje.broken_barh(
            [(izquierda, mdates.date2num(fin) - izquierda)],
            (centro_y - alto / 2, alto),
            facecolors=color_de_valor[valor], linewidth=0,
        )


# =============================================================================
# Gráfico
# =============================================================================

def dibujar_cronograma_alarmas(ruta: Path, series: Series) -> None:
    """Guarda el cronograma de las alarmas de todo el festival."""
    figura, eje = nueva_figura(ALTO_FIGURA_PULGADAS)
    colores_niveles = dict(enumerate(COLORES_UMBRALES, start=1))

    menos_fiable = serie_si_no(series, ACTIVO_RECINTO,
                               CLAVE_PREVISION_MENOS_FIABLE)
    barras(
        eje,
        tramos([h for h, _ in menos_fiable], [v for _, v in menos_fiable],
               DURACION_MAXIMA_AVISO_PREVISION),
        0, ALTO_BARRA_NIVEL, {True: AZUL_MEDIO_FIGURAS},
    )

    for fila, zona in enumerate(ZONAS, start=1):
        horas, niveles = nivel_de_alarma(series, zona.codigo)
        barras(eje, tramos(horas, niveles, DURACION_MAXIMA_NIVEL), fila,
               ALTO_BARRA_NIVEL, colores_niveles)
        fallo = serie_si_no(series, zona.codigo, CLAVE_POSIBLE_FALLO)
        barras(
            eje,
            tramos([h for h, _ in fallo], [v for _, v in fallo],
                   DURACION_MAXIMA_AVISO_PREVISION),
            fila + ALTO_BARRA_NIVEL / 2 + SEPARACION_BARRA_FALLO
            + ALTO_BARRA_FALLO / 2,
            ALTO_BARRA_FALLO, {True: MORADO_FIGURAS},
        )

    etiquetas = [ACTIVO_RECINTO] + [zona.codigo for zona in ZONAS]
    eje.set_yticks(range(len(etiquetas)), etiquetas)
    eje.set_ylim(len(etiquetas) - 0.4, -0.6)
    eje.grid(False, axis="y")
    inicio, fin = inicio_y_fin_festival()
    eje.set_xlim(inicio, fin)
    eje_de_dias(eje)

    leyenda = [
        Patch(color=color, label=nombre)
        for color, nombre in zip(COLORES_UMBRALES, NOMBRES_ALARMAS,
                                 strict=True)
    ] + [
        Patch(color=MORADO_FIGURAS, label="Posible fallo de estación"),
        Patch(color=AZUL_MEDIO_FIGURAS, label="Previsión menos fiable"),
    ]
    eje.legend(handles=leyenda, loc="upper center",
               bbox_to_anchor=(0.5, -0.12), ncol=5, frameon=False,
               fontsize=7, labelcolor=COLOR_TEXTO, columnspacing=1.0,
               handlelength=1.4)

    poner_titulo(
        figura,
        "Alarmas encendidas durante el festival",
        "Alarma de nivel más alta de cada zona, con histéresis, y avisos "
        "del programa de previsión",
    )
    guardar(figura, ruta)

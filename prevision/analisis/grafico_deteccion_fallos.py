"""
Gráfico de la detección de fallos con lo medido en cada hora.

Enseña, para todo el festival, los dos avisos que da el programa de
previsión al comparar lo medido con lo previsto (apartado 4.2.4.2 del
TFM):

- Arriba, la diferencia entre lo medido y la fórmula en cada zona. Si las
  ocho zonas se alejan más de 2 °C, la previsión es menos fiable (franjas
  azules).
- Abajo, la distancia de cada zona a lo normal (la mediana de las ocho).
  Si una sola zona se aleja más de 2 °C, puede fallar su estación (puntos
  morados).

Cada zona tiene su color del panel del director.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import math
from datetime import timedelta
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.axes import Axes
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from configuracion.prevision import UMBRAL_DESVIACION_C
from configuracion.recinto import ZONAS
from prevision.analisis.diferencias_medido_formula import DiferenciaHora
from prevision.analisis.estilo_graficos_prevision import (
    ANCHO_PULGADAS,
    AZUL_CLARO_FIGURAS,
    COLOR_TEXTO,
    COLOR_TEXTO_SUAVE,
    COLORES_ZONAS,
    MORADO_FIGURAS,
    eje_de_dias,
    guardar,
    poner_titulo,
    preparar_ejes,
)

__author__ = "Andrea Llorente Gómez"

ALTO_FIGURA_PULGADAS: float = 5.6
GROSOR_LINEA_ZONA: float = 1.0
TAMANO_PUNTO_FALLO: float = 28
TRANSPARENCIA_FRANJA: float = 0.45

# Cada aviso de «menos fiable» se pinta como una franja de una hora
# centrada en la hora del cálculo.
MEDIA_HORA: timedelta = timedelta(minutes=30)


# =============================================================================
# Partes del gráfico
# =============================================================================

def valor_o_hueco(valor: float | None) -> float:
    """Devuelve el valor, o NaN (hueco en la línea) si no lo hay."""
    return math.nan if valor is None else valor


def dibujar_lineas_zonas(
    eje: Axes, diferencias: list[DiferenciaHora], atributo: str,
) -> None:
    """Una línea por zona con el valor elegido de cada hora."""
    for zona in ZONAS:
        de_la_zona = [d for d in diferencias if d.zona == zona.codigo]
        eje.plot(
            [d.hora for d in de_la_zona],
            [valor_o_hueco(getattr(d, atributo)) for d in de_la_zona],
            color=COLORES_ZONAS[zona.codigo], linewidth=GROSOR_LINEA_ZONA,
        )


def dibujar_umbrales(eje: Axes) -> None:
    """Líneas discontinuas en +2 y −2 °C."""
    for signo in (1, -1):
        eje.axhline(signo * UMBRAL_DESVIACION_C, color=COLOR_TEXTO_SUAVE,
                    linestyle="--", linewidth=0.9)


def dibujar_menos_fiable(eje: Axes, diferencias: list[DiferenciaHora]) -> None:
    """Franja azul en cada hora con aviso de «previsión menos fiable»."""
    horas = sorted({d.hora for d in diferencias if d.menos_fiable})
    for hora in horas:
        eje.axvspan(hora - MEDIA_HORA, hora + MEDIA_HORA,
                    color=AZUL_CLARO_FIGURAS, alpha=TRANSPARENCIA_FRANJA,
                    linewidth=0)


def dibujar_posibles_fallos(
    eje: Axes, diferencias: list[DiferenciaHora],
) -> None:
    """Punto morado en cada zona y hora con aviso de posible fallo, y el
    código de la zona junto al primero."""
    fallos = [d for d in diferencias if d.posible_fallo]
    eje.scatter([d.hora for d in fallos],
                [d.distancia_normal_c for d in fallos],
                s=TAMANO_PUNTO_FALLO, color=MORADO_FIGURAS, zorder=3)
    zonas_anotadas = set()
    for fallo in fallos:
        if fallo.zona in zonas_anotadas:
            continue
        zonas_anotadas.add(fallo.zona)
        eje.annotate(
            f"{fallo.zona}: posible fallo", (fallo.hora,
                                             fallo.distancia_normal_c),
            xytext=(8, 0), textcoords="offset points", va="center",
            fontsize=8, color=MORADO_FIGURAS,
        )


def leyenda_comun(eje: Axes) -> None:
    """Leyenda debajo del gráfico: las zonas y los dos avisos."""
    elementos = [
        Line2D([], [], color=COLORES_ZONAS[zona.codigo],
               linewidth=GROSOR_LINEA_ZONA * 1.6, label=zona.codigo)
        for zona in ZONAS
    ]
    elementos += [
        Line2D([], [], color=COLOR_TEXTO_SUAVE, linestyle="--",
               linewidth=0.9, label=f"±{UMBRAL_DESVIACION_C:.0f} °C"),
        Patch(color=AZUL_CLARO_FIGURAS, alpha=TRANSPARENCIA_FRANJA,
              label="Previsión menos fiable"),
        Line2D([], [], marker="o", linestyle="", color=MORADO_FIGURAS,
               label="Posible fallo de estación"),
    ]
    eje.legend(handles=elementos, loc="upper center",
               bbox_to_anchor=(0.5, -0.2), ncol=6, frameon=False,
               fontsize=7.5, labelcolor=COLOR_TEXTO, columnspacing=1.2,
               handlelength=1.6)


# =============================================================================
# Gráfico
# =============================================================================

def dibujar_deteccion_fallos(
    ruta: Path, diferencias: list[DiferenciaHora],
) -> None:
    """Guarda el gráfico de la detección de fallos de todo el festival."""
    figura, (arriba, abajo) = plt.subplots(
        2, 1, sharex=True, figsize=(ANCHO_PULGADAS, ALTO_FIGURA_PULGADAS),
    )
    for eje in (arriba, abajo):
        preparar_ejes(eje)
        eje_de_dias(eje)
        dibujar_umbrales(eje)

    dibujar_menos_fiable(arriba, diferencias)
    dibujar_lineas_zonas(arriba, diferencias, "diferencia_c")
    arriba.set_ylabel("Medido − fórmula (°C)")
    arriba.set_title("Todas las zonas a más de 2 °C de lo previsto → "
                     "previsión menos fiable", fontsize=8.5, loc="left",
                     color=COLOR_TEXTO)

    dibujar_lineas_zonas(abajo, diferencias, "distancia_normal_c")
    dibujar_posibles_fallos(abajo, diferencias)
    abajo.set_ylabel("Diferencia con lo normal (°C)")
    abajo.set_title("Una zona a más de 2 °C de las demás → posible fallo "
                    "de su estación", fontsize=8.5, loc="left",
                    color=COLOR_TEXTO)
    leyenda_comun(abajo)

    poner_titulo(
        figura,
        "Detección de fallos con lo medido en cada hora",
        "Diferencia entre el WBGT medido en la última hora y la fórmula "
        "del modelo, en cada zona y cada cálculo",
    )
    guardar(figura, ruta)

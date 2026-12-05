"""
Gráficos de cada zona con los resultados de la previsión.

Dibuja con la biblioteca matplotlib el WBGT medido y el previsto de las
zonas durante el festival, y los guarda como PNG en la carpeta
«resultados». Contiene:

- El gráfico de una zona, en grande, para el cuerpo del TFM.
- Una figura con un gráfico pequeño por zona (cuatro filas y dos
  columnas), todos con la misma escala, para comparar las ocho zonas de
  un vistazo.

En cada gráfico, lo medido va en negro, lo previsto 1 hora antes en el
azul de UNIR y lo previsto 24 horas antes en morado, con los umbrales de
la Tabla 3 (25, 28 y 31 °C) en sus colores.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.axes import Axes

from configuracion.prevision import UMBRALES_WBGT_C
from configuracion.recinto import ZONA_HORARIA, ZONAS
from prevision.analisis.estilo_graficos_prevision import (
    ALTO_TITULO_PULGADAS,
    ANCHO_PULGADAS,
    AZUL_UNIR,
    COLOR_MEDIDO,
    COLOR_TEXTO,
    COLORES_UMBRALES,
    GROSOR_LINEA,
    MORADO_FIGURAS,
    RESOLUCION_PPP,
    guardar,
    leyenda,
    nueva_figura,
    poner_titulo,
    preparar_ejes,
)
from prevision.analisis.lectura_previsiones_emitidas import (
    PrevisionEvaluada,
)

__author__ = "Andrea Llorente Gómez"


# =============================================================================
# Constantes
# =============================================================================

# Antelaciones que se dibujan y su color.
ANTELACIONES_DIBUJADAS: tuple[tuple[int, str], ...] = (
    (1, AZUL_UNIR), (24, MORADO_FIGURAS),
)

# Figura con una zona por gráfico: filas, columnas y alto.
FILAS_POR_ZONA: int = 4
COLUMNAS_POR_ZONA: int = 2
ALTO_POR_ZONA_PULGADAS: float = 8.6

# Margen arriba y abajo del eje del WBGT, en °C.
MARGEN_EJE_C: float = 1.0


# =============================================================================
# Un gráfico
# =============================================================================

def nombre_zona(codigo: str) -> str:
    """Nombre de la zona de la Tabla 5, p. ej., «Z1 · Escenario 1 …»."""
    for zona in ZONAS:
        if zona.codigo == codigo:
            return f"{codigo} · {zona.nombre}"
    return codigo


def dibujar_zona(
    eje: Axes, previsiones: list[PrevisionEvaluada], zona: str,
    grosor: float = GROSOR_LINEA,
) -> None:
    """WBGT medido y previsto de una zona, con los umbrales."""
    de_la_zona = [p for p in previsiones if p.zona == zona]
    medido = sorted({(p.hora_prevista, p.wbgt_medido_c) for p in de_la_zona})
    for umbral, color in zip(UMBRALES_WBGT_C, COLORES_UMBRALES):
        eje.axhline(umbral, color=color, linewidth=1, linestyle=":")
    eje.plot([m[0] for m in medido], [m[1] for m in medido],
             color=COLOR_MEDIDO, linewidth=grosor, label="Medido")
    for horizonte, color in ANTELACIONES_DIBUJADAS:
        puntos = sorted((p.hora_prevista, p.wbgt_previsto_c)
                        for p in de_la_zona if p.horizonte == horizonte)
        eje.plot([p[0] for p in puntos], [p[1] for p in puntos],
                 color=color, linewidth=grosor * 0.8, linestyle="--",
                 label=f"Previsto {horizonte} h antes")
    eje.xaxis.set_major_formatter(
        mdates.DateFormatter("%d/%m", tz=ZONA_HORARIA),
    )
    eje.xaxis.set_major_locator(mdates.DayLocator(tz=ZONA_HORARIA))


def limites_wbgt(previsiones: list[PrevisionEvaluada]) -> tuple[float, float]:
    """Mínimo y máximo del eje del WBGT, iguales para todas las zonas."""
    valores = [p.wbgt_medido_c for p in previsiones] + [
        p.wbgt_previsto_c for p in previsiones
        if p.horizonte in dict(ANTELACIONES_DIBUJADAS)
    ]
    return min(valores) - MARGEN_EJE_C, max(valores) + MARGEN_EJE_C


# =============================================================================
# Figuras
# =============================================================================

def dibujar_medido_y_previsto(
    ruta: Path, previsiones: list[PrevisionEvaluada], zona: str,
) -> None:
    """Una zona en grande."""
    figura, eje = nueva_figura(alto=4.0)
    dibujar_zona(eje, previsiones, zona)
    eje.set_ylabel("WBGT medio de la última hora (°C)")
    leyenda(eje, ncol=3, loc="upper right")
    poner_titulo(
        figura,
        f"WBGT medido y previsto en {nombre_zona(zona)}",
        "Líneas de puntos: umbrales de la Tabla 3 (25, 28 y 31 °C) · "
        "festival completo",
    )
    guardar(figura, ruta)


def dibujar_medido_y_previsto_por_zona(
    ruta: Path, previsiones: list[PrevisionEvaluada],
) -> None:
    """Un gráfico pequeño por zona, todos con la misma escala."""
    figura, ejes = plt.subplots(
        FILAS_POR_ZONA, COLUMNAS_POR_ZONA, sharex=True, sharey=True,
        figsize=(ANCHO_PULGADAS, ALTO_POR_ZONA_PULGADAS),
    )
    minimo, maximo = limites_wbgt(previsiones)
    for eje, zona in zip(ejes.flat, ZONAS):
        preparar_ejes(eje)
        dibujar_zona(eje, previsiones, zona.codigo, grosor=1.1)
        eje.set_ylim(minimo, maximo)
        eje.set_title(nombre_zona(zona.codigo), fontsize=8, loc="left",
                      color=COLOR_TEXTO)
        eje.tick_params(labelsize=7)
    manejadores, etiquetas = ejes.flat[0].get_legend_handles_labels()
    figura.legend(manejadores, etiquetas, loc="lower center", ncol=3,
                  frameon=False, fontsize=8, labelcolor=COLOR_TEXTO)
    figura.supylabel("WBGT medio de la última hora (°C)", fontsize=9,
                     color=COLOR_TEXTO)
    poner_titulo(
        figura,
        "WBGT medido y previsto en cada zona",
        "Misma escala en las ocho zonas · líneas de puntos: umbrales de la "
        "Tabla 3 (25, 28 y 31 °C)",
    )
    # Como guardar(), pero dejando sitio abajo para la leyenda común.
    figura.tight_layout(
        rect=(0, 0.04, 1, 1 - ALTO_TITULO_PULGADAS / ALTO_POR_ZONA_PULGADAS),
    )
    figura.savefig(ruta, dpi=RESOLUCION_PPP)
    plt.close(figura)

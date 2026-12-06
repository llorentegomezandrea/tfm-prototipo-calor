"""
Estilo común de los gráficos de los resultados de la previsión.

Reúne lo que comparten todos los gráficos, para que se vean iguales en el
TFM. Contiene:

- El tamaño (el ancho de la página del Word) y la resolución.
- Los colores: los azules del documento del TFM, un color fijo por
  método y un color fijo por zona (el del panel del director).
- Las funciones para crear una figura, darle título y subtítulo, preparar
  los ejes (también el de los días del festival), poner la leyenda y
  guardarla como PNG.

Lo usan también los gráficos de las alarmas (thingsboard/analisis), para
que todos los gráficos del TFM se vean iguales.

Los colores son los del Word: el azul de UNIR de los títulos (#0098CD)
para la previsión con corrección, el azul oscuro de las tablas (#1F4E79)
para la fórmula sola y gris para la persistencia. Amarillo, naranja y rojo
solo se usan en las líneas de los umbrales, porque son los colores de los
niveles.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

from pathlib import Path
from zoneinfo import ZoneInfo

import matplotlib

matplotlib.use("Agg")  # Dibuja en archivos, sin abrir ventanas.

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.axes import Axes

from configuracion.recinto import ZONA_HORARIA
from prevision.analisis.calculo_errores_prevision import (
    CON_CORRECCION,
    PERSISTENCIA,
    SIN_CORRECCION,
)

__author__ = "Andrea Llorente Gómez"


# =============================================================================
# Tamaño
# =============================================================================

# Ancho de la página del Word (16 cm) y alto normal de un gráfico.
ANCHO_PULGADAS: float = 6.3
ALTO_PULGADAS: float = 3.8
RESOLUCION_PPP: int = 200

# Alto que se reserva arriba para el título y el subtítulo.
ALTO_TITULO_PULGADAS: float = 0.55


# =============================================================================
# Colores
# =============================================================================

COLOR_TEXTO: str = "#333333"
COLOR_TEXTO_SUAVE: str = "#666666"
COLOR_CUADRICULA: str = "#E6E6E6"
COLOR_MEDIDO: str = "#191919"
COLOR_PERSISTENCIA: str = "#8C8C8C"

# Azules del documento del TFM.
AZUL_UNIR: str = "#0098CD"
AZUL_OSCURO_TABLAS: str = "#1F4E79"
AZUL_MEDIO_FIGURAS: str = "#4A86C4"
AZUL_CLARO_FIGURAS: str = "#9ABEE4"

# Morado, como los de las figuras del TFM, para lo previsto 24 horas antes
# (se distingue bien del azul de UNIR de lo previsto 1 hora antes).
MORADO_FIGURAS: str = "#7B3F99"

# Un color fijo por método, el mismo en todos los gráficos.
ESTILO_METODOS: dict[str, dict] = {
    CON_CORRECCION: {
        "color": AZUL_UNIR, "linestyle": "-",
        "label": "Previsión con corrección",
    },
    SIN_CORRECCION: {
        "color": AZUL_OSCURO_TABLAS, "linestyle": "-",
        "label": "Fórmula sola (sin corrección)",
    },
    PERSISTENCIA: {
        "color": COLOR_PERSISTENCIA, "linestyle": "--",
        "label": "Persistencia («seguirá igual que ahora»)",
    },
}

# Colores de los umbrales de la Tabla 3, los mismos que en el panel.
COLORES_UMBRALES: tuple[str, ...] = ("#F5C800", "#F07814", "#D71E1E")

# Color fijo de cada zona, el mismo que en el panel del director, para los
# gráficos con una línea por zona.
COLORES_ZONAS: dict[str, str] = {
    "Z1": "#0D3B8C",
    "Z2": "#64B5F6",
    "Z3": "#6A1B9A",
    "Z4": "#F48FB1",
    "Z5": "#8D6E63",
    "Z6": "#212121",
    "Z7": "#00ACC1",
    "Z8": "#BDBDBD",
}

# Eje de los días del festival.
FORMATO_DIA: str = "%d/%m"
HORAS_MARCAS_PEQUENAS: tuple[int, ...] = (6, 12, 18)
COLOR_CUADRICULA_DIA: str = "#BFBFBF"

GROSOR_LINEA: float = 1.6
TAMANO_PUNTO: float = 4.5


# =============================================================================
# Funciones comunes
# =============================================================================

def preparar_ejes(eje: Axes) -> None:
    """Ejes discretos: sin marco arriba ni a la derecha y cuadrícula suave."""
    for lado in ("top", "right"):
        eje.spines[lado].set_visible(False)
    for lado in ("left", "bottom"):
        eje.spines[lado].set_color(COLOR_TEXTO_SUAVE)
    eje.tick_params(colors=COLOR_TEXTO_SUAVE, labelsize=8)
    eje.grid(True, color=COLOR_CUADRICULA, linewidth=0.8)
    eje.set_axisbelow(True)
    eje.xaxis.label.set_color(COLOR_TEXTO)
    eje.yaxis.label.set_color(COLOR_TEXTO)
    eje.xaxis.label.set_size(9)
    eje.yaxis.label.set_size(9)


def nueva_figura(alto: float = ALTO_PULGADAS) -> tuple[plt.Figure, Axes]:
    """Crea una figura del ancho de la página, con un solo gráfico."""
    figura, eje = plt.subplots(figsize=(ANCHO_PULGADAS, alto))
    preparar_ejes(eje)
    return figura, eje


def poner_titulo(figura: plt.Figure, titulo: str, subtitulo: str) -> None:
    """Título y subtítulo arriba a la izquierda de la figura."""
    alto = figura.get_figheight()
    figura.text(0.01, 1 - 0.08 / alto, titulo, ha="left", va="top",
                fontsize=10.5, fontweight="bold", color=COLOR_TEXTO)
    figura.text(0.01, 1 - 0.33 / alto, subtitulo, ha="left", va="top",
                fontsize=8, color=COLOR_TEXTO_SUAVE)


def leyenda(eje: Axes, **opciones) -> None:
    """Leyenda sin marco y con el texto en gris oscuro."""
    eje.legend(frameon=False, fontsize=8, labelcolor=COLOR_TEXTO, **opciones)


def eje_de_dias(eje: Axes) -> None:
    """Eje horizontal con los días del festival, en hora de Madrid.

    Una marca con la fecha a las 00:00 de cada día («08/07») y marcas
    pequeñas a las 06:00, 12:00 y 18:00.
    """
    zona_horaria = ZoneInfo(ZONA_HORARIA)
    eje.xaxis.set_major_locator(mdates.DayLocator(tz=zona_horaria))
    eje.xaxis.set_major_formatter(
        mdates.DateFormatter(FORMATO_DIA, tz=zona_horaria),
    )
    eje.xaxis.set_minor_locator(
        mdates.HourLocator(byhour=HORAS_MARCAS_PEQUENAS, tz=zona_horaria),
    )
    eje.grid(True, which="major", axis="x", color=COLOR_CUADRICULA_DIA,
             linewidth=0.9)


def guardar(figura: plt.Figure, ruta: Path) -> None:
    """Ajusta los márgenes bajo el título, guarda el PNG y cierra."""
    alto = figura.get_figheight()
    figura.tight_layout(rect=(0, 0, 1, 1 - ALTO_TITULO_PULGADAS / alto))
    figura.savefig(ruta, dpi=RESOLUCION_PPP)
    plt.close(figura)

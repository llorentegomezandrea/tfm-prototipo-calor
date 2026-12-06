"""
Gráfico de un ejemplo real de la histéresis de las alarmas.

Toma la primera vez que salta una alarma de nivel en una zona (por
defecto, «Nivel rojo» en Z1) y enseña:

- Arriba, el WBGT medio de la última hora, en escalones porque cada valor
  se mantiene hasta el cálculo siguiente, con el umbral con el que salta
  la alarma (p. ej., 31 °C) y el umbral con el que se apaga con
  histéresis (0,5 °C por debajo, 30,5 °C).
- Abajo, cuándo está encendida la alarma sin histéresis (se apaga al
  bajar del umbral) y con ella (se apaga al bajar 0,5 °C más).

Así se ve con datos de la simulación que, con histéresis, la alarma se
apaga un poco más tarde, cuando el WBGT ya ha bajado de verdad (apartado
4.3.4 del TFM).

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.axes import Axes

from configuracion.alarmas import (
    CLAVE_WBGT_MEDIA_HORA,
    MARGEN_APAGADO_ALARMA_C,
    REGLAS_ALARMA_NIVEL,
)
from configuracion.prevision import UMBRALES_WBGT_C
from configuracion.recinto import ZONA_HORARIA
from prevision.analisis.estilo_graficos_prevision import (
    ANCHO_PULGADAS,
    AZUL_OSCURO_TABLAS,
    COLOR_TEXTO,
    COLOR_TEXTO_SUAVE,
    COLORES_UMBRALES,
    GROSOR_LINEA,
    guardar,
    leyenda,
    poner_titulo,
    preparar_ejes,
)
from thingsboard.analisis.estados_alarmas import alarma_encendida, tramos
from thingsboard.analisis.lectura_series_zonas import (
    Series,
    niveles_emparejados,
    serie_numerica,
)

__author__ = "Andrea Llorente Gómez"

ALTO_FIGURA_PULGADAS: float = 4.5
PROPORCION_EJES: tuple[int, int] = (4, 1)

# Tiempo que se enseña antes de que salte la alarma y después de que se
# apague.
MARGEN_VENTANA: timedelta = timedelta(hours=1)
DURACION_MAXIMA_NIVEL: timedelta = timedelta(minutes=20)
ALTO_BARRA: float = 0.6
FORMATO_HORA: str = "%H:%M"
MINUTOS_MARCAS: tuple[int, ...] = (0, 30)


# =============================================================================
# Datos del ejemplo
# =============================================================================

def primer_episodio(
    horas: list[datetime], estados: list[bool],
) -> tuple[datetime, datetime] | None:
    """Hora a la que salta la alarma por primera vez y hora a la que se
    apaga (o None si no salta nunca)."""
    episodios = [
        (inicio, fin) for inicio, fin, encendida in
        tramos(horas, estados, DURACION_MAXIMA_NIVEL) if encendida
    ]
    return episodios[0] if episodios else None


def hora_apagado(
    horas: list[datetime], estados: list[bool], desde: datetime,
) -> datetime | None:
    """Primera hora a partir de «desde» con la alarma apagada."""
    for hora, encendida in zip(horas, estados, strict=True):
        if hora > desde and not encendida:
            return hora
    return None


# =============================================================================
# Partes del gráfico
# =============================================================================

def dibujar_wbgt(
    eje: Axes, wbgt: list[tuple[datetime, float]], umbral: float,
    nombre_alarma: str,
) -> None:
    """WBGT medio con el umbral de la alarma y el de apagarla."""
    eje.plot([h for h, _ in wbgt], [v for _, v in wbgt],
             color=AZUL_OSCURO_TABLAS, linewidth=GROSOR_LINEA,
             drawstyle="steps-post", label="WBGT medio (última hora)")
    color = COLORES_UMBRALES[-1]
    eje.axhline(umbral, color=color, linewidth=1.2,
                label=f"{umbral:.1f} °C: salta «{nombre_alarma}»".replace(
                    ".", ","))
    eje.axhline(umbral - MARGEN_APAGADO_ALARMA_C, color=color,
                linewidth=1.2, linestyle="--",
                label=(f"{umbral - MARGEN_APAGADO_ALARMA_C:.1f} °C: se apaga "
                       "con histéresis").replace(".", ","))
    eje.set_ylabel("WBGT (°C)")


def dibujar_estados(
    eje: Axes, horas: list[datetime], filas: dict[str, list[bool]],
) -> None:
    """Una fila por caso, con barra roja cuando la alarma está encendida."""
    for posicion, estados in enumerate(filas.values()):
        for inicio, fin, encendida in tramos(horas, estados,
                                             DURACION_MAXIMA_NIVEL):
            if not encendida:
                continue
            izquierda = mdates.date2num(inicio)
            eje.broken_barh(
                [(izquierda, mdates.date2num(fin) - izquierda)],
                (posicion - ALTO_BARRA / 2, ALTO_BARRA),
                facecolors=COLORES_UMBRALES[-1], linewidth=0,
            )
    eje.set_yticks(range(len(filas)), list(filas))
    eje.set_ylim(len(filas) - 0.5, -0.5)
    eje.grid(False, axis="y")


def eje_de_horas(eje: Axes) -> None:
    """Marcas cada media hora, en hora de Madrid."""
    zona_horaria = ZoneInfo(ZONA_HORARIA)
    eje.xaxis.set_major_locator(
        mdates.MinuteLocator(byminute=MINUTOS_MARCAS, tz=zona_horaria),
    )
    eje.xaxis.set_major_formatter(
        mdates.DateFormatter(FORMATO_HORA, tz=zona_horaria),
    )


# =============================================================================
# Gráfico
# =============================================================================

def dibujar_ejemplo_histeresis(
    ruta: Path, series: Series, zona: str, nivel_minimo: int,
) -> bool:
    """Guarda el ejemplo de la histéresis de una zona y una alarma.

    Returns:
        False si esa alarma no saltó nunca en esa zona (no hay gráfico).
    """
    horas, niveles, para_apagar = niveles_emparejados(series, zona)
    con = alarma_encendida(niveles, para_apagar, nivel_minimo)
    sin = alarma_encendida(niveles, para_apagar, nivel_minimo,
                           con_histeresis=False)
    episodio = primer_episodio(horas, con)
    if episodio is None:
        return False
    salta, _ = episodio
    apaga_sin = hora_apagado(horas, sin, salta)
    apaga_con = hora_apagado(horas, con, salta)
    desde = salta - MARGEN_VENTANA
    hasta = (apaga_con or episodio[1]) + MARGEN_VENTANA

    en_ventana = [i for i, h in enumerate(horas) if desde <= h <= hasta]
    horas_ventana = [horas[i] for i in en_ventana]
    wbgt = [(h, v) for h, v in serie_numerica(series, zona,
                                              CLAVE_WBGT_MEDIA_HORA)
            if desde <= h <= hasta]
    regla = REGLAS_ALARMA_NIVEL[nivel_minimo - 1]

    figura, (arriba, abajo) = plt.subplots(
        2, 1, sharex=True, figsize=(ANCHO_PULGADAS, ALTO_FIGURA_PULGADAS),
        gridspec_kw={"height_ratios": PROPORCION_EJES},
    )
    for eje in (arriba, abajo):
        preparar_ejes(eje)
    dibujar_wbgt(arriba, wbgt, UMBRALES_WBGT_C[nivel_minimo - 1],
                 regla.nombre)
    dibujar_estados(abajo, horas_ventana, {
        "Sin histéresis": [sin[i] for i in en_ventana],
        "Con histéresis": [con[i] for i in en_ventana],
    })
    for hora in (apaga_sin, apaga_con):
        if hora is not None:
            for eje in (arriba, abajo):
                eje.axvline(hora, color=COLOR_TEXTO_SUAVE, linewidth=0.8,
                            linestyle=":")
    abajo.set_xlim(desde, hasta)
    eje_de_horas(abajo)
    # La leyenda va debajo de todo, para que no tape la curva del WBGT.
    lineas, textos = arriba.get_legend_handles_labels()
    leyenda(abajo, handles=lineas, labels=textos, loc="upper center",
            bbox_to_anchor=(0.5, -0.45), ncol=3, columnspacing=0.9,
            handlelength=1.5)
    abajo.tick_params(axis="y", labelsize=8, labelcolor=COLOR_TEXTO)

    zona_horaria = ZoneInfo(ZONA_HORARIA)
    texto_hora = (lambda hora: "—" if hora is None else
                  hora.astimezone(zona_horaria).strftime(FORMATO_HORA))
    poner_titulo(
        figura,
        f"Histéresis de la alarma «{regla.nombre}» en {zona}, "
        f"{salta.astimezone(zona_horaria):%d/%m/%Y}",
        f"Salta a las {texto_hora(salta)}. Sin histéresis se apagaría a "
        f"las {texto_hora(apaga_sin)}; con histéresis se apaga a las "
        f"{texto_hora(apaga_con)}.",
    )
    guardar(figura, ruta)
    return True

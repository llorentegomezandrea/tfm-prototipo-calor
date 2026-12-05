"""
Gráficos generales de los resultados de la previsión.

Dibuja con la biblioteca matplotlib los gráficos del apartado 4.3.5 del
TFM que juntan las ocho zonas, y los guarda como PNG en la carpeta
«resultados». Contiene una función por gráfico:

- Error medio según las horas de antelación, con y sin corrección.
- Horas con el nivel por calor acertado según la antelación, comparado
  con la persistencia.
- Sesgo de la fórmula según la hora del día (si se pasa o se queda corta).
- Error del modelo de cada día, tras cada reentrenamiento.
- Matriz de confusión de los niveles, a 1 hora y a 24 horas.

Los gráficos de cada zona están en graficos_por_zona_prevision.py, y el
estilo común, en estilo_graficos_prevision.py.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

from datetime import date
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.axes import Axes
from matplotlib.colors import LinearSegmentedColormap, PowerNorm
from matplotlib.patches import Patch

from configuracion.prevision import NIVELES
from prevision.analisis.calculo_errores_prevision import (
    PERSISTENCIA,
    ResumenErrores,
)
from prevision.analisis.estilo_graficos_prevision import (
    ALTO_PULGADAS,
    ANCHO_PULGADAS,
    AZUL_CLARO_FIGURAS,
    AZUL_MEDIO_FIGURAS,
    AZUL_OSCURO_TABLAS,
    AZUL_UNIR,
    COLOR_TEXTO,
    COLOR_TEXTO_SUAVE,
    ESTILO_METODOS,
    GROSOR_LINEA,
    TAMANO_PUNTO,
    guardar,
    leyenda,
    nueva_figura,
    poner_titulo,
)

__author__ = "Andrea Llorente Gómez"


# =============================================================================
# Constantes
# =============================================================================

# Marcas del eje de las horas de antelación.
MARCAS_ANTELACION: tuple[int, ...] = (1, 3, 6, 9, 12, 15, 18, 21, 24)

# Tonos de azul, de claro a oscuro, para las horas de antelación.
TONOS_ANTELACION: tuple[str, ...] = (AZUL_CLARO_FIGURAS, AZUL_MEDIO_FIGURAS,
                                     AZUL_UNIR, AZUL_OSCURO_TABLAS)

# Sesgo: azul oscuro si la fórmula se pasa y azul claro si se queda corta.
COLOR_SE_PASA: str = AZUL_OSCURO_TABLAS
COLOR_SE_QUEDA_CORTA: str = AZUL_CLARO_FIGURAS

# Matriz de confusión: de blanco a azul oscuro, con raíz cuadrada para que
# también se vean las casillas con pocos casos.
EXPONENTE_ESCALA_MATRIZ: float = 0.5
LIMITE_TEXTO_BLANCO: float = 0.6
ESCALA_MATRIZ: LinearSegmentedColormap = LinearSegmentedColormap.from_list(
    "azules_tfm", ["#FFFFFF", AZUL_CLARO_FIGURAS, AZUL_OSCURO_TABLAS],
)

# Horas de montaje con las que aprende el primer modelo (10 días × 24).
HORAS_MONTAJE: int = 240


# =============================================================================
# Gráficos según la antelación
# =============================================================================

def dibujar_segun_antelacion(
    eje: Axes,
    errores: dict[str, dict[int, ResumenErrores]],
    campo: str,
    etiqueta_eje_y: str,
) -> None:
    """Una línea por método con un valor según las horas de antelación."""
    for metodo, por_horizonte in errores.items():
        estilo = ESTILO_METODOS[metodo]
        horizontes = list(por_horizonte)
        valores = [getattr(r, campo) for r in por_horizonte.values()]
        eje.plot(horizontes, valores, marker="o", markersize=TAMANO_PUNTO,
                 linewidth=GROSOR_LINEA, **estilo)
    eje.set_xlabel("Horas de antelación de la previsión")
    eje.set_ylabel(etiqueta_eje_y)
    eje.set_xticks(MARCAS_ANTELACION)
    eje.set_xlim(0.5, 24.5)
    eje.set_ylim(bottom=0)
    leyenda(eje, loc="lower left")


def dibujar_error_segun_antelacion(
    ruta: Path, errores: dict[str, dict[int, ResumenErrores]],
) -> None:
    """Error medio absoluto según las horas de antelación.

    Solo con la previsión con corrección y la fórmula sola. La
    persistencia llega a casi 8 °C a 12 horas y, en la misma escala, no se
    verían las diferencias entre las otras dos; su error está en la tabla
    y su acierto de nivel, en el otro gráfico.
    """
    del_modelo = {metodo: por_horizonte
                  for metodo, por_horizonte in errores.items()
                  if metodo != PERSISTENCIA}
    figura, eje = nueva_figura()
    dibujar_segun_antelacion(eje, del_modelo, "error_medio_c",
                             "Error medio absoluto (°C)")
    poner_titulo(
        figura,
        "Error de la previsión del WBGT según la antelación",
        "Diferencia media, sin signo, entre el WBGT previsto y el medido · "
        "8 zonas, festival completo",
    )
    guardar(figura, ruta)


def dibujar_acierto_segun_antelacion(
    ruta: Path, errores: dict[str, dict[int, ResumenErrores]],
) -> None:
    """Porcentaje de horas con el nivel por calor acertado."""
    figura, eje = nueva_figura()
    dibujar_segun_antelacion(eje, errores, "acierto_nivel_pct",
                             "Horas con el nivel acertado (%)")
    poner_titulo(
        figura,
        "Nivel por calor (WBGT) acertado según la antelación",
        "Nivel de la Tabla 3 sin la densidad · comparado con la "
        "persistencia, la previsión más simple · 8 zonas",
    )
    guardar(figura, ruta)


# =============================================================================
# Sesgo según la hora del día
# =============================================================================

def dibujar_sesgo_por_hora_del_dia(
    ruta: Path, errores: dict[int, ResumenErrores],
) -> None:
    """Barras con el error medio con signo de la fórmula en cada hora."""
    figura, eje = nueva_figura()
    horas = list(errores)
    sesgos = [r.sesgo_c for r in errores.values()]
    colores = [COLOR_SE_PASA if s > 0 else COLOR_SE_QUEDA_CORTA
               for s in sesgos]
    eje.bar(horas, sesgos, color=colores, width=0.75)
    eje.axhline(0, color=COLOR_TEXTO_SUAVE, linewidth=0.8)
    eje.set_xlabel("Hora del día prevista")
    eje.set_ylabel("Sesgo de la fórmula (°C)")
    eje.set_xticks(range(0, 24, 2))
    eje.set_xticklabels([f"{h:02d}" for h in range(0, 24, 2)])
    eje.legend(
        handles=[
            Patch(color=COLOR_SE_PASA, label="Se pasa (prevé más calor)"),
            Patch(color=COLOR_SE_QUEDA_CORTA,
                  label="Se queda corta (prevé menos calor)"),
        ],
        frameon=False, fontsize=8, labelcolor=COLOR_TEXTO, loc="upper left",
    )
    poner_titulo(
        figura,
        "Sesgo de la fórmula del WBGT según la hora del día",
        "Media del error con signo (previsto − medido), con todas las "
        "antelaciones · 8 zonas",
    )
    guardar(figura, ruta)


# =============================================================================
# Error del modelo de cada día
# =============================================================================

def etiqueta_dia(dia: date, horas_festival: int) -> str:
    """Etiqueta de un día del modelo, con las horas con las que aprendió,
    p. ej., «09/07» y debajo «240 + 29 h»."""
    return f"{dia.strftime('%d/%m')}\n{HORAS_MONTAJE} + {horas_festival} h"


def dibujar_error_por_dia_modelo(
    ruta: Path,
    errores: dict[date, dict[int, ResumenErrores]],
    horas_festival: dict[date, int],
) -> None:
    """Barras agrupadas: un grupo por día del modelo y una barra por
    antelación."""
    figura, eje = nueva_figura(alto=ALTO_PULGADAS + 0.3)
    dias = list(errores)
    horizontes = sorted({h for por_h in errores.values() for h in por_h})
    ancho = 0.8 / len(horizontes)
    for n, (tono, horizonte) in enumerate(zip(TONOS_ANTELACION, horizontes)):
        posiciones, valores = [], []
        for i, dia in enumerate(dias):
            resumen = errores[dia].get(horizonte)
            if resumen:
                posiciones.append(i - 0.4 + ancho * (n + 0.5))
                valores.append(resumen.error_medio_c)
        eje.bar(posiciones, valores, width=ancho * 0.9, color=tono,
                label=f"Previsión a {horizonte} h")
    eje.set_xticks(range(len(dias)))
    eje.set_xticklabels([etiqueta_dia(d, horas_festival[d]) for d in dias],
                        fontsize=8)
    eje.set_xlabel("Día del modelo (horas con las que aprendió: montaje + "
                   "festival)")
    eje.set_ylabel("Error medio absoluto (°C)")
    eje.set_ylim(0, max(r.error_medio_c for por_h in errores.values()
                        for r in por_h.values()) * 1.3)
    eje.grid(False, axis="x")
    leyenda(eje, ncol=len(horizontes), loc="upper left")
    poner_titulo(
        figura,
        "Error de la previsión del WBGT con el modelo de cada día",
        "El modelo se reentrena cada día a las 05:00 con todas las horas "
        "medidas · previsión con corrección · 8 zonas",
    )
    guardar(figura, ruta)


# =============================================================================
# Matriz de confusión de los niveles
# =============================================================================

def dibujar_matriz(eje: Axes, matriz: list[list[int]], titulo: str) -> None:
    """Una matriz: filas = nivel medido, columnas = nivel previsto."""
    maximo = max(max(fila) for fila in matriz) or 1
    escala = PowerNorm(gamma=EXPONENTE_ESCALA_MATRIZ, vmin=0, vmax=maximo)
    eje.imshow(matriz, cmap=ESCALA_MATRIZ, norm=escala)
    for medido, fila in enumerate(matriz):
        for previsto, cuenta in enumerate(fila):
            color = ("#FFFFFF" if escala(cuenta) > LIMITE_TEXTO_BLANCO
                     else COLOR_TEXTO)
            eje.text(previsto, medido, str(cuenta), ha="center",
                     va="center", fontsize=8, color=color)
    eje.set_xticks(range(len(NIVELES)))
    eje.set_yticks(range(len(NIVELES)))
    eje.set_xticklabels(NIVELES, fontsize=8, color=COLOR_TEXTO_SUAVE)
    eje.set_yticklabels(NIVELES, fontsize=8, color=COLOR_TEXTO_SUAVE)
    eje.set_xlabel("Nivel previsto", fontsize=9, color=COLOR_TEXTO)
    eje.set_ylabel("Nivel medido", fontsize=9, color=COLOR_TEXTO)
    eje.set_title(titulo, fontsize=9, color=COLOR_TEXTO)
    for lado in eje.spines.values():
        lado.set_visible(False)


def dibujar_matrices_confusion(
    ruta: Path, matrices: dict[int, list[list[int]]],
) -> None:
    """Una matriz de confusión por antelación, una al lado de la otra."""
    figura, ejes = plt.subplots(1, len(matrices),
                                figsize=(ANCHO_PULGADAS, 3.7))
    for eje, (horizonte, matriz) in zip(ejes, matrices.items()):
        dibujar_matriz(eje, matriz, f"Previsión a {horizonte} h")
    poner_titulo(
        figura,
        "Matriz de confusión del nivel por calor (WBGT)",
        "Casos = zonas × horas · diagonal: aciertos · a la derecha: falsas "
        "alarmas · a la izquierda: avisos que faltan",
    )
    guardar(figura, ruta)

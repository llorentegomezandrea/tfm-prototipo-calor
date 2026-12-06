"""
Análisis de los resultados de la previsión de una simulación completa.

Compara lo que previó el programa de previsión con el WBGT que se midió
después y guarda las tablas y los gráficos del apartado 4.3.5 del TFM en
la carpeta «resultados/<nombre del registro>». Responde a seis preguntas:

1. ¿Cuánto se equivoca la previsión según las horas de antelación?
2. ¿Ayuda la corrección de cada hora con lo medido?
3. ¿Aporta algo el modelo frente a la persistencia («seguirá igual que
   ahora»), la previsión más simple posible?
4. ¿Mejora el modelo tras cada reentrenamiento nocturno?
5. ¿En qué horas del día se equivoca más, y sirve el aviso de «previsión
   menos fiable»?
6. ¿Cuándo avisó el programa de «previsión menos fiable» y de un
   «posible fallo de estación» (versión 3)?

Se ejecuta después de una simulación completa con el programa de
previsión. Por defecto usa el registro más reciente:

    python -m prevision.analizar_resultados_prevision
    python -m prevision.analizar_resultados_prevision --registro \\
        registros/previsiones_emitidas_2026-12-05_12-24.csv

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import argparse
import logging
from pathlib import Path

from prevision.analisis.calculo_errores_prevision import (
    CON_CORRECCION,
    PERSISTENCIA,
    SIN_CORRECCION,
    errores_por_dia_modelo,
    errores_por_hora_del_dia,
    errores_por_horizonte,
    errores_por_zona,
    errores_segun_aviso,
    horas_del_festival_aprendidas,
    matriz_niveles,
    resumir,
    solo_comparables,
)
from prevision.analisis.diferencias_medido_formula import leer_diferencias
from prevision.analisis.grafico_deteccion_fallos import (
    dibujar_deteccion_fallos,
)
from prevision.analisis.graficos_por_zona_prevision import (
    dibujar_medido_y_previsto,
    dibujar_medido_y_previsto_por_zona,
)
from prevision.analisis.graficos_resultados_prevision import (
    dibujar_acierto_segun_antelacion,
    dibujar_error_por_dia_modelo,
    dibujar_error_segun_antelacion,
    dibujar_matrices_confusion,
    dibujar_sesgo_por_hora_del_dia,
)
from prevision.analisis.lectura_previsiones_emitidas import (
    leer_filas,
    leer_previsiones_evaluadas,
)
from prevision.analisis.tablas_resultados_prevision import (
    guardar_errores_por_dia_modelo,
    guardar_errores_por_hora_del_dia,
    guardar_errores_por_horizonte,
    guardar_errores_por_zona,
    guardar_errores_segun_aviso,
    guardar_matriz_niveles,
)
from simulacion.datos_meteorologicos.descarga_open_meteo import (
    RAIZ_REPOSITORIO,
)
from simulacion.terminal.mensajes_terminal import configurar_mensajes

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger("analizar_resultados_prevision")


# =============================================================================
# Constantes
# =============================================================================

CARPETA_REGISTROS: Path = RAIZ_REPOSITORIO / "registros"
CARPETA_RESULTADOS: Path = RAIZ_REPOSITORIO / "resultados"
PATRON_REGISTROS: str = "previsiones_emitidas_*.csv"

METODOS: tuple[str, ...] = (CON_CORRECCION, SIN_CORRECCION, PERSISTENCIA)

# Horas de antelación que se comparan día a día y en las tablas de niveles.
HORIZONTES_POR_DIA: tuple[int, ...] = (1, 6, 12, 24)
HORIZONTES_MATRIZ: tuple[int, ...] = (1, 24)

# El aviso de «menos fiable» se mira en las 3 primeras horas, las que el
# director tiene más en cuenta.
HORIZONTE_MAXIMO_AVISO: int = 3

# Zona del gráfico grande de medido y previsto (además hay una figura con
# las ocho zonas).
ZONA_POR_DEFECTO: str = "Z1"

CODIGO_SALIDA_ERROR: int = 1


# =============================================================================
# Programa
# =============================================================================

def leer_argumentos() -> argparse.Namespace:
    """Lee las opciones con las que se ejecuta el programa."""
    analizador = argparse.ArgumentParser(
        description=(
            "Compara lo previsto con lo medido en una simulación completa "
            "y guarda las tablas y los gráficos de los resultados."
        ),
        epilog=(
            "Prototipo del TFM «Diseño de una arquitectura IoT para la "
            "gestión del riesgo por estrés térmico en festivales al aire "
            f"libre». Autora: {__author__}."
        ),
    )
    analizador.add_argument(
        "--registro",
        type=Path,
        help="CSV de lo previsto (por defecto, el más reciente de registros)",
    )
    analizador.add_argument(
        "--zona",
        default=ZONA_POR_DEFECTO,
        help=f"zona del gráfico grande de medido y previsto (por defecto, "
             f"{ZONA_POR_DEFECTO})",
    )
    analizador.add_argument(
        "--detallado",
        action="store_true",
        help="muestra también los mensajes de detalle (DEBUG)",
    )
    return analizador.parse_args()


def registro_mas_reciente() -> Path:
    """El CSV de lo previsto más reciente de la carpeta registros.

    Raises:
        FileNotFoundError: si no hay ninguno.
    """
    registros = sorted(CARPETA_REGISTROS.glob(PATRON_REGISTROS))
    if not registros:
        raise FileNotFoundError(
            f"No hay ningún {PATRON_REGISTROS} en {CARPETA_REGISTROS}",
        )
    return registros[-1]


def mostrar_resumen(previsiones: list) -> None:
    """Muestra en la terminal el resumen de cada método."""
    for metodo in METODOS:
        resumen = resumir(previsiones, metodo)
        registro.info(
            "%-15s error medio %.2f °C  sesgo %+.2f °C  nivel acertado "
            "%.1f %%", metodo, resumen.error_medio_c, resumen.sesgo_c,
            resumen.acierto_nivel_pct,
        )


def main() -> None:
    """Analiza el registro y guarda las tablas y los gráficos."""
    argumentos = leer_argumentos()
    configurar_mensajes(argumentos.detallado)
    try:
        ruta_registro = argumentos.registro or registro_mas_reciente()
    except FileNotFoundError as error:
        registro.error("%s", error)
        raise SystemExit(CODIGO_SALIDA_ERROR) from error

    todas = leer_previsiones_evaluadas(ruta_registro)
    previsiones = solo_comparables(todas)
    registro.info(
        "Registro %s: %d previsiones con WBGT medido",
        ruta_registro.name, len(previsiones),
    )
    carpeta = CARPETA_RESULTADOS / ruta_registro.stem
    carpeta.mkdir(parents=True, exist_ok=True)
    mostrar_resumen(previsiones)

    por_horizonte = errores_por_horizonte(previsiones, METODOS)
    por_dia = errores_por_dia_modelo(
        previsiones, HORIZONTES_POR_DIA, CON_CORRECCION,
    )
    # Con todas las previsiones, para contar también la primera hora medida.
    horas_festival = horas_del_festival_aprendidas(todas, por_dia)
    por_hora = errores_por_hora_del_dia(previsiones, SIN_CORRECCION)
    por_zona = {
        metodo: errores_por_zona(previsiones, metodo)
        for metodo in (CON_CORRECCION, SIN_CORRECCION)
    }
    segun_aviso = {
        metodo: errores_segun_aviso(previsiones, HORIZONTE_MAXIMO_AVISO,
                                    metodo)
        for metodo in (CON_CORRECCION, SIN_CORRECCION)
    }
    matrices = {
        horizonte: matriz_niveles(previsiones, horizonte, CON_CORRECCION)
        for horizonte in HORIZONTES_MATRIZ
    }

    guardar_errores_por_horizonte(
        carpeta / "errores_segun_antelacion.csv", por_horizonte,
    )
    guardar_errores_por_dia_modelo(
        carpeta / "errores_por_dia_del_modelo.csv", por_dia,
    )
    guardar_errores_por_hora_del_dia(
        carpeta / "errores_por_hora_del_dia.csv", por_hora,
    )
    guardar_errores_por_zona(carpeta / "errores_por_zona.csv", por_zona)
    guardar_errores_segun_aviso(
        carpeta / "errores_segun_aviso_menos_fiable.csv", segun_aviso,
    )
    for horizonte, matriz in matrices.items():
        guardar_matriz_niveles(
            carpeta / f"matriz_confusion_niveles_{horizonte}h.csv",
            matriz,
        )
    registro.info("Tablas guardadas en %s",
                  carpeta.relative_to(RAIZ_REPOSITORIO))

    dibujar_error_segun_antelacion(
        carpeta / "error_segun_antelacion.png", por_horizonte,
    )
    dibujar_acierto_segun_antelacion(
        carpeta / "acierto_nivel_segun_antelacion.png", por_horizonte,
    )
    dibujar_sesgo_por_hora_del_dia(
        carpeta / "sesgo_por_hora_del_dia.png", por_hora,
    )
    dibujar_error_por_dia_modelo(
        carpeta / "error_por_dia_del_modelo.png", por_dia, horas_festival,
    )
    dibujar_medido_y_previsto(
        carpeta / f"medido_y_previsto_{argumentos.zona.lower()}.png",
        previsiones, argumentos.zona,
    )
    dibujar_medido_y_previsto_por_zona(
        carpeta / "medido_y_previsto_por_zona.png", previsiones,
    )
    dibujar_matrices_confusion(
        carpeta / "matriz_confusion_niveles.png", matrices,
    )
    dibujar_deteccion_fallos(
        carpeta / "deteccion_fallos.png",
        leer_diferencias(leer_filas(ruta_registro)),
    )
    registro.info("Gráficos guardados en %s",
                  carpeta.relative_to(RAIZ_REPOSITORIO))


if __name__ == "__main__":
    main()

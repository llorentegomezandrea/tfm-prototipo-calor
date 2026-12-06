"""
Gráficos de las alarmas de una simulación completa (versión 3).

Dibuja, con el CSV que guarda thingsboard/descarga_series_zonas.py, los
dos gráficos de las alarmas para el TFM (apartados 4.3.4 y 4.3.5):

- cronograma_alarmas.png: las alarmas encendidas en cada zona durante
  todo el festival.
- ejemplo_histeresis_<zona>.png: la primera vez que salta una alarma de
  nivel en una zona, con histéresis y sin ella (por defecto, «Nivel rojo»
  en Z1).

No necesita ThingsBoard. Se ejecuta desde la raíz del repositorio:

    python -m thingsboard.descarga_series_zonas   # una vez, con ThingsBoard
    python -m thingsboard.graficos_alarmas
    python -m thingsboard.graficos_alarmas --zona Z3 --nivel 2

Guarda los gráficos en resultados/alarmas/.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import argparse
import logging
from pathlib import Path

from configuracion.alarmas import REGLAS_ALARMA_NIVEL
from configuracion.recinto import ZONAS
from simulacion.terminal.mensajes_terminal import configurar_mensajes
from thingsboard.analisis.grafico_cronograma_alarmas import (
    dibujar_cronograma_alarmas,
)
from thingsboard.analisis.grafico_ejemplo_histeresis import (
    dibujar_ejemplo_histeresis,
)
from thingsboard.analisis.lectura_series_zonas import (
    RUTA_SERIES_POR_DEFECTO,
    leer_series,
)

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger("graficos_alarmas")

RAIZ_REPOSITORIO: Path = Path(__file__).resolve().parents[1]
CARPETA_GRAFICOS: Path = RAIZ_REPOSITORIO / "resultados" / "alarmas"

ZONA_POR_DEFECTO: str = "Z1"
NIVEL_POR_DEFECTO: int = 3  # «Nivel rojo»

CODIGO_SALIDA_ERROR: int = 1


def leer_argumentos() -> argparse.Namespace:
    """Lee las opciones con las que se ejecuta el programa."""
    analizador = argparse.ArgumentParser(
        description=(
            "Dibuja los gráficos de las alarmas de una simulación completa "
            "con los datos descargados de ThingsBoard."
        ),
        epilog=(
            "Prototipo del TFM «Diseño de una arquitectura IoT para la "
            "gestión del riesgo por estrés térmico en festivales al aire "
            f"libre». Autora: {__author__}."
        ),
    )
    analizador.add_argument(
        "--series",
        type=Path,
        default=RAIZ_REPOSITORIO / RUTA_SERIES_POR_DEFECTO,
        help=f"CSV con los datos (por defecto, {RUTA_SERIES_POR_DEFECTO})",
    )
    analizador.add_argument(
        "--zona",
        default=ZONA_POR_DEFECTO,
        choices=[zona.codigo for zona in ZONAS],
        help=f"zona del ejemplo de la histéresis (por defecto, "
             f"{ZONA_POR_DEFECTO})",
    )
    analizador.add_argument(
        "--nivel",
        type=int,
        default=NIVEL_POR_DEFECTO,
        choices=[regla.nivel_minimo for regla in REGLAS_ALARMA_NIVEL],
        help="alarma del ejemplo: 1 amarillo, 2 naranja o 3 rojo (por "
             f"defecto, {NIVEL_POR_DEFECTO})",
    )
    analizador.add_argument(
        "--detallado",
        action="store_true",
        help="muestra también los mensajes de detalle (DEBUG)",
    )
    return analizador.parse_args()


def main() -> None:
    """Lee el CSV y guarda los dos gráficos."""
    argumentos = leer_argumentos()
    configurar_mensajes(argumentos.detallado)
    if not argumentos.series.exists():
        registro.error(
            "No existe %s. Primero hay que ejecutar "
            "python -m thingsboard.descarga_series_zonas",
            argumentos.series,
        )
        raise SystemExit(CODIGO_SALIDA_ERROR)

    series = leer_series(argumentos.series)
    CARPETA_GRAFICOS.mkdir(parents=True, exist_ok=True)

    dibujar_cronograma_alarmas(
        CARPETA_GRAFICOS / "cronograma_alarmas.png", series,
    )
    nombre_ejemplo = f"ejemplo_histeresis_{argumentos.zona.lower()}.png"
    hay_ejemplo = dibujar_ejemplo_histeresis(
        CARPETA_GRAFICOS / nombre_ejemplo, series, argumentos.zona,
        argumentos.nivel,
    )
    if not hay_ejemplo:
        registro.warning(
            "La alarma de nivel %d no saltó en %s: no hay ejemplo de la "
            "histéresis", argumentos.nivel, argumentos.zona,
        )
    registro.info("Gráficos guardados en %s",
                  CARPETA_GRAFICOS.relative_to(RAIZ_REPOSITORIO))


if __name__ == "__main__":
    main()

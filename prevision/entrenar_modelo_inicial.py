"""
Entrenamiento del primer modelo de previsión de cada zona.

Reproduce lo que hace el sistema antes de que abra el festival (apartado
4.2.4.2 del TFM): las estaciones WBGT miden durante los días de montaje,
cada hora se guarda la previsión de esa hora junto con el WBGT medido, y
con esas parejas se entrena el primer modelo de cada zona. Hace cinco
pasos:

1. Obtiene la previsión de Open-Meteo hecha el día anterior a cada hora,
   del montaje y del festival.
2. Simula el WBGT que miden las estaciones durante el montaje, con el
   mismo código que el programa de simulación.
3. Calcula el WBGT medido de cada hora en cada zona, con la media de las
   medidas de esa hora, como ThingsBoard.
4. Forma las parejas de cada zona y las guarda en su archivo CSV. Así se
   empieza de cero: se sustituyen también las parejas del festival que
   hubiera guardado una ejecución anterior del programa de previsión.
5. Entrena el modelo de cada zona, lo guarda en su archivo JSON y muestra
   su fórmula y su error.

Se ejecuta desde la raíz del repositorio, por ejemplo:

    python -m prevision.entrenar_modelo_inicial

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import argparse
import logging
import sys

import requests

from configuracion.escenario import DIAS_MONTAJE, FECHA_INICIO_MONTAJE
from configuracion.recinto import ZONAS
from prevision.datos_prevision.descarga_previsiones_dia_anterior import (
    leer_previsiones,
    obtener_previsiones,
)
from prevision.entrenamiento.modelo_regresion_zona import (
    entrenar_modelo,
    guardar_modelo,
    texto_formula,
)
from prevision.entrenamiento.parejas_prevision import (
    ORIGEN_MONTAJE,
    formar_parejas,
    guardar_parejas,
)
from prevision.entrenamiento.wbgt_medido_montaje import simular_wbgt_montaje
from prevision.entrenamiento.wbgt_medido_por_hora import (
    calcular_wbgt_medio_por_hora,
)
from simulacion.datos_meteorologicos.descarga_open_meteo import (
    RAIZ_REPOSITORIO,
)
from simulacion.terminal.mensajes_terminal import configurar_mensajes

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger("entrenar_modelo_inicial")


# =============================================================================
# Constantes
# =============================================================================

# Número de pasos del programa, para los mensajes.
NUMERO_PASOS: int = 5

# Código con el que termina el programa si algo falla.
CODIGO_SALIDA_ERROR: int = 1

# Formato de fecha en los mensajes, p. ej., «28/06/2026».
FORMATO_FECHA: str = "%d/%m/%Y"


# =============================================================================
# Mensajes
# =============================================================================

def anunciar_paso(numero: int, descripcion: str) -> None:
    """Muestra en la terminal el paso que empieza."""
    registro.info("Paso %d de %d: %s", numero, NUMERO_PASOS, descripcion)


def leer_argumentos() -> argparse.Namespace:
    """Lee las opciones con las que se ejecuta el programa."""
    analizador = argparse.ArgumentParser(
        description=(
            "Entrena el primer modelo de previsión del WBGT de cada zona "
            "con los días de montaje anteriores al Mad Cool de 2026."
        ),
        epilog=(
            "Prototipo del TFM «Diseño de una arquitectura IoT para la "
            "gestión del riesgo por estrés térmico en festivales al aire "
            f"libre». Autora: {__author__}."
        ),
    )
    analizador.add_argument(
        "--forzar-descarga",
        action="store_true",
        help=(
            "descarga los datos de Open-Meteo aunque ya existan las copias "
            "locales"
        ),
    )
    analizador.add_argument(
        "--detallado",
        action="store_true",
        help="muestra también los mensajes de detalle (DEBUG)",
    )
    return analizador.parse_args()


# =============================================================================
# Programa
# =============================================================================

def main() -> None:
    """Entrena el primer modelo de cada zona, paso a paso."""
    argumentos = leer_argumentos()
    configurar_mensajes(argumentos.detallado)
    registro.info(
        "Montaje de %d días desde el %s", DIAS_MONTAJE,
        FECHA_INICIO_MONTAJE.strftime(FORMATO_FECHA),
    )
    try:
        anunciar_paso(1, "Previsión de Open-Meteo hecha el día anterior")
        previsiones = leer_previsiones(
            obtener_previsiones(argumentos.forzar_descarga),
        )

        anunciar_paso(2, "WBGT medido por las estaciones en el montaje")
        medidas = simular_wbgt_montaje(argumentos.forzar_descarga)

        anunciar_paso(3, "WBGT medido de cada hora en cada zona")
        wbgt_por_zona = calcular_wbgt_medio_por_hora(medidas)

        anunciar_paso(4, "Parejas de previsión y WBGT medido")
        parejas_por_zona = {}
        for zona in ZONAS:
            parejas = formar_parejas(
                previsiones, wbgt_por_zona[zona.codigo], ORIGEN_MONTAJE,
            )
            ruta = guardar_parejas(zona.codigo, parejas)
            parejas_por_zona[zona.codigo] = parejas
            registro.info(
                "%s: %d parejas en %s", zona.codigo, len(parejas),
                ruta.relative_to(RAIZ_REPOSITORIO),
            )

        anunciar_paso(5, "Modelo de regresión de cada zona")
        for zona in ZONAS:
            modelo = entrenar_modelo(
                zona.codigo, parejas_por_zona[zona.codigo],
            )
            guardar_modelo(modelo)
            registro.info(
                "%s: %s  (error medio %.2f °C, RMSE %.2f °C)",
                zona.codigo, texto_formula(modelo),
                modelo.error_medio_absoluto_c,
                modelo.raiz_error_cuadratico_c,
            )
    except (requests.RequestException, KeyError, ValueError) as error:
        registro.error("No se pudo entrenar el modelo: %s", error)
        sys.exit(CODIGO_SALIDA_ERROR)

    registro.info(
        "Listo. Modelos guardados en datos/modelos_prevision y parejas en "
        "datos/parejas_prevision",
    )


if __name__ == "__main__":
    main()

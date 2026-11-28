"""
Programa principal del simulador.

Es el único archivo del simulador que se ejecuta. Lee las opciones con
las que se lanza, prepara los mensajes de la terminal y llama a los demás
archivos en orden. De momento:

1. Obtiene los datos meteorológicos del recinto.
2. Los pasa a la frecuencia de envío de las estaciones.
3. Calcula la temperatura húmeda natural y la de globo con Liljegren.
4. Crea las medidas de las ocho estaciones, con la variación de sus
   sensores.
5. Muestra un resumen para comprobarlo.

Se ejecuta desde la raíz del repositorio:

    python -m simulacion.ejecutar_simulacion
    python -m simulacion.ejecutar_simulacion --detallado

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import argparse
import logging
import time

from configuracion.recinto import ZONAS
from simulacion.datos_meteorologicos.descarga_open_meteo import (
    obtener_datos_horarios,
)
from simulacion.datos_meteorologicos.preparacion_datos_meteorologicos import (
    preparar_datos_meteorologicos,
)
from simulacion.estaciones_wbgt.calculo_temperaturas_liljegren import (
    calcular_temperaturas_todos_los_instantes,
)
from simulacion.estaciones_wbgt.medidas_estaciones_wbgt import (
    generar_medidas_estaciones,
)
from simulacion.terminal.mensajes_terminal import (
    configurar_mensajes,
    mostrar_cartel_inicio,
)
from simulacion.terminal.resumen_comprobacion import (
    mostrar_resumen_datos_meteorologicos,
    mostrar_resumen_estaciones,
)

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger(__name__)


# =============================================================================
# Pasos del simulador
# =============================================================================

# Número total de pasos, para los mensajes «Paso 1/4», «Paso 2/4»…
NUMERO_PASOS: int = 4


def anunciar_paso(numero: int, descripcion: str) -> None:
    """Escribe el mensaje de inicio de un paso, p. ej., «Paso 1/4 · …»."""
    registro.info("Paso %d/%d · %s", numero, NUMERO_PASOS, descripcion)


# =============================================================================
# Opciones
# =============================================================================

def leer_argumentos() -> argparse.Namespace:
    """Lee las opciones con las que se ejecuta el simulador."""
    analizador = argparse.ArgumentParser(
        description=(
            "Simulador de las estaciones WBGT y las cámaras del recinto "
            "Iberdrola Music durante el Mad Cool de 2026."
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
            "descarga los datos meteorológicos aunque ya exista la copia "
            "local"
        ),
    )
    analizador.add_argument(
        "--detallado",
        action="store_true",
        help="muestra también los mensajes de detalle (DEBUG)",
    )
    return analizador.parse_args()


# =============================================================================
# Programa principal
# =============================================================================

def main() -> None:
    """Ejecuta el simulador paso a paso."""
    argumentos = leer_argumentos()
    mostrar_cartel_inicio()
    configurar_mensajes(argumentos.detallado)
    inicio = time.perf_counter()
    registro.info("Iniciando el simulador")

    anunciar_paso(1, "Datos meteorológicos de Open-Meteo")
    datos_horarios = obtener_datos_horarios(argumentos.forzar_descarga)

    anunciar_paso(2, "Paso a la frecuencia de envío de las estaciones")
    datos = preparar_datos_meteorologicos(datos_horarios)

    anunciar_paso(3, "Temperatura húmeda natural y de globo (Liljegren)")
    temperaturas = calcular_temperaturas_todos_los_instantes(datos)

    anunciar_paso(4, "Medidas de las estaciones, con la variación")
    medidas = generar_medidas_estaciones(datos, temperaturas)

    mostrar_resumen_datos_meteorologicos(datos_horarios, datos)
    mostrar_resumen_estaciones(medidas, len(ZONAS))

    segundos = time.perf_counter() - inicio
    registro.info(
        "Simulador terminado en %s s", f"{segundos:.1f}".replace(".", ","),
    )


if __name__ == "__main__":
    main()

"""
Programa principal del simulador.

Es el único archivo del simulador que se ejecuta. Lee las opciones con
las que se lanza, prepara los mensajes de la terminal y llama a los demás
archivos en orden. De momento:

1. Obtiene los datos meteorológicos del recinto.
2. Los pasa a la frecuencia de envío de las estaciones.
3. Muestra un resumen para comprobarlos.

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

from simulacion.descarga_open_meteo import obtener_datos_horarios
from simulacion.mensajes_terminal import (
    configurar_mensajes,
    mostrar_cartel_inicio,
)
from simulacion.preparacion_datos_meteorologicos import (
    FORMATO_FECHA_HORA,
    DatosMeteorologicos,
    preparar_datos_meteorologicos,
)

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger(__name__)


# =============================================================================
# Pasos del simulador
# =============================================================================

# Número total de pasos, para los mensajes «Paso 1/2», «Paso 2/2»…
NUMERO_PASOS: int = 2

# Instantes que se muestran en el resumen: del primer día, de las 14:00 a
# las 15:00 (posiciones 84 a 90, porque 14 horas × 6 envíos por hora = 84).
PRIMER_INSTANTE_RESUMEN: int = 84
ULTIMO_INSTANTE_RESUMEN: int = 90


def anunciar_paso(numero: int, descripcion: str) -> None:
    """Escribe el mensaje de inicio de un paso, p. ej., «Paso 1/2 · …»."""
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
# Resumen
# =============================================================================

def mostrar_resumen(
    datos_horarios: dict, datos: list[DatosMeteorologicos],
) -> None:
    """Muestra la celda de Open-Meteo usada y unos datos de ejemplo."""
    registro.info(
        "Celda de Open-Meteo: latitud %s, longitud %s, altitud %s m",
        datos_horarios["latitude"],
        datos_horarios["longitude"],
        datos_horarios["elevation"],
    )
    registro.info("Ejemplo de datos del primer día:")
    for dato in datos[PRIMER_INSTANTE_RESUMEN:ULTIMO_INSTANTE_RESUMEN + 1]:
        registro.info(
            "%s  aire %.1f °C  humedad %.0f %%  viento %.1f m/s  "
            "radiación %.0f W/m²  presión %.1f hPa",
            dato.hora.strftime(FORMATO_FECHA_HORA),
            dato.temperatura_aire_c,
            dato.humedad_relativa_pct,
            dato.velocidad_viento_m_s,
            dato.radiacion_solar_w_m2,
            dato.presion_hpa,
        )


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

    mostrar_resumen(datos_horarios, datos)

    segundos = time.perf_counter() - inicio
    registro.info(
        "Simulador terminado en %s s", f"{segundos:.1f}".replace(".", ","),
    )


if __name__ == "__main__":
    main()

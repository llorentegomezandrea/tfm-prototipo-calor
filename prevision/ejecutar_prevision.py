"""
Programa de previsión del nivel de alerta de cada zona.

Se ejecuta a la vez que el programa de simulación, en otra terminal.
Escucha en Mosquitto las medidas de las estaciones WBGT y, cada vez que
llegan las de una hora en punto, hace el ciclo de esa hora (apartado
4.2.4.2 del TFM): guarda la pareja de esa hora, corrige la previsión con
lo medido, prevé el WBGT, la densidad y el nivel de las 24 horas
siguientes y los publica en Mosquitto. A las 05:00 vuelve a entrenar el
modelo de cada zona con todas las parejas.

Antes hay que entrenar el modelo inicial, para empezar con los modelos y
las parejas del montaje:

    python -m prevision.entrenar_modelo_inicial
    python -m prevision.ejecutar_prevision

Se para con Control + C, o solo, cuando deja de recibir medidas durante
el tiempo indicado con --espera-maxima.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import argparse
import logging
import queue
import sys
import time

from configuracion.recinto import ZONAS
from prevision.ciclo_horario.ciclo_de_cada_hora import CicloHorario
from prevision.ciclo_horario.conexion_mosquitto_prevision import (
    ConexionMosquittoPrevision,
)
from prevision.ciclo_horario.recepcion_medidas_estaciones import (
    ReceptorMedidasEstaciones,
)
from prevision.datos_prevision.descarga_previsiones_dia_anterior import (
    RUTA_COPIA_LOCAL_PREVISIONES,
    leer_previsiones,
    obtener_previsiones,
)
from prevision.entrenamiento.modelo_regresion_zona import (
    cargar_modelo,
    ruta_modelo,
)
from simulacion.terminal.mensajes_terminal import configurar_mensajes

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger("ejecutar_prevision")

# Código con el que termina el programa si algo falla.
CODIGO_SALIDA_ERROR: int = 1

# Minutos sin recibir medidas tras los que el programa termina solo, por
# defecto. Con la simulación a velocidad 30, entre dos horas en punto
# pasan 2 minutos reales.
ESPERA_MAXIMA_POR_DEFECTO_MIN: int = 10
SEGUNDOS_POR_MINUTO: int = 60

# Segundos que se espera cada vez a que llegue una hora completa.
ESPERA_COLA_S: float = 1.0


def leer_argumentos() -> argparse.Namespace:
    """Lee las opciones con las que se ejecuta el programa."""
    analizador = argparse.ArgumentParser(
        description=(
            "Programa de previsión del WBGT y del nivel de alerta de cada "
            "zona para las 24 horas siguientes."
        ),
        epilog=(
            "Prototipo del TFM «Diseño de una arquitectura IoT para la "
            "gestión del riesgo por estrés térmico en festivales al aire "
            f"libre». Autora: {__author__}."
        ),
    )
    analizador.add_argument(
        "--detallado",
        action="store_true",
        help="muestra también los mensajes de detalle (DEBUG)",
    )
    analizador.add_argument(
        "--espera-maxima",
        type=int,
        default=ESPERA_MAXIMA_POR_DEFECTO_MIN,
        help=(
            "minutos sin recibir medidas tras los que el programa termina "
            f"(por defecto, {ESPERA_MAXIMA_POR_DEFECTO_MIN})"
        ),
    )
    return analizador.parse_args()


def cargar_modelos() -> dict:
    """Lee el modelo de cada zona.

    Raises:
        FileNotFoundError: si falta alguno; hay que entrenar antes el
            modelo inicial.
    """
    modelos = {}
    for zona in ZONAS:
        if not ruta_modelo(zona.codigo).exists():
            raise FileNotFoundError(
                f"Falta el modelo de {zona.codigo}. Ejecuta antes "
                "«python -m prevision.entrenar_modelo_inicial»"
            )
        modelos[zona.codigo] = cargar_modelo(zona.codigo)
    return modelos


def main() -> None:
    """Escucha las medidas y hace el ciclo de cada hora."""
    argumentos = leer_argumentos()
    configurar_mensajes(argumentos.detallado)
    try:
        modelos = cargar_modelos()
        if not RUTA_COPIA_LOCAL_PREVISIONES.exists():
            raise FileNotFoundError(
                "Falta la previsión del día anterior. Ejecuta antes "
                "«python -m prevision.entrenar_modelo_inicial»"
            )
        previsiones = leer_previsiones(obtener_previsiones())

        horas_completas: queue.Queue = queue.Queue()
        receptor = ReceptorMedidasEstaciones()
        conexion = ConexionMosquittoPrevision(receptor, horas_completas)
        ciclo = CicloHorario(modelos, previsiones, conexion.publicar)
        conexion.conectar()
    except (FileNotFoundError, ConnectionError, ValueError) as error:
        registro.error("No se puede empezar: %s", error)
        sys.exit(CODIGO_SALIDA_ERROR)

    espera_s = argumentos.espera_maxima * SEGUNDOS_POR_MINUTO
    registro.info(
        "Esperando las medidas de las estaciones. Lanza ahora la "
        "simulación en otra terminal (Control + C para parar)",
    )
    horas_hechas = 0
    ultima_hora_real = time.monotonic()
    try:
        while True:
            # Se espera de segundo en segundo, y no los minutos enteros de
            # una vez, para que Control + C pare el programa enseguida.
            try:
                hora = horas_completas.get(timeout=ESPERA_COLA_S)
            except queue.Empty:
                if time.monotonic() - ultima_hora_real > espera_s:
                    registro.info(
                        "%d minutos sin medidas: se da por terminada la "
                        "simulación", argumentos.espera_maxima,
                    )
                    break
                continue
            ultima_hora_real = time.monotonic()
            ciclo.ejecutar(hora, receptor.medidas_de_la_hora(hora))
            receptor.olvidar_antes_de(hora)
            horas_hechas += 1
    except KeyboardInterrupt:
        registro.info("Parado con Control + C")
    finally:
        conexion.desconectar()

    registro.info(
        "Listo. %d horas previstas; todo lo previsto está en %s",
        horas_hechas, ciclo.registro_previsiones.ruta.name,
    )


if __name__ == "__main__":
    main()

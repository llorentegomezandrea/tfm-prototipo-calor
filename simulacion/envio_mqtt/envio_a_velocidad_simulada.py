"""
Envío de los mensajes a la velocidad de la simulación.

Ordena todos los mensajes por su hora simulada y los envía al ritmo
elegido, esperando entre un instante y el siguiente. Contiene:

- La selección de los mensajes de un periodo (opciones --desde y --hasta).
- El orden de los mensajes por hora.
- El envío con esperas, según la velocidad, y un aviso de avance por cada
  hora simulada.

Ejemplo: con velocidad 60, entre dos instantes de cámara (1 minuto
simulado) se espera 1 segundo real.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import logging
import time
from collections.abc import Callable
from datetime import datetime
from itertools import groupby

from simulacion.envio_mqtt.mensaje_mqtt import MensajeMqtt

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger(__name__)

# Formato de la hora simulada en los avisos de avance.
FORMATO_FECHA_HORA: str = "%d/%m/%Y %H:%M"


# =============================================================================
# Selección y orden de los mensajes
# =============================================================================

def seleccionar_periodo(
    mensajes: list[MensajeMqtt],
    desde: datetime | None,
    hasta: datetime | None,
) -> list[MensajeMqtt]:
    """Deja solo los mensajes entre «desde» y «hasta», ambos incluidos.

    Si alguno de los dos no se indica, no se pone ese límite.
    """
    return [
        mensaje for mensaje in mensajes
        if (desde is None or mensaje.hora >= desde)
        and (hasta is None or mensaje.hora <= hasta)
    ]


def ordenar_por_hora(mensajes: list[MensajeMqtt]) -> list[MensajeMqtt]:
    """Ordena los mensajes por su hora simulada.

    Los mensajes de la misma hora mantienen su orden: primero los de las
    estaciones y después los de las cámaras.
    """
    return sorted(mensajes, key=lambda mensaje: mensaje.hora)


# =============================================================================
# Envío
# =============================================================================

def esperar_hasta(momento_real: float) -> None:
    """Espera hasta un momento del reloj del ordenador, si no ha llegado."""
    espera = momento_real - time.monotonic()
    if espera > 0:
        time.sleep(espera)


# Cómo se describen los mensajes según se envíen de verdad o no.
TEXTO_ENVIADOS: str = "mensajes enviados"
TEXTO_SIN_ENVIAR: str = "mensajes recorridos (sin enviar)"


def avisar_avance(hora: datetime, enviados: int, texto: str) -> None:
    """Escribe cuántos mensajes se llevan hasta una hora simulada."""
    registro.info(
        "%s · %d %s", hora.strftime(FORMATO_FECHA_HORA), enviados, texto,
    )


def enviar_a_velocidad_simulada(
    mensajes: list[MensajeMqtt],
    publicar: Callable[[MensajeMqtt], None],
    velocidad: float | None,
    sin_envio: bool = False,
) -> int:
    """Envía los mensajes en orden, al ritmo de la simulación.

    Args:
        mensajes: mensajes ya ordenados por hora.
        publicar: función que publica un mensaje.
        velocidad: cuántas veces más rápido que en la realidad pasa el
            tiempo simulado. Con None no se espera entre instantes.
        sin_envio: True si los mensajes solo se recorren, sin enviarlos
            (opción --sin-envio). Cambia el texto de los avisos.

    Returns:
        El número de mensajes enviados.
    """
    if not mensajes:
        registro.warning("No hay mensajes que enviar en ese periodo")
        return 0

    texto = TEXTO_SIN_ENVIAR if sin_envio else TEXTO_ENVIADOS
    primera_hora = mensajes[0].hora
    inicio_real = time.monotonic()
    enviados = 0
    for hora, mensajes_instante in groupby(mensajes, key=lambda m: m.hora):
        if velocidad is not None:
            segundos_simulados = (hora - primera_hora).total_seconds()
            esperar_hasta(inicio_real + segundos_simulados / velocidad)
        if hora.minute == 0 and enviados > 0:
            avisar_avance(hora, enviados, texto)
        for mensaje in mensajes_instante:
            publicar(mensaje)
            registro.debug("%s  %s", mensaje.tema, mensaje.contenido)
            enviados += 1

    registro.info(
        "Terminado: %d %s en %.0f s",
        enviados,
        texto,
        time.monotonic() - inicio_real,
    )
    return enviados

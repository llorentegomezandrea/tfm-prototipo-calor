"""
Mensajes del simulador en la terminal.

Prepara cómo se ven en la terminal los mensajes del simulador. Contiene:

- El cartel de inicio, con el nombre del simulador y la autora.
- El formato de cada mensaje: hora, nivel, archivo que lo escribe y texto.
- La elección del nivel de detalle: normal (INFO) o detallado (DEBUG).

Ejemplo de mensaje:

    19:10:50 INFO    [descarga_open_meteo] Leyendo la copia local ...

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import logging

__author__ = "Andrea Llorente Gómez"


# =============================================================================
# Cartel de inicio
# =============================================================================

# Línea que enmarca el cartel.
LINEA_CARTEL: str = "═" * 64

CARTEL_INICIO: str = "\n".join((
    LINEA_CARTEL,
    "  Simulador de estaciones WBGT y cámaras · Mad Cool 2026",
    f"  Prototipo del TFM · Autora: {__author__}",
    LINEA_CARTEL,
))


def mostrar_cartel_inicio() -> None:
    """Escribe el cartel de inicio en la terminal.

    Se escribe con print y no con el registro, porque es la presentación
    del programa y no un mensaje sobre lo que va haciendo.
    """
    print(CARTEL_INICIO)


# =============================================================================
# Formato y nivel de los mensajes
# =============================================================================

# Formato de cada mensaje: hora, nivel (con 7 caracteres para que los
# textos queden alineados), archivo que lo escribe y texto.
FORMATO_MENSAJE: str = (
    "%(asctime)s %(levelname)-7s [%(module)s] %(message)s"
)

# Formato de la hora de cada mensaje, p. ej., «19:10:50».
FORMATO_HORA_MENSAJE: str = "%H:%M:%S"


def configurar_mensajes(detallado: bool) -> None:
    """Hace que los mensajes del simulador se muestren en la terminal.

    Args:
        detallado: si es True, muestra también los mensajes DEBUG, con el
            detalle para buscar fallos. Si es False, muestra desde INFO.
    """
    nivel = logging.DEBUG if detallado else logging.INFO
    logging.basicConfig(
        level=nivel,
        format=FORMATO_MENSAJE,
        datefmt=FORMATO_HORA_MENSAJE,
    )
    # La biblioteca urllib3, que usa requests, escribe sus propios
    # mensajes DEBUG de cada conexión. Se ocultan para que no se mezclen
    # con los del simulador.
    logging.getLogger("urllib3").setLevel(logging.WARNING)

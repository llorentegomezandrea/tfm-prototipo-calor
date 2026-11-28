"""
Recuento de personas de cada cámara.

Pasa la densidad esperada de cada zona al número de personas que cuenta
cada una de sus cámaras en cada instante:

    personas = densidad × superficie del área × parte de la cámara
               × (1 ± variación al azar)

El resultado se redondea y nunca pasa de 500, el máximo que cuenta la
cámara. Por eso, con 3 personas/m² o más, la cámara marca 500 personas,
que en 166,7 m² son 3,0 personas/m²: la densidad alta.

Ejemplo: en Z1, con 2,0 personas/m², la primera cámara cuenta unas
2,0 × 166,7 = 333 personas, y la segunda (90 %), unas 300.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import logging
import random
from dataclasses import dataclass
from datetime import datetime

from configuracion.camaras import (
    MAXIMO_PERSONAS_CAMARA,
    REDUCCION_POR_CAMARA,
    VARIACION_RECUENTO,
)
from configuracion.dispositivos import SEMILLA_VARIACION, nombres_camaras
from configuracion.recinto import SUPERFICIE_AREA_MEDIDA_M2, ZONAS, Zona

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger(__name__)


# =============================================================================
# Ficha del recuento de una cámara
# =============================================================================

@dataclass(frozen=True)
class RecuentoCamara:
    """Personas que cuenta una cámara en un instante.

    Atributos:
        camara: nombre de la cámara, p. ej., «Z1-CAM1».
        zona: zona de la cámara.
        hora: instante del recuento, en hora local.
        personas: número de personas en su área de medida.
    """

    camara: str
    zona: Zona
    hora: datetime
    personas: int


# =============================================================================
# Recuento de una cámara
# =============================================================================

def parte_de_la_camara(posicion: int) -> float:
    """Parte de la densidad de la zona que ve una cámara.

    La primera cámara (posición 1) ve el punto más lleno, el 100 %. Cada
    una de las siguientes, un 10 % menos: 90 %, 80 %…
    """
    return 1 - REDUCCION_POR_CAMARA * (posicion - 1)


def contar_personas(
    densidad: float, parte: float, generador: random.Random,
) -> int:
    """Calcula las personas que cuenta una cámara, con su variación.

    Args:
        densidad: densidad esperada en la zona, en personas/m².
        parte: parte de esa densidad que ve la cámara, de 0 a 1.
        generador: generador de números al azar.

    Returns:
        Personas contadas, entre 0 y el máximo de la cámara.
    """
    variacion = generador.uniform(-VARIACION_RECUENTO, VARIACION_RECUENTO)
    personas = round(
        densidad * SUPERFICIE_AREA_MEDIDA_M2 * parte * (1 + variacion)
    )
    return max(0, min(personas, MAXIMO_PERSONAS_CAMARA))


# =============================================================================
# Recuento de todas las cámaras
# =============================================================================

def generar_recuentos(
    instantes: list[datetime], densidades: dict[str, list[float]],
) -> list[RecuentoCamara]:
    """Crea el recuento de cada cámara en cada instante.

    Usa la misma semilla que la variación de las estaciones, para que
    cada ejecución dé los mismos recuentos.

    Args:
        instantes: instantes en los que cuentan las cámaras.
        densidades: densidad esperada de cada zona en cada instante.

    Returns:
        Un recuento por cámara e instante, ordenados por instante.
    """
    generador = random.Random(SEMILLA_VARIACION)
    recuentos = []
    for posicion_instante, instante in enumerate(instantes):
        for zona in ZONAS:
            densidad = densidades[zona.codigo][posicion_instante]
            for posicion, camara in enumerate(nombres_camaras(zona), 1):
                recuentos.append(RecuentoCamara(
                    camara=camara,
                    zona=zona,
                    hora=instante,
                    personas=contar_personas(
                        densidad, parte_de_la_camara(posicion), generador,
                    ),
                ))

    en_el_maximo = sum(
        1 for recuento in recuentos
        if recuento.personas == MAXIMO_PERSONAS_CAMARA
    )
    registro.info(
        "%d recuentos: %d cámaras × %d instantes; %d en el máximo de "
        "%d personas",
        len(recuentos),
        len(recuentos) // len(instantes),
        len(instantes),
        en_el_maximo,
        MAXIMO_PERSONAS_CAMARA,
    )
    return recuentos

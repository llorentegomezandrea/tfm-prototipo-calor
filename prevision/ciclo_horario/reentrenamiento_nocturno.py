"""
Reentrenamiento de cada noche.

Cada noche se vuelve a entrenar el modelo de cada zona con todas las
parejas guardadas: las del montaje y las de los días de festival que ya
han pasado (apartado 4.2.4.2 del TFM). No se hace cada hora, porque una
hora más apenas cambia el modelo y no arregla el error de la previsión de
ese día, que ya resuelve la corrección. Contiene:

- Si a una hora le toca reentrenar.
- El reentrenamiento de los modelos de todas las zonas.

Ejemplo: la noche del 08 al 09/07, a las 05:00, cada zona tiene unas 240
parejas del montaje y unas 29 del primer día de festival, y su modelo se
entrena de nuevo con las 269.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import logging
from datetime import datetime

from configuracion.prevision import HORA_REENTRENAMIENTO
from configuracion.recinto import ZONAS
from prevision.entrenamiento.modelo_regresion_zona import (
    ModeloZona,
    entrenar_modelo,
    guardar_modelo,
    texto_formula,
)
from prevision.entrenamiento.parejas_prevision import leer_parejas

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger(__name__)


def toca_reentrenar(hora: datetime) -> bool:
    """Indica si a esa hora se reentrenan los modelos (las 05:00)."""
    return hora.time() == HORA_REENTRENAMIENTO


def reentrenar_modelos() -> dict[str, ModeloZona]:
    """Vuelve a entrenar el modelo de cada zona con todas sus parejas.

    Returns:
        Los modelos nuevos, ya guardados en sus archivos JSON.
    """
    modelos = {}
    for zona in ZONAS:
        parejas = leer_parejas(zona.codigo)
        modelo = entrenar_modelo(zona.codigo, parejas)
        guardar_modelo(modelo)
        modelos[zona.codigo] = modelo
        registro.info(
            "Reentrenado %s con %d parejas: %s  (error medio %.2f °C)",
            zona.codigo, modelo.numero_parejas, texto_formula(modelo),
            modelo.error_medio_absoluto_c,
        )
    return modelos

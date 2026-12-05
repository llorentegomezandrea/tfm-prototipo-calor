"""
Publicación de la previsión de cada zona.

Cada hora, el programa publica en Mosquitto la previsión de las 24 horas
siguientes de cada zona, para que ThingsBoard la lea (apartado 4.2.4.2
del TFM). Además guarda todo lo previsto en un archivo CSV, con el que se
mide después el error de la previsión (apartado 4.3.5). Contiene:

- Las fichas de la previsión de una hora y de una zona.
- El mensaje MQTT de una zona.
- El registro de todo lo previsto en la carpeta «registros».

Ejemplo de mensaje en «prevision/zonas/Z1» (abreviado, con una sola
hora de las 24):

    {"zona": "Z1", "hora_calculo": "2026-07-08T14:00:00Z",
     "ts_calculo": 1783519200000, "wbgt_medido": 28.0,
     "diferencia": 1.0, "prevision_menos_fiable": false,
     "posible_fallo_estacion": false, "peor_nivel_previsto": 2,
     "peor_nivel_previsto_texto": "Naranja 17:00",
     "niveles_previstos_24h": "AANNNAAVVVVVVVVVVVVVVVVA",
     "horas": [{"hora": "2026-07-08T15:00:00Z", "ts": 1783522800000,
                "horizonte": 1, "wbgt_formula": 27.4, "correccion": 1.0,
                "wbgt_previsto": 28.4, "densidad_prevista": 0.0,
                "nivel_codigo": 2, "nivel_previsto": "Naranja"}]}

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import csv
import json
import logging
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from configuracion.prevision import TEMA_PREVISION
from configuracion.recinto import ZONA_HORARIA
from prevision.ciclo_horario.nivel_previsto import nombre_nivel
from simulacion.datos_meteorologicos.descarga_open_meteo import (
    RAIZ_REPOSITORIO,
)
from simulacion.datos_meteorologicos.preparacion_datos_meteorologicos import (
    FORMATO_FECHA_HORA,
)
from simulacion.envio_mqtt.mensaje_mqtt import hora_en_utc

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger(__name__)

# Milisegundos por segundo, para escribir las horas como las guarda
# ThingsBoard (milisegundos desde 1970).
MILISEGUNDOS_POR_SEGUNDO: int = 1000

# Formato de la hora del peor nivel previsto, en hora de Madrid, p. ej.,
# «17:00». Es la que enseña el panel del director.
FORMATO_HORA_PEOR_NIVEL: str = "%H:%M"

# Letra de cada nivel en «niveles_previstos_24h»: la inicial de su nombre
# (V verde, A amarillo, N naranja, R rojo). Se usan letras y no cifras
# porque ThingsBoard guarda un texto de solo cifras como número y perdería
# los ceros del principio.
LETRAS_NIVELES: str = "VANR"


# =============================================================================
# Fichas de la previsión
# =============================================================================

@dataclass(frozen=True)
class HoraPrevista:
    """Previsión de una zona para una hora.

    Atributos:
        hora: hora prevista, en hora local.
        horizonte: cuántas horas por delante está (de 1 a 24).
        wbgt_formula_c: WBGT que da la fórmula del modelo, en °C.
        correccion_c: corrección con lo medido que se le suma, en °C.
        wbgt_previsto_c: WBGT previsto, fórmula más corrección, en °C.
        densidad_prevista: densidad estimada con el horario, en
            personas/m².
        nivel_codigo: nivel previsto (0 verde, 1 amarillo, 2 naranja,
            3 rojo).
    """

    hora: datetime
    horizonte: int
    wbgt_formula_c: float
    correccion_c: float
    wbgt_previsto_c: float
    densidad_prevista: float
    nivel_codigo: int


@dataclass(frozen=True)
class PrevisionZona:
    """Previsión de las 24 horas siguientes de una zona.

    Atributos:
        codigo_zona: código de la zona, de «Z1» a «Z8».
        hora_calculo: hora en punto en la que se calcula.
        wbgt_medido_c: WBGT medido en esa hora, o None si no se pudo.
        diferencia_c: medido menos fórmula en esa hora, o None.
        prevision_menos_fiable: si todas las zonas se alejan de lo
            previsto.
        posible_fallo_estacion: si esta zona se aleja mucho más que las
            demás.
        horas: la previsión de cada una de las horas siguientes.
    """

    codigo_zona: str
    hora_calculo: datetime
    wbgt_medido_c: float | None
    diferencia_c: float | None
    prevision_menos_fiable: bool
    posible_fallo_estacion: bool
    horas: list[HoraPrevista]


# =============================================================================
# Mensaje MQTT
# =============================================================================

def milisegundos(hora: datetime) -> int:
    """Hora en milisegundos desde 1970, como la usa ThingsBoard."""
    return int(hora.timestamp() * MILISEGUNDOS_POR_SEGUNDO)


def peor_hora(prevision: PrevisionZona) -> HoraPrevista | None:
    """Devuelve la primera hora con el peor nivel previsto, o None."""
    if not prevision.horas:
        return None
    peor_codigo = max(hora.nivel_codigo for hora in prevision.horas)
    return next(hora for hora in prevision.horas
                if hora.nivel_codigo == peor_codigo)


def crear_mensaje(prevision: PrevisionZona) -> tuple[str, str]:
    """Crea el mensaje MQTT de la previsión de una zona.

    Además de las 24 horas, lleva dos resúmenes para el panel del
    director:

    - El peor nivel previsto y su hora, p. ej., «Naranja 17:00».
    - El nivel de cada una de las 24 horas, en orden y con una letra por
      hora (niveles_previstos_24h), p. ej., «AANNNAAVVV…». ThingsBoard lo
      guarda en una sola clave, con la hora del cálculo, y el panel pinta
      una casilla por hora.

    Returns:
        El tema y el texto JSON del mensaje.
    """
    contenido = {
        "zona": prevision.codigo_zona,
        "hora_calculo": hora_en_utc(prevision.hora_calculo),
        "ts_calculo": milisegundos(prevision.hora_calculo),
        "wbgt_medido": prevision.wbgt_medido_c,
        "diferencia": prevision.diferencia_c,
        "prevision_menos_fiable": prevision.prevision_menos_fiable,
        "posible_fallo_estacion": prevision.posible_fallo_estacion,
        "horas": [
            {
                "hora": hora_en_utc(hora.hora),
                "ts": milisegundos(hora.hora),
                "horizonte": hora.horizonte,
                "wbgt_formula": hora.wbgt_formula_c,
                "correccion": hora.correccion_c,
                "wbgt_previsto": hora.wbgt_previsto_c,
                "densidad_prevista": hora.densidad_prevista,
                "nivel_codigo": hora.nivel_codigo,
                "nivel_previsto": nombre_nivel(hora.nivel_codigo),
            }
            for hora in prevision.horas
        ],
    }
    peor = peor_hora(prevision)
    if peor is not None:
        hora_local = peor.hora.astimezone(ZoneInfo(ZONA_HORARIA))
        contenido["peor_nivel_previsto"] = peor.nivel_codigo
        contenido["peor_nivel_previsto_texto"] = (
            f"{nombre_nivel(peor.nivel_codigo)} "
            f"{hora_local.strftime(FORMATO_HORA_PEOR_NIVEL)}"
        )
    contenido["niveles_previstos_24h"] = "".join(
        LETRAS_NIVELES[hora.nivel_codigo] for hora in prevision.horas
    )
    tema = TEMA_PREVISION.format(zona=prevision.codigo_zona)
    return tema, json.dumps(contenido, ensure_ascii=False)


# =============================================================================
# Registro de todo lo previsto
# =============================================================================

# Carpeta de los registros, la misma que la del simulador.
CARPETA_REGISTROS: Path = RAIZ_REPOSITORIO / "registros"

# Nombre del archivo de cada ejecución, p. ej.,
# «previsiones_emitidas_2026-12-03_21-30.csv».
FORMATO_NOMBRE_ARCHIVO: str = "previsiones_emitidas_%Y-%m-%d_%H-%M.csv"

COLUMNAS_REGISTRO: tuple[str, ...] = (
    "hora_calculo", "zona", "hora_prevista", "horizonte", "wbgt_formula",
    "correccion", "wbgt_previsto", "densidad_prevista", "nivel_codigo",
    "nivel_previsto", "wbgt_medido_calculo", "prevision_menos_fiable",
    "posible_fallo_estacion",
)


class RegistroPrevisiones:
    """Guarda cada hora todo lo previsto en un archivo CSV."""

    def __init__(self) -> None:
        CARPETA_REGISTROS.mkdir(exist_ok=True)
        ahora = datetime.now(ZoneInfo(ZONA_HORARIA))
        self.ruta = CARPETA_REGISTROS / ahora.strftime(
            FORMATO_NOMBRE_ARCHIVO,
        )
        with self.ruta.open("w", newline="", encoding="utf-8") as archivo:
            csv.writer(archivo).writerow(COLUMNAS_REGISTRO)
        registro.info(
            "Lo previsto se guarda en %s",
            self.ruta.relative_to(RAIZ_REPOSITORIO),
        )

    def guardar(self, prevision: PrevisionZona) -> None:
        """Añade las 24 horas previstas de una zona al archivo."""
        with self.ruta.open("a", newline="", encoding="utf-8") as archivo:
            escritor = csv.writer(archivo)
            for hora in prevision.horas:
                escritor.writerow([
                    prevision.hora_calculo.strftime(FORMATO_FECHA_HORA),
                    prevision.codigo_zona,
                    hora.hora.strftime(FORMATO_FECHA_HORA),
                    hora.horizonte,
                    hora.wbgt_formula_c,
                    hora.correccion_c,
                    hora.wbgt_previsto_c,
                    hora.densidad_prevista,
                    hora.nivel_codigo,
                    nombre_nivel(hora.nivel_codigo),
                    prevision.wbgt_medido_c,
                    prevision.prevision_menos_fiable,
                    prevision.posible_fallo_estacion,
                ])

"""
Recepción de las medidas de las estaciones WBGT.

El programa de previsión lee las mismas medidas que recibe ThingsBoard,
en los mensajes que publican los equipos de cada estación (apartado
4.2.4.2 del TFM). Con las tres temperaturas de una estación en un mismo
instante calcula el WBGT con la ecuación (1), igual que ThingsBoard.
Contiene:

- La lectura de un mensaje de un equipo (THN, TG o ATM).
- La unión de las tres temperaturas de cada estación en cada instante.
- El aviso de que una hora en punto está completa, para hacer su ciclo.

Una hora en punto se da por completa cuando llegan sus medidas de las
ocho estaciones. Si alguna estación falla y su medida no llega, la hora
se da por completa en cuanto llega una medida de un instante posterior.

Ejemplo: con THN 20,7 °C, TG 53,4 °C y TA 37,0 °C de Z1 a las 15:00,
el WBGT es 0,7 · 20,7 + 0,2 · 53,4 + 0,1 · 37,0 = 28,87 °C.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import json
import logging
import threading
from datetime import datetime
from zoneinfo import ZoneInfo

from configuracion.dispositivos import (
    GLOBO,
    METEOROLOGICO,
    TEMPERATURA,
    TEMPERATURA_AIRE,
    TEMPERATURA_HUMEDA,
)
from configuracion.recinto import ZONA_HORARIA, ZONAS
from configuracion.validez_datos import RANGO_TA, RANGO_TG, RANGO_THN
from prevision.entrenamiento.wbgt_medido_por_hora import (
    UNA_HORA,
    MedidaWbgt,
    hora_de_la_media,
)
from simulacion.estaciones_wbgt.calculo_wbgt_ecuacion_1 import (
    calcular_wbgt_ecuacion_1,
)

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger(__name__)


# =============================================================================
# Qué valor se lee de cada equipo
# =============================================================================

# Clave del valor que interesa en el mensaje de cada equipo. El sensor de
# temperatura húmeda natural y el globo la envían como «temperature», y el
# equipo meteorológico, como «air_temperature».
CLAVE_DE_CADA_EQUIPO: dict[str, str] = {
    TEMPERATURA_HUMEDA.codigo: TEMPERATURA.clave,
    GLOBO.codigo: TEMPERATURA.clave,
    METEOROLOGICO.codigo: TEMPERATURA_AIRE.clave,
}

# Número de estaciones que tienen que llegar para dar una hora por
# completa sin esperar al instante siguiente.
NUMERO_ESTACIONES: int = len(ZONAS)


# =============================================================================
# Lectura de un mensaje
# =============================================================================

def leer_mensaje_equipo(
    texto: str,
) -> tuple[str, str, datetime, float] | None:
    """Lee el mensaje de un equipo de una estación.

    Args:
        texto: el mensaje en texto JSON, como lo publica ChirpStack.

    Returns:
        La zona (p. ej., «Z1»), el equipo (p. ej., «TG»), el instante en
        hora de Madrid y la temperatura que interesa. None si el mensaje
        no es de un equipo conocido o le falta algún dato.
    """
    try:
        mensaje = json.loads(texto)
        nombre = mensaje["deviceInfo"]["deviceName"]
        codigo_zona, codigo_equipo = nombre.split("-")
        clave = CLAVE_DE_CADA_EQUIPO[codigo_equipo]
        valor = float(mensaje["object"][clave]["value"])
        instante = datetime.fromisoformat(
            mensaje["time"].replace("Z", "+00:00"),
        ).astimezone(ZoneInfo(ZONA_HORARIA))
    except (json.JSONDecodeError, KeyError, ValueError, TypeError) as error:
        registro.debug("Mensaje descartado (%s): %s", error, texto[:120])
        return None
    return codigo_zona, codigo_equipo, instante, valor


def medida_valida(parcial: dict[str, float]) -> bool:
    """Dice si las tres temperaturas de una estación están dentro del rango
    de medida de su sensor (configuracion/validez_datos.py)."""
    return (
        RANGO_THN.contiene(parcial[TEMPERATURA_HUMEDA.codigo])
        and RANGO_TG.contiene(parcial[GLOBO.codigo])
        and RANGO_TA.contiene(parcial[METEOROLOGICO.codigo])
    )


# =============================================================================
# Unión de las medidas
# =============================================================================

class ReceptorMedidasEstaciones:
    """Junta las medidas de las estaciones y avisa de cada hora completa.

    Se usa desde el hilo de paho-mqtt, que recibe los mensajes, y desde el
    programa principal, que hace los ciclos; por eso usa un cerrojo.
    """

    def __init__(self) -> None:
        self._cerrojo = threading.Lock()
        # Temperaturas recibidas de cada estación e instante, hasta tener
        # las tres: {(zona, instante): {equipo: valor}}.
        self._parciales: dict[tuple[str, datetime], dict[str, float]] = {}
        self._medidas: list[MedidaWbgt] = []
        # Estaciones completas en cada hora en punto.
        self._completas: dict[datetime, set[str]] = {}
        self._horas_avisadas: set[datetime] = set()

    def procesar_mensaje(self, texto: str) -> list[datetime]:
        """Procesa un mensaje y devuelve las horas en punto completas.

        Args:
            texto: el mensaje de un equipo, en texto JSON.

        Returns:
            Las horas en punto que se acaban de completar, en orden. Casi
            siempre está vacía; tiene una hora cuando llega la última
            medida de esa hora.
        """
        leido = leer_mensaje_equipo(texto)
        if leido is None:
            return []
        codigo_zona, codigo_equipo, instante, valor = leido

        with self._cerrojo:
            parcial = self._parciales.setdefault(
                (codigo_zona, instante), {},
            )
            parcial[codigo_equipo] = valor
            if len(parcial) == len(CLAVE_DE_CADA_EQUIPO):
                self._anadir_medida(codigo_zona, instante, parcial)
                del self._parciales[(codigo_zona, instante)]
            return self._horas_completas(instante)

    def _anadir_medida(
        self, codigo_zona: str, instante: datetime,
        parcial: dict[str, float],
    ) -> None:
        """Calcula el WBGT de una estación completa y lo guarda.

        Si alguna temperatura está fuera del rango de medida de su sensor
        (versión 3), la medida no se usa: es un dato no válido.
        """
        if not medida_valida(parcial):
            registro.warning(
                "%s, %s: dato no válido (fuera del rango del sensor); esa "
                "medida no se usa", codigo_zona,
                instante.strftime("%d/%m %H:%M"),
            )
            return
        wbgt = calcular_wbgt_ecuacion_1(
            parcial[TEMPERATURA_HUMEDA.codigo],
            parcial[GLOBO.codigo],
            parcial[METEOROLOGICO.codigo],
        )
        self._medidas.append(MedidaWbgt(codigo_zona, instante, wbgt))
        if instante.minute == 0:
            self._completas.setdefault(instante, set()).add(codigo_zona)

    def _horas_completas(self, instante: datetime) -> list[datetime]:
        """Busca las horas en punto que ya se pueden dar por completas.

        Una hora está completa si han llegado sus ocho estaciones, o si ya
        llegan medidas de un instante posterior.
        """
        nuevas = []
        for hora, zonas in self._completas.items():
            if hora in self._horas_avisadas:
                continue
            if len(zonas) == NUMERO_ESTACIONES or instante > hora:
                self._horas_avisadas.add(hora)
                nuevas.append(hora)
        return sorted(nuevas)

    def medidas_de_la_hora(self, hora: datetime) -> list[MedidaWbgt]:
        """Devuelve las medidas de la hora que termina en esa hora en punto.

        Por ejemplo, para las 16:00, las de 15:10 a 16:00.
        """
        with self._cerrojo:
            return [
                medida for medida in self._medidas
                if hora_de_la_media(medida.hora) == hora
            ]

    def olvidar_antes_de(self, hora: datetime) -> None:
        """Borra las medidas de horas ya procesadas, para no acumularlas."""
        with self._cerrojo:
            limite = hora - UNA_HORA
            self._medidas = [
                medida for medida in self._medidas if medida.hora > limite
            ]

"""
Limpieza de las alarmas y de las reglas de alarma (versión 3).

Es la parte del programa de borrado (borrado_datos_simulados.py) que
deja limpias las alarmas, para repetir una simulación desde el principio.
Hace tres cosas:

1. Borra los datos del activo «Recinto» posteriores a la hora inicial (el
   aviso «previsión menos fiable»). No tiene campos calculados, así que
   basta con borrarlos una vez.
2. Reinicia la memoria de las reglas de alarma. Como los campos
   calculados, rechazan los datos más antiguos que el último que han
   leído, así que sin reiniciarlas no saltarían al volver a julio. Se
   reinician igual que los campos: guardándolas dos veces, primero con el
   valor por defecto de sus argumentos escrito de otra forma («0» → «0.0»,
   «false» → «False») y después como estaban.
3. Borra todas las alarmas, encendidas y apagadas.

Las reglas «Equipo sin datos» no se reinician. Leen el atributo «active»,
que ThingsBoard guarda con la hora real, así que nunca rechazan datos. Si
se reiniciaran con la simulación parada, verían los equipos inactivos y
saltarían 24 alarmas, con su aviso al técnico.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import copy
import logging
import time

from configuracion.plataforma_thingsboard import ACTIVO_RECINTO
from thingsboard.cliente_api_thingsboard import ClienteThingsBoard

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger(__name__)

# Tipo de los argumentos que leen un atributo. Las reglas con alguno no se
# reinician (ver arriba).
TIPO_ARGUMENTO_ATRIBUTO: str = "ATTRIBUTE"

# El borrado llega hasta un día después de ahora, como en el borrado de
# los datos, por si hay datos con la hora actual.
MILISEGUNDOS_POR_DIA: int = 24 * 60 * 60 * 1000
MILISEGUNDOS_POR_SEGUNDO: int = 1000


# =============================================================================
# Recinto
# =============================================================================

def borrar_datos_recinto(cliente: ClienteThingsBoard, hora_ms: int) -> None:
    """Borra los datos del activo «Recinto» posteriores a la hora dada."""
    activo = cliente.buscar_activo(ACTIVO_RECINTO)
    if activo is None:
        registro.info("No existe el activo «%s»", ACTIVO_RECINTO)
        return
    claves = cliente.claves_telemetria(activo["id"])
    if claves:
        ahora_ms = int(time.time() * MILISEGUNDOS_POR_SEGUNDO)
        cliente.borrar_telemetria_periodo(
            activo["id"], claves, hora_ms + 1,
            ahora_ms + MILISEGUNDOS_POR_DIA,
        )
    registro.info(
        "Datos del activo «%s» posteriores a la hora inicial borrados",
        ACTIVO_RECINTO,
    )


# =============================================================================
# Reglas de alarma
# =============================================================================

def valor_escrito_distinto(texto: str) -> str:
    """Escribe el mismo valor de otra forma: «0» → «0.0», «20.0» → «20.00»
    y «false» → «False»."""
    if texto.lower() in ("true", "false"):
        return texto.capitalize() if texto.islower() else texto.lower()
    return f"{texto}0" if "." in texto else f"{texto}.0"


def lee_atributos(regla: dict) -> bool:
    """Dice si alguno de los argumentos de la regla lee un atributo."""
    argumentos = regla["configuration"].get("arguments") or {}
    return any(
        (argumento.get("refEntityKey") or {}).get("type")
        == TIPO_ARGUMENTO_ATRIBUTO
        for argumento in argumentos.values()
    )


def reiniciar_reglas_alarma(cliente: ClienteThingsBoard) -> int:
    """Reinicia la memoria de las reglas de alarma que leen telemetría.

    Returns:
        El número de reglas reiniciadas.
    """
    reiniciadas = 0
    for resumen in cliente.todas_las_reglas_alarma():
        original = cliente.regla_alarma(resumen["id"]["id"])
        if lee_atributos(original):
            registro.debug("«%s» lee un atributo; no se reinicia",
                           original["name"])
            continue
        cambiada = copy.deepcopy(original)
        for argumento in cambiada["configuration"]["arguments"].values():
            if argumento.get("defaultValue") not in (None, ""):
                argumento["defaultValue"] = valor_escrito_distinto(
                    str(argumento["defaultValue"]),
                )
        guardada = cliente.guardar_regla_alarma(cambiada)
        # Se restaura sobre lo guardado, que trae la versión nueva.
        restaurada = copy.deepcopy(guardada)
        restaurada["configuration"]["arguments"] = copy.deepcopy(
            original["configuration"]["arguments"],
        )
        cliente.guardar_regla_alarma(restaurada)
        reiniciadas += 1
    registro.info("Reglas de alarma reiniciadas: %d", reiniciadas)
    return reiniciadas


# =============================================================================
# Alarmas
# =============================================================================

def borrar_todas_las_alarmas(cliente: ClienteThingsBoard) -> int:
    """Borra todas las alarmas del tenant, de 100 en 100.

    Returns:
        El número de alarmas borradas.
    """
    borradas = 0
    while alarmas := cliente.alarmas():
        for alarma in alarmas:
            cliente.borrar_alarma(alarma["id"]["id"])
            borradas += 1
    registro.info("Alarmas borradas: %d", borradas)
    return borradas

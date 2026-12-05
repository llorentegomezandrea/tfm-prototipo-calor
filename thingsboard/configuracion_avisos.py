"""
Configuración de los avisos de ThingsBoard.

Prepara los avisos de la versión 3 (configuracion/avisos.py), que llegan
a la campana de ThingsBoard de cada usuario. Hace cuatro pasos:

1. Crea un destinatario por cada grupo de usuarios del festival
   («Director del PAE» y «Técnicos de mantenimiento»).
2. Crea las plantillas, con el texto en español de cada aviso.
3. Crea las reglas: qué alarmas avisan, con qué plantilla y a quién.
4. Desactiva las demás reglas de aviso de alarmas, como la que trae
   ThingsBoard por defecto («New alarm»). Esa regla avisa de todas las
   alarmas a los usuarios con autoridad de tenant, que en ThingsBoard 4.4
   incluyen al director y al técnico, así que les llegarían avisos
   repetidos y en inglés. Se desactivan, no se borran: se pueden volver a
   activar en Notification center → Rules.

Se puede ejecutar varias veces: lo que ya existe se actualiza. Se ejecuta
desde la raíz del repositorio, después de configuracion_usuarios.py:

    python -m thingsboard.configuracion_avisos

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import argparse
import logging

import requests

from configuracion.avisos import (
    AVISAR_CUANDO,
    REGLAS_AVISO,
    PlantillaAviso,
    ReglaAviso,
)
from configuracion.usuarios import USUARIOS_FESTIVAL
from simulacion.terminal.mensajes_terminal import configurar_mensajes
from thingsboard.cliente_api_thingsboard import ClienteThingsBoard

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger(__name__)

# Tipo de aviso y de disparador de las alarmas en ThingsBoard.
TIPO_ALARMA: str = "ALARM"

# Forma de entrega: la campana de ThingsBoard (WEB). El correo no se usa en
# el prototipo (haría falta configurar un servidor de correo).
ENTREGA_WEB: str = "WEB"

# Campos que trae la lista de reglas de aviso y que no se mandan al
# guardar una regla.
CAMPOS_SOLO_DE_LA_LISTA: tuple[str, ...] = ("templateName", "deliveryMethods")

# Nombre de cada tipo de elemento en los mensajes, con la terminación de
# «creado» o «creada».
NOMBRES_TIPOS: dict[str, tuple[str, str]] = {
    "target": ("Destinatario", "o"),
    "template": ("Plantilla", "a"),
    "rule": ("Regla de aviso", "a"),
}

# Código con el que termina el programa si algo falla.
CODIGO_SALIDA_ERROR: int = 1


# =============================================================================
# Ayuda
# =============================================================================

def guardar_por_nombre(
    cliente: ClienteThingsBoard,
    tipo: str,
    elemento: dict,
    existentes: list[dict],
) -> dict:
    """Crea un elemento de los avisos o actualiza el que tiene su nombre.

    Args:
        tipo: «target», «template» o «rule».
        elemento: lo que se guarda, con su «name».
        existentes: los elementos de ese tipo que ya hay en ThingsBoard.

    Returns:
        El elemento guardado.
    """
    anterior = next(
        (e for e in existentes if e["name"] == elemento["name"]), None,
    )
    if anterior is not None:
        elemento["id"] = anterior["id"]
    guardado = cliente.guardar_elemento_avisos(tipo, elemento)
    nombre_tipo, terminacion = NOMBRES_TIPOS[tipo]
    registro.info(
        "%s «%s» %s%s",
        nombre_tipo,
        elemento["name"],
        "actualizad" if anterior is not None else "cread",
        terminacion,
    )
    return guardado


# =============================================================================
# Pasos
# =============================================================================

def preparar_destinatarios(cliente: ClienteThingsBoard) -> dict[str, str]:
    """Paso 1. Un destinatario por grupo de usuarios.

    Returns:
        El identificador de cada destinatario, por el nombre del grupo.
    """
    conectado = cliente.usuario_conectado()
    existentes = cliente.elementos_avisos("targets")
    destinatarios = {}
    for usuario in USUARIOS_FESTIVAL:
        grupo = cliente.buscar_grupo_usuarios(
            conectado["tenantId"]["id"], usuario.grupo,
        )
        if grupo is None:
            raise RuntimeError(
                f"No existe el grupo «{usuario.grupo}». Ejecuta antes "
                "python -m thingsboard.configuracion_usuarios"
            )
        guardado = guardar_por_nombre(cliente, "target", {
            "name": usuario.grupo,
            "configuration": {
                "type": "PLATFORM_USERS",
                "usersFilter": {
                    "type": "USER_GROUP_LIST",
                    "groupsIds": [grupo["id"]["id"]],
                },
                "description": f"Usuarios del grupo «{usuario.grupo}»",
            },
        }, existentes)
        destinatarios[usuario.grupo] = guardado["id"]["id"]
    return destinatarios


def definicion_plantilla(plantilla: PlantillaAviso) -> dict:
    """Construye la plantilla de un aviso en la campana."""
    return {
        "name": plantilla.nombre,
        "notificationType": TIPO_ALARMA,
        "configuration": {
            "deliveryMethodsTemplates": {
                ENTREGA_WEB: {
                    "method": ENTREGA_WEB,
                    "enabled": True,
                    "subject": plantilla.asunto,
                    "body": plantilla.texto,
                    "additionalConfig": {
                        "icon": {
                            "enabled": True,
                            "icon": plantilla.icono,
                            "color": plantilla.color,
                        },
                        "actionButtonConfig": {"enabled": False},
                    },
                },
            },
        },
    }


def preparar_plantillas(cliente: ClienteThingsBoard) -> dict[str, dict]:
    """Paso 2. Crea o actualiza las plantillas de las reglas.

    Returns:
        El identificador de cada plantilla, por su nombre.
    """
    existentes = cliente.elementos_avisos("templates")
    plantillas = {regla.plantilla for regla in REGLAS_AVISO}
    return {
        plantilla.nombre: guardar_por_nombre(
            cliente, "template", definicion_plantilla(plantilla), existentes,
        )["id"]
        for plantilla in sorted(plantillas, key=lambda p: p.nombre)
    }


def definicion_regla(
    regla: ReglaAviso, id_plantilla: dict, id_destinatario: str,
) -> dict:
    """Construye la regla de un aviso de alarmas."""
    return {
        "name": regla.nombre,
        "enabled": True,
        "templateId": id_plantilla,
        "triggerType": TIPO_ALARMA,
        "triggerConfig": {
            "triggerType": TIPO_ALARMA,
            "alarmTypes": list(regla.tipos_alarma),
            "notifyOn": list(AVISAR_CUANDO),
        },
        "recipientsConfig": {
            "triggerType": TIPO_ALARMA,
            # Destinatarios que se avisan nada más saltar la alarma (0
            # segundos). ThingsBoard permite avisar a otros más tarde si
            # nadie la reconoce; el prototipo no lo usa.
            "escalationTable": {"0": [id_destinatario]},
        },
        "additionalConfig": {
            "description": "Aviso del prototipo del TFM (versión 3)",
        },
    }


def preparar_reglas(
    cliente: ClienteThingsBoard,
    plantillas: dict[str, dict],
    destinatarios: dict[str, str],
) -> None:
    """Paso 3. Crea o actualiza las reglas de aviso."""
    existentes = cliente.elementos_avisos("rules")
    for regla in REGLAS_AVISO:
        guardar_por_nombre(cliente, "rule", definicion_regla(
            regla,
            plantillas[regla.plantilla.nombre],
            destinatarios[regla.grupo_destino],
        ), existentes)


def desactivar_otras_reglas(cliente: ClienteThingsBoard) -> None:
    """Paso 4. Desactiva las reglas de aviso de alarmas que no son del TFM."""
    nombres_propios = {regla.nombre for regla in REGLAS_AVISO}
    for regla in cliente.elementos_avisos("rules"):
        if (regla["triggerType"] != TIPO_ALARMA
                or regla["name"] in nombres_propios
                or not regla["enabled"]):
            continue
        regla["enabled"] = False
        # La lista trae dos campos más que no forman parte de la regla.
        for campo in CAMPOS_SOLO_DE_LA_LISTA:
            regla.pop(campo, None)
        cliente.guardar_elemento_avisos("rule", regla)
        registro.info(
            "Regla de aviso «%s» desactivada (no se ha borrado)",
            regla["name"],
        )


def leer_argumentos() -> argparse.Namespace:
    """Lee las opciones con las que se ejecuta el programa."""
    analizador = argparse.ArgumentParser(
        description=(
            "Crea en ThingsBoard los avisos de las alarmas para el director "
            "del PAE y el técnico de mantenimiento."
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
        help="muestra también cada petición a ThingsBoard (DEBUG)",
    )
    return analizador.parse_args()


def main() -> None:
    """Configura los avisos de las alarmas en ThingsBoard."""
    argumentos = leer_argumentos()
    configurar_mensajes(argumentos.detallado)
    try:
        cliente = ClienteThingsBoard()
        registro.info("Conectado como %s", cliente.comprobar_acceso())
        destinatarios = preparar_destinatarios(cliente)
        plantillas = preparar_plantillas(cliente)
        preparar_reglas(cliente, plantillas, destinatarios)
        desactivar_otras_reglas(cliente)
    except (RuntimeError, requests.RequestException) as error:
        registro.error("%s", error)
        if isinstance(error, requests.HTTPError):
            registro.error("Respuesta de ThingsBoard: %s", error.response.text)
        raise SystemExit(CODIGO_SALIDA_ERROR) from error
    registro.info("Terminado: %d reglas de aviso", len(REGLAS_AVISO))


if __name__ == "__main__":
    main()

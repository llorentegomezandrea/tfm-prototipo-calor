"""
Configuración de las alarmas del nivel de alerta en ThingsBoard.

Crea en el perfil de activo «Zona» las tres reglas de alarma de la
versión 3 (configuracion/alarmas.py): «Nivel amarillo o superior»,
«Nivel naranja o superior» y «Nivel rojo». Al estar en el perfil, cada
regla vigila las ocho zonas por separado: la zona Z3 en naranja enciende
las alarmas de Z3, no las de las demás.

Cada regla:

- Salta cuando nivel_codigo llega a su nivel (p. ej., 2 o más para la de
  naranja), con la gravedad de configuracion/alarmas.py.
- Se apaga cuando nivel_codigo_para_apagar baja de su nivel. Ese nivel usa
  los umbrales 0,5 °C más bajos, así que la alarma no salta y se apaga
  cada pocos minutos cuando el WBGT medio está justo en un umbral.

Además, crea el perfil y el activo «Recinto» y, en ese perfil, la regla
«Previsión menos fiable»: salta cuando el programa de previsión avisa de
que lo medido se aleja de lo previsto en las ocho zonas, y se apaga cuando
deja de avisar. Va en el recinto para que salte una vez y no ocho.

Se puede ejecutar varias veces: si una regla ya existe, se actualiza con
la configuración de configuracion/alarmas.py. Se ejecuta desde la raíz
del repositorio, con ThingsBoard arrancado, las zonas ya creadas
(thingsboard/configuracion_zonas.py) y el archivo .env relleno:

    python -m thingsboard.configuracion_alarmas

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import argparse
import logging

import requests

from configuracion.alarmas import (
    CLAVE_NIVEL,
    CLAVE_NIVEL_PARA_APAGAR,
    CLAVE_PREVISION_MENOS_FIABLE,
    CLAVE_WBGT_MEDIA_HORA,
    DETALLES_ALARMA,
    DETALLES_ALARMA_PREVISION,
    GRAVEDAD_ALARMA_PREVISION,
    NOMBRE_ALARMA_PREVISION,
    REGLAS_ALARMA_NIVEL,
    VALOR_POR_DEFECTO,
    VALOR_POR_DEFECTO_PREVISION,
    ReglaAlarmaNivel,
)
from configuracion.plataforma_thingsboard import (
    ACTIVO_RECINTO,
    DESCRIPCION_PERFIL_RECINTO,
    PERFIL_RECINTO,
    PERFIL_ZONA,
)
from simulacion.terminal.mensajes_terminal import configurar_mensajes
from thingsboard.cliente_api_thingsboard import ClienteThingsBoard

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger(__name__)

# Tipo de las claves que leen las reglas: el último valor de la telemetría.
# Las reglas de alarma no admiten el tipo Time series rolling.
TIPO_ULTIMO_VALOR: str = "TS_LATEST"

# Operaciones de comparación de ThingsBoard.
MAYOR_O_IGUAL: str = "GREATER_OR_EQUAL"
MENOR: str = "LESS"
IGUAL: str = "EQUAL"

# Código con el que termina el programa si algo falla.
CODIGO_SALIDA_ERROR: int = 1


# =============================================================================
# Construcción de las reglas
# =============================================================================

def argumento_activo(clave: str, valor_por_defecto: str) -> dict:
    """Argumento de la regla: el último valor de una clave del activo."""
    return {
        "refEntityKey": {"key": clave, "type": TIPO_ULTIMO_VALOR},
        "defaultValue": valor_por_defecto,
    }


def condicion_sencilla(
    clave: str, tipo: str, operacion: str, valor: float | bool,
) -> dict:
    """Condición que compara el último valor de una clave.

    Por ejemplo, condicion_sencilla("nivel_codigo", "NUMERIC",
    "GREATER_OR_EQUAL", 2.0) es «nivel_codigo ≥ 2».

    Args:
        clave: clave que se compara.
        tipo: «NUMERIC» para números o «BOOLEAN» para sí o no.
        operacion: operación de ThingsBoard, p. ej., «LESS».
        valor: valor con el que se compara.
    """
    filtro = {
        "argument": clave,
        "valueType": tipo,
        "operation": "AND",
        "predicates": [{
            "type": tipo,
            "operation": operacion,
            "value": {"staticValue": valor},
        }],
    }
    return {
        "type": "SIMPLE",
        "expression": {
            "type": "SIMPLE",
            "operation": "AND",
            "filters": [filtro],
        },
    }


def definicion_regla(regla: ReglaAlarmaNivel, id_perfil: dict) -> dict:
    """Construye la regla de alarma de un nivel para el perfil «Zona»."""
    return {
        "entityId": id_perfil,
        "name": regla.nombre,
        "configuration": {
            "type": "ALARM",
            "arguments": {
                clave: argumento_activo(clave, VALOR_POR_DEFECTO)
                for clave in (
                    CLAVE_NIVEL,
                    CLAVE_NIVEL_PARA_APAGAR,
                    CLAVE_WBGT_MEDIA_HORA,
                )
            },
            "createRules": {
                regla.gravedad: {
                    "condition": condicion_sencilla(
                        CLAVE_NIVEL, "NUMERIC", MAYOR_O_IGUAL,
                        float(regla.nivel_minimo),
                    ),
                    "alarmDetails": DETALLES_ALARMA,
                },
            },
            "clearRule": {
                "condition": condicion_sencilla(
                    CLAVE_NIVEL_PARA_APAGAR, "NUMERIC", MENOR,
                    float(regla.nivel_minimo),
                ),
                "alarmDetails": DETALLES_ALARMA,
            },
            "propagate": False,
        },
        "additionalInfo": {
            "description": (
                f"Salta con {CLAVE_NIVEL} ≥ {regla.nivel_minimo} y se apaga "
                f"con {CLAVE_NIVEL_PARA_APAGAR} < {regla.nivel_minimo} "
                "(TFM, prototipo v3)"
            ),
        },
    }


def definicion_regla_prevision(id_perfil: dict) -> dict:
    """Construye la regla «Previsión menos fiable» del perfil «Recinto»."""
    return {
        "entityId": id_perfil,
        "name": NOMBRE_ALARMA_PREVISION,
        "configuration": {
            "type": "ALARM",
            "arguments": {
                CLAVE_PREVISION_MENOS_FIABLE: argumento_activo(
                    CLAVE_PREVISION_MENOS_FIABLE,
                    VALOR_POR_DEFECTO_PREVISION,
                ),
            },
            "createRules": {
                GRAVEDAD_ALARMA_PREVISION: {
                    "condition": condicion_sencilla(
                        CLAVE_PREVISION_MENOS_FIABLE, "BOOLEAN", IGUAL, True,
                    ),
                    "alarmDetails": DETALLES_ALARMA_PREVISION,
                },
            },
            "clearRule": {
                "condition": condicion_sencilla(
                    CLAVE_PREVISION_MENOS_FIABLE, "BOOLEAN", IGUAL, False,
                ),
            },
            "propagate": False,
        },
        "additionalInfo": {
            "description": (
                f"Salta con {CLAVE_PREVISION_MENOS_FIABLE} = true y se apaga "
                "con false (TFM, prototipo v3)"
            ),
        },
    }


# =============================================================================
# Pasos
# =============================================================================

def preparar_recinto(cliente: ClienteThingsBoard) -> dict:
    """Crea el perfil y el activo «Recinto», si no existen.

    Returns:
        El identificador del perfil «Recinto».
    """
    id_perfil = cliente.buscar_perfil_activo(PERFIL_RECINTO)
    if id_perfil is None:
        id_perfil = cliente.crear_perfil_activo(
            PERFIL_RECINTO, DESCRIPCION_PERFIL_RECINTO,
        )
        registro.info("Perfil de activo «%s» creado", PERFIL_RECINTO)
    if cliente.buscar_activo(ACTIVO_RECINTO) is None:
        cliente.crear_activo(ACTIVO_RECINTO, "Recinto del festival", id_perfil)
        registro.info("Activo «%s» creado", ACTIVO_RECINTO)
    return id_perfil


def guardar_regla(
    cliente: ClienteThingsBoard, definicion: dict, existentes: dict,
) -> None:
    """Crea una regla o, si ya existe una con su nombre, la actualiza."""
    anterior = existentes.get(definicion["name"])
    if anterior is not None:
        # Para actualizarla hay que mandar su identificador y su versión;
        # si no, ThingsBoard crearía otra regla igual.
        definicion["id"] = anterior["id"]
        definicion["version"] = anterior.get("version")
    cliente.guardar_regla_alarma(definicion)
    registro.info(
        "Regla «%s» %s", definicion["name"],
        "actualizada" if anterior is not None else "creada",
    )


def reglas_por_nombre(cliente: ClienteThingsBoard, id_perfil: dict) -> dict:
    """Devuelve las reglas de alarma de un perfil por su nombre."""
    return {
        regla["name"]: regla for regla in cliente.reglas_alarma(id_perfil)
    }


def guardar_reglas(cliente: ClienteThingsBoard, id_perfil: dict) -> None:
    """Crea o actualiza las tres reglas del nivel en el perfil «Zona»."""
    existentes = reglas_por_nombre(cliente, id_perfil)
    for regla in REGLAS_ALARMA_NIVEL:
        guardar_regla(
            cliente, definicion_regla(regla, id_perfil), existentes,
        )


def guardar_regla_prevision(cliente: ClienteThingsBoard) -> None:
    """Crea o actualiza la regla «Previsión menos fiable» del recinto."""
    id_perfil = preparar_recinto(cliente)
    guardar_regla(
        cliente,
        definicion_regla_prevision(id_perfil),
        reglas_por_nombre(cliente, id_perfil),
    )


def leer_argumentos() -> argparse.Namespace:
    """Lee las opciones con las que se ejecuta el programa."""
    analizador = argparse.ArgumentParser(
        description=(
            "Crea en ThingsBoard las tres reglas de alarma del nivel de "
            "alerta, con histéresis, y la regla «Previsión menos fiable»."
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
    """Configura las reglas de alarma en ThingsBoard."""
    argumentos = leer_argumentos()
    configurar_mensajes(argumentos.detallado)
    try:
        cliente = ClienteThingsBoard()
        registro.info("Conectado como %s", cliente.comprobar_acceso())
        id_perfil = cliente.buscar_perfil_activo(PERFIL_ZONA)
        if id_perfil is None:
            raise RuntimeError(
                f"No existe el perfil de activo «{PERFIL_ZONA}». Ejecuta "
                "antes python -m thingsboard.configuracion_zonas"
            )
        guardar_reglas(cliente, id_perfil)
        guardar_regla_prevision(cliente)
    except (RuntimeError, requests.RequestException) as error:
        registro.error("%s", error)
        # ThingsBoard explica en la respuesta por qué no acepta una regla.
        if isinstance(error, requests.HTTPError):
            registro.error("Respuesta de ThingsBoard: %s", error.response.text)
        raise SystemExit(CODIGO_SALIDA_ERROR) from error
    registro.info(
        "Terminado: %d reglas de alarma", len(REGLAS_ALARMA_NIVEL) + 1,
    )


if __name__ == "__main__":
    main()

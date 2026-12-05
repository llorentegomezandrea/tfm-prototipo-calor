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
    CLAVE_WBGT_MEDIA_HORA,
    DETALLES_ALARMA,
    REGLAS_ALARMA_NIVEL,
    VALOR_POR_DEFECTO,
    ReglaAlarmaNivel,
)
from configuracion.plataforma_thingsboard import PERFIL_ZONA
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

# Código con el que termina el programa si algo falla.
CODIGO_SALIDA_ERROR: int = 1


# =============================================================================
# Construcción de las reglas
# =============================================================================

def argumento_zona(clave: str) -> dict:
    """Argumento de la regla: el último valor de una clave de la zona."""
    return {
        "refEntityKey": {"key": clave, "type": TIPO_ULTIMO_VALOR},
        "defaultValue": VALOR_POR_DEFECTO,
    }


def condicion_nivel(clave: str, operacion: str, nivel: int) -> dict:
    """Condición sencilla que compara el nivel guardado en una clave.

    Por ejemplo, condicion_nivel("nivel_codigo", "GREATER_OR_EQUAL", 2) es
    «nivel_codigo ≥ 2».
    """
    filtro = {
        "argument": clave,
        "valueType": "NUMERIC",
        "operation": "AND",
        "predicates": [{
            "type": "NUMERIC",
            "operation": operacion,
            "value": {"staticValue": float(nivel)},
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
    """Construye la regla de alarma que se manda a ThingsBoard."""
    return {
        "entityId": id_perfil,
        "name": regla.nombre,
        "configuration": {
            "type": "ALARM",
            "arguments": {
                clave: argumento_zona(clave)
                for clave in (
                    CLAVE_NIVEL,
                    CLAVE_NIVEL_PARA_APAGAR,
                    CLAVE_WBGT_MEDIA_HORA,
                )
            },
            "createRules": {
                regla.gravedad: {
                    "condition": condicion_nivel(
                        CLAVE_NIVEL, MAYOR_O_IGUAL, regla.nivel_minimo,
                    ),
                    "alarmDetails": DETALLES_ALARMA,
                },
            },
            "clearRule": {
                "condition": condicion_nivel(
                    CLAVE_NIVEL_PARA_APAGAR, MENOR, regla.nivel_minimo,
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


# =============================================================================
# Pasos
# =============================================================================

def guardar_reglas(cliente: ClienteThingsBoard, id_perfil: dict) -> None:
    """Crea las reglas que faltan y actualiza las que ya existen."""
    existentes = {
        regla["name"]: regla for regla in cliente.reglas_alarma(id_perfil)
    }
    for regla in REGLAS_ALARMA_NIVEL:
        definicion = definicion_regla(regla, id_perfil)
        anterior = existentes.get(regla.nombre)
        if anterior is not None:
            # Para actualizarla hay que mandar su identificador y su
            # versión; si no, ThingsBoard crearía otra regla igual.
            definicion["id"] = anterior["id"]
            definicion["version"] = anterior.get("version")
        cliente.guardar_regla_alarma(definicion)
        registro.info(
            "Regla «%s» %s (%s, salta con nivel ≥ %d)",
            regla.nombre,
            "actualizada" if anterior is not None else "creada",
            regla.gravedad,
            regla.nivel_minimo,
        )


def leer_argumentos() -> argparse.Namespace:
    """Lee las opciones con las que se ejecuta el programa."""
    analizador = argparse.ArgumentParser(
        description=(
            "Crea en el perfil de activo «Zona» de ThingsBoard las tres "
            "reglas de alarma del nivel de alerta, con histéresis."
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
    except (RuntimeError, requests.RequestException) as error:
        registro.error("%s", error)
        # ThingsBoard explica en la respuesta por qué no acepta una regla.
        if isinstance(error, requests.HTTPError):
            registro.error("Respuesta de ThingsBoard: %s", error.response.text)
        raise SystemExit(CODIGO_SALIDA_ERROR) from error
    registro.info("Terminado: %d reglas de alarma", len(REGLAS_ALARMA_NIVEL))


if __name__ == "__main__":
    main()

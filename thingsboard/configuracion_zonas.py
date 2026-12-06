"""
Configuración de las zonas en ThingsBoard.

Prepara en ThingsBoard lo que necesitan los campos calculados de las
zonas, a partir de los 44 dispositivos que ya ha creado la integración
MQTT. Hace cuatro pasos:

1. Crea el perfil de activo «Zona», si no existe.
2. Crea los activos Z1 a Z8, uno por zona, si no existen.
3. Relaciona cada zona con sus dispositivos («Z1 contiene Z1-TG»…).
4. Guarda los atributos de servidor:
   - en cada zona, su contorno y el punto de su etiqueta sobre el plano
     del panel;
   - en cada cámara, la superficie de su área de medida (166,6 m²);
   - en cada equipo de estación, el tiempo de inactividad (30 minutos).
     Con --velocidad (versión 3), ese tiempo se divide entre la velocidad
     de la simulación, porque ThingsBoard lo cuenta en hora real.

Se puede ejecutar varias veces: lo que ya existe no se vuelve a crear.
Se ejecuta desde la raíz del repositorio, con ThingsBoard arrancado y el
archivo .env relleno:

    python -m thingsboard.configuracion_zonas

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import argparse
import logging
import math

import requests

from configuracion.dispositivos import (
    EQUIPOS_ESTACION,
    nombre_equipo,
    nombres_camaras,
)
from configuracion.plano_recinto import CONTORNOS_ZONAS, POSICIONES_ETIQUETAS
from configuracion.plataforma_thingsboard import (
    ATRIBUTO_CONTORNO,
    ATRIBUTO_ETIQUETA_X,
    ATRIBUTO_ETIQUETA_Y,
    ATRIBUTO_INACTIVIDAD,
    ATRIBUTO_SUPERFICIE,
    DESCRIPCION_PERFIL_ZONA,
    INACTIVIDAD_ESTACIONES,
    PERFIL_ZONA,
    TIPO_RELACION,
)
from configuracion.recinto import SUPERFICIE_AREA_MEDIDA_M2, ZONAS, Zona
from simulacion.terminal.mensajes_terminal import configurar_mensajes
from thingsboard.cliente_api_thingsboard import ClienteThingsBoard

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger(__name__)

# Milisegundos que tiene un segundo, para el tiempo de inactividad.
MILISEGUNDOS_POR_SEGUNDO: int = 1000

# La superficie del área de medida se guarda con 1 decimal, redondeada
# hacia abajo: 166,66… m² se guarda como 166,6 m². Si se redondeara hacia
# arriba (166,67 m²), 500 personas darían 2,9999 personas/m² y la densidad
# alta no se alcanzaría nunca. Con 166,6 m² dan 3,0012 personas/m².
FACTOR_REDONDEO_SUPERFICIE: int = 10  # 10 para 1 decimal

# Código con el que termina el programa si algo falla.
CODIGO_SALIDA_ERROR: int = 1


# =============================================================================
# Pasos
# =============================================================================

def preparar_perfil_zona(cliente: ClienteThingsBoard) -> dict:
    """Paso 1. Devuelve el perfil «Zona», creándolo si no existe."""
    id_perfil = cliente.buscar_perfil_activo(PERFIL_ZONA)
    if id_perfil is None:
        id_perfil = cliente.crear_perfil_activo(
            PERFIL_ZONA, DESCRIPCION_PERFIL_ZONA,
        )
        registro.info("Perfil de activo «%s» creado", PERFIL_ZONA)
    else:
        registro.info("El perfil de activo «%s» ya existía", PERFIL_ZONA)
    return id_perfil


def preparar_activo_zona(
    cliente: ClienteThingsBoard, zona: Zona, id_perfil: dict,
) -> dict:
    """Paso 2. Devuelve el activo de una zona, creándolo si no existe.

    El activo se llama como la zona («Z1») y su etiqueta es el nombre de
    la zona («Escenario 1 Region of Madrid»).
    """
    activo = cliente.buscar_activo(zona.codigo)
    if activo is None:
        activo = cliente.crear_activo(zona.codigo, zona.nombre, id_perfil)
        registro.info("Activo %s (%s) creado", zona.codigo, zona.nombre)
    else:
        registro.info("El activo %s ya existía", zona.codigo)
    return activo["id"]


def contorno_para_thingsboard(zona: Zona) -> list:
    """Devuelve el contorno de la zona en el formato del widget Image Map.

    Una zona con un solo polígono se guarda como lista de puntos, p. ej.,
    [[0.01, 0.62], [0.29, 0.62], …]. Una zona con varios, como los
    Accesos, se guarda como lista de polígonos: [[[…], …], [[…], …]].
    """
    poligonos = [
        [[x, y] for x, y in poligono]
        for poligono in CONTORNOS_ZONAS[zona.numero]
    ]
    return poligonos[0] if len(poligonos) == 1 else poligonos


def relacionar_dispositivo(
    cliente: ClienteThingsBoard, id_zona: dict, nombre: str,
) -> dict | None:
    """Paso 3. Relaciona la zona con uno de sus dispositivos.

    Returns:
        El identificador del dispositivo, o None si no existe todavía.
    """
    dispositivo = cliente.buscar_dispositivo(nombre)
    if dispositivo is None:
        registro.warning(
            "No existe el dispositivo %s. Ejecuta antes el simulador para "
            "que la integración lo cree.", nombre,
        )
        return None
    cliente.crear_relacion(id_zona, dispositivo["id"], TIPO_RELACION)
    registro.debug("%s contiene %s", id_zona["id"], nombre)
    return dispositivo["id"]


def configurar_zona(
    cliente: ClienteThingsBoard, zona: Zona, id_perfil: dict,
    velocidad: int = 1,
) -> int:
    """Hace los pasos 2 a 4 para una zona.

    Args:
        velocidad: velocidad de la simulación. El tiempo de inactividad se
            divide entre ella (versión 3), ver leer_argumentos.

    Returns:
        El número de dispositivos relacionados con la zona.
    """
    id_zona = preparar_activo_zona(cliente, zona, id_perfil)
    etiqueta_x, etiqueta_y = POSICIONES_ETIQUETAS[zona.numero]
    cliente.guardar_atributos_servidor(
        id_zona,
        {
            ATRIBUTO_CONTORNO: contorno_para_thingsboard(zona),
            ATRIBUTO_ETIQUETA_X: etiqueta_x,
            ATRIBUTO_ETIQUETA_Y: etiqueta_y,
        },
    )
    inactividad_ms = int(
        INACTIVIDAD_ESTACIONES.total_seconds() * MILISEGUNDOS_POR_SEGUNDO
        / velocidad
    )
    superficie = (
        math.floor(SUPERFICIE_AREA_MEDIDA_M2 * FACTOR_REDONDEO_SUPERFICIE)
        / FACTOR_REDONDEO_SUPERFICIE
    )
    relacionados = 0

    for equipo in EQUIPOS_ESTACION:
        id_equipo = relacionar_dispositivo(
            cliente, id_zona, nombre_equipo(zona, equipo),
        )
        if id_equipo is not None:
            cliente.guardar_atributos_servidor(
                id_equipo, {ATRIBUTO_INACTIVIDAD: inactividad_ms},
            )
            relacionados += 1

    for camara in nombres_camaras(zona):
        id_camara = relacionar_dispositivo(cliente, id_zona, camara)
        if id_camara is not None:
            cliente.guardar_atributos_servidor(
                id_camara, {ATRIBUTO_SUPERFICIE: superficie},
            )
            relacionados += 1

    registro.info(
        "%s: %d dispositivos relacionados", zona.codigo, relacionados,
    )
    return relacionados


# =============================================================================
# Programa principal
# =============================================================================

def leer_argumentos() -> argparse.Namespace:
    """Lee las opciones con las que se ejecuta el programa."""
    analizador = argparse.ArgumentParser(
        description=(
            "Crea en ThingsBoard las ocho zonas del recinto, las relaciona "
            "con sus dispositivos y guarda sus atributos."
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
    analizador.add_argument(
        "--velocidad",
        type=int,
        default=1,
        help=(
            "velocidad a la que se va a simular (versión 3). ThingsBoard "
            "cuenta el tiempo de inactividad en hora real, así que se divide "
            "entre la velocidad: a velocidad 30, los 30 minutos pasan a ser "
            "1 minuto real, que son 30 minutos simulados (por defecto, 1)"
        ),
    )
    return analizador.parse_args()


def main() -> None:
    """Configura las zonas en ThingsBoard."""
    argumentos = leer_argumentos()
    configurar_mensajes(argumentos.detallado)
    try:
        cliente = ClienteThingsBoard()
        registro.info("Conectado como %s", cliente.comprobar_acceso())
        id_perfil = preparar_perfil_zona(cliente)
        total = sum(
            configurar_zona(cliente, zona, id_perfil, argumentos.velocidad)
            for zona in ZONAS
        )
        registro.info(
            "Tiempo de inactividad de los equipos de las estaciones: %s s "
            "reales (velocidad %d)",
            round(
                INACTIVIDAD_ESTACIONES.total_seconds() / argumentos.velocidad
            ),
            argumentos.velocidad,
        )
    except (RuntimeError, requests.RequestException) as error:
        registro.error("%s", error)
        raise SystemExit(CODIGO_SALIDA_ERROR) from error
    registro.info(
        "Terminado: %d zonas y %d dispositivos relacionados",
        len(ZONAS),
        total,
    )


if __name__ == "__main__":
    main()

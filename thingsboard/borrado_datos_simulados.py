"""
Borrado de los datos simulados en ThingsBoard.

Deja ThingsBoard listo para repetir una simulación desde una hora dada.
ThingsBoard no acepta datos más antiguos que los últimos que tiene, así que
para volver a simular un periodo hay que borrar antes lo que ya se envió.
Hace cinco pasos:

1. Guarda un valor inicial de 0 en cada clave que usan los campos
   calculados, con una hora 2 horas anterior al inicio de la simulación.
2. Borra todos los datos posteriores a esa hora, de los 44 dispositivos y
   de las 8 zonas. El último valor de cada clave pasa a ser el anterior que
   quede, que es el valor inicial. No toca los atributos, las relaciones,
   los campos calculados ni el panel.
3. Reinicia la memoria de todos los campos calculados, para que lean los
   valores iniciales. ThingsBoard solo la reinicia si cambian los
   argumentos del campo. Por eso cada campo se guarda dos veces: primero
   con los valores por defecto escritos de otra forma («0» pasa a «0.0»),
   que es el mismo número, y después otra vez como estaba.
4. Al reiniciarse, los campos de las zonas (los que agrupan los datos de
   sus dispositivos) calculan una vez y guardan el resultado con la hora
   actual. Este paso borra esos datos de las zonas y reinicia solo el
   campo del nivel, que es el que los usa.
5. Comprueba que no ha quedado ningún dato posterior a la hora inicial. Si
   queda alguno en las zonas, repite el paso 4, como mucho tres veces.

Entre paso y paso espera 20 segundos. Los campos de las zonas calculan como
mucho una vez cada 10 segundos y siguen escribiendo un rato después de cada
cambio.

El orden importa. Si una clave se queda sin ningún valor, aunque sea un
momento, ThingsBoard pone a los campos calculados su valor por defecto con
la hora actual, calculan resultados con esa hora y después rechazan los
datos de julio por ser más antiguos. Por eso primero se guarda el valor
inicial y después se borra solo lo posterior.

Se ejecuta desde la raíz del repositorio, con ThingsBoard arrancado y el
archivo .env relleno, por ejemplo:

    python -m thingsboard.borrado_datos_simulados --inicio "2026-07-11 21:30"

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import argparse
import copy
import logging
import time
from datetime import datetime
from zoneinfo import ZoneInfo

import requests

from configuracion.dispositivos import (
    EQUIPOS_ESTACION,
    nombre_equipo,
    nombres_camaras,
)
from configuracion.escenario import FECHA_INICIO
from configuracion.plataforma_thingsboard import (
    ANTELACION_VALORES_INICIALES,
    CLAVES_INICIALES_CAMARAS,
    CLAVES_INICIALES_EQUIPOS,
    CLAVES_INICIALES_ZONAS,
    VALOR_INICIAL,
)
from configuracion.recinto import ZONA_HORARIA, ZONAS
from simulacion.terminal.mensajes_terminal import configurar_mensajes
from thingsboard.cliente_api_thingsboard import ClienteThingsBoard

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger(__name__)

# Formato de la hora de inicio en la línea de órdenes.
FORMATO_FECHA_HORA: str = "%Y-%m-%d %H:%M"

# Palabra que hay que escribir para confirmar el borrado.
PALABRA_CONFIRMACION: str = "BORRAR"

# Segundos que se espera tras borrar y tras reiniciar los campos calculados.
# Es más que los 10 segundos que agrupan los campos de las zonas, para que
# ThingsBoard termine de procesar todo antes del paso siguiente.
ESPERA_PROCESADO_S: int = 20

# Veces que se repite el paso 4 si quedan datos posteriores en las zonas.
INTENTOS_MAXIMOS: int = 3

# Tipo de los campos calculados que agrupan los datos de los dispositivos de
# cada zona. Al reiniciarse escriben en la zona con la hora actual, así que
# en el paso 4 no se reinician.
TIPO_AGRUPACION: str = "RELATED_ENTITIES_AGGREGATION"

# Formato de la hora de los datos que quedan, en los avisos.
FORMATO_HORA_AVISO: str = "%d/%m/%Y %H:%M:%S"

# El borrado llega hasta un día después de ahora, para incluir los datos
# que los campos calculados hayan guardado con la hora actual.
MILISEGUNDOS_POR_DIA: int = 24 * 60 * 60 * 1000

MILISEGUNDOS_POR_SEGUNDO: int = 1000
CODIGO_SALIDA_ERROR: int = 1


# =============================================================================
# Entidades
# =============================================================================

def buscar_entidades(
    cliente: ClienteThingsBoard,
) -> tuple[dict[str, dict], dict[str, tuple[dict, tuple[str, ...]]]]:
    """Busca las zonas y los dispositivos en ThingsBoard.

    Returns:
        Las zonas (código → identificador) y los dispositivos (nombre →
        identificador y claves que usan los campos calculados).

    Raises:
        RuntimeError: si falta alguna zona o algún dispositivo.
    """
    zonas = {}
    dispositivos = {}
    for zona in ZONAS:
        activo = cliente.buscar_activo(zona.codigo)
        if activo is None:
            raise RuntimeError(f"No existe la zona {zona.codigo}")
        zonas[zona.codigo] = activo["id"]
        equipos = [
            (nombre_equipo(zona, equipo),
             CLAVES_INICIALES_EQUIPOS[equipo.codigo])
            for equipo in EQUIPOS_ESTACION
        ]
        camaras = [
            (camara, CLAVES_INICIALES_CAMARAS)
            for camara in nombres_camaras(zona)
        ]
        nombres = equipos + camaras
        for nombre, claves in nombres:
            dispositivo = cliente.buscar_dispositivo(nombre)
            if dispositivo is None:
                raise RuntimeError(f"No existe el dispositivo {nombre}")
            dispositivos[nombre] = (dispositivo["id"], claves)
    return zonas, dispositivos


# =============================================================================
# Pasos
# =============================================================================

def guardar_valores_iniciales(
    cliente: ClienteThingsBoard,
    id_entidad: dict,
    claves: tuple[str, ...],
    hora_ms: int,
) -> None:
    """Paso 1. Guarda el valor inicial en cada clave, con la hora dada."""
    cliente.guardar_telemetria(
        id_entidad, hora_ms, {clave: VALOR_INICIAL for clave in claves},
    )


def borrar_datos_posteriores(
    cliente: ClienteThingsBoard, nombre: str, id_entidad: dict,
    hora_ms: int, claves: list[str] | None = None,
) -> int:
    """Paso 2. Borra los datos de una entidad posteriores a la hora dada.

    Args:
        claves: las claves que se borran. Si no se indican, todas las de la
            entidad.

    Returns:
        El número de claves revisadas.
    """
    if claves is None:
        claves = cliente.claves_telemetria(id_entidad)
    if claves:
        hasta_ms = int(time.time() * MILISEGUNDOS_POR_SEGUNDO)
        cliente.borrar_telemetria_periodo(
            id_entidad, claves, hora_ms + 1, hasta_ms + MILISEGUNDOS_POR_DIA,
        )
    registro.debug("%s: %d claves revisadas", nombre, len(claves))
    return len(claves)


def mismo_numero_escrito_distinto(texto: str) -> str:
    """Escribe el mismo número de otra forma, p. ej., «0» → «0.0» y
    «166.6» → «166.60»."""
    return f"{texto}0" if "." in texto else f"{texto}.0"


def cambiar_valores_por_defecto(campo: dict) -> tuple[dict, int]:
    """Copia el campo con los valores por defecto escritos de otra forma.

    Returns:
        La copia del campo y cuántos argumentos se han cambiado.
    """
    copia = copy.deepcopy(campo)
    argumentos = copia["configuration"].get("arguments") or {}
    cambiados = 0
    for argumento in argumentos.values():
        valor = argumento.get("defaultValue")
        if valor not in (None, ""):
            argumento["defaultValue"] = mismo_numero_escrito_distinto(
                str(valor),
            )
            cambiados += 1
    return copia, cambiados


def reiniciar_campos_calculados(
    cliente: ClienteThingsBoard, solo_nivel: bool = False,
) -> None:
    """Pasos 3 y 4. Reinicia la memoria de los campos calculados.

    Guarda el campo con los valores por defecto escritos de otra forma y
    después lo vuelve a guardar como estaba. Los dos guardados cambian los
    argumentos, así que ThingsBoard reinicia la memoria las dos veces.

    Args:
        solo_nivel: si es True, solo reinicia los campos de las zonas que no
            agrupan datos de dispositivos, es decir, el del nivel de alerta.
    """
    for resumen in cliente.campos_calculados():
        original = cliente.campo_calculado(resumen["id"]["id"])
        de_zona = original["entityId"]["entityType"] == "ASSET_PROFILE"
        agrupa = original["type"] == TIPO_AGRUPACION
        if solo_nivel and (not de_zona or agrupa):
            continue
        cambiado, cambiados = cambiar_valores_por_defecto(original)
        if not cambiados:
            registro.warning(
                "El campo «%s» no tiene valores por defecto y no se puede "
                "reiniciar", original["name"],
            )
            continue
        guardado = cliente.guardar_campo_calculado(cambiado)
        # Se restaura sobre lo guardado, que trae la versión nueva del campo.
        restaurado = copy.deepcopy(guardado)
        restaurado["configuration"]["arguments"] = copy.deepcopy(
            original["configuration"]["arguments"],
        )
        cliente.guardar_campo_calculado(restaurado)
        registro.info("Campo calculado «%s» reiniciado", original["name"])


def datos_posteriores(
    cliente: ClienteThingsBoard, id_entidad: dict, hora_ms: int,
) -> dict[str, int]:
    """Paso 5. Devuelve las claves con algún dato posterior a la hora.

    Returns:
        La hora en milisegundos del último dato de cada una de esas claves.
    """
    claves = cliente.claves_telemetria(id_entidad)
    if not claves:
        return {}
    ultimos = cliente.ultimos_valores(id_entidad, claves)
    return {
        clave: valores[0]["ts"]
        for clave, valores in ultimos.items()
        if valores and valores[0]["ts"] > hora_ms
    }


def hora_legible(hora_ms: int) -> str:
    """Convierte una hora en milisegundos en texto con la hora de Madrid."""
    hora = datetime.fromtimestamp(
        hora_ms / MILISEGUNDOS_POR_SEGUNDO, tz=ZoneInfo(ZONA_HORARIA),
    )
    return hora.strftime(FORMATO_HORA_AVISO)


# =============================================================================
# Programa principal
# =============================================================================

def leer_argumentos() -> argparse.Namespace:
    """Lee las opciones con las que se ejecuta el programa."""
    analizador = argparse.ArgumentParser(
        description=(
            "Borra los datos simulados de ThingsBoard y lo deja listo para "
            "simular desde una hora dada."
        ),
        epilog=(
            "Prototipo del TFM «Diseño de una arquitectura IoT para la "
            "gestión del riesgo por estrés térmico en festivales al aire "
            f"libre». Autora: {__author__}."
        ),
    )
    analizador.add_argument(
        "--inicio",
        default=f"{FECHA_INICIO:%Y-%m-%d} 00:00",
        help=(
            "hora de Madrid desde la que se va a simular, como "
            "«2026-07-08 00:00» (por defecto, el inicio del festival)"
        ),
    )
    analizador.add_argument(
        "--sin-confirmacion",
        action="store_true",
        help="no pide escribir BORRAR antes de borrar",
    )
    analizador.add_argument(
        "--detallado",
        action="store_true",
        help="muestra también cada entidad borrada (DEBUG)",
    )
    return analizador.parse_args()


def confirmar_borrado() -> bool:
    """Pide escribir la palabra de confirmación antes de borrar."""
    respuesta = input(
        "Se borrará toda la telemetría de los dispositivos y las zonas. "
        f"Escribe {PALABRA_CONFIRMACION} para continuar: "
    )
    return respuesta.strip() == PALABRA_CONFIRMACION


def main() -> None:
    """Borra los datos simulados y deja ThingsBoard listo para simular."""
    argumentos = leer_argumentos()
    configurar_mensajes(argumentos.detallado)
    inicio = datetime.strptime(
        argumentos.inicio, FORMATO_FECHA_HORA,
    ).replace(tzinfo=ZoneInfo(ZONA_HORARIA))
    hora_inicial = inicio - ANTELACION_VALORES_INICIALES
    hora_inicial_ms = int(hora_inicial.timestamp() * MILISEGUNDOS_POR_SEGUNDO)

    if not argumentos.sin_confirmacion and not confirmar_borrado():
        registro.info("Borrado cancelado. No se ha cambiado nada.")
        return

    try:
        cliente = ClienteThingsBoard()
        registro.info("Conectado como %s", cliente.comprobar_acceso())
        zonas, dispositivos = buscar_entidades(cliente)
        entidades = dict(zonas)
        entidades.update(
            {nombre: datos[0] for nombre, datos in dispositivos.items()}
        )

        for id_dispositivo, claves in dispositivos.values():
            guardar_valores_iniciales(
                cliente, id_dispositivo, claves, hora_inicial_ms,
            )
        for id_zona in zonas.values():
            guardar_valores_iniciales(
                cliente, id_zona, CLAVES_INICIALES_ZONAS, hora_inicial_ms,
            )
        registro.info(
            "Paso 1: valores iniciales guardados con la hora %s",
            hora_inicial.strftime("%d/%m/%Y %H:%M"),
        )

        for nombre, id_entidad in entidades.items():
            borrar_datos_posteriores(
                cliente, nombre, id_entidad, hora_inicial_ms,
            )
        registro.info(
            "Paso 2: datos posteriores borrados en %d dispositivos y %d "
            "zonas. Espera de %d s",
            len(dispositivos), len(zonas), ESPERA_PROCESADO_S,
        )
        time.sleep(ESPERA_PROCESADO_S)

        reiniciar_campos_calculados(cliente)
        registro.info(
            "Paso 3: campos calculados reiniciados. Espera de %d s",
            ESPERA_PROCESADO_S,
        )
        time.sleep(ESPERA_PROCESADO_S)

        problemas: dict[str, dict[str, int]] = {}
        for intento in range(1, INTENTOS_MAXIMOS + 1):
            for nombre, id_zona in zonas.items():
                borrar_datos_posteriores(
                    cliente, nombre, id_zona, hora_inicial_ms,
                )
            time.sleep(ESPERA_PROCESADO_S)
            reiniciar_campos_calculados(cliente, solo_nivel=True)
            registro.info(
                "Paso 4 (intento %d): datos de las zonas borrados y campo "
                "del nivel reiniciado. Espera de %d s",
                intento, ESPERA_PROCESADO_S,
            )
            time.sleep(ESPERA_PROCESADO_S)

            problemas = {
                nombre: claves
                for nombre, id_entidad in entidades.items()
                if (claves := datos_posteriores(cliente, id_entidad,
                                                hora_inicial_ms))
            }
            if not problemas or not set(problemas) <= set(zonas):
                break
            registro.info(
                "Paso 5 (intento %d): quedan datos posteriores en %d "
                "zonas; se repite el paso 4", intento, len(problemas),
            )
            for nombre, claves in problemas.items():
                registro.debug(
                    "%s: %s", nombre,
                    ", ".join(f"{clave} ({hora_legible(hora)})"
                              for clave, hora in claves.items()),
                )
    except (RuntimeError, requests.RequestException) as error:
        registro.error("%s", error)
        raise SystemExit(CODIGO_SALIDA_ERROR) from error

    if problemas:
        for nombre, claves in problemas.items():
            registro.warning(
                "%s tiene datos posteriores a la hora inicial: %s",
                nombre,
                ", ".join(f"{clave} ({hora_legible(hora)})"
                          for clave, hora in claves.items()),
            )
        registro.warning("Paso 5: revisa estos datos antes de simular")
    else:
        registro.info("Paso 5: no queda ningún dato posterior")
        registro.info(
            "Listo. Ya puedes simular desde el %s",
            inicio.strftime("%d/%m/%Y %H:%M"),
        )


if __name__ == "__main__":
    main()

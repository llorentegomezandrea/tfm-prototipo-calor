"""
Borrado de los datos simulados en ThingsBoard.

Deja ThingsBoard listo para repetir una simulación desde una hora dada.
ThingsBoard no acepta datos más antiguos que los últimos que tiene, así que
para volver a simular un periodo hay que borrar antes lo que ya se envió.
Los datos pasan por tres capas de campos calculados, y cada capa usa lo
que escribe la anterior:

- Capa 1. El campo de cada cámara calcula su densidad (clave densidad).
- Capa 2. Los campos de cada zona agrupan los datos de sus dispositivos
  (temperaturas y densidad_maxima).
- Capa 3. El campo del nivel de cada zona calcula el nivel de alerta.

El programa limpia las capas de abajo arriba:

1. Guarda un valor inicial de 0 en cada clave que usan los campos
   calculados, con una hora 2 horas anterior al inicio de la simulación.
2. Borra todos los datos posteriores a esa hora, de los 44 dispositivos y
   de las 8 zonas. El último valor de cada clave pasa a ser el anterior que
   quede, que es el valor inicial. No toca los atributos, las relaciones,
   los campos calculados ni el panel.
3. Capa 1. Reinicia el campo de las cámaras y borra lo que haya quedado
   después en los dispositivos.
4. Capa 2. Reinicia los campos que agrupan los datos de cada zona y borra
   lo que hayan escrito en las zonas.
5. Capa 3. Reinicia el campo del nivel.
6. Comprueba que no ha quedado ningún dato posterior a la hora inicial. Si
   queda alguno, repite desde la capa más baja que lo tenga, como mucho
   tres veces.

Después, desde la versión 3, limpia las alarmas (thingsboard/
limpieza_alarmas.py):

7. Borra los datos del activo «Recinto» posteriores a la hora inicial.
8. Reinicia la memoria de las reglas de alarma, salvo «Equipo sin datos».
9. Borra todas las alarmas.

Si después de los pasos 1 a 6 aún quedan datos, espera un minuto y hace
otra ronda completa, desde el paso 1, como mucho tres rondas. En las
pruebas, la primera ronda después de una simulación completa dejaba a
menudo datos con la hora actual en las zonas y la segunda salía limpia,
igual que al lanzar el programa dos veces seguidas.

Tres detalles importan:

- Primero el valor inicial y después el borrado. Si una clave se queda sin
  ningún valor, aunque sea un momento, ThingsBoard pone a los campos
  calculados su valor por defecto con la hora actual, calculan resultados
  con esa hora y después rechazan los datos de julio por ser más antiguos.
- Reiniciar un campo es guardarlo dos veces. ThingsBoard solo reinicia su
  memoria si cambian sus argumentos, así que primero se guarda con un
  cambio que no altera el cálculo y después otra vez como estaba. En los
  argumentos con valor por defecto, el mismo número escrito de otra forma
  («0» pasa a «0.0»). En los del tipo Time series rolling, que no tienen
  valor por defecto, un valor menos en el máximo de valores guardados
  (1000 pasa a 999).
- Borrar o reiniciar una capa hace que la capa de encima calcule con la
  hora actual. Por eso se limpia de abajo arriba y se espera 20 segundos
  tras cada borrado y cada reinicio (los campos de las zonas calculan como
  mucho una vez cada 10 segundos).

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
from thingsboard.limpieza_alarmas import (
    borrar_datos_recinto,
    borrar_todas_las_alarmas,
    reiniciar_reglas_alarma,
)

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

# Veces que se repite la limpieza si quedan datos posteriores.
INTENTOS_MAXIMOS: int = 3

# Rondas completas (pasos 1 a 6) como máximo. En las pruebas, la primera
# ronda tras una simulación deja a menudo datos con la hora actual en las
# zonas, y la segunda sale limpia.
RONDAS_MAXIMAS: int = 3

# Segundos que se espera antes de empezar otra ronda, para que ThingsBoard
# termine lo que tenga pendiente de la anterior.
ESPERA_ENTRE_RONDAS_S: int = 60

# Tipo de los campos calculados que agrupan los datos de los dispositivos de
# cada zona.
TIPO_AGRUPACION: str = "RELATED_ENTITIES_AGGREGATION"

# Tipo de los argumentos que guardan los valores de una ventana de tiempo
# (Time series rolling).
TIPO_ARGUMENTO_VENTANA: str = "TS_ROLLING"

# Capas de campos calculados, de abajo arriba.
GRUPO_CAMARAS: str = "camaras"
GRUPO_ZONAS: str = "zonas"
GRUPO_NIVEL: str = "nivel"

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
    """Copia el campo con un cambio en sus argumentos que no altera el
    cálculo.

    - Argumento con valor por defecto: el mismo número escrito de otra
      forma.
    - Argumento del tipo Time series rolling: un valor menos en el máximo
      de valores guardados. Si no tiene máximo, un milisegundo más en la
      ventana de tiempo.

    Returns:
        La copia del campo y cuántos argumentos se han cambiado.
    """
    copia = copy.deepcopy(campo)
    argumentos = copia["configuration"].get("arguments") or {}
    cambiados = 0
    for argumento in argumentos.values():
        valor = argumento.get("defaultValue")
        tipo = (argumento.get("refEntityKey") or {}).get("type")
        if valor not in (None, ""):
            argumento["defaultValue"] = mismo_numero_escrito_distinto(
                str(valor),
            )
            cambiados += 1
        elif tipo == TIPO_ARGUMENTO_VENTANA:
            if argumento.get("limit"):
                argumento["limit"] = int(argumento["limit"]) - 1
            else:
                argumento["timeWindow"] = int(argumento["timeWindow"]) + 1
            cambiados += 1
    return copia, cambiados


def grupo_campo(campo: dict) -> str:
    """Devuelve la capa de un campo calculado: «camaras», «zonas» o «nivel».

    - Campos de un perfil de dispositivo: «camaras» (capa 1).
    - Campos que agrupan los datos de los dispositivos de una zona:
      «zonas» (capa 2).
    - El resto de campos de un perfil de activo: «nivel» (capa 3).
    """
    if campo["entityId"]["entityType"] != "ASSET_PROFILE":
        return GRUPO_CAMARAS
    if campo["type"] == TIPO_AGRUPACION:
        return GRUPO_ZONAS
    return GRUPO_NIVEL


def reiniciar_campos_calculados(
    cliente: ClienteThingsBoard, grupo: str,
) -> None:
    """Reinicia la memoria de los campos calculados de una capa.

    Guarda el campo con los valores por defecto escritos de otra forma y
    después lo vuelve a guardar como estaba. Los dos guardados cambian los
    argumentos, así que ThingsBoard reinicia la memoria las dos veces.
    """
    for resumen in cliente.campos_calculados():
        original = cliente.campo_calculado(resumen["id"]["id"])
        if grupo_campo(original) != grupo:
            continue
        cambiado, cambiados = cambiar_valores_por_defecto(original)
        if not cambiados:
            registro.warning(
                "El campo «%s» no tiene argumentos que se puedan cambiar y "
                "no se puede reiniciar", original["name"],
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
    """Devuelve las claves con algún dato posterior a la hora.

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


def borrar_lo_que_quede(
    cliente: ClienteThingsBoard, entidades: dict[str, dict], hora_ms: int,
) -> int:
    """Borra solo las claves que tienen datos posteriores a la hora.

    Así no se avisa a los campos calculados de claves que no han cambiado.

    Returns:
        El número de entidades en las que se ha borrado algo.
    """
    borradas = 0
    for nombre, id_entidad in entidades.items():
        claves = datos_posteriores(cliente, id_entidad, hora_ms)
        if claves:
            borrar_datos_posteriores(
                cliente, nombre, id_entidad, hora_ms, list(claves),
            )
            borradas += 1
    return borradas


def esperar(segundos: int = 0) -> None:
    """Espera a que ThingsBoard termine de procesar el último cambio."""
    time.sleep(segundos or ESPERA_PROCESADO_S)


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
        "Se borrarán la telemetría de los dispositivos, las zonas y el "
        "recinto y todas las alarmas. "
        f"Escribe {PALABRA_CONFIRMACION} para continuar: "
    )
    return respuesta.strip() == PALABRA_CONFIRMACION


def limpiar_una_ronda(
    cliente: ClienteThingsBoard,
    zonas: dict[str, dict],
    dispositivos: dict[str, tuple[dict, tuple[str, ...]]],
    hora_inicial: datetime,
) -> dict[str, dict[str, int]]:
    """Hace los pasos 1 a 6 una vez.

    Returns:
        Las entidades que aún tienen datos posteriores a la hora inicial,
        con la hora de cada clave. Vacío si todo ha quedado limpio.
    """
    hora_inicial_ms = int(hora_inicial.timestamp() * MILISEGUNDOS_POR_SEGUNDO)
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

    dispositivos_ids = {
        nombre: datos[0] for nombre, datos in dispositivos.items()
    }
    problemas: dict[str, dict[str, int]] = {}
    # Capa desde la que hay que limpiar: 0 = todo, 2 = solo las zonas.
    desde_capa = 0
    for intento in range(1, INTENTOS_MAXIMOS + 1):
        if desde_capa == 0:
            for nombre, id_entidad in entidades.items():
                borrar_datos_posteriores(
                    cliente, nombre, id_entidad, hora_inicial_ms,
                )
            registro.info(
                "Paso 2 (intento %d): datos posteriores borrados en %d "
                "dispositivos y %d zonas", intento, len(dispositivos),
                len(zonas),
            )
            esperar()

            reiniciar_campos_calculados(cliente, GRUPO_CAMARAS)
            esperar()
            n = borrar_lo_que_quede(
                cliente, dispositivos_ids, hora_inicial_ms,
            )
            registro.info(
                "Paso 3 (intento %d): capa de las cámaras reiniciada; "
                "borrado lo que quedaba en %d dispositivos", intento, n,
            )
            esperar()

            reiniciar_campos_calculados(cliente, GRUPO_ZONAS)
            esperar()

        n = borrar_lo_que_quede(cliente, zonas, hora_inicial_ms)
        registro.info(
            "Paso 4 (intento %d): capa de las zonas limpia; borrado lo "
            "que quedaba en %d zonas", intento, n,
        )
        esperar()

        reiniciar_campos_calculados(cliente, GRUPO_NIVEL)
        registro.info(
            "Paso 5 (intento %d): campo del nivel reiniciado. Espera de "
            "%d s", intento, ESPERA_PROCESADO_S,
        )
        esperar()

        problemas = {
            nombre: claves
            for nombre, id_entidad in entidades.items()
            if (claves := datos_posteriores(cliente, id_entidad,
                                            hora_inicial_ms))
        }
        if not problemas:
            break
        desde_capa = 2 if set(problemas) <= set(zonas) else 0
        siguiente = (
            "se repite desde las zonas" if desde_capa == 2
            else "se repite desde el paso 2"
        ) if intento < INTENTOS_MAXIMOS else "fin de la ronda"
        registro.info(
            "Paso 6 (intento %d): quedan datos posteriores en %d "
            "entidades; %s", intento, len(problemas), siguiente,
        )
        for nombre, claves in problemas.items():
            registro.debug(
                "%s: %s", nombre,
                ", ".join(f"{clave} ({hora_legible(hora)})"
                          for clave, hora in claves.items()),
            )
    return problemas


def limpiar_alarmas(
    cliente: ClienteThingsBoard, hora_inicial: datetime,
) -> None:
    """Pasos 7 a 9 (versión 3): recinto, reglas de alarma y alarmas.

    Las alarmas se borran al final, porque al reiniciar una regla puede
    volver a evaluar sus datos y encender una alarma.
    """
    hora_inicial_ms = int(hora_inicial.timestamp() * MILISEGUNDOS_POR_SEGUNDO)
    borrar_datos_recinto(cliente, hora_inicial_ms)
    registro.info("Paso 7: datos del recinto borrados")
    reiniciar_reglas_alarma(cliente)
    registro.info("Paso 8: reglas de alarma reiniciadas")
    esperar()
    borrar_todas_las_alarmas(cliente)
    registro.info("Paso 9: alarmas borradas")


def main() -> None:
    """Borra los datos simulados y deja ThingsBoard listo para simular."""
    argumentos = leer_argumentos()
    configurar_mensajes(argumentos.detallado)
    inicio = datetime.strptime(
        argumentos.inicio, FORMATO_FECHA_HORA,
    ).replace(tzinfo=ZoneInfo(ZONA_HORARIA))
    hora_inicial = inicio - ANTELACION_VALORES_INICIALES

    if not argumentos.sin_confirmacion and not confirmar_borrado():
        registro.info("Borrado cancelado. No se ha cambiado nada.")
        return

    try:
        cliente = ClienteThingsBoard()
        registro.info("Conectado como %s", cliente.comprobar_acceso())
        zonas, dispositivos = buscar_entidades(cliente)
        problemas: dict[str, dict[str, int]] = {}
        for ronda in range(1, RONDAS_MAXIMAS + 1):
            if ronda > 1:
                registro.info(
                    "Ronda %d: se empieza otra vez desde el paso 1 dentro de "
                    "%d s", ronda, ESPERA_ENTRE_RONDAS_S,
                )
                esperar(ESPERA_ENTRE_RONDAS_S)
            problemas = limpiar_una_ronda(
                cliente, zonas, dispositivos, hora_inicial,
            )
            if not problemas:
                break
            registro.info(
                "Ronda %d: quedan datos posteriores en %d entidades",
                ronda, len(problemas),
            )
        limpiar_alarmas(cliente, hora_inicial)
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
        registro.warning("Paso 6: revisa estos datos antes de simular")
    else:
        registro.info("Paso 6: no queda ningún dato posterior")
        registro.info(
            "Listo. Ya puedes simular desde el %s",
            inicio.strftime("%d/%m/%Y %H:%M"),
        )


if __name__ == "__main__":
    main()

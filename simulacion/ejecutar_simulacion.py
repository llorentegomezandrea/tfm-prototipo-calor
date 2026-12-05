"""
Programa principal del simulador.

Es el único archivo del simulador que se ejecuta. Lee las opciones con
las que se lanza, prepara los mensajes de la terminal y llama a los demás
archivos en orden. De momento:

1. Obtiene los datos meteorológicos del recinto.
2. Los pasa a la frecuencia de envío de las estaciones.
3. Calcula la temperatura húmeda natural y la de globo con Liljegren.
4. Crea las medidas de las ocho estaciones, con la variación de sus
   sensores.
5. Lee el horario de actuaciones y calcula la densidad esperada en cada
   zona.
6. Crea el recuento de personas de las 20 cámaras.
7. Muestra un resumen para comprobarlo y crea los mensajes MQTT.
8. Envía los mensajes a Mosquitto a la velocidad elegida.

Se ejecuta desde la raíz del repositorio. Ejemplos:

    python -m simulacion.ejecutar_simulacion
    python -m simulacion.ejecutar_simulacion --velocidad 600
    python -m simulacion.ejecutar_simulacion --desde "2026-07-08 21:00"
        --hasta "2026-07-09 01:00"
    python -m simulacion.ejecutar_simulacion --sin-envio --detallado
    python -m simulacion.ejecutar_simulacion --fallo-estacion Z3
        --fallo-desde "2026-07-09 15:00"

Fallos simulados (versión 3), para probar los tres avisos al técnico:

- --fallo-estacion Z3 --fallo-desde … [--fallo-hasta …]: la estación de
  esa zona mide mal entre esas horas (estación que se aleja de las demás).
- --dato-no-valido Z5 --dato-no-valido-en …: el sensor de temperatura
  húmeda natural de esa zona envía un valor imposible en ese instante.
- --equipo-sin-datos Z6-TG --sin-datos-desde … --sin-datos-hasta …: ese
  equipo no envía nada entre esas horas.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import argparse
import logging
import time
from datetime import datetime
from zoneinfo import ZoneInfo

from configuracion.dispositivos import (
    EQUIPOS_ESTACION,
    INTERVALO_CAMARAS,
    SEMILLA_VARIACION,
    nombre_equipo,
    nombres_camaras,
)
from configuracion.escenario import (
    FECHA_FIN,
    FECHA_INICIO,
    HORA_FIN_SIMULACION,
)
from configuracion.modelo_liljegren import TERRENO_URBANO
from configuracion.mqtt import VELOCIDAD_MAXIMA, VELOCIDAD_POR_DEFECTO
from configuracion.recinto import ZONA_HORARIA, ZONAS
from simulacion.camaras.calculo_densidad_esperada import calcular_densidades
from simulacion.camaras.lectura_horario_actuaciones import (
    leer_horario_actuaciones,
)
from simulacion.camaras.recuento_camaras import generar_recuentos
from simulacion.datos_meteorologicos.descarga_open_meteo import (
    obtener_datos_horarios,
)
from simulacion.datos_meteorologicos.preparacion_datos_meteorologicos import (
    preparar_datos_meteorologicos,
)
from simulacion.envio_mqtt.conexion_mosquitto import ConexionMosquitto
from simulacion.envio_mqtt.creacion_mensajes_camaras import (
    crear_mensajes_camaras,
)
from simulacion.envio_mqtt.creacion_mensajes_estaciones import (
    crear_mensajes_estaciones,
)
from simulacion.envio_mqtt.envio_a_velocidad_simulada import (
    enviar_a_velocidad_simulada,
    ordenar_por_hora,
    seleccionar_periodo,
)
from simulacion.envio_mqtt.equipo_sin_datos import quitar_mensajes_equipo
from simulacion.envio_mqtt.mensaje_mqtt import MensajeMqtt
from simulacion.estaciones_wbgt.calculo_temperaturas_liljegren import (
    calcular_temperaturas_todos_los_instantes,
)
from simulacion.estaciones_wbgt.dato_no_valido import aplicar_dato_no_valido
from simulacion.estaciones_wbgt.fallo_estacion import aplicar_fallo_estacion
from simulacion.estaciones_wbgt.medidas_estaciones_wbgt import (
    generar_medidas_estaciones,
)
from simulacion.herramientas_tiempo.generacion_instantes import (
    instantes_de_la_simulacion,
)
from simulacion.terminal.mensajes_terminal import (
    configurar_mensajes,
    mostrar_cartel_inicio,
)
from simulacion.terminal.registro_en_archivo import (
    activar_registro_en_archivo,
)
from simulacion.terminal.resumen_comprobacion import (
    mostrar_resumen_camaras,
    mostrar_resumen_datos_meteorologicos,
    mostrar_resumen_estaciones,
)

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger(__name__)


# =============================================================================
# Pasos del simulador
# =============================================================================

# Número total de pasos, para los mensajes «Paso 1/8», «Paso 2/8»…
NUMERO_PASOS: int = 8

# Código con el que termina el programa si no puede conectarse a
# Mosquitto. Cualquier valor distinto de 0 indica a la terminal que algo
# ha fallado.
CODIGO_SALIDA_ERROR: int = 1

# Segundos que tiene un minuto, para el mensaje de la velocidad.
SEGUNDOS_POR_MINUTO: int = 60

# Formato de las fechas en el mensaje de configuración.
FORMATO_FECHA: str = "%d/%m/%Y"


def anunciar_paso(numero: int, descripcion: str) -> None:
    """Escribe el mensaje de inicio de un paso, p. ej., «Paso 1/8 · …»."""
    registro.info("Paso %d/%d · %s", numero, NUMERO_PASOS, descripcion)


def mostrar_configuracion() -> None:
    """Escribe los valores principales con los que se ejecuta.

    Así, cada registro dice con qué configuración se hizo esa ejecución.
    """
    numero_camaras = sum(len(nombres_camaras(zona)) for zona in ZONAS)
    terreno = "urbano" if TERRENO_URBANO else "abierto"
    registro.info(
        "Configuración: %d zonas, %d cámaras, del %s al %s (hasta las "
        "%s del día siguiente), semilla %d, terreno %s",
        len(ZONAS),
        numero_camaras,
        FECHA_INICIO.strftime(FORMATO_FECHA),
        FECHA_FIN.strftime(FORMATO_FECHA),
        HORA_FIN_SIMULACION.strftime("%H:%M"),
        SEMILLA_VARIACION,
        terreno,
    )


# =============================================================================
# Opciones
# =============================================================================

def leer_fecha_hora(texto: str) -> datetime:
    """Convierte una fecha y hora escrita en la terminal en hora de Madrid.

    Por ejemplo, «2026-07-08 21:00» son las 21:00 del 8 de julio de 2026.
    """
    try:
        fecha_hora = datetime.fromisoformat(texto)
    except ValueError as error:
        raise argparse.ArgumentTypeError(
            f"«{texto}» no es una fecha y hora válida. "
            "Escríbela así: \"2026-07-08 21:00\""
        ) from error
    return fecha_hora.replace(tzinfo=ZoneInfo(ZONA_HORARIA))


def leer_velocidad(texto: str) -> int:
    """Comprueba que la velocidad está entre 1 y la máxima permitida."""
    velocidad = int(texto)
    if not 1 <= velocidad <= VELOCIDAD_MAXIMA:
        raise argparse.ArgumentTypeError(
            f"La velocidad tiene que estar entre 1 y {VELOCIDAD_MAXIMA}"
        )
    return velocidad


def leer_argumentos() -> argparse.Namespace:
    """Lee las opciones con las que se ejecuta el simulador."""
    analizador = argparse.ArgumentParser(
        description=(
            "Simulador de las estaciones WBGT y las cámaras del recinto "
            "Iberdrola Music durante el Mad Cool de 2026."
        ),
        epilog=(
            "Prototipo del TFM «Diseño de una arquitectura IoT para la "
            "gestión del riesgo por estrés térmico en festivales al aire "
            f"libre». Autora: {__author__}."
        ),
    )
    analizador.add_argument(
        "--forzar-descarga",
        action="store_true",
        help=(
            "descarga los datos meteorológicos aunque ya exista la copia "
            "local"
        ),
    )
    analizador.add_argument(
        "--detallado",
        action="store_true",
        help="muestra también los mensajes de detalle (DEBUG)",
    )
    analizador.add_argument(
        "--velocidad",
        type=leer_velocidad,
        default=VELOCIDAD_POR_DEFECTO,
        help=(
            "cuántas veces más rápido que en la realidad pasa el tiempo "
            f"simulado, de 1 a {VELOCIDAD_MAXIMA} "
            f"(por defecto, {VELOCIDAD_POR_DEFECTO})"
        ),
    )
    analizador.add_argument(
        "--desde",
        type=leer_fecha_hora,
        help='envía solo desde esta fecha y hora, p. ej., "2026-07-08 21:00"',
    )
    analizador.add_argument(
        "--hasta",
        type=leer_fecha_hora,
        help='envía solo hasta esta fecha y hora, p. ej., "2026-07-09 01:00"',
    )
    analizador.add_argument(
        "--sin-envio",
        action="store_true",
        help="lo hace todo menos conectarse a Mosquitto, para probar",
    )
    analizador.add_argument(
        "--fallo-estacion",
        choices=[zona.codigo for zona in ZONAS],
        help=(
            "simula que la estación de esta zona mide mal (mecha seca del "
            "termómetro húmedo), p. ej., Z3. Va con --fallo-desde"
        ),
    )
    analizador.add_argument(
        "--fallo-desde",
        type=leer_fecha_hora,
        help='hora desde la que falla la estación, p. ej., "2026-07-09 15:00"',
    )
    analizador.add_argument(
        "--fallo-hasta",
        type=leer_fecha_hora,
        help="hora a la que la estación se arregla (opcional)",
    )
    analizador.add_argument(
        "--dato-no-valido",
        choices=[zona.codigo for zona in ZONAS],
        help=(
            "zona cuyo sensor de temperatura húmeda natural envía un valor "
            "imposible. Va con --dato-no-valido-en"
        ),
    )
    analizador.add_argument(
        "--dato-no-valido-en",
        type=leer_fecha_hora,
        help='instante del valor imposible, p. ej., "2026-07-09 20:00"',
    )
    analizador.add_argument(
        "--equipo-sin-datos",
        choices=[
            nombre_equipo(zona, equipo)
            for zona in ZONAS for equipo in EQUIPOS_ESTACION
        ],
        help=(
            "equipo que deja de enviar, p. ej., Z6-TG. Va con "
            "--sin-datos-desde y --sin-datos-hasta"
        ),
    )
    analizador.add_argument(
        "--sin-datos-desde",
        type=leer_fecha_hora,
        help="hora desde la que el equipo no envía",
    )
    analizador.add_argument(
        "--sin-datos-hasta",
        type=leer_fecha_hora,
        help="hora a la que el equipo vuelve a enviar",
    )
    argumentos = analizador.parse_args()
    comprobar_opciones_juntas(analizador, argumentos, (
        ("fallo_estacion", "fallo_desde"),
        ("dato_no_valido", "dato_no_valido_en"),
        ("equipo_sin_datos", "sin_datos_desde", "sin_datos_hasta"),
    ))
    if argumentos.fallo_hasta and not argumentos.fallo_estacion:
        analizador.error("--fallo-hasta va con --fallo-estacion")
    return argumentos


def comprobar_opciones_juntas(
    analizador: argparse.ArgumentParser,
    argumentos: argparse.Namespace,
    grupos: tuple[tuple[str, ...], ...],
) -> None:
    """Comprueba que las opciones de cada fallo van todas o ninguna."""
    for grupo in grupos:
        puestas = [getattr(argumentos, opcion) is not None for opcion in grupo]
        if any(puestas) and not all(puestas):
            nombres = ", ".join(
                "--" + opcion.replace("_", "-") for opcion in grupo
            )
            analizador.error(f"{nombres} van juntas")


def enviar_mensajes(
    mensajes: list[MensajeMqtt], argumentos: argparse.Namespace,
) -> None:
    """Envía los mensajes del periodo elegido, o los recorre sin enviar."""
    mensajes = seleccionar_periodo(
        mensajes, argumentos.desde, argumentos.hasta,
    )
    if argumentos.sin_envio:
        registro.info("Opción --sin-envio: no se conecta a Mosquitto")
        enviar_a_velocidad_simulada(
            mensajes,
            publicar=lambda mensaje: None,
            velocidad=None,
            sin_envio=True,
        )
        return

    segundos_por_minuto = SEGUNDOS_POR_MINUTO / argumentos.velocidad
    registro.info(
        "%d mensajes a velocidad %d (1 minuto simulado = %s s reales)",
        len(mensajes),
        argumentos.velocidad,
        f"{segundos_por_minuto:.1f}".replace(".", ","),
    )
    conexion = ConexionMosquitto()
    try:
        conexion.conectar()
    except ConnectionError as error:
        registro.error("%s", error)
        raise SystemExit(CODIGO_SALIDA_ERROR) from error
    try:
        enviar_a_velocidad_simulada(
            mensajes, conexion.publicar, argumentos.velocidad,
        )
    except KeyboardInterrupt:
        registro.warning("Envío detenido con Ctrl+C")
    finally:
        conexion.desconectar()


# =============================================================================
# Programa principal
# =============================================================================

def main() -> None:
    """Ejecuta el simulador paso a paso."""
    argumentos = leer_argumentos()
    mostrar_cartel_inicio()
    configurar_mensajes(argumentos.detallado)
    activar_registro_en_archivo()
    inicio = time.perf_counter()
    registro.info("Iniciando el simulador")
    mostrar_configuracion()

    anunciar_paso(1, "Datos meteorológicos de Open-Meteo")
    datos_horarios = obtener_datos_horarios(argumentos.forzar_descarga)

    anunciar_paso(2, "Paso a la frecuencia de envío de las estaciones")
    datos = preparar_datos_meteorologicos(datos_horarios)

    anunciar_paso(3, "Temperatura húmeda natural y de globo (Liljegren)")
    temperaturas = calcular_temperaturas_todos_los_instantes(datos)

    anunciar_paso(4, "Medidas de las estaciones, con la variación")
    medidas = generar_medidas_estaciones(datos, temperaturas)
    if argumentos.fallo_estacion:
        medidas = aplicar_fallo_estacion(
            medidas, argumentos.fallo_estacion, argumentos.fallo_desde,
            argumentos.fallo_hasta,
        )
    if argumentos.dato_no_valido:
        medidas = aplicar_dato_no_valido(
            medidas, argumentos.dato_no_valido, argumentos.dato_no_valido_en,
        )

    anunciar_paso(5, "Horario de actuaciones y densidad esperada")
    conciertos = leer_horario_actuaciones()
    instantes_camaras = instantes_de_la_simulacion(INTERVALO_CAMARAS)
    densidades = calcular_densidades(instantes_camaras, conciertos)

    anunciar_paso(6, "Recuento de personas de las cámaras")
    recuentos = generar_recuentos(instantes_camaras, densidades)

    anunciar_paso(7, "Resumen de comprobación y mensajes MQTT")
    mostrar_resumen_datos_meteorologicos(datos_horarios, datos)
    mostrar_resumen_estaciones(medidas, len(ZONAS))
    mostrar_resumen_camaras(recuentos)
    mensajes = ordenar_por_hora(
        crear_mensajes_estaciones(medidas) + crear_mensajes_camaras(recuentos)
    )
    registro.info("%d mensajes creados", len(mensajes))
    if argumentos.equipo_sin_datos:
        mensajes = quitar_mensajes_equipo(
            mensajes,
            argumentos.equipo_sin_datos,
            argumentos.sin_datos_desde,
            argumentos.sin_datos_hasta,
        )

    anunciar_paso(8, "Envío de los mensajes a Mosquitto")
    enviar_mensajes(mensajes, argumentos)

    segundos = time.perf_counter() - inicio
    registro.info(
        "Simulador terminado en %s s", f"{segundos:.1f}".replace(".", ","),
    )


if __name__ == "__main__":
    main()

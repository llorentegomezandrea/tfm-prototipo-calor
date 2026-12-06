"""
Recuento de los avisos de nivel con histéresis y sin ella (versión 3).

Después de una simulación, lee de ThingsBoard el nivel de cada zona en
cada cálculo (nivel_codigo) y el nivel para apagar las alarmas
(nivel_codigo_para_apagar), y cuenta cuántas veces habría saltado cada
alarma de nivel, y por tanto cuántos avisos habría recibido el director:

- Sin histéresis: la alarma se apaga en cuanto el nivel baja del umbral,
  así que salta cada vez que el nivel vuelve a subir.
- Con histéresis: la alarma se apaga solo cuando el nivel para apagar
  (umbrales 0,5 °C más bajos) baja del umbral. Es lo que hace el
  prototipo.

Ejemplo: si el WBGT medio de una zona va 24,98 → 25,02 → 24,97 → 25,03,
sin histéresis son dos avisos de amarillo y con histéresis, uno.

Es un resultado para el apartado 4.3.5 del TFM. Guarda la tabla en
resultados/avisos_histeresis.csv. Se ejecuta desde la raíz del
repositorio, con ThingsBoard arrancado, después de la simulación:

    python -m thingsboard.recuento_avisos_histeresis

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import argparse
import csv
import logging
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

from configuracion.alarmas import (
    CLAVE_NIVEL,
    CLAVE_NIVEL_PARA_APAGAR,
    REGLAS_ALARMA_NIVEL,
)
from configuracion.escenario import (
    FECHA_FIN,
    FECHA_INICIO,
    HORA_FIN_SIMULACION,
)
from configuracion.recinto import ZONA_HORARIA, ZONAS
from simulacion.terminal.mensajes_terminal import configurar_mensajes
from thingsboard.cliente_api_thingsboard import ClienteThingsBoard

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger("recuento_avisos_histeresis")

RAIZ_REPOSITORIO: Path = Path(__file__).resolve().parents[1]
RUTA_TABLA: Path = RAIZ_REPOSITORIO / "resultados" / "avisos_histeresis.csv"

MILISEGUNDOS_POR_SEGUNDO: int = 1000
CODIGO_SALIDA_ERROR: int = 1


# =============================================================================
# Recuento
# =============================================================================

def avisos_sin_histeresis(niveles: list[int], nivel_minimo: int) -> int:
    """Veces que el nivel pasa de estar por debajo del umbral a llegar a
    él (la primera vez cuenta si empieza ya por encima)."""
    avisos = 0
    encendida = False
    for nivel in niveles:
        if nivel >= nivel_minimo and not encendida:
            avisos += 1
        encendida = nivel >= nivel_minimo
    return avisos


def avisos_con_histeresis(
    niveles: list[int], niveles_para_apagar: list[int], nivel_minimo: int,
) -> int:
    """Veces que salta la alarma si solo se apaga cuando el nivel para
    apagar baja del umbral."""
    avisos = 0
    encendida = False
    for nivel, para_apagar in zip(niveles, niveles_para_apagar):
        if nivel >= nivel_minimo:
            if not encendida:
                avisos += 1
            encendida = True
        elif encendida and para_apagar < nivel_minimo:
            encendida = False
    return avisos


def niveles_de_la_zona(
    cliente: ClienteThingsBoard, codigo: str, desde_ms: int, hasta_ms: int,
) -> tuple[list[int], list[int]]:
    """Lee los dos niveles de una zona, emparejados por la hora del cálculo.

    Returns:
        Los niveles y los niveles para apagar, en orden de tiempo.
    """
    activo = cliente.buscar_activo(codigo)
    if activo is None:
        raise RuntimeError(f"No existe la zona {codigo}")
    serie = cliente.serie_temporal(
        activo["id"], [CLAVE_NIVEL, CLAVE_NIVEL_PARA_APAGAR],
        desde_ms, hasta_ms,
    )
    nivel = {
        v["ts"]: int(float(v["value"]))
        for v in serie.get(CLAVE_NIVEL, [])
    }
    para_apagar = {
        v["ts"]: int(float(v["value"]))
        for v in serie.get(CLAVE_NIVEL_PARA_APAGAR, [])
    }
    horas = sorted(set(nivel) & set(para_apagar))
    return [nivel[h] for h in horas], [para_apagar[h] for h in horas]


# =============================================================================
# Programa
# =============================================================================

def leer_argumentos() -> argparse.Namespace:
    """Lee las opciones con las que se ejecuta el programa."""
    analizador = argparse.ArgumentParser(
        description=(
            "Cuenta los avisos de nivel que recibiría el director con "
            "histéresis y sin ella, con los datos de ThingsBoard."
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
    """Cuenta los avisos y guarda la tabla."""
    argumentos = leer_argumentos()
    configurar_mensajes(argumentos.detallado)
    zona_horaria = ZoneInfo(ZONA_HORARIA)
    desde = datetime.combine(FECHA_INICIO, datetime.min.time(), zona_horaria)
    # La simulación termina a las 03:00 del día siguiente al último.
    hasta = datetime.combine(
        FECHA_FIN + timedelta(days=1), HORA_FIN_SIMULACION, zona_horaria,
    )
    filas = []
    try:
        cliente = ClienteThingsBoard()
        for zona in ZONAS:
            niveles, para_apagar = niveles_de_la_zona(
                cliente, zona.codigo,
                int(desde.timestamp() * MILISEGUNDOS_POR_SEGUNDO),
                int(hasta.timestamp() * MILISEGUNDOS_POR_SEGUNDO),
            )
            for regla in REGLAS_ALARMA_NIVEL:
                filas.append({
                    "zona": zona.codigo,
                    "alarma": regla.nombre,
                    "calculos": len(niveles),
                    "avisos_sin_histeresis": avisos_sin_histeresis(
                        niveles, regla.nivel_minimo,
                    ),
                    "avisos_con_histeresis": avisos_con_histeresis(
                        niveles, para_apagar, regla.nivel_minimo,
                    ),
                })
    except (RuntimeError, requests.RequestException) as error:
        registro.error("%s", error)
        raise SystemExit(CODIGO_SALIDA_ERROR) from error

    RUTA_TABLA.parent.mkdir(exist_ok=True)
    with RUTA_TABLA.open("w", newline="", encoding="utf-8") as archivo:
        escritor = csv.DictWriter(
            archivo, fieldnames=list(filas[0]), delimiter=";",
        )
        escritor.writeheader()
        escritor.writerows(filas)

    for regla in REGLAS_ALARMA_NIVEL:
        de_la_regla = [f for f in filas if f["alarma"] == regla.nombre]
        sin = sum(f["avisos_sin_histeresis"] for f in de_la_regla)
        con = sum(f["avisos_con_histeresis"] for f in de_la_regla)
        registro.info(
            "%-26s sin histéresis %4d avisos, con histéresis %4d",
            regla.nombre, sin, con,
        )
    total_sin = sum(f["avisos_sin_histeresis"] for f in filas)
    total_con = sum(f["avisos_con_histeresis"] for f in filas)
    registro.info(
        "Total: %d avisos sin histéresis y %d con histéresis (%d menos)",
        total_sin, total_con, total_sin - total_con,
    )
    registro.info("Tabla guardada en %s", RUTA_TABLA.relative_to(
        RAIZ_REPOSITORIO))


if __name__ == "__main__":
    main()

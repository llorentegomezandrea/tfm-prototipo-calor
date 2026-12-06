"""
Descarga de ThingsBoard los datos de las zonas para los gráficos de las
alarmas (versión 3).

Después de una simulación completa, guarda en un CSV los datos con los
que se encienden y se apagan las alarmas durante todo el festival:

- De cada zona (Z1 a Z8): el WBGT medio de la última hora
  (wbgt_media_hora), el nivel (nivel_codigo), el nivel para apagar las
  alarmas (nivel_codigo_para_apagar) y el aviso de posible fallo de su
  estación (posible_fallo_estacion).
- Del activo «Recinto»: el aviso de previsión menos fiable
  (prevision_menos_fiable).

Así los gráficos se pueden repetir sin ThingsBoard
(python -m thingsboard.graficos_alarmas). Se ejecuta desde la raíz del
repositorio, con ThingsBoard arrancado, después de la simulación:

    python -m thingsboard.descarga_series_zonas

El CSV (resultados/series_zonas_festival.csv) tiene una fila por valor,
con punto y coma: entidad;clave;hora;valor. La hora es la de Madrid, p.
ej., «08/07/2026 12:50:00».

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import argparse
import csv
import logging
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

from configuracion.alarmas import (
    CLAVE_NIVEL,
    CLAVE_NIVEL_PARA_APAGAR,
    CLAVE_POSIBLE_FALLO,
    CLAVE_PREVISION_MENOS_FIABLE,
    CLAVE_WBGT_MEDIA_HORA,
)
from configuracion.plataforma_thingsboard import ACTIVO_RECINTO
from configuracion.recinto import ZONA_HORARIA, ZONAS
from simulacion.terminal.mensajes_terminal import configurar_mensajes
from thingsboard.analisis.lectura_series_zonas import (
    COLUMNAS_SERIES,
    FORMATO_HORA_SERIES,
    RUTA_SERIES_POR_DEFECTO,
)
from thingsboard.analisis.periodo_festival import (
    MILISEGUNDOS_POR_SEGUNDO,
    en_milisegundos,
    inicio_y_fin_festival,
)
from thingsboard.cliente_api_thingsboard import ClienteThingsBoard

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger("descarga_series_zonas")

RAIZ_REPOSITORIO: Path = Path(__file__).resolve().parents[1]

CLAVES_ZONA: tuple[str, ...] = (
    CLAVE_WBGT_MEDIA_HORA,
    CLAVE_NIVEL,
    CLAVE_NIVEL_PARA_APAGAR,
    CLAVE_POSIBLE_FALLO,
)
CLAVES_RECINTO: tuple[str, ...] = (CLAVE_PREVISION_MENOS_FIABLE,)

CODIGO_SALIDA_ERROR: int = 1


# =============================================================================
# Descarga
# =============================================================================

def filas_de_la_entidad(
    cliente: ClienteThingsBoard,
    nombre: str,
    claves: tuple[str, ...],
    desde: datetime,
    hasta: datetime,
) -> list[dict[str, str]]:
    """Lee de ThingsBoard los valores de unas claves de un activo.

    Returns:
        Una fila del CSV por valor, en orden de tiempo dentro de cada clave.
    """
    activo = cliente.buscar_activo(nombre)
    if activo is None:
        raise RuntimeError(f"No existe el activo {nombre}")
    serie = cliente.serie_temporal(
        activo["id"], list(claves),
        en_milisegundos(desde), en_milisegundos(hasta),
    )
    zona_horaria = ZoneInfo(ZONA_HORARIA)
    filas = []
    for clave in claves:
        for valor in serie.get(clave, []):
            hora = datetime.fromtimestamp(
                valor["ts"] / MILISEGUNDOS_POR_SEGUNDO, zona_horaria,
            )
            filas.append({
                "entidad": nombre,
                "clave": clave,
                "hora": hora.strftime(FORMATO_HORA_SERIES),
                "valor": str(valor["value"]),
            })
        registro.info(
            "%-8s %-26s %5d valores", nombre, clave,
            len(serie.get(clave, [])),
        )
    return filas


# =============================================================================
# Programa
# =============================================================================

def leer_argumentos() -> argparse.Namespace:
    """Lee las opciones con las que se ejecuta el programa."""
    analizador = argparse.ArgumentParser(
        description=(
            "Guarda en un CSV los datos de las zonas y del recinto de "
            "ThingsBoard con los que se dibujan los gráficos de las "
            "alarmas."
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
    """Descarga los datos y guarda el CSV."""
    argumentos = leer_argumentos()
    configurar_mensajes(argumentos.detallado)
    desde, hasta = inicio_y_fin_festival()
    filas = []
    try:
        cliente = ClienteThingsBoard()
        for zona in ZONAS:
            filas += filas_de_la_entidad(
                cliente, zona.codigo, CLAVES_ZONA, desde, hasta,
            )
        filas += filas_de_la_entidad(
            cliente, ACTIVO_RECINTO, CLAVES_RECINTO, desde, hasta,
        )
    except (RuntimeError, requests.RequestException) as error:
        registro.error("%s", error)
        raise SystemExit(CODIGO_SALIDA_ERROR) from error

    ruta = RAIZ_REPOSITORIO / RUTA_SERIES_POR_DEFECTO
    ruta.parent.mkdir(exist_ok=True)
    with ruta.open("w", newline="", encoding="utf-8") as archivo:
        escritor = csv.DictWriter(
            archivo, fieldnames=list(COLUMNAS_SERIES), delimiter=";",
        )
        escritor.writeheader()
        escritor.writerows(filas)
    registro.info("%d valores guardados en %s", len(filas),
                  RUTA_SERIES_POR_DEFECTO)


if __name__ == "__main__":
    main()

"""
Lectura del CSV con los datos de las zonas descargados de ThingsBoard.

Lee el CSV que guarda thingsboard/descarga_series_zonas.py (una fila por
valor: entidad;clave;hora;valor) y devuelve cada serie en orden de
tiempo, lista para los gráficos de las alarmas.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import csv
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from configuracion.alarmas import CLAVE_NIVEL, CLAVE_NIVEL_PARA_APAGAR
from configuracion.recinto import ZONA_HORARIA

__author__ = "Andrea Llorente Gómez"

# Ruta del CSV, desde la raíz del repositorio.
RUTA_SERIES_POR_DEFECTO: Path = (
    Path("resultados") / "series_zonas_festival.csv"
)

COLUMNAS_SERIES: tuple[str, ...] = ("entidad", "clave", "hora", "valor")
FORMATO_HORA_SERIES: str = "%d/%m/%Y %H:%M:%S"

# ThingsBoard guarda los valores sí/no como texto «true» o «false».
TEXTO_VERDADERO: str = "true"

# Series del CSV: (entidad, clave) → lista de (hora, valor en texto).
Series = dict[tuple[str, str], list[tuple[datetime, str]]]


def leer_series(ruta: Path) -> Series:
    """Lee el CSV y agrupa los valores por entidad y clave.

    Returns:
        Para cada entidad y clave, sus valores en orden de tiempo.
    """
    zona_horaria = ZoneInfo(ZONA_HORARIA)
    series: Series = defaultdict(list)
    with ruta.open(encoding="utf-8", newline="") as archivo:
        for fila in csv.DictReader(archivo, delimiter=";"):
            hora = datetime.strptime(
                fila["hora"], FORMATO_HORA_SERIES,
            ).replace(tzinfo=zona_horaria)
            series[(fila["entidad"], fila["clave"])].append(
                (hora, fila["valor"]),
            )
    for valores in series.values():
        valores.sort()
    return dict(series)


def serie_numerica(
    series: Series, entidad: str, clave: str,
) -> list[tuple[datetime, float]]:
    """Valores de una serie convertidos en números."""
    return [(hora, float(valor)) for hora, valor in
            series.get((entidad, clave), [])]


def serie_si_no(
    series: Series, entidad: str, clave: str,
) -> list[tuple[datetime, bool]]:
    """Valores de una serie de sí o no convertidos en True o False."""
    return [(hora, valor.lower() == TEXTO_VERDADERO) for hora, valor in
            series.get((entidad, clave), [])]


def niveles_emparejados(
    series: Series, zona: str,
) -> tuple[list[datetime], list[int], list[int]]:
    """Nivel y nivel para apagar de una zona, en los cálculos que tienen
    los dos.

    Returns:
        Las horas de los cálculos, los niveles y los niveles para apagar.
    """
    nivel = dict(serie_numerica(series, zona, CLAVE_NIVEL))
    para_apagar = dict(serie_numerica(series, zona, CLAVE_NIVEL_PARA_APAGAR))
    horas = sorted(set(nivel) & set(para_apagar))
    return (
        horas,
        [int(nivel[hora]) for hora in horas],
        [int(para_apagar[hora]) for hora in horas],
    )

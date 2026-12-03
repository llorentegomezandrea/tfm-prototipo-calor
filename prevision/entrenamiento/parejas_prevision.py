"""
Parejas de previsión y WBGT medido de cada hora.

El modelo de cada zona aprende con parejas: lo que la previsión decía para
una hora y el WBGT que midió la estación de la zona en esa hora (apartado
4.2.4.2 del TFM). En el diseño se guardan en la base de datos PostgreSQL;
en el prototipo, en un archivo CSV por zona, que se puede abrir y revisar.
Contiene:

- La ficha de una pareja.
- La formación de las parejas con la previsión y el WBGT medido.
- La lectura y escritura de los archivos CSV, y el añadido de una pareja
  cada hora durante el festival.

Ejemplo de una fila del archivo de la zona 1:

    hora,temperatura,humedad,viento,radiacion,wbgt_medido,origen
    02/07/2026 16:00,33.1,22,2.4,812.0,27.85,montaje

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import csv
import logging
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from configuracion.recinto import ZONA_HORARIA
from prevision.datos_prevision.descarga_previsiones_dia_anterior import (
    PrevisionHora,
)
from simulacion.datos_meteorologicos.descarga_open_meteo import (
    RAIZ_REPOSITORIO,
)
from simulacion.datos_meteorologicos.preparacion_datos_meteorologicos import (
    FORMATO_FECHA_HORA,
)

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger(__name__)


# =============================================================================
# Archivos
# =============================================================================

# Carpeta de los archivos de parejas, uno por zona.
CARPETA_PAREJAS: Path = RAIZ_REPOSITORIO / "datos" / "parejas_prevision"

# Nombre del archivo de cada zona, p. ej., «parejas_z1.csv».
PLANTILLA_NOMBRE_ARCHIVO: str = "parejas_{zona}.csv"

# Columnas del archivo, en este orden.
COLUMNAS: tuple[str, ...] = (
    "hora", "temperatura", "humedad", "viento", "radiacion",
    "wbgt_medido", "origen",
)

# De dónde sale cada pareja: de los días de montaje o de los de festival.
ORIGEN_MONTAJE: str = "montaje"
ORIGEN_FESTIVAL: str = "festival"


# =============================================================================
# Ficha de una pareja
# =============================================================================

@dataclass(frozen=True)
class Pareja:
    """Previsión de una hora y WBGT medido en esa hora en una zona.

    Atributos:
        hora: hora de la pareja, en hora local.
        temperatura_aire_c: temperatura prevista, en °C.
        humedad_relativa_pct: humedad prevista, en %.
        velocidad_viento_m_s: viento previsto a 10 m, en m/s.
        radiacion_solar_w_m2: radiación solar prevista, en W/m².
        wbgt_medido_c: WBGT medio medido en la hora, en °C.
        origen: «montaje» o «festival».
    """

    hora: datetime
    temperatura_aire_c: float
    humedad_relativa_pct: float
    velocidad_viento_m_s: float
    radiacion_solar_w_m2: float
    wbgt_medido_c: float
    origen: str


# =============================================================================
# Formación de las parejas
# =============================================================================

def formar_parejas(
    previsiones: dict[datetime, PrevisionHora],
    wbgt_por_hora: dict[datetime, float],
    origen: str,
) -> list[Pareja]:
    """Junta la previsión y el WBGT medido de las mismas horas.

    Solo se forman parejas de las horas que tienen las dos cosas.

    Args:
        previsiones: la previsión de cada hora.
        wbgt_por_hora: el WBGT medido de cada hora en una zona.
        origen: «montaje» o «festival».

    Returns:
        Las parejas, ordenadas por hora.
    """
    return [
        Pareja(
            hora=hora,
            temperatura_aire_c=previsiones[hora].temperatura_aire_c,
            humedad_relativa_pct=previsiones[hora].humedad_relativa_pct,
            velocidad_viento_m_s=previsiones[hora].velocidad_viento_m_s,
            radiacion_solar_w_m2=previsiones[hora].radiacion_solar_w_m2,
            wbgt_medido_c=wbgt,
            origen=origen,
        )
        for hora, wbgt in sorted(wbgt_por_hora.items())
        if hora in previsiones
    ]


# =============================================================================
# Archivos CSV
# =============================================================================

def ruta_parejas(codigo_zona: str) -> Path:
    """Devuelve el archivo de parejas de una zona."""
    nombre = PLANTILLA_NOMBRE_ARCHIVO.format(zona=codigo_zona.lower())
    return CARPETA_PAREJAS / nombre


def guardar_parejas(codigo_zona: str, parejas: list[Pareja]) -> Path:
    """Escribe todas las parejas de una zona, sustituyendo el archivo.

    Returns:
        La ruta del archivo escrito.
    """
    ruta = ruta_parejas(codigo_zona)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("w", newline="", encoding="utf-8") as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow(COLUMNAS)
        for pareja in parejas:
            escritor.writerow(fila_de_la_pareja(pareja))
    registro.debug(
        "%s: %d parejas guardadas en %s", codigo_zona, len(parejas),
        ruta.relative_to(RAIZ_REPOSITORIO),
    )
    return ruta


def fila_de_la_pareja(pareja: Pareja) -> list:
    """Devuelve los valores de una pareja en el orden de las columnas."""
    return [
        pareja.hora.strftime(FORMATO_FECHA_HORA),
        pareja.temperatura_aire_c,
        pareja.humedad_relativa_pct,
        pareja.velocidad_viento_m_s,
        pareja.radiacion_solar_w_m2,
        pareja.wbgt_medido_c,
        pareja.origen,
    ]


def anadir_pareja(codigo_zona: str, pareja: Pareja) -> None:
    """Añade una pareja al final del archivo de una zona.

    Si el archivo no existe, lo crea con la fila de los nombres de las
    columnas.
    """
    ruta = ruta_parejas(codigo_zona)
    nuevo = not ruta.exists()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("a", newline="", encoding="utf-8") as archivo:
        escritor = csv.writer(archivo)
        if nuevo:
            escritor.writerow(COLUMNAS)
        escritor.writerow(fila_de_la_pareja(pareja))


def leer_parejas(codigo_zona: str) -> list[Pareja]:
    """Lee las parejas guardadas de una zona.

    Las horas del archivo van en hora de Madrid.

    Returns:
        Las parejas, en el orden del archivo. Vacío si no hay archivo.
    """
    ruta = ruta_parejas(codigo_zona)
    if not ruta.exists():
        return []
    zona_horaria = ZoneInfo(ZONA_HORARIA)
    with ruta.open(newline="", encoding="utf-8") as archivo:
        return [
            Pareja(
                hora=datetime.strptime(
                    fila["hora"], FORMATO_FECHA_HORA,
                ).replace(tzinfo=zona_horaria),
                temperatura_aire_c=float(fila["temperatura"]),
                humedad_relativa_pct=float(fila["humedad"]),
                velocidad_viento_m_s=float(fila["viento"]),
                radiacion_solar_w_m2=float(fila["radiacion"]),
                wbgt_medido_c=float(fila["wbgt_medido"]),
                origen=fila["origen"],
            )
            for fila in csv.DictReader(archivo)
        ]

"""
Registro de los mensajes en un archivo.

Además de mostrarse en la terminal, los mensajes de cada ejecución se
guardan en un archivo propio dentro de la carpeta «registros», con la
fecha y la hora de la ejecución en el nombre. La carpeta no se sube a
GitHub.

Ejemplo: una ejecución del 28/11/2026 a las 20:38 se guarda en
registros/simulacion_2026-11-28_20-38.log.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import logging
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from configuracion.recinto import ZONA_HORARIA
from simulacion.terminal.mensajes_terminal import FORMATO_MENSAJE

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger(__name__)


# =============================================================================
# Archivo de registro
# =============================================================================

# Raíz del repositorio, dos carpetas por encima de la de este archivo.
RAIZ_REPOSITORIO: Path = Path(__file__).resolve().parents[2]

CARPETA_REGISTROS: Path = RAIZ_REPOSITORIO / "registros"

# Nombre de cada archivo, con la fecha y la hora de la ejecución.
FORMATO_NOMBRE_ARCHIVO: str = "simulacion_%Y-%m-%d_%H-%M.log"

# En el archivo, la hora de cada mensaje lleva también la fecha, porque
# se puede consultar días después.
FORMATO_HORA_ARCHIVO: str = "%Y-%m-%d %H:%M:%S"


def activar_registro_en_archivo() -> Path:
    """Hace que los mensajes se guarden también en un archivo nuevo.

    Returns:
        La ruta del archivo creado.
    """
    CARPETA_REGISTROS.mkdir(exist_ok=True)
    ruta = CARPETA_REGISTROS / datetime.now(ZoneInfo(ZONA_HORARIA)).strftime(
        FORMATO_NOMBRE_ARCHIVO
    )
    manejador = logging.FileHandler(ruta, encoding="utf-8")
    manejador.setFormatter(
        logging.Formatter(FORMATO_MENSAJE, datefmt=FORMATO_HORA_ARCHIVO)
    )
    logging.getLogger().addHandler(manejador)
    registro.info(
        "Los mensajes se guardan también en %s",
        ruta.relative_to(RAIZ_REPOSITORIO),
    )
    return ruta

"""
Tablas con los resultados de la previsión.

Guarda cada resultado del análisis en un CSV de la carpeta «resultados»,
para revisarlo con una hoja de cálculo o copiarlo a las tablas del TFM.
Contiene una función por tabla:

- Errores según las horas de antelación, de los tres métodos.
- Errores del modelo de cada día.
- Errores según la hora del día.
- Errores de cada zona.
- Errores con y sin el aviso de «previsión menos fiable».
- Niveles previstos frente a niveles medidos.

Los números se escriben con coma decimal y las columnas se separan con
punto y coma, como espera Excel en español.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import csv
from datetime import date
from pathlib import Path

from configuracion.prevision import NIVELES
from prevision.analisis.calculo_errores_prevision import ResumenErrores

__author__ = "Andrea Llorente Gómez"


# =============================================================================
# Formato
# =============================================================================

SEPARADOR_COLUMNAS: str = ";"

COLUMNAS_RESUMEN: tuple[str, ...] = (
    "numero", "error_medio_c", "raiz_error_cuadratico_c", "sesgo_c",
    "acierto_nivel_pct",
)

FORMATO_DIA: str = "%d/%m/%Y"


def numero_con_coma(valor: float) -> str:
    """Escribe un número con coma decimal, p. ej., 0,73."""
    return str(valor).replace(".", ",")


def columnas_resumen(resumen: ResumenErrores) -> list[str]:
    """Valores de un resumen, en el orden de COLUMNAS_RESUMEN."""
    return [
        numero_con_coma(getattr(resumen, columna))
        for columna in COLUMNAS_RESUMEN
    ]


def escribir_csv(
    ruta: Path, cabecera: list[str], filas: list[list[str]],
) -> None:
    """Escribe un CSV con su cabecera."""
    with ruta.open("w", encoding="utf-8", newline="") as archivo:
        escritor = csv.writer(archivo, delimiter=SEPARADOR_COLUMNAS)
        escritor.writerow(cabecera)
        escritor.writerows(filas)


# =============================================================================
# Tablas
# =============================================================================

def guardar_errores_por_horizonte(
    ruta: Path, errores: dict[str, dict[int, ResumenErrores]],
) -> None:
    """Una fila por método y horas de antelación."""
    filas = [
        [metodo, str(horizonte), *columnas_resumen(resumen)]
        for metodo, por_horizonte in errores.items()
        for horizonte, resumen in por_horizonte.items()
    ]
    escribir_csv(ruta, ["metodo", "horizonte_h", *COLUMNAS_RESUMEN], filas)


def guardar_errores_por_dia_modelo(
    ruta: Path, errores: dict[date, dict[int, ResumenErrores]],
) -> None:
    """Una fila por día del modelo y horas de antelación."""
    filas = [
        [dia.strftime(FORMATO_DIA), str(horizonte), *columnas_resumen(resumen)]
        for dia, por_horizonte in errores.items()
        for horizonte, resumen in por_horizonte.items()
    ]
    escribir_csv(ruta, ["dia_modelo", "horizonte_h", *COLUMNAS_RESUMEN], filas)


def guardar_errores_por_hora_del_dia(
    ruta: Path, errores: dict[int, ResumenErrores],
) -> None:
    """Una fila por hora del día prevista."""
    filas = [
        [f"{hora:02d}:00", *columnas_resumen(resumen)]
        for hora, resumen in errores.items()
    ]
    escribir_csv(ruta, ["hora", *COLUMNAS_RESUMEN], filas)


def guardar_errores_por_zona(
    ruta: Path, errores: dict[str, dict[str, ResumenErrores]],
) -> None:
    """Una fila por método y zona."""
    filas = [
        [metodo, zona, *columnas_resumen(resumen)]
        for metodo, por_zona in errores.items()
        for zona, resumen in por_zona.items()
    ]
    escribir_csv(ruta, ["metodo", "zona", *COLUMNAS_RESUMEN], filas)


def guardar_errores_segun_aviso(
    ruta: Path, errores: dict[str, dict[bool, ResumenErrores]],
) -> None:
    """Una fila por método, con y sin el aviso de «menos fiable»."""
    filas = [
        [metodo, "sí" if aviso else "no", *columnas_resumen(resumen)]
        for metodo, por_aviso in errores.items()
        for aviso, resumen in por_aviso.items()
    ]
    escribir_csv(ruta, ["metodo", "aviso_menos_fiable", *COLUMNAS_RESUMEN],
                 filas)


def guardar_matriz_niveles(ruta: Path, matriz: list[list[int]]) -> None:
    """Una fila por nivel medido y una columna por nivel previsto."""
    filas = [
        [f"medido {NIVELES[medido].lower()}", *map(str, cuentas)]
        for medido, cuentas in enumerate(matriz)
    ]
    cabecera = ["", *(f"previsto {nivel.lower()}" for nivel in NIVELES)]
    escribir_csv(ruta, cabecera, filas)

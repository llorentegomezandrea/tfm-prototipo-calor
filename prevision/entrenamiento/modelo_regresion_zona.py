"""
Modelo de regresión del WBGT de cada zona.

Cada zona tiene su modelo, porque cada estación mide unas condiciones
distintas (apartado 4.2.4.2 del TFM). El modelo es una regresión lineal
múltiple (apartado 2.3.4): una fórmula que da el WBGT a partir de las
cuatro variables de la previsión. Entrenar es calcular los números de la
fórmula (los coeficientes) que menos se equivocan con todas las parejas
guardadas. Contiene:

- La ficha del modelo de una zona, con sus coeficientes y su error.
- El entrenamiento con las parejas de la zona.
- El cálculo del WBGT previsto con una previsión.
- La lectura y escritura del modelo en un archivo JSON por zona.

Ejemplo de fórmula (los números reales salen del entrenamiento):

    WBGT = 2,10 + 0,620·T − 0,030·HR − 0,150·V + 0,0040·R

Con T = 33 °C, HR = 22 %, V = 2,4 m/s y R = 812 W/m², da 24,8 °C.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import json
import logging
import math
from dataclasses import asdict, dataclass
from pathlib import Path

from sklearn.linear_model import LinearRegression

from prevision.datos_prevision.descarga_previsiones_dia_anterior import (
    PrevisionHora,
)
from prevision.entrenamiento.parejas_prevision import Pareja
from simulacion.datos_meteorologicos.descarga_open_meteo import (
    RAIZ_REPOSITORIO,
)
from simulacion.datos_meteorologicos.preparacion_datos_meteorologicos import (
    FORMATO_FECHA_HORA,
)

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger(__name__)


# =============================================================================
# Variables del modelo
# =============================================================================

# Nombres de las cuatro variables de entrada, en el orden de la fórmula,
# con su abreviatura para mostrarla.
VARIABLES_MODELO: tuple[str, ...] = (
    "temperatura", "humedad", "viento", "radiacion",
)
ABREVIATURAS: dict[str, str] = {
    "temperatura": "T", "humedad": "HR", "viento": "V", "radiacion": "R",
}

# Parejas mínimas para entrenar: las de un día entero. Con menos, la
# fórmula no tendría datos de día y de noche.
PAREJAS_MINIMAS: int = 24

# Decimales con los que se guardan y se muestran los coeficientes.
DECIMALES_COEFICIENTES: int = 4
DECIMALES_ERROR: int = 2


# =============================================================================
# Archivos
# =============================================================================

CARPETA_MODELOS: Path = RAIZ_REPOSITORIO / "datos" / "modelos_prevision"
PLANTILLA_NOMBRE_ARCHIVO: str = "modelo_{zona}.json"


# =============================================================================
# Ficha del modelo de una zona
# =============================================================================

@dataclass(frozen=True)
class ModeloZona:
    """Modelo de regresión del WBGT de una zona.

    Atributos:
        codigo_zona: código de la zona, de «Z1» a «Z8».
        termino_independiente: número de la fórmula que no multiplica a
            ninguna variable, en °C.
        coeficientes: número que multiplica a cada variable.
        numero_parejas: parejas con las que se entrenó.
        entrenado_hasta: hora de la última pareja usada.
        error_medio_absoluto_c: diferencia media, sin signo, entre el WBGT
            de la fórmula y el medido en las parejas de entrenamiento.
        raiz_error_cuadratico_c: como el anterior, pero pesan más las
            diferencias grandes (RMSE).
    """

    codigo_zona: str
    termino_independiente: float
    coeficientes: dict[str, float]
    numero_parejas: int
    entrenado_hasta: str
    error_medio_absoluto_c: float
    raiz_error_cuadratico_c: float


# =============================================================================
# Entrenamiento
# =============================================================================

def entradas_de_la_pareja(pareja: Pareja | PrevisionHora) -> list[float]:
    """Devuelve las cuatro variables de entrada, en el orden del modelo."""
    return [
        pareja.temperatura_aire_c,
        pareja.humedad_relativa_pct,
        pareja.velocidad_viento_m_s,
        pareja.radiacion_solar_w_m2,
    ]


def entrenar_modelo(codigo_zona: str, parejas: list[Pareja]) -> ModeloZona:
    """Entrena el modelo de una zona con sus parejas.

    Args:
        codigo_zona: código de la zona.
        parejas: las parejas de la zona, de cualquier origen.

    Returns:
        El modelo entrenado, con su error en las mismas parejas.

    Raises:
        ValueError: si hay menos parejas de las necesarias.
    """
    if len(parejas) < PAREJAS_MINIMAS:
        raise ValueError(
            f"{codigo_zona}: solo hay {len(parejas)} parejas y hacen falta "
            f"al menos {PAREJAS_MINIMAS}"
        )
    entradas = [entradas_de_la_pareja(pareja) for pareja in parejas]
    medidos = [pareja.wbgt_medido_c for pareja in parejas]

    regresion = LinearRegression().fit(entradas, medidos)
    previstos = regresion.predict(entradas)
    diferencias = [previsto - medido
                   for previsto, medido in zip(previstos, medidos)]

    modelo = ModeloZona(
        codigo_zona=codigo_zona,
        termino_independiente=round(
            float(regresion.intercept_), DECIMALES_COEFICIENTES,
        ),
        coeficientes={
            variable: round(float(coeficiente), DECIMALES_COEFICIENTES)
            for variable, coeficiente in zip(
                VARIABLES_MODELO, regresion.coef_,
            )
        },
        numero_parejas=len(parejas),
        entrenado_hasta=max(pareja.hora for pareja in parejas).strftime(
            FORMATO_FECHA_HORA,
        ),
        error_medio_absoluto_c=round(
            sum(abs(d) for d in diferencias) / len(diferencias),
            DECIMALES_ERROR,
        ),
        raiz_error_cuadratico_c=round(
            math.sqrt(sum(d * d for d in diferencias) / len(diferencias)),
            DECIMALES_ERROR,
        ),
    )
    registro.debug("%s: %s", codigo_zona, texto_formula(modelo))
    return modelo


# =============================================================================
# Previsión con el modelo
# =============================================================================

def prever_wbgt(modelo: ModeloZona, prevision: PrevisionHora) -> float:
    """Calcula el WBGT previsto con la fórmula del modelo, en °C."""
    return modelo.termino_independiente + sum(
        modelo.coeficientes[variable] * valor
        for variable, valor in zip(
            VARIABLES_MODELO, entradas_de_la_pareja(prevision),
        )
    )


def texto_formula(modelo: ModeloZona) -> str:
    """Escribe la fórmula del modelo, p. ej., «WBGT = 2.10 + 0.620·T …»."""
    partes = [f"WBGT = {modelo.termino_independiente:.2f}"]
    for variable in VARIABLES_MODELO:
        coeficiente = modelo.coeficientes[variable]
        signo = "−" if coeficiente < 0 else "+"
        partes.append(
            f"{signo} {abs(coeficiente):.4f}·{ABREVIATURAS[variable]}"
        )
    return " ".join(partes)


# =============================================================================
# Archivos JSON
# =============================================================================

def ruta_modelo(codigo_zona: str) -> Path:
    """Devuelve el archivo del modelo de una zona."""
    nombre = PLANTILLA_NOMBRE_ARCHIVO.format(zona=codigo_zona.lower())
    return CARPETA_MODELOS / nombre


def guardar_modelo(modelo: ModeloZona) -> Path:
    """Guarda el modelo de una zona en su archivo JSON.

    Returns:
        La ruta del archivo escrito.
    """
    ruta = ruta_modelo(modelo.codigo_zona)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(
        json.dumps(asdict(modelo), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return ruta


def cargar_modelo(codigo_zona: str) -> ModeloZona:
    """Lee el modelo de una zona de su archivo JSON."""
    datos = json.loads(ruta_modelo(codigo_zona).read_text(encoding="utf-8"))
    return ModeloZona(**datos)

"""
Cálculo de la densidad de público esperada en cada zona.

A partir del horario de actuaciones, calcula cuántas personas por metro
cuadrado se espera que haya en cada zona en cada instante. Usa las reglas
de configuracion/camaras.py:

- Con el festival cerrado, no hay nadie.
- En las zonas de escenario, la densidad depende de si hay concierto, de
  quién toca y de a qué hora empieza. Sube durante los 20 minutos antes de
  empezar y baja durante los 20 minutos después de terminar.
- En la zona de accesos hay mucha gente en la primera hora y al salir.
- En el resto de zonas, la densidad es fija con el festival abierto.

Ejemplos:

- El 08/07/2026 a las 22:30 toca Foo Fighters, cabeza de cartel, en el
  escenario 1, así que la zona Z1 tiene 3,5 personas/m².
- El 09/07/2026 a las 22:00 toca Zara Larsson en el escenario 2, que es
  principal, y su concierto empieza a las 21:35, dentro de la franja de más
  público. La zona Z2 también tiene 3,5 personas/m².

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import logging
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from configuracion.camaras import (
    CABEZAS_DE_CARTEL,
    DENSIDAD_ACCESOS_ENTRADA_Y_SALIDA,
    DENSIDAD_ACCESOS_RESTO,
    DENSIDAD_CABEZA_DE_CARTEL,
    DENSIDAD_CONCIERTO_ESCENARIO_PRINCIPAL,
    DENSIDAD_CONCIERTO_OTRO_ESCENARIO,
    DENSIDAD_ENTRE_CONCIERTOS,
    DENSIDAD_ZONAS_SIN_ESCENARIO,
    ESCENARIOS_PRINCIPALES,
    FIN_FRANJA_MAS_PUBLICO,
    HORA_APERTURA,
    INICIO_FRANJA_MAS_PUBLICO,
    NUMERO_ZONA_ACCESOS,
    TIEMPO_ENTRADA_PUBLICO,
    TIEMPO_LLENADO_Y_VACIADO,
    TIEMPO_SALIDA_TRAS_ULTIMO_CONCIERTO,
    ZONA_DE_CADA_ESCENARIO,
)
from configuracion.recinto import ZONAS, Zona
from simulacion.camaras.lectura_horario_actuaciones import Concierto

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger(__name__)

# Densidad con el festival cerrado.
SIN_PUBLICO: float = 0.0


# =============================================================================
# Jornadas del festival
# =============================================================================

@dataclass(frozen=True)
class Jornada:
    """Un día del festival, desde que abre hasta que sale el público.

    Atributos:
        apertura: apertura de puertas.
        fin_ultimo_concierto: fin del último concierto del día.
        cierre: momento en que ya ha salido todo el público.
    """

    apertura: datetime
    fin_ultimo_concierto: datetime
    cierre: datetime

    def esta_abierta(self, instante: datetime) -> bool:
        """Indica si el festival está abierto en ese instante."""
        return self.apertura <= instante < self.cierre


def calcular_jornadas(conciertos: list[Concierto]) -> list[Jornada]:
    """Calcula la apertura y el cierre de cada día del festival."""
    dias: dict[date, list[Concierto]] = {}
    for concierto in conciertos:
        dias.setdefault(concierto.dia, []).append(concierto)

    jornadas = []
    for dia, conciertos_dia in sorted(dias.items()):
        zona_horaria = conciertos_dia[0].inicio.tzinfo
        fin_ultimo = max(concierto.fin for concierto in conciertos_dia)
        jornadas.append(Jornada(
            apertura=datetime.combine(dia, HORA_APERTURA, zona_horaria),
            fin_ultimo_concierto=fin_ultimo,
            cierre=fin_ultimo + TIEMPO_SALIDA_TRAS_ULTIMO_CONCIERTO,
        ))
    return jornadas


def jornada_abierta(
    jornadas: list[Jornada], instante: datetime,
) -> Jornada | None:
    """Devuelve la jornada abierta en ese instante, o None si no hay."""
    for jornada in jornadas:
        if jornada.esta_abierta(instante):
            return jornada
    return None


# =============================================================================
# Zonas de escenario
# =============================================================================

def empieza_en_franja_mas_publico(concierto: Concierto) -> bool:
    """Indica si el concierto empieza entre las 21:30 de su día y las
    00:30 del día siguiente."""
    zona_horaria = concierto.inicio.tzinfo
    inicio_franja = datetime.combine(
        concierto.dia, INICIO_FRANJA_MAS_PUBLICO, zona_horaria,
    )
    fin_franja = datetime.combine(
        concierto.dia + timedelta(days=1), FIN_FRANJA_MAS_PUBLICO,
        zona_horaria,
    )
    return inicio_franja <= concierto.inicio <= fin_franja


def llena_su_escenario(concierto: Concierto) -> bool:
    """Indica si el concierto llena la parte delantera de su escenario.

    Lo llenan los cabezas de cartel y los conciertos de los escenarios
    principales que empiezan en la franja de más público de la noche.
    """
    if concierto.artista in CABEZAS_DE_CARTEL:
        return True
    return (
        concierto.escenario in ESCENARIOS_PRINCIPALES
        and empieza_en_franja_mas_publico(concierto)
    )


def densidad_durante_concierto(concierto: Concierto) -> float:
    """Densidad delante del escenario mientras toca un artista."""
    if llena_su_escenario(concierto):
        return DENSIDAD_CABEZA_DE_CARTEL
    if concierto.escenario in ESCENARIOS_PRINCIPALES:
        return DENSIDAD_CONCIERTO_ESCENARIO_PRINCIPAL
    return DENSIDAD_CONCIERTO_OTRO_ESCENARIO


def fraccion_de_llenado(concierto: Concierto, instante: datetime) -> float:
    """Indica cuánto se ha llenado la zona por un concierto, de 0 a 1.

    Vale 1 durante el concierto. Sube de 0 a 1 en los 20 minutos antes de
    empezar y baja de 1 a 0 en los 20 minutos después de terminar.
    Por ejemplo, 10 minutos antes de empezar vale 0,5.
    """
    if concierto.inicio <= instante <= concierto.fin:
        return 1.0
    if concierto.inicio - TIEMPO_LLENADO_Y_VACIADO < instante < (
        concierto.inicio
    ):
        return 1 - (concierto.inicio - instante) / TIEMPO_LLENADO_Y_VACIADO
    if concierto.fin < instante < concierto.fin + TIEMPO_LLENADO_Y_VACIADO:
        return 1 - (instante - concierto.fin) / TIEMPO_LLENADO_Y_VACIADO
    return 0.0


def densidad_zona_escenario(
    conciertos_zona: list[Concierto], instante: datetime,
) -> float:
    """Densidad de una zona de escenario con el festival abierto.

    Entre conciertos queda la densidad mínima. Si hay un concierto (o
    está a punto de empezar o acaba de terminar), sube hacia la densidad
    de ese concierto según cuánto se haya llenado la zona.
    """
    densidad = DENSIDAD_ENTRE_CONCIERTOS
    for concierto in conciertos_zona:
        fraccion = fraccion_de_llenado(concierto, instante)
        if fraccion > 0:
            con_concierto = DENSIDAD_ENTRE_CONCIERTOS + fraccion * (
                densidad_durante_concierto(concierto)
                - DENSIDAD_ENTRE_CONCIERTOS
            )
            densidad = max(densidad, con_concierto)
    return densidad


# =============================================================================
# Zona de accesos
# =============================================================================

def densidad_accesos(jornada: Jornada, instante: datetime) -> float:
    """Densidad de los accesos con el festival abierto.

    Hay mucha gente en la primera hora, al entrar, y desde que acaba el
    último concierto hasta el cierre, al salir.
    """
    entrando = instante < jornada.apertura + TIEMPO_ENTRADA_PUBLICO
    saliendo = instante >= jornada.fin_ultimo_concierto
    if entrando or saliendo:
        return DENSIDAD_ACCESOS_ENTRADA_Y_SALIDA
    return DENSIDAD_ACCESOS_RESTO


# =============================================================================
# Densidad de cada zona en cada instante
# =============================================================================

def conciertos_de_la_zona(
    zona: Zona, conciertos: list[Concierto],
) -> list[Concierto]:
    """Devuelve los conciertos de los escenarios que hay en una zona."""
    return [
        concierto for concierto in conciertos
        if ZONA_DE_CADA_ESCENARIO[concierto.escenario] == zona.numero
    ]


def densidad_esperada(
    zona: Zona,
    instante: datetime,
    jornadas: list[Jornada],
    conciertos_zona: list[Concierto],
) -> float:
    """Densidad esperada en una zona en un instante, en personas/m²."""
    jornada = jornada_abierta(jornadas, instante)
    if jornada is None:
        return SIN_PUBLICO
    if conciertos_zona:
        return densidad_zona_escenario(conciertos_zona, instante)
    if zona.numero == NUMERO_ZONA_ACCESOS:
        return densidad_accesos(jornada, instante)
    return DENSIDAD_ZONAS_SIN_ESCENARIO[zona.numero]


def calcular_densidades(
    instantes: list[datetime], conciertos: list[Concierto],
) -> dict[str, list[float]]:
    """Calcula la densidad esperada de cada zona en cada instante.

    Returns:
        Para cada zona (por su código, p. ej., «Z1»), la lista de
        densidades, en el mismo orden que los instantes.
    """
    jornadas = calcular_jornadas(conciertos)
    for jornada in jornadas:
        registro.info(
            "Jornada: abre el %s y cierra el %s",
            jornada.apertura.strftime("%d/%m/%Y %H:%M"),
            jornada.cierre.strftime("%d/%m/%Y %H:%M"),
        )

    densidades = {}
    for zona in ZONAS:
        conciertos_zona = conciertos_de_la_zona(zona, conciertos)
        densidades[zona.codigo] = [
            densidad_esperada(zona, instante, jornadas, conciertos_zona)
            for instante in instantes
        ]
    return densidades

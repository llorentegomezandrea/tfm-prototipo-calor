"""
Configuración de los avisos de ThingsBoard (versión 3).

Contiene:

- Los destinatarios: el grupo del director y el de los técnicos.
- Las plantillas: el texto de cada aviso.
- Las reglas: qué alarmas avisan y a quién.

Los avisos llegan a la campana de ThingsBoard de cada usuario. Se avisa
solo cuando una alarma salta, no cuando se apaga: así el director recibe un
aviso por cada zona que pasa a amarillo, naranja o rojo, y ninguno cuando
baja. El panel ya enseña el nivel de cada momento.

En los textos, ThingsBoard cambia cada ${…} por su valor:

- ${alarmOriginatorName}: la zona, p. ej., «Z3».
- ${alarmType}: el nombre de la alarma, p. ej., «Nivel naranja o superior».

Los detalles de la alarma (el WBGT medio) no se ponen en el texto: en la
prueba, ThingsBoard no cambió ${data} por su valor y el aviso enseñaba
«${data}» tal cual. El WBGT ya se ve en el panel.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

from dataclasses import dataclass

from configuracion.alarmas import NOMBRE_ALARMA_PREVISION, REGLAS_ALARMA_NIVEL
from configuracion.usuarios import DIRECTOR

__author__ = "Andrea Llorente Gómez"


# =============================================================================
# Plantillas
# =============================================================================

@dataclass(frozen=True)
class PlantillaAviso:
    """Texto de un aviso en la campana de ThingsBoard.

    Attributes:
        nombre: nombre de la plantilla en ThingsBoard.
        asunto: primera línea del aviso, en negrita.
        texto: texto del aviso.
        icono: icono de Material Icons que se ve junto al aviso.
        color: color del icono.
    """

    nombre: str
    asunto: str
    texto: str
    icono: str
    color: str


PLANTILLA_NIVEL: PlantillaAviso = PlantillaAviso(
    nombre="Nivel de alerta de una zona",
    asunto="${alarmOriginatorName}: ${alarmType}",
    texto=(
        "La zona ${alarmOriginatorName} ha subido de nivel "
        "(${alarmType}). Mira su WBGT y su previsión en el panel."
    ),
    icono="thermostat",
    color="#F07814",
)

PLANTILLA_PREVISION: PlantillaAviso = PlantillaAviso(
    nombre="Previsión menos fiable",
    asunto="Previsión menos fiable",
    texto=(
        "Lo medido se aleja más de 2 °C de lo previsto en las ocho zonas. "
        "Hasta que vuelvan a coincidir, usa con cuidado el nivel previsto "
        "y fíjate sobre todo en el nivel medido."
    ),
    icono="cloud_off",
    color="#1F4E79",
)


# =============================================================================
# Reglas
# =============================================================================

@dataclass(frozen=True)
class ReglaAviso:
    """Regla de aviso: qué alarmas avisan, con qué texto y a quién.

    Attributes:
        nombre: nombre de la regla en ThingsBoard.
        plantilla: texto del aviso.
        tipos_alarma: nombres de las alarmas que avisan.
        grupo_destino: grupo de usuarios que recibe el aviso.
    """

    nombre: str
    plantilla: PlantillaAviso
    tipos_alarma: tuple[str, ...]
    grupo_destino: str


REGLAS_AVISO: tuple[ReglaAviso, ...] = (
    ReglaAviso(
        nombre="Nivel de alerta al director",
        plantilla=PLANTILLA_NIVEL,
        tipos_alarma=tuple(regla.nombre for regla in REGLAS_ALARMA_NIVEL),
        grupo_destino=DIRECTOR.grupo,
    ),
    ReglaAviso(
        nombre="Previsión menos fiable al director",
        plantilla=PLANTILLA_PREVISION,
        tipos_alarma=(NOMBRE_ALARMA_PREVISION,),
        grupo_destino=DIRECTOR.grupo,
    ),
)

# Momento de la alarma que avisa: solo cuando salta.
AVISAR_CUANDO: tuple[str, ...] = ("CREATED",)

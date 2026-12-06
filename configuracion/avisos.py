"""
Configuración de los avisos de ThingsBoard (versión 3).

Contiene:

- Los destinatarios: el grupo del director y el de los técnicos.
- Las plantillas: el texto de cada aviso. Los avisos de nivel llevan las
  acciones que el criterio propone para ese nivel (Tabla 4 del TFM), para
  que el director decida cuáles aplica (versión 3.1).
- Las reglas: qué alarmas avisan y a quién. Al director, las del nivel y
  «Previsión menos fiable»; al técnico, las de los equipos: «Posible fallo
  de estación», «Dato no válido» y «Equipo sin datos» (los tres casos del
  apartado 4.2.4.2).

Los avisos llegan a la campana de ThingsBoard de cada usuario. Se avisa
solo cuando una alarma salta, no cuando se apaga: así el director recibe un
aviso por cada zona que pasa a amarillo, naranja o rojo, y ninguno cuando
baja. El panel ya enseña el nivel de cada momento.

En los textos, ThingsBoard cambia cada ${…} por su valor:

- ${alarmOriginatorName}: la zona, p. ej., «Z3».
- ${alarmType}: el nombre de la alarma, p. ej., «Nivel naranja o superior»
  (ya no se usa en los textos; se deja como ejemplo).

Los detalles de la alarma (el WBGT medio) no se ponen en el texto: en la
prueba, ThingsBoard no cambió ${data} por su valor y el aviso enseñaba
«${data}» tal cual. El WBGT ya se ve en el panel.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

from dataclasses import dataclass

from configuracion.alarmas import (
    NOMBRE_ALARMA_DATO_NO_VALIDO,
    NOMBRE_ALARMA_FALLO,
    NOMBRE_ALARMA_PREVISION,
    NOMBRE_ALARMA_SIN_DATOS,
    REGLAS_ALARMA_NIVEL,
)
from configuracion.usuarios import DIRECTOR, TECNICO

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


# Acciones de cada nivel según la Tabla 4 del TFM (apartado 4.1.3), para
# el público, los trabajadores y los artistas, resumidas porque ThingsBoard
# no admite avisos de la campana de más de 250 caracteres. Cada nivel suma
# las suyas a las del nivel anterior.
@dataclass(frozen=True)
class AccionesNivel:
    """Acciones que el criterio propone al director para un nivel.

    Attributes:
        nivel_minimo: código del nivel (1 amarillo, 2 naranja, 3 rojo).
        color: nombre del color del nivel, en minúscula.
        publico: acciones para el público.
        trabajadores: acciones para los trabajadores.
        artistas: acciones para los artistas.
        color_icono: color del icono del aviso, el del nivel en el panel.
    """

    nivel_minimo: int
    color: str
    publico: str
    trabajadores: str
    artistas: str
    color_icono: str


ACCIONES_NIVELES: tuple[AccionesNivel, ...] = (
    AccionesNivel(
        nivel_minimo=1,
        color="amarillo",
        publico="mensajes para beber agua y buscar sombra",
        trabajadores="pausas a la sombra",
        artistas="agua y sombra en el escenario",
        color_icono="#F5C800",
    ),
    AccionesNivel(
        nivel_minimo=2,
        color="naranja",
        publico="más agua, nebulizadores, zonas verdes y más sanitarios",
        trabajadores="turnos cortos",
        artistas="pausas o cambio de horario",
        color_icono="#F07814",
    ),
    AccionesNivel(
        nivel_minimo=3,
        color="rojo",
        publico="entrada limitada y, si no basta, suspensión",
        trabajadores="solo tareas imprescindibles",
        artistas="retrasar o pausar la actuación",
        color_icono="#D71E1E",
    ),
)

# Frase del final de los avisos de nivel: las acciones que aplica el
# director quedan anotadas en el comentario de la alarma (apartado 4.2.5).
FRASE_RECONOCER: str = "Anota cuáles aplicas al reconocerla."

# Longitud máxima del texto de un aviso de la campana en ThingsBoard
# (cuenta cada ${…} tal cual, antes de cambiarlo por su valor).
LONGITUD_MAXIMA_TEXTO_WEB: int = 250


def plantilla_nivel(acciones: AccionesNivel) -> PlantillaAviso:
    """Plantilla del aviso de un nivel, con sus acciones propuestas.

    Ejemplo de texto del naranja: «La zona Z1 pasa a naranja.
    Acciones (y las del amarillo). Público, más agua…».

    Raises:
        ValueError: si el texto pasa del límite de ThingsBoard.
    """
    anterior = ""
    if acciones.nivel_minimo > 1:
        nivel_anterior = ACCIONES_NIVELES[acciones.nivel_minimo - 2]
        anterior = f" (y las del {nivel_anterior.color})"
    texto = (
        "La zona ${alarmOriginatorName} pasa a "
        f"{acciones.color}. Acciones{anterior}. "
        f"Público, {acciones.publico}. "
        f"Trabajadores, {acciones.trabajadores}. "
        f"Artistas, {acciones.artistas}. {FRASE_RECONOCER}"
    )
    if len(texto) > LONGITUD_MAXIMA_TEXTO_WEB:
        raise ValueError(
            f"El aviso del nivel {acciones.color} tiene {len(texto)} "
            f"caracteres; ThingsBoard admite {LONGITUD_MAXIMA_TEXTO_WEB}",
        )
    return PlantillaAviso(
        nombre=f"Nivel {acciones.color} de una zona",
        asunto="${alarmOriginatorName}: " + f"nivel {acciones.color}",
        texto=texto,
        icono="thermostat",
        color=acciones.color_icono,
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

PLANTILLA_FALLO: PlantillaAviso = PlantillaAviso(
    nombre="Posible fallo de estación",
    asunto="${alarmOriginatorName}: posible fallo de estación",
    texto=(
        "La estación WBGT de la zona ${alarmOriginatorName} se aleja más de "
        "2 °C de las demás zonas. Revísala: que la mecha del termómetro "
        "húmedo esté mojada, que el globo no tenga sombra encima y que el "
        "equipo meteorológico esté limpio."
    ),
    icono="build",
    color="#7B3F99",
)

PLANTILLA_DATO_NO_VALIDO: PlantillaAviso = PlantillaAviso(
    nombre="Dato no válido",
    asunto="${alarmOriginatorName}: dato no válido",
    texto=(
        "El equipo ${alarmOriginatorName} ha enviado una temperatura fuera "
        "del rango de medida de su sensor. Ese dato no se usa para el nivel "
        "de la zona. Revisa el sensor y su cable."
    ),
    icono="error_outline",
    color="#7B3F99",
)

PLANTILLA_SIN_DATOS: PlantillaAviso = PlantillaAviso(
    nombre="Equipo sin datos",
    asunto="${alarmOriginatorName}: sin datos",
    texto=(
        "El equipo ${alarmOriginatorName} no envía datos. Revisa que esté "
        "encendido, su batería y su cobertura."
    ),
    icono="signal_cellular_off",
    color="#7B3F99",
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
    *(
        ReglaAviso(
            nombre=f"Nivel {acciones.color} al director",
            plantilla=plantilla_nivel(acciones),
            tipos_alarma=(regla.nombre,),
            grupo_destino=DIRECTOR.grupo,
        )
        for regla, acciones in zip(
            REGLAS_ALARMA_NIVEL, ACCIONES_NIVELES, strict=True,
        )
    ),
    ReglaAviso(
        nombre="Previsión menos fiable al director",
        plantilla=PLANTILLA_PREVISION,
        tipos_alarma=(NOMBRE_ALARMA_PREVISION,),
        grupo_destino=DIRECTOR.grupo,
    ),
    ReglaAviso(
        nombre="Posible fallo de estación al técnico",
        plantilla=PLANTILLA_FALLO,
        tipos_alarma=(NOMBRE_ALARMA_FALLO,),
        grupo_destino=TECNICO.grupo,
    ),
    ReglaAviso(
        nombre="Dato no válido al técnico",
        plantilla=PLANTILLA_DATO_NO_VALIDO,
        tipos_alarma=(NOMBRE_ALARMA_DATO_NO_VALIDO,),
        grupo_destino=TECNICO.grupo,
    ),
    ReglaAviso(
        nombre="Equipo sin datos al técnico",
        plantilla=PLANTILLA_SIN_DATOS,
        tipos_alarma=(NOMBRE_ALARMA_SIN_DATOS,),
        grupo_destino=TECNICO.grupo,
    ),
)

# Momento de la alarma que avisa: solo cuando salta.
AVISAR_CUANDO: tuple[str, ...] = ("CREATED",)

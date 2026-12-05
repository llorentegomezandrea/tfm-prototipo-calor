"""
Configuración de las alarmas del nivel de alerta (versión 3).

Contiene:

- El margen para apagar las alarmas (la histéresis).
- Las tres reglas de alarma de cada zona, una por cada umbral del nivel.
- Las claves de ThingsBoard que usan las reglas.
- La alarma «Previsión menos fiable» del recinto.

Cada zona tiene tres alarmas, una por cada nivel que hay que vigilar:

- «Nivel amarillo o superior» salta cuando la zona pasa a amarillo, y
  sigue encendida mientras esté en amarillo, naranja o rojo.
- «Nivel naranja o superior» salta cuando pasa a naranja.
- «Nivel rojo» salta cuando pasa a rojo.

Son tres alarmas y no una sola con tres gravedades porque ThingsBoard
nunca baja la gravedad de una alarma encendida (comprobado en su código,
AlarmCalculatedFieldState, versión 4.4.1). Con una sola alarma, una zona
que llega a rojo seguiría en rojo hasta volver a verde. Con tres, al bajar
de rojo a naranja se apaga la alarma «Nivel rojo» y siguen encendidas las
otras dos, así que las alarmas encendidas muestran siempre el nivel.

Cada alarma salta con el nivel de la zona (nivel_codigo) y se apaga con
el nivel calculado con los umbrales 0,5 °C más bajos
(nivel_codigo_para_apagar). Los dos los calcula el campo «Nivel de alerta
actual» (thingsboard/campos_calculados/nivel_alerta_actual.tbel).

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

from dataclasses import dataclass

__author__ = "Andrea Llorente Gómez"


# =============================================================================
# Histéresis
# =============================================================================

# Margen para apagar las alarmas, en °C. Una alarma que salta al pasar de
# 25,0 °C se apaga al bajar de 24,5 °C. Es un supuesto del prototipo, que
# se ajustaría con los datos del propio recinto. Tiene que ser el mismo que
# MARGEN_APAGADO_ALARMA del campo «Nivel de alerta actual».
MARGEN_APAGADO_ALARMA_C: float = 0.5


# =============================================================================
# Reglas de alarma
# =============================================================================

@dataclass(frozen=True)
class ReglaAlarmaNivel:
    """Regla de alarma de un nivel, igual en las ocho zonas.

    Attributes:
        nombre: nombre de la regla, que es también el tipo de la alarma.
        gravedad: gravedad de la alarma en ThingsBoard (WARNING, MAJOR o
            CRITICAL).
        nivel_minimo: código del nivel con el que salta (1 amarillo,
            2 naranja, 3 rojo).
    """

    nombre: str
    gravedad: str
    nivel_minimo: int


REGLAS_ALARMA_NIVEL: tuple[ReglaAlarmaNivel, ...] = (
    ReglaAlarmaNivel("Nivel amarillo o superior", "WARNING", 1),
    ReglaAlarmaNivel("Nivel naranja o superior", "MAJOR", 2),
    ReglaAlarmaNivel("Nivel rojo", "CRITICAL", 3),
)

# Claves de la zona que usan las reglas. Las guarda el campo «Nivel de
# alerta actual».
CLAVE_NIVEL: str = "nivel_codigo"
CLAVE_NIVEL_PARA_APAGAR: str = "nivel_codigo_para_apagar"
CLAVE_WBGT_MEDIA_HORA: str = "wbgt_media_hora"

# Valor de las claves antes de que llegue el primer dato. Va como texto,
# porque así lo guarda ThingsBoard, y con un número, porque el programa de
# borrado lo escribe de otra forma («0» → «0.0») para reiniciar las reglas.
VALOR_POR_DEFECTO: str = "0"

# Texto de los detalles de la alarma. ThingsBoard cambia ${clave} por el
# último valor de esa clave.
DETALLES_ALARMA: str = (
    "WBGT medio de la última hora: ${" + CLAVE_WBGT_MEDIA_HORA + "} °C"
)


# =============================================================================
# Previsión menos fiable
# =============================================================================

# Alarma del activo «Recinto». Salta cuando el programa de previsión avisa
# de que lo medido se aleja de lo previsto en las ocho zonas a la vez, y se
# apaga cuando deja de avisar. Va en el recinto, y no en cada zona, para que
# el director reciba un solo aviso y no ocho iguales.
NOMBRE_ALARMA_PREVISION: str = "Previsión menos fiable"
GRAVEDAD_ALARMA_PREVISION: str = "MINOR"
CLAVE_PREVISION_MENOS_FIABLE: str = "prevision_menos_fiable"
VALOR_POR_DEFECTO_PREVISION: str = "false"
DETALLES_ALARMA_PREVISION: str = (
    "Lo medido se aleja más de 2 °C de lo previsto en las ocho zonas"
)

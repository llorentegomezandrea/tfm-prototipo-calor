"""
Configuración del recuento de las cámaras.

Las cámaras del prototipo no ven a nadie, así que el número de personas
que cuentan se calcula con unas reglas sencillas, a partir del horario de
actuaciones. Este archivo reúne los supuestos de esas reglas, para que se
puedan revisar y cambiar en un solo sitio. Contiene:

- La apertura y el cierre del festival cada día.
- Qué escenarios hay en cada zona y cuáles son los principales.
- Los cabezas de cartel.
- La densidad de público esperada en cada situación.
- Cómo se reparte el público entre las cámaras de una zona.
- La variación al azar de cada recuento y el límite de la cámara.

Ninguno de estos valores se puede medir sin el festival real. Son
supuestos razonables para comprobar que el sistema funciona.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

from datetime import time, timedelta

__author__ = "Andrea Llorente Gómez"


# =============================================================================
# Apertura y cierre del festival
# =============================================================================

# Hora de apertura de puertas. No se ha publicado; se toma la hora a la
# que empieza el horario oficial de cada día, media hora antes del primer
# concierto.
HORA_APERTURA: time = time(18, 0)

# Tiempo que tarda el público en salir después del último concierto.
TIEMPO_SALIDA_TRAS_ULTIMO_CONCIERTO: timedelta = timedelta(minutes=30)

# Tiempo que tarda una zona en llenarse antes de un concierto y en
# vaciarse después. La densidad cambia poco a poco durante ese tiempo.
TIEMPO_LLENADO_Y_VACIADO: timedelta = timedelta(minutes=20)

# Primera hora después de abrir, cuando entra la mayor parte del público.
TIEMPO_ENTRADA_PUBLICO: timedelta = timedelta(hours=1)


# =============================================================================
# Escenarios
# =============================================================================

# Zona en la que está cada escenario (Tabla 5). Los escenarios 4 y 5
# (Mahou Cinco Estrellas y Mahou Reserva) forman la misma zona.
ZONA_DE_CADA_ESCENARIO: dict[int, int] = {1: 1, 2: 2, 3: 3, 4: 4, 5: 4}

# Escenarios principales, los más grandes: Region of Madrid y Orange.
ESCENARIOS_PRINCIPALES: tuple[int, ...] = (1, 2)

# Conciertos que llenan la parte delantera de su escenario por encima de la
# densidad alta. Son de dos tipos:
# - Los cabezas de cartel, según la prensa (esdiario, 2025), a cualquier
#   hora.
# - Los conciertos de los escenarios principales que empiezan en la franja
#   de más público de la noche, de las 21:30 a las 00:30 (la hora de fin
#   es del día siguiente). Es un supuesto: la franja va desde el primer
#   cabeza de cartel de la noche (Foo Fighters y Nick Cave, a las 22:00)
#   hasta el último (Florence + The Machine, a las 00:30), con media hora
#   de margen al principio. Así, conciertos como el de Zara Larsson en el
#   escenario Orange también llenan su escenario.
CABEZAS_DE_CARTEL: tuple[str, ...] = (
    "Foo Fighters",
    "Florence + The Machine",
    "Lorde",
    "Nick Cave & The Bad Seeds",
    "Twenty One Pilots",
)


# Franja de más público de la noche en los escenarios principales.
INICIO_FRANJA_MAS_PUBLICO: time = time(21, 30)
FIN_FRANJA_MAS_PUBLICO: time = time(0, 30)


# =============================================================================
# Densidad esperada, en personas/m²
# =============================================================================

# Densidad alta según el criterio de alerta (apartado 4.1.2): el máximo
# que recomienda el Ayuntamiento de Madrid para público de pie.
DENSIDAD_ALTA: float = 3.0

# Zonas de escenario. Es la densidad delante del escenario, que es donde
# está el área de medida de la cámara principal. La primera es la de los
# conciertos que llenan su escenario (cabezas de cartel y franja de más
# público).
DENSIDAD_CABEZA_DE_CARTEL: float = 3.5
DENSIDAD_CONCIERTO_ESCENARIO_PRINCIPAL: float = 2.0
DENSIDAD_CONCIERTO_OTRO_ESCENARIO: float = 1.5
DENSIDAD_ENTRE_CONCIERTOS: float = 0.5

# Zonas sin escenario, con el festival abierto. La clave es el número de
# la zona (Tabla 5): 5 Restauración, 6 Zona central y 7 VIP y The Club.
DENSIDAD_ZONAS_SIN_ESCENARIO: dict[int, float] = {5: 1.5, 6: 1.0, 7: 1.0}

# Zona de accesos (zona 8): mucha gente al entrar y al salir, poca el
# resto del tiempo.
NUMERO_ZONA_ACCESOS: int = 8
DENSIDAD_ACCESOS_ENTRADA_Y_SALIDA: float = 2.5
DENSIDAD_ACCESOS_RESTO: float = 0.5


# =============================================================================
# Cámaras
# =============================================================================

# La primera cámara de cada zona mira al punto más lleno. Cada una de las
# siguientes cuenta un 10 % menos que la anterior: 100 %, 90 %, 80 %…
REDUCCION_POR_CAMARA: float = 0.10

# Variación al azar de cada recuento: hasta un 10 % por encima o por
# debajo de lo esperado.
VARIACION_RECUENTO: float = 0.10

# Máximo de personas que cuenta cada cámara (Hanwha Vision, 2026).
MAXIMO_PERSONAS_CAMARA: int = 500

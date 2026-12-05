"""
Configuración de la plataforma ThingsBoard.

Valores que usa el programa que prepara ThingsBoard
(thingsboard/configuracion_zonas.py). Contiene:

- Cómo se llaman en ThingsBoard el perfil de las zonas y la relación entre
  cada zona y sus dispositivos.
- Los atributos que se guardan en las zonas, en las cámaras y en los
  equipos de las estaciones.
- Los valores iniciales que se dejan tras borrar los datos simulados.
- Los nombres de las variables del archivo .env, donde están la dirección
  de ThingsBoard y la clave de acceso.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

from datetime import timedelta

__author__ = "Andrea Llorente Gómez"


# =============================================================================
# Zonas
# =============================================================================

# Perfil de activo de las zonas. Los campos calculados de las zonas se
# configuran en este perfil y sirven para las ocho a la vez.
PERFIL_ZONA: str = "Zona"
DESCRIPCION_PERFIL_ZONA: str = (
    "Zona del recinto con su estación WBGT y sus cámaras"
)

# Perfil y activo del recinto entero (versión 3). Guarda lo que es igual
# para todas las zonas, como el aviso «previsión menos fiable», para que su
# alarma y su aviso al director salgan una sola vez y no una por zona.
PERFIL_RECINTO: str = "Recinto"
ACTIVO_RECINTO: str = "Recinto"
DESCRIPCION_PERFIL_RECINTO: str = (
    "Recinto entero del festival. Guarda los datos comunes a todas las zonas."
)

# Relación entre cada zona y sus dispositivos: la zona «contiene» el
# dispositivo. Es el tipo de relación habitual en ThingsBoard.
TIPO_RELACION: str = "Contains"


# =============================================================================
# Atributos
# =============================================================================

# Atributo de cada cámara con la superficie de su área de medida, en m².
# Lo usa el campo calculado de la densidad: personas ÷ superficie.
ATRIBUTO_SUPERFICIE: str = "superficie_area_medida_m2"

# Atributo de cada zona con su contorno sobre el plano del panel, como
# lista de puntos de 0 a 1. Lo dibuja el widget Image Map.
ATRIBUTO_CONTORNO: str = "contorno_plano"

# Atributos de cada zona con el punto de su etiqueta sobre el plano, de 0
# a 1. El widget Image Map pone ahí un marcador con el código de la zona.
ATRIBUTO_ETIQUETA_X: str = "etiqueta_x"
ATRIBUTO_ETIQUETA_Y: str = "etiqueta_y"

# Atributo de ThingsBoard con el tiempo sin datos tras el que un
# dispositivo se marca como inactivo, en milisegundos.
ATRIBUTO_INACTIVIDAD: str = "inactivityTimeout"

# Tiempo de inactividad de los equipos de las estaciones (apartado 4.2.4):
# envían cada 10 minutos, así que 30 minutos son tres medidas perdidas.
INACTIVIDAD_ESTACIONES: timedelta = timedelta(minutes=30)


# =============================================================================
# Borrado de los datos simulados
# =============================================================================

# Tras borrar los datos, se guarda un valor inicial de 0 en cada clave que
# usan los campos calculados, con una hora anterior al inicio de la
# simulación. Si una clave no existe, ThingsBoard pone su valor por defecto
# con la hora actual y después rechaza los datos simulados, que son de
# julio, por ser más antiguos. Con 2 horas, los valores iniciales no entran
# en la media de la primera hora.
ANTELACION_VALORES_INICIALES: timedelta = timedelta(hours=2)
VALOR_INICIAL: float = 0.0

# Claves que usan los campos calculados, por equipo de estación, en las
# cámaras y en las zonas.
CLAVES_INICIALES_EQUIPOS: dict[str, tuple[str, ...]] = {
    "THN": ("temperatura_humeda_natural",),
    "TG": ("temperatura_globo",),
    "ATM": ("temperatura_aire",),
}
CLAVES_INICIALES_CAMARAS: tuple[str, ...] = ("personas", "densidad")
CLAVES_INICIALES_ZONAS: tuple[str, ...] = ("densidad_maxima",)


# =============================================================================
# Archivo .env
# =============================================================================

# Variables del archivo .env de la raíz del repositorio. Ese archivo no se
# sube a GitHub, porque contiene la clave de acceso.
VARIABLE_URL: str = "THINGSBOARD_URL"
VARIABLE_CLAVE_API: str = "THINGSBOARD_API_KEY"

# Correos de los usuarios del director y del técnico (versión 3). Van en el
# .env para no publicar direcciones personales en el repositorio.
VARIABLE_CORREO_DIRECTOR: str = "CORREO_DIRECTOR"
VARIABLE_CORREO_TECNICO: str = "CORREO_TECNICO"

"""
Configuración de los usuarios del festival en ThingsBoard (versión 3).

Contiene:

- El rol de los usuarios del festival y sus permisos.
- Los dos usuarios: el director del PAE y el técnico de mantenimiento.
- El panel que ven al entrar y su idioma.

Los dos usuarios entran en ThingsBoard con su propio correo. Así:

- Cada uno recibe solo sus avisos: el director, los del nivel de alerta y
  los de «previsión menos fiable»; el técnico, los de «posible fallo de
  estación».
- Cuando el director reconoce una alarma, queda su nombre.
- Pueden ver los datos y las alarmas, pero no cambiar la configuración
  (dispositivos, campos calculados, reglas…). Eso lo hace el administrador.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

from dataclasses import dataclass

from configuracion.plataforma_thingsboard import (
    VARIABLE_CORREO_DIRECTOR,
    VARIABLE_CORREO_TECNICO,
)

__author__ = "Andrea Llorente Gómez"


# =============================================================================
# Rol
# =============================================================================

# Rol de los usuarios del festival. Permite:
# - leer todo (paneles, zonas, datos y atributos);
# - todo con las alarmas: verlas, reconocerlas y comentarlas;
# - todo con sus avisos (marcarlos como leídos) y con su perfil (cambiar su
#   contraseña).
# No permite crear, cambiar ni borrar nada de la configuración.
ROL_USUARIOS_FESTIVAL: str = "Usuario del festival"
DESCRIPCION_ROL: str = (
    "Lee datos y paneles y gestiona las alarmas y sus avisos (TFM, v3)"
)
PERMISOS_ROL: dict[str, list[str]] = {
    "ALL": ["READ", "READ_ATTRIBUTES", "READ_TELEMETRY"],
    "ALARM": ["ALL"],
    "NOTIFICATION": ["ALL"],
    "PROFILE": ["ALL"],
}


# =============================================================================
# Usuarios
# =============================================================================

@dataclass(frozen=True)
class UsuarioFestival:
    """Usuario del festival y su grupo en ThingsBoard.

    Attributes:
        grupo: nombre del grupo de usuarios. Los avisos se mandan al grupo,
            así que se pueden añadir más personas sin cambiar los avisos.
        nombre: nombre que se ve en ThingsBoard.
        apellidos: apellidos que se ven en ThingsBoard.
        variable_correo: variable del .env con su correo.
    """

    grupo: str
    nombre: str
    apellidos: str
    variable_correo: str


DIRECTOR: UsuarioFestival = UsuarioFestival(
    grupo="Director del PAE",
    nombre="Director",
    apellidos="del PAE",
    variable_correo=VARIABLE_CORREO_DIRECTOR,
)
TECNICO: UsuarioFestival = UsuarioFestival(
    grupo="Técnicos de mantenimiento",
    nombre="Técnico",
    apellidos="de mantenimiento",
    variable_correo=VARIABLE_CORREO_TECNICO,
)
USUARIOS_FESTIVAL: tuple[UsuarioFestival, ...] = (DIRECTOR, TECNICO)


# =============================================================================
# Al entrar
# =============================================================================

# Panel que ven al entrar, con su título en ThingsBoard. Es la copia de la
# versión 3 del panel del director, que lleva la tabla de alarmas.
PANEL_INICIO: str = "Panel del director del PAE v3.0"

# Idioma de ThingsBoard para los dos usuarios.
IDIOMA: str = "es_ES"

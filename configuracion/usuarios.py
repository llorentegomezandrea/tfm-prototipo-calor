"""
Configuración de los usuarios del festival en ThingsBoard (versión 3).

Contiene:

- El rol de cada tipo de usuario y sus permisos.
- Los dos usuarios: el director del PAE y el técnico de mantenimiento.
- El panel que ve el director al entrar y el idioma de los dos.

Los dos usuarios entran en ThingsBoard con su propio correo. Así:

- Cada uno recibe solo sus avisos: el director, los del nivel de alerta y
  los de «previsión menos fiable»; el técnico, los de los equipos
  («posible fallo de estación», «dato no válido» y «equipo sin datos»).
- Cuando el director reconoce una alarma, queda su nombre.
- Cada uno ve solo lo que necesita: el director, su panel, las alarmas y
  sus avisos; el técnico, los equipos, las alarmas y sus avisos, sin panel.
  Ninguno puede cambiar la configuración. Eso lo hace el administrador.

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
# Roles
# =============================================================================

# Cada usuario solo tiene los permisos que necesita (principio de mínimo
# privilegio). Ninguno puede ver ni cambiar la configuración (integraciones,
# campos calculados, reglas…), así que en el menú de la izquierda solo les
# salen las partes que usan.
LEER: list[str] = ["READ"]
LEER_DATOS: list[str] = ["READ", "READ_ATTRIBUTES", "READ_TELEMETRY"]
TODOS_LOS_PERMISOS: list[str] = ["ALL"]


@dataclass(frozen=True)
class RolFestival:
    """Rol de ThingsBoard de un tipo de usuario del festival.

    Attributes:
        nombre: nombre del rol en ThingsBoard.
        descripcion: para qué sirve.
        permisos: qué puede hacer con cada tipo de recurso.
    """

    nombre: str
    descripcion: str
    permisos: dict[str, list[str]]


# Director: ve el panel (los widgets, las imágenes, como el plano, y las
# zonas con sus datos) y gestiona las alarmas (verlas, reconocerlas y
# comentarlas), sus avisos y su perfil (cambiar su contraseña).
ROL_DIRECTOR: RolFestival = RolFestival(
    nombre="Director del festival",
    descripcion=(
        "Ve el panel y las zonas y gestiona las alarmas y sus avisos "
        "(TFM, v3)"
    ),
    permisos={
        "DASHBOARD": LEER,
        "WIDGETS_BUNDLE": LEER,
        "WIDGET_TYPE": LEER,
        "TB_RESOURCE": LEER,
        "ASSET": LEER_DATOS,
        "ASSET_PROFILE": LEER,
        "ALARM": TODOS_LOS_PERMISOS,
        "NOTIFICATION": TODOS_LOS_PERMISOS,
        "PROFILE": TODOS_LOS_PERMISOS,
    },
)

# Técnico: no tiene panel (el panel es del director, apartado 4.2.5). Ve
# las zonas y los equipos de las estaciones y las cámaras, con sus datos,
# porque sus avisos son de un equipo concreto (p. ej., Z5-THN), y gestiona
# las alarmas, sus avisos y su perfil. Lee también los widgets, para que
# su página de inicio de ThingsBoard (cuántos equipos están activos y
# cuántas alarmas hay) se pueda ver.
ROL_TECNICO: RolFestival = RolFestival(
    nombre="Técnico del festival",
    descripcion=(
        "Ve los equipos y las zonas y gestiona las alarmas y sus avisos "
        "(TFM, v3)"
    ),
    permisos={
        "WIDGETS_BUNDLE": LEER,
        "WIDGET_TYPE": LEER,
        "TB_RESOURCE": LEER,
        "DEVICE": LEER_DATOS,
        "DEVICE_PROFILE": LEER,
        "ASSET": LEER_DATOS,
        "ASSET_PROFILE": LEER,
        "ALARM": TODOS_LOS_PERMISOS,
        "NOTIFICATION": TODOS_LOS_PERMISOS,
        "PROFILE": TODOS_LOS_PERMISOS,
    },
)


# =============================================================================
# Usuarios
# =============================================================================

# Panel que ve el director al entrar, con su título en ThingsBoard. Es la
# copia de la versión 3.1 del panel del director, que lleva la tabla de
# alarmas.
PANEL_DIRECTOR: str = "Panel del director del PAE v3.1"


@dataclass(frozen=True)
class UsuarioFestival:
    """Usuario del festival, su grupo y su rol en ThingsBoard.

    Attributes:
        grupo: nombre del grupo de usuarios. Los avisos se mandan al grupo,
            así que se pueden añadir más personas sin cambiar los avisos.
        nombre: nombre que se ve en ThingsBoard.
        apellidos: apellidos que se ven en ThingsBoard.
        variable_correo: variable del .env con su correo.
        rol: rol del grupo.
        panel_inicio: título del panel que ve al entrar, o None si no
            tiene panel (entra a sus avisos y a la lista de alarmas).
    """

    grupo: str
    nombre: str
    apellidos: str
    variable_correo: str
    rol: RolFestival
    panel_inicio: str | None


DIRECTOR: UsuarioFestival = UsuarioFestival(
    grupo="Director del PAE",
    nombre="Director",
    apellidos="del PAE",
    variable_correo=VARIABLE_CORREO_DIRECTOR,
    rol=ROL_DIRECTOR,
    panel_inicio=PANEL_DIRECTOR,
)
TECNICO: UsuarioFestival = UsuarioFestival(
    grupo="Técnicos de mantenimiento",
    nombre="Técnico",
    apellidos="de mantenimiento",
    variable_correo=VARIABLE_CORREO_TECNICO,
    rol=ROL_TECNICO,
    panel_inicio=None,
)
USUARIOS_FESTIVAL: tuple[UsuarioFestival, ...] = (DIRECTOR, TECNICO)

# Idioma de ThingsBoard para los dos usuarios.
IDIOMA: str = "es_ES"

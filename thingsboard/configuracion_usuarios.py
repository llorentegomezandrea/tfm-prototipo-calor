"""
Configuración de los usuarios del festival en ThingsBoard.

Crea los dos usuarios de la versión 3 (configuracion/usuarios.py), el
director del PAE y el técnico de mantenimiento. Hace cuatro pasos:

1. Crea el rol de cada uno: «Director del festival» y «Técnico del
   festival». Solo tienen los permisos que necesitan y ninguno puede
   cambiar la configuración.
2. Crea un grupo de usuarios para cada uno («Director del PAE» y
   «Técnicos de mantenimiento») y le da su rol. Si el grupo tenía otro
   rol (p. ej., el «Usuario del festival» de una prueba anterior), se lo
   quita.
3. Crea cada usuario dentro de su grupo, con ThingsBoard en español. El
   director entra a su panel; el técnico no tiene panel, entra a sus
   avisos y a la lista de alarmas.
4. Muestra el enlace para que cada usuario ponga su contraseña. La
   contraseña no pasa por este programa ni se guarda en ningún archivo.

Los correos de los usuarios se leen del archivo .env (CORREO_DIRECTOR y
CORREO_TECNICO). Se puede ejecutar varias veces: lo que ya existe se
actualiza. Se ejecuta desde la raíz del repositorio, con ThingsBoard
arrancado y el panel de la versión 3 ya importado:

    python -m thingsboard.configuracion_usuarios

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import argparse
import logging
import os

import requests

from configuracion.usuarios import (
    IDIOMA,
    USUARIOS_FESTIVAL,
    RolFestival,
    UsuarioFestival,
)
from simulacion.terminal.mensajes_terminal import configurar_mensajes
from thingsboard.cliente_api_thingsboard import ClienteThingsBoard

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger(__name__)

# En ThingsBoard 4.4, los usuarios del tenant tienen la autoridad
# TENANT_ADMIN, pero solo pueden hacer lo que permiten los roles de sus
# grupos. Estos usuarios no están en el grupo de administradores.
AUTORIDAD_USUARIO_TENANT: str = "TENANT_ADMIN"

# Código con el que termina el programa si algo falla.
CODIGO_SALIDA_ERROR: int = 1


# =============================================================================
# Pasos
# =============================================================================

def preparar_rol(cliente: ClienteThingsBoard, rol: RolFestival) -> dict:
    """Paso 1. Crea o actualiza un rol y devuelve su identificador."""
    datos = cliente.buscar_rol(rol.nombre) or {}
    existia = bool(datos)
    datos.update({
        "name": rol.nombre,
        "type": "GENERIC",
        "permissions": rol.permisos,
        "additionalInfo": {"description": rol.descripcion},
    })
    guardado = cliente.guardar_rol(datos)
    registro.info(
        "Rol «%s» %s", rol.nombre, "actualizado" if existia else "creado",
    )
    return guardado["id"]


def preparar_grupo(
    cliente: ClienteThingsBoard,
    id_tenant: str,
    usuario: UsuarioFestival,
    id_rol: dict,
) -> dict:
    """Paso 2. Crea el grupo del usuario, si no existe, y le deja solo su
    rol."""
    grupo = cliente.buscar_grupo_usuarios(id_tenant, usuario.grupo)
    if grupo is None:
        grupo = cliente.crear_grupo_usuarios(
            usuario.grupo, f"Grupo de usuarios «{usuario.grupo}» (TFM, v3)",
        )
        registro.info("Grupo «%s» creado", usuario.grupo)
    tiene_su_rol = False
    for permiso in cliente.permisos_grupo(grupo["id"]["id"]):
        if permiso["roleId"] == id_rol:
            tiene_su_rol = True
        else:
            cliente.quitar_permiso_grupo(permiso["id"]["id"])
            registro.info(
                "Al grupo «%s» se le quita un rol anterior", usuario.grupo,
            )
    if not tiene_su_rol:
        cliente.dar_rol_a_grupo(grupo["id"], id_rol)
        registro.info(
            "El grupo «%s» tiene ahora el rol «%s»",
            usuario.grupo, usuario.rol.nombre,
        )
    return grupo["id"]


def buscar_panel_inicio(
    cliente: ClienteThingsBoard, usuario: UsuarioFestival,
) -> dict | None:
    """Devuelve el panel de inicio del usuario, o None si no tiene.

    Raises:
        RuntimeError: si tiene panel y no está importado en ThingsBoard.
    """
    if usuario.panel_inicio is None:
        return None
    id_panel = cliente.buscar_panel(usuario.panel_inicio)
    if id_panel is None:
        raise RuntimeError(
            f"No existe el panel «{usuario.panel_inicio}». Impórtalo antes "
            "desde Dashboards → Import."
        )
    return id_panel


def leer_correo(usuario: UsuarioFestival) -> str:
    """Lee del .env el correo de un usuario.

    Raises:
        RuntimeError: si falta en el .env.
    """
    correo = os.getenv(usuario.variable_correo)
    if not correo:
        raise RuntimeError(
            f"Falta {usuario.variable_correo} en el .env. Mira .env.example."
        )
    return correo


def preparar_usuario(
    cliente: ClienteThingsBoard,
    usuario: UsuarioFestival,
    id_grupo: dict,
    id_panel: dict | None,
) -> dict:
    """Paso 3. Crea o actualiza el usuario dentro de su grupo.

    Args:
        id_panel: panel que ve al entrar, o None si no tiene panel.
    """
    correo = leer_correo(usuario)
    datos = cliente.buscar_usuario(correo) or {}
    existia = bool(datos)
    informacion = datos.get("additionalInfo") or {}
    # Página de inicio: su panel, con la barra de arriba (donde está la
    # campana de los avisos). Sin panel, ThingsBoard abre su página de
    # inicio normal, desde la que se llega a las alarmas.
    id_texto = id_panel["id"] if id_panel else None
    informacion.update({
        "defaultDashboardId": id_texto,
        "defaultDashboardFullscreen": False,
        "homeDashboardId": id_texto,
        "homeDashboardHideToolbar": False,
        "lang": IDIOMA,
        "description": f"Usuario «{usuario.grupo}» del prototipo (TFM, v3)",
    })
    datos.update({
        "email": correo,
        "authority": AUTORIDAD_USUARIO_TENANT,
        "firstName": usuario.nombre,
        "lastName": usuario.apellidos,
        "additionalInfo": informacion,
    })
    guardado = cliente.guardar_usuario(datos, id_grupo["id"])
    registro.info(
        "Usuario «%s %s» %s (%s)",
        usuario.nombre, usuario.apellidos,
        "actualizado" if existia else "creado", correo,
    )
    return guardado


def mostrar_enlace_activacion(
    cliente: ClienteThingsBoard, usuario: UsuarioFestival, datos: dict,
) -> None:
    """Paso 4. Muestra el enlace para poner la contraseña, si hace falta."""
    enlace = cliente.enlace_activacion(datos["id"]["id"])
    if enlace is None:
        registro.info(
            "«%s %s» ya tiene contraseña", usuario.nombre, usuario.apellidos,
        )
        return
    registro.info(
        "Enlace para poner la contraseña de «%s %s» (ábrelo en una ventana "
        "privada):\n    %s", usuario.nombre, usuario.apellidos, enlace,
    )


def leer_argumentos() -> argparse.Namespace:
    """Lee las opciones con las que se ejecuta el programa."""
    analizador = argparse.ArgumentParser(
        description=(
            "Crea en ThingsBoard los usuarios del director del PAE y del "
            "técnico de mantenimiento, con sus grupos y sus roles."
        ),
        epilog=(
            "Prototipo del TFM «Diseño de una arquitectura IoT para la "
            "gestión del riesgo por estrés térmico en festivales al aire "
            f"libre». Autora: {__author__}."
        ),
    )
    analizador.add_argument(
        "--detallado",
        action="store_true",
        help="muestra también cada petición a ThingsBoard (DEBUG)",
    )
    return analizador.parse_args()


def main() -> None:
    """Configura los usuarios del festival en ThingsBoard."""
    argumentos = leer_argumentos()
    configurar_mensajes(argumentos.detallado)
    try:
        cliente = ClienteThingsBoard()
        conectado = cliente.usuario_conectado()
        registro.info("Conectado como %s", conectado["email"])
        for usuario in USUARIOS_FESTIVAL:
            id_panel = buscar_panel_inicio(cliente, usuario)
            id_rol = preparar_rol(cliente, usuario.rol)
            id_grupo = preparar_grupo(
                cliente, conectado["tenantId"]["id"], usuario, id_rol,
            )
            datos = preparar_usuario(cliente, usuario, id_grupo, id_panel)
            mostrar_enlace_activacion(cliente, usuario, datos)
    except (RuntimeError, requests.RequestException) as error:
        registro.error("%s", error)
        if isinstance(error, requests.HTTPError):
            registro.error("Respuesta de ThingsBoard: %s", error.response.text)
        raise SystemExit(CODIGO_SALIDA_ERROR) from error
    registro.info("Terminado: %d usuarios", len(USUARIOS_FESTIVAL))


if __name__ == "__main__":
    main()

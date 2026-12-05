"""
Configuración de los usuarios del festival en ThingsBoard.

Crea los dos usuarios de la versión 3 (configuracion/usuarios.py), el
director del PAE y el técnico de mantenimiento. Hace cuatro pasos:

1. Crea el rol «Usuario del festival», que puede leer todo y gestionar las
   alarmas, pero no cambiar la configuración.
2. Crea un grupo de usuarios para cada uno («Director del PAE» y
   «Técnicos de mantenimiento») y les da ese rol.
3. Crea cada usuario dentro de su grupo, con el panel del director como
   página de inicio y ThingsBoard en español.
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
    DESCRIPCION_ROL,
    IDIOMA,
    PANEL_INICIO,
    PERMISOS_ROL,
    ROL_USUARIOS_FESTIVAL,
    USUARIOS_FESTIVAL,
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

def preparar_rol(cliente: ClienteThingsBoard) -> dict:
    """Paso 1. Crea o actualiza el rol y devuelve su identificador."""
    rol = cliente.buscar_rol(ROL_USUARIOS_FESTIVAL) or {}
    existia = bool(rol)
    rol.update({
        "name": ROL_USUARIOS_FESTIVAL,
        "type": "GENERIC",
        "permissions": PERMISOS_ROL,
        "additionalInfo": {"description": DESCRIPCION_ROL},
    })
    guardado = cliente.guardar_rol(rol)
    registro.info(
        "Rol «%s» %s", ROL_USUARIOS_FESTIVAL,
        "actualizado" if existia else "creado",
    )
    return guardado["id"]


def preparar_grupo(
    cliente: ClienteThingsBoard,
    id_tenant: str,
    usuario: UsuarioFestival,
    id_rol: dict,
) -> dict:
    """Paso 2. Crea el grupo del usuario, si no existe, y le da el rol."""
    grupo = cliente.buscar_grupo_usuarios(id_tenant, usuario.grupo)
    if grupo is None:
        grupo = cliente.crear_grupo_usuarios(
            usuario.grupo, f"Grupo de usuarios «{usuario.grupo}» (TFM, v3)",
        )
        registro.info("Grupo «%s» creado", usuario.grupo)
    roles = cliente.permisos_grupo(grupo["id"]["id"])
    if not any(permiso["roleId"] == id_rol for permiso in roles):
        cliente.dar_rol_a_grupo(grupo["id"], id_rol)
        registro.info(
            "El grupo «%s» tiene ahora el rol «%s»",
            usuario.grupo, ROL_USUARIOS_FESTIVAL,
        )
    return grupo["id"]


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
    id_panel: dict,
) -> dict:
    """Paso 3. Crea o actualiza el usuario dentro de su grupo."""
    correo = leer_correo(usuario)
    datos = cliente.buscar_usuario(correo) or {}
    existia = bool(datos)
    informacion = datos.get("additionalInfo") or {}
    informacion.update({
        # Página de inicio: el panel del director, con la barra de arriba
        # (donde está la campana de los avisos).
        "defaultDashboardId": id_panel["id"],
        "defaultDashboardFullscreen": False,
        "homeDashboardId": id_panel["id"],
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
            "técnico de mantenimiento, con sus grupos y su rol."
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
        id_panel = cliente.buscar_panel(PANEL_INICIO)
        if id_panel is None:
            raise RuntimeError(
                f"No existe el panel «{PANEL_INICIO}». Impórtalo antes desde "
                "Dashboards → Import."
            )
        id_rol = preparar_rol(cliente)
        for usuario in USUARIOS_FESTIVAL:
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

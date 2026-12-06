"""
Cliente de la API REST de ThingsBoard.

Hace las peticiones a ThingsBoard que necesita el programa de
configuración, con la clave de API del administrador del tenant. Contiene:

- La lectura de la dirección y la clave del archivo .env.
- La búsqueda de dispositivos y activos por su nombre.
- La creación de perfiles de activo, activos y relaciones.
- El guardado de atributos de servidor y de telemetría.
- El borrado de telemetría.
- La lectura y el guardado de los campos calculados.
- La lectura y el guardado de las reglas de alarma (versión 3).
- Los roles, grupos y usuarios del festival (versión 3).
- Los destinatarios, plantillas y reglas de los avisos (versión 3).

Cada operación es una petición HTTP a la API. Por ejemplo, buscar el
dispositivo Z1-TG es pedir GET /api/tenant/device?deviceName=Z1-TG.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import logging
import os
from pathlib import Path
from urllib.parse import quote

import requests
from dotenv import load_dotenv

from configuracion.plataforma_thingsboard import (
    VARIABLE_CLAVE_API,
    VARIABLE_URL,
)

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger(__name__)


# =============================================================================
# Constantes
# =============================================================================

# Raíz del repositorio, una carpeta por encima de la de este archivo.
RAIZ_REPOSITORIO: Path = Path(__file__).resolve().parents[1]
RUTA_ENV: Path = RAIZ_REPOSITORIO / ".env"

# Segundos que se espera cada respuesta de ThingsBoard.
TIEMPO_MAXIMO_ESPERA_S: int = 30

# Valores que se piden como mucho de cada clave en una serie temporal. Un
# campo de nivel calcula unas 3 veces cada 10 minutos: en el festival
# entero (99 horas) son unos 2 000 valores por zona.
LIMITE_VALORES_SERIE: int = 50_000

# Códigos HTTP que devuelve ThingsBoard cuando la clave no vale y cuando
# algo no existe.
NO_AUTORIZADO: int = 401
NO_ENCONTRADO: int = 404


# =============================================================================
# Cliente
# =============================================================================

class ClienteThingsBoard:
    """Cliente sencillo de la API REST de ThingsBoard."""

    def __init__(self) -> None:
        """Lee la dirección y la clave del archivo .env.

        Raises:
            RuntimeError: si falta el archivo .env o alguna variable.
        """
        if not RUTA_ENV.exists():
            raise RuntimeError(
                "No existe el archivo .env en la raíz del repositorio. "
                "Cópialo de .env.example y rellena la clave de API."
            )
        load_dotenv(RUTA_ENV)
        url = os.getenv(VARIABLE_URL)
        clave = os.getenv(VARIABLE_CLAVE_API)
        if not url or not clave:
            raise RuntimeError(
                f"Faltan {VARIABLE_URL} o {VARIABLE_CLAVE_API} en el .env"
            )
        self._url = url.rstrip("/")
        self._sesion = requests.Session()
        self._sesion.headers["X-Authorization"] = f"ApiKey {clave}"

    # --- Peticiones ----------------------------------------------------------

    def _pedir(self, metodo: str, ruta: str, **opciones) -> dict | list:
        """Hace una petición a la API y devuelve la respuesta en JSON.

        Raises:
            requests.HTTPError: si ThingsBoard responde con un error.
        """
        respuesta = self._sesion.request(
            metodo,
            f"{self._url}/api{ruta}",
            timeout=TIEMPO_MAXIMO_ESPERA_S,
            **opciones,
        )
        registro.debug("%s %s → %d", metodo, ruta, respuesta.status_code)
        respuesta.raise_for_status()
        return respuesta.json() if respuesta.content else {}

    def _buscar(self, ruta: str, parametros: dict) -> dict | None:
        """Busca una entidad; devuelve None si no existe."""
        try:
            return self._pedir("GET", ruta, params=parametros)
        except requests.HTTPError as error:
            if error.response.status_code == NO_ENCONTRADO:
                return None
            raise

    # --- Consultas -----------------------------------------------------------

    def comprobar_acceso(self) -> str:
        """Comprueba la clave y devuelve el correo del usuario.

        Raises:
            RuntimeError: si ThingsBoard no acepta la clave de API.
        """
        try:
            return self._pedir("GET", "/auth/user")["email"]
        except requests.HTTPError as error:
            if error.response.status_code == NO_AUTORIZADO:
                raise RuntimeError(
                    "ThingsBoard no acepta la clave de API del .env. "
                    "Comprueba que está copiada entera y sin «ApiKey»."
                ) from error
            raise

    def buscar_dispositivo(self, nombre: str) -> dict | None:
        """Busca un dispositivo del tenant por su nombre."""
        return self._buscar("/tenant/device", {"deviceName": nombre})

    def buscar_activo(self, nombre: str) -> dict | None:
        """Busca un activo del tenant por su nombre."""
        return self._buscar("/tenant/asset", {"assetName": nombre})

    def buscar_perfil_activo(self, nombre: str) -> dict | None:
        """Busca un perfil de activo por su nombre.

        Returns:
            Su identificador, p. ej., {"entityType": "ASSET_PROFILE",
            "id": "…"}, o None si no existe.
        """
        for perfil in self._pedir("GET", "/assetProfile/names"):
            if perfil["name"] == nombre:
                return perfil["id"]
        return None

    def buscar_perfil_dispositivo(self, nombre: str) -> dict | None:
        """Busca un perfil de dispositivo por su nombre.

        Returns:
            Su identificador, p. ej., {"entityType": "DEVICE_PROFILE",
            "id": "…"}, o None si no existe.
        """
        perfiles = self._pedir(
            "GET",
            "/deviceProfileInfos",
            params={"pageSize": 100, "page": 0, "textSearch": nombre},
        )["data"]
        for perfil in perfiles:
            if perfil["name"] == nombre:
                return perfil["id"]
        return None

    # --- Creación ------------------------------------------------------------

    def crear_perfil_activo(self, nombre: str, descripcion: str) -> dict:
        """Crea un perfil de activo y devuelve su identificador."""
        perfil = self._pedir(
            "POST",
            "/assetProfile",
            json={"name": nombre, "description": descripcion},
        )
        return perfil["id"]

    def crear_activo(
        self, nombre: str, etiqueta: str, id_perfil: dict,
    ) -> dict:
        """Crea un activo con su perfil y devuelve el activo creado."""
        return self._pedir(
            "POST",
            "/asset",
            json={
                "name": nombre,
                "label": etiqueta,
                "assetProfileId": id_perfil,
            },
        )

    def crear_relacion(
        self, desde: dict, hasta: dict, tipo: str,
    ) -> None:
        """Crea una relación entre dos entidades, o la deja si ya existe.

        Args:
            desde: identificador de la entidad de origen, p. ej., la zona.
            hasta: identificador de la entidad de destino, p. ej., Z1-TG.
            tipo: tipo de relación, p. ej., «Contains».
        """
        self._pedir(
            "POST",
            "/v2/relation",
            json={"from": desde, "to": hasta, "type": tipo},
        )

    def guardar_atributos_servidor(
        self, id_entidad: dict, atributos: dict,
    ) -> None:
        """Guarda atributos de servidor en una entidad.

        Si el atributo ya existe, se sustituye su valor.
        """
        self._pedir(
            "POST",
            f"/plugins/telemetry/{id_entidad['entityType']}/"
            f"{id_entidad['id']}/attributes/SERVER_SCOPE",
            json=atributos,
        )

    # --- Telemetría ----------------------------------------------------------

    def _ruta_telemetria(self, id_entidad: dict) -> str:
        """Ruta de la telemetría de una entidad, p. ej., /plugins/telemetry/
        DEVICE/<id>."""
        return (
            f"/plugins/telemetry/{id_entidad['entityType']}/{id_entidad['id']}"
        )

    def claves_telemetria(self, id_entidad: dict) -> list[str]:
        """Devuelve las claves de telemetría que tiene una entidad."""
        return self._pedir(
            "GET", f"{self._ruta_telemetria(id_entidad)}/keys/timeseries",
        )

    def borrar_telemetria_periodo(
        self,
        id_entidad: dict,
        claves: list[str],
        desde_ms: int,
        hasta_ms: int,
    ) -> None:
        """Borra los datos de esas claves entre dos horas, en milisegundos.

        El último valor de cada clave pasa a ser el dato anterior que quede
        (opción rewriteLatestIfDeleted). Así la clave nunca se queda sin
        valor.
        """
        self._pedir(
            "DELETE",
            f"{self._ruta_telemetria(id_entidad)}/timeseries/delete",
            params={
                "keys": ",".join(claves),
                "deleteAllDataForKeys": "false",
                "startTs": desde_ms,
                "endTs": hasta_ms,
                "rewriteLatestIfDeleted": "true",
            },
        )

    def guardar_telemetria(
        self, id_entidad: dict, hora_ms: int, valores: dict,
    ) -> None:
        """Guarda valores de telemetría con una hora dada, en milisegundos."""
        self._pedir(
            "POST",
            f"{self._ruta_telemetria(id_entidad)}/timeseries/ANY",
            json={"ts": hora_ms, "values": valores},
        )

    def ultimos_valores(
        self, id_entidad: dict, claves: list[str],
    ) -> dict[str, list[dict]]:
        """Devuelve el último valor de cada clave, p. ej.,
        {"personas": [{"ts": 1783…, "value": "0"}]}."""
        return self._pedir(
            "GET",
            f"{self._ruta_telemetria(id_entidad)}/values/timeseries",
            params={"keys": ",".join(claves)},
        )

    def serie_temporal(
        self, id_entidad: dict, claves: list[str], desde_ms: int,
        hasta_ms: int,
    ) -> dict[str, list[dict]]:
        """Devuelve todos los valores de unas claves entre dos horas, del
        más antiguo al más reciente, p. ej., {"nivel_codigo": [{"ts": …,
        "value": "1"}, …]}."""
        return self._pedir(
            "GET",
            f"{self._ruta_telemetria(id_entidad)}/values/timeseries",
            params={
                "keys": ",".join(claves),
                "startTs": desde_ms,
                "endTs": hasta_ms,
                "limit": LIMITE_VALORES_SERIE,
                "orderBy": "ASC",
                "agg": "NONE",
            },
        )

    # --- Campos calculados ---------------------------------------------------

    def campos_calculados(self) -> list[dict]:
        """Devuelve los campos calculados del tenant (su resumen)."""
        return self._pedir(
            "GET", "/calculatedFields", params={"pageSize": 100, "page": 0},
        )["data"]

    def campo_calculado(self, id_campo: str) -> dict:
        """Devuelve la configuración completa de un campo calculado."""
        return self._pedir("GET", f"/calculatedField/{id_campo}")

    def guardar_campo_calculado(self, campo: dict) -> dict:
        """Guarda un campo calculado y devuelve cómo ha quedado guardado.

        ThingsBoard solo reinicia la memoria del campo si cambian sus
        argumentos. Si se guarda sin cambios, la memoria sigue igual.
        """
        return self._pedir("POST", "/calculatedField", json=campo)

    # --- Reglas de alarma ----------------------------------------------------

    def reglas_alarma(self, id_entidad: dict) -> list[dict]:
        """Devuelve las reglas de alarma de una entidad o de un perfil.

        En ThingsBoard 4.4, las reglas de alarma son campos calculados del
        tipo Alarm, pero la lista de campos calculados no las incluye y
        tienen sus propias peticiones.
        """
        return self._pedir(
            "GET",
            f"/alarm/rules/{id_entidad['entityType']}/{id_entidad['id']}",
            params={"pageSize": 100, "page": 0},
        )["data"]

    def todas_las_reglas_alarma(self) -> list[dict]:
        """Devuelve las reglas de alarma del tenant (su resumen)."""
        return self._pedir(
            "GET", "/alarm/rules", params={"pageSize": 100, "page": 0},
        )["data"]

    def regla_alarma(self, id_regla: str) -> dict:
        """Devuelve la configuración completa de una regla de alarma."""
        return self._pedir("GET", f"/alarm/rule/{id_regla}")

    def alarmas(self) -> list[dict]:
        """Devuelve hasta 100 alarmas del tenant, encendidas o apagadas."""
        return self._pedir(
            "GET", "/alarms", params={"pageSize": 100, "page": 0},
        )["data"]

    def borrar_alarma(self, id_alarma: str) -> None:
        """Borra una alarma (no se puede deshacer)."""
        self._pedir("DELETE", f"/alarm/{id_alarma}")

    def guardar_regla_alarma(self, regla: dict) -> dict:
        """Crea o actualiza una regla de alarma y la devuelve guardada.

        Si la regla lleva «id», se actualiza esa; si no, se crea una nueva.
        """
        return self._pedir("POST", "/alarm/rule", json=regla)

    # --- Usuario conectado y paneles -----------------------------------------

    def usuario_conectado(self) -> dict:
        """Devuelve el usuario de la clave de API, con su tenant."""
        return self._pedir("GET", "/auth/user")

    def buscar_panel(self, titulo: str) -> dict | None:
        """Busca un panel por su título exacto.

        Returns:
            Su identificador, p. ej., {"entityType": "DASHBOARD", "id": "…"},
            o None si no existe.
        """
        paneles = self._pedir(
            "GET",
            "/tenant/dashboards",
            params={"pageSize": 100, "page": 0, "textSearch": titulo},
        )["data"]
        for panel in paneles:
            if panel["title"] == titulo:
                return panel["id"]
        return None

    # --- Roles, grupos y usuarios --------------------------------------------

    def buscar_rol(self, nombre: str) -> dict | None:
        """Busca un rol genérico por su nombre; None si no existe."""
        roles = self._pedir(
            "GET",
            "/roles",
            params={
                "pageSize": 100, "page": 0, "type": "GENERIC",
                "textSearch": nombre,
            },
        )["data"]
        return next((rol for rol in roles if rol["name"] == nombre), None)

    def guardar_rol(self, rol: dict) -> dict:
        """Crea o actualiza un rol y lo devuelve guardado."""
        return self._pedir("POST", "/role", json=rol)

    def buscar_grupo_usuarios(
        self, id_tenant: str, nombre: str,
    ) -> dict | None:
        """Busca un grupo de usuarios del tenant; None si no existe."""
        return self._buscar(
            f"/entityGroup/TENANT/{id_tenant}/USER/{quote(nombre, safe='')}",
            {},
        )

    def crear_grupo_usuarios(self, nombre: str, descripcion: str) -> dict:
        """Crea un grupo de usuarios del tenant y lo devuelve."""
        return self._pedir(
            "POST",
            "/entityGroup",
            json={
                "name": nombre,
                "type": "USER",
                "additionalInfo": {"description": descripcion},
            },
        )

    def permisos_grupo(self, id_grupo: str) -> list[dict]:
        """Devuelve los roles que tiene un grupo de usuarios."""
        return self._pedir("GET", f"/userGroup/{id_grupo}/groupPermissions")

    def dar_rol_a_grupo(self, id_grupo: dict, id_rol: dict) -> dict:
        """Da un rol genérico a un grupo de usuarios."""
        return self._pedir(
            "POST",
            "/groupPermission",
            json={"userGroupId": id_grupo, "roleId": id_rol},
        )

    def quitar_permiso_grupo(self, id_permiso: str) -> None:
        """Quita un rol a un grupo de usuarios (borra ese permiso)."""
        self._pedir("DELETE", f"/groupPermission/{id_permiso}")

    def buscar_usuario(self, correo: str) -> dict | None:
        """Busca un usuario por su correo y lo devuelve completo."""
        usuarios = self._pedir(
            "GET",
            "/users/info",
            params={"pageSize": 100, "page": 0, "textSearch": correo},
        )["data"]
        for usuario in usuarios:
            if usuario["email"].lower() == correo.lower():
                return self._pedir("GET", f"/user/{usuario['id']['id']}")
        return None

    def guardar_usuario(self, usuario: dict, id_grupo: str) -> dict:
        """Crea o actualiza un usuario dentro de un grupo.

        No manda el correo de activación: la contraseña se pone con el
        enlace de activar_usuario.
        """
        return self._pedir(
            "POST",
            "/user",
            params={"sendActivationMail": "false", "entityGroupId": id_grupo},
            json=usuario,
        )

    def enlace_activacion(self, id_usuario: str) -> str | None:
        """Devuelve el enlace para que el usuario ponga su contraseña.

        Returns:
            El enlace, o None si el usuario ya está activado.
        """
        try:
            respuesta = self._sesion.get(
                f"{self._url}/api/user/{id_usuario}/activationLink",
                timeout=TIEMPO_MAXIMO_ESPERA_S,
            )
            respuesta.raise_for_status()
        except requests.HTTPError:
            return None
        return respuesta.text

    # --- Avisos --------------------------------------------------------------

    def elementos_avisos(self, tipo: str) -> list[dict]:
        """Devuelve los destinatarios, plantillas o reglas de los avisos.

        Args:
            tipo: «targets», «templates» o «rules».
        """
        return self._pedir(
            "GET",
            f"/notification/{tipo}",
            params={"pageSize": 100, "page": 0},
        )["data"]

    def guardar_elemento_avisos(self, tipo: str, elemento: dict) -> dict:
        """Crea o actualiza un destinatario, plantilla o regla de avisos.

        Args:
            tipo: «target», «template» o «rule».
            elemento: lo que se guarda; con «id» se actualiza.
        """
        return self._pedir("POST", f"/notification/{tipo}", json=elemento)

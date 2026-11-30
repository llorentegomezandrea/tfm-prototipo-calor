"""
Cliente de la API REST de ThingsBoard.

Hace las peticiones a ThingsBoard que necesita el programa de
configuración, con la clave de API del administrador del tenant. Contiene:

- La lectura de la dirección y la clave del archivo .env.
- La búsqueda de dispositivos y activos por su nombre.
- La creación de perfiles de activo, activos y relaciones.
- El guardado de atributos de servidor.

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

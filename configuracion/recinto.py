"""
Configuración del recinto.

Contiene:

- La ubicación del recinto Iberdrola Music y su zona horaria.
- Las ocho zonas en las que se divide, con su número de cámaras.
- La superficie del área de medida de cada cámara.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

from dataclasses import dataclass

from configuracion.camaras import DENSIDAD_ALTA, MAXIMO_PERSONAS_CAMARA

__author__ = "Andrea Llorente Gómez"


# =============================================================================
# Ubicación
# =============================================================================

# Centro del recinto Iberdrola Music (Villaverde, Madrid), tomado de
# Google Maps. Se usa para descargar los datos meteorológicos.
LATITUD_RECINTO: float = 40.330207
LONGITUD_RECINTO: float = -3.711521

# Zona horaria del recinto. Las horas del prototipo van en hora local.
ZONA_HORARIA: str = "Europe/Madrid"


# =============================================================================
# Zonas (apartado 4.2.1, Tabla 5)
# =============================================================================

@dataclass(frozen=True)
class Zona:
    """Zona del recinto, con su estación WBGT y sus cámaras.

    Atributos:
        numero: número de la zona, del 1 al 8, como en la Tabla 5.
        nombre: nombre de la zona, como en la Tabla 5.
        numero_camaras: número de cámaras de la zona.
    """

    numero: int
    nombre: str
    numero_camaras: int

    @property
    def codigo(self) -> str:
        """Código corto de la zona, de «Z1» a «Z8»."""
        return f"Z{self.numero}"


ZONAS: tuple[Zona, ...] = (
    Zona(1, "Escenario 1 Region of Madrid", 5),
    Zona(2, "Escenario 2 Orange", 3),
    Zona(3, "The Loop Iberdrola", 2),
    Zona(4, "Escenarios 4 y 5 Mahou", 2),
    Zona(5, "Restauración", 2),
    Zona(6, "Zona central", 2),
    Zona(7, "VIP y The Club", 1),
    Zona(8, "Accesos", 3),
)


# =============================================================================
# Área de medida de las cámaras (apartado 4.2.1 y Anexo B)
# =============================================================================

# Superficie máxima del área de medida de cada cámara, en m², según la
# ecuación (B.3): 500 personas ÷ 3 personas/m² = 166,67 m². Se calcula y
# no se escribe redondeada, porque con 166,7 m² las 500 personas darían
# 2,9994 personas/m² y la densidad alta no se alcanzaría nunca.
SUPERFICIE_AREA_MEDIDA_M2: float = MAXIMO_PERSONAS_CAMARA / DENSIDAD_ALTA

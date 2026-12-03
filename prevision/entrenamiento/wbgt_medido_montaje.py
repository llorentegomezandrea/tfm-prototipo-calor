"""
WBGT medido por las estaciones durante los días de montaje.

Las estaciones WBGT se instalan al empezar el montaje y miden antes de que
abra el festival (apartado 4.2.4.2 del TFM). En el prototipo esas medidas
se simulan con el mismo código que el programa de simulación: el tiempo
real de esos días de Open-Meteo, el modelo de Liljegren y la variación de
cada sensor. Contiene:

- Los instantes de medida del montaje, cada 10 minutos.
- La simulación de las medidas de las ocho estaciones.
- El WBGT de cada medida, con la ecuación (1).

Ejemplo: del 28/06/2026 a las 00:00 al 07/07/2026 a las 23:50 son 1.440
instantes, y con 8 estaciones, 11.520 medidas.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import logging
from datetime import datetime, time
from zoneinfo import ZoneInfo

from configuracion.dispositivos import INTERVALO_ESTACIONES
from configuracion.escenario import FECHA_INICIO, FECHA_INICIO_MONTAJE
from configuracion.recinto import ZONA_HORARIA
from prevision.entrenamiento.wbgt_medido_por_hora import MedidaWbgt
from simulacion.datos_meteorologicos.descarga_open_meteo import (
    obtener_datos_horarios_montaje,
)
from simulacion.datos_meteorologicos.preparacion_datos_meteorologicos import (
    preparar_datos_meteorologicos,
)
from simulacion.estaciones_wbgt.calculo_temperaturas_liljegren import (
    calcular_temperaturas_todos_los_instantes,
)
from simulacion.estaciones_wbgt.calculo_wbgt_ecuacion_1 import (
    calcular_wbgt_ecuacion_1,
)
from simulacion.estaciones_wbgt.medidas_estaciones_wbgt import (
    generar_medidas_estaciones,
)
from simulacion.herramientas_tiempo.generacion_instantes import (
    generar_instantes,
)

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger(__name__)


# =============================================================================
# Instantes del montaje
# =============================================================================

def instantes_del_montaje() -> list[datetime]:
    """Genera los instantes de medida del montaje, en hora de Madrid.

    Van desde las 00:00 del primer día de montaje hasta la última medida
    antes de las 00:00 del primer día del festival, cada 10 minutos.
    """
    zona = ZoneInfo(ZONA_HORARIA)
    inicio = datetime.combine(FECHA_INICIO_MONTAJE, time(0, 0), zona)
    fin = datetime.combine(FECHA_INICIO, time(0, 0), zona)
    return generar_instantes(
        inicio, fin - INTERVALO_ESTACIONES, INTERVALO_ESTACIONES,
    )


# =============================================================================
# Medidas del montaje
# =============================================================================

def simular_wbgt_montaje(forzar_descarga: bool = False) -> list[MedidaWbgt]:
    """Simula el WBGT que miden las estaciones durante el montaje.

    Args:
        forzar_descarga: si es True, vuelve a descargar los datos de
            Open-Meteo aunque exista la copia local.

    Returns:
        El WBGT de cada medida de cada estación.
    """
    datos_horarios = obtener_datos_horarios_montaje(forzar_descarga)
    datos = preparar_datos_meteorologicos(
        datos_horarios, instantes_del_montaje(),
    )
    temperaturas = calcular_temperaturas_todos_los_instantes(datos)
    medidas = generar_medidas_estaciones(datos, temperaturas)

    medidas_wbgt = [
        MedidaWbgt(
            codigo_zona=medida.zona.codigo,
            hora=medida.hora,
            wbgt_c=calcular_wbgt_ecuacion_1(
                medida.temperatura_humeda_natural_c,
                medida.temperatura_globo_c,
                medida.temperatura_aire_c,
            ),
        )
        for medida in medidas
    ]
    registro.info(
        "WBGT simulado del montaje: %d medidas", len(medidas_wbgt),
    )
    return medidas_wbgt

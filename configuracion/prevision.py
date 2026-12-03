"""
Configuración del programa de previsión (versión 2).

Contiene:

- Los umbrales y niveles de la Tabla 3, para calcular el nivel previsto
  igual que el campo calculado de ThingsBoard.
- La corrección de cada hora con lo medido.
- La hora del reentrenamiento de cada noche.
- Los límites para descartar horas con valores erróneos y para detectar
  fallos.
- Los temas MQTT de la previsión y el nombre del programa ante Mosquitto.

Los valores que el TFM deja para ajustar «con los datos del propio
recinto» son supuestos del prototipo y se explican junto a cada uno.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

from datetime import time, timedelta

__author__ = "Andrea Llorente Gómez"


# =============================================================================
# Nivel de alerta (apartado 4.1.2, Tabla 3)
# =============================================================================

# Umbrales del WBGT, en °C, que separan los cuatro niveles. Cada umbral
# pertenece ya al nivel superior: 28,0 °C es naranja. Son los mismos que
# los del campo calculado «Nivel de alerta actual» de ThingsBoard.
UMBRALES_WBGT_C: tuple[float, ...] = (25.0, 28.0, 31.0)

# Nombres de los niveles, en orden. Su posición es el código del nivel
# (0 verde, 1 amarillo, 2 naranja, 3 rojo), como «nivel_codigo».
NIVELES: tuple[str, ...] = ("Verde", "Amarillo", "Naranja", "Rojo")

# Decimales del WBGT antes de compararlo con los umbrales, como en
# ThingsBoard.
DECIMALES_WBGT: int = 2


# =============================================================================
# Previsión
# =============================================================================

# Horas que se prevén por delante (apartado 4.1.1).
HORAS_PREVISION: int = 24

# La densidad prevista de una hora es la más alta de los instantes de esa
# hora, cada 10 minutos (lado prudente).
INTERVALO_DENSIDAD: timedelta = timedelta(minutes=10)


# =============================================================================
# Corrección con lo medido (apartado 4.2.4.2)
# =============================================================================

# Parte de la diferencia entre lo medido y lo previsto que se suma a cada
# una de las horas siguientes: toda a la primera, la mitad a la segunda y
# nada después. Es el ejemplo del TFM (1 °C, 0,5 °C y nada). Schuhen et
# al. (2020) vieron que esta corrección mejora sobre todo las horas
# próximas y deja de aportar a partir de unas cinco horas; los valores
# exactos son un supuesto que se ajusta con los datos.
FACTORES_CORRECCION: tuple[float, ...] = (1.0, 0.5)


# =============================================================================
# Reentrenamiento de cada noche (apartado 4.2.4.2)
# =============================================================================

# Las jornadas cierran entre la 01:10 y las 02:25. A las 05:00 ya están
# guardadas todas las parejas del día y aún no ha vuelto el personal de
# producción. El TFM solo dice «cada noche»: cualquier hora de 03:00 a
# 08:00 serviría igual.
HORA_REENTRENAMIENTO: time = time(5, 0)


# =============================================================================
# Valores erróneos y detección de fallos (apartado 4.2.4.2)
# =============================================================================

# Una hora cuyo WBGT medio queda fuera de este rango se considera un valor
# imposible (fallo del sensor) y no se usa ni para aprender ni para
# corregir. Es un filtro amplio: el WBGT de julio en Madrid va de unos 15
# a 33 °C. En un sistema real se usaría el rango que da el fabricante.
WBGT_MINIMO_VALIDO_C: float = 0.0
WBGT_MAXIMO_VALIDO_C: float = 50.0

# Diferencia, en °C, a partir de la cual se considera que lo medido «se
# aleja» de lo previsto. El modelo inicial se equivoca de media 1,15 °C
# (RMSE); con errores repartidos de forma normal, unas 95 de cada 100
# horas quedan por debajo de unas dos veces ese valor. El TFM dice que se
# ajusta con los datos; este es el supuesto del prototipo.
UMBRAL_DESVIACION_C: float = 2.0


# =============================================================================
# MQTT
# =============================================================================

# Tema en el que se publica la previsión de cada zona, p. ej.,
# «prevision/zonas/Z1».
TEMA_PREVISION: str = "prevision/zonas/{zona}"

# Nombre con el que el programa de previsión se identifica ante Mosquitto.
ID_CLIENTE_MQTT_PREVISION: str = "prevision-tfm-calor"

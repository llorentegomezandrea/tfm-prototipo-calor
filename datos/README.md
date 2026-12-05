# Datos del prototipo

Archivos de datos que usan el simulador y el programa de previsión. Se
guardan en el repositorio para que cada ejecución dé siempre los mismos
resultados. Las carpetas `parejas_prevision/` y `modelos_prevision/` no se
guardan: las crea el programa de previsión cada vez que se ejecuta.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del riesgo
por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez. Máster Universitario en Industria 4.0, UNIR, 2026.

## `open_meteo_mad_cool_2026.json`

Tiempo horario en el recinto Iberdrola Music (latitud 40,330207, longitud
−3,711521), del 7 al 12 de julio de 2026, tal como lo devuelve la API de datos
históricos de Open-Meteo (`https://archive-api.open-meteo.com/v1/archive`), con
las horas en UTC. Lo crea `simulacion/datos_meteorologicos/descarga_open_meteo.py`.

Variables: temperatura a 2 m, humedad relativa a 2 m, viento a 10 m (m/s),
radiación de onda corta (media de la hora anterior) y presión en superficie.

## `horario_actuaciones_mad_cool_2026.csv`

Horario de los conciertos del Mad Cool de 2026, una fila por concierto:

| Columna | Contenido |
|---|---|
| `dia` | Día de la jornada del festival (AAAA-MM-DD), aunque el concierto acabe de madrugada |
| `escenario` | Número del escenario: 1 Region of Madrid, 2 Orange, 3 The Loop Iberdrola, 4 Mahou Cinco Estrellas, 5 Mahou Reserva |
| `artista` | Nombre del artista |
| `inicio` | Hora de inicio (HH:MM) |
| `fin` | Hora de fin (HH:MM) |

Fuente: los cuadros de horarios que publicó el festival en su cuenta oficial
de Instagram (@madcoolfestival) cada día del festival, del 8 al 11 de julio
de 2026. Las horas de inicio son las que aparecen en cada cuadro. Las horas de
fin se han leído de la longitud de cada concierto en el cuadro, redondeadas a
5 minutos, porque el festival no las publica escritas.

El simulador calcula con este horario la densidad de público esperada en cada
zona (`simulacion/camaras/calculo_densidad_esperada.py`, con los supuestos de
`configuracion/camaras.py`). Llenan la parte delantera de su escenario, con
3,5 personas/m², los cabezas de cartel (Foo Fighters, Lorde, Florence + The
Machine, Twenty One Pilots y Nick Cave & The Bad Seeds) y los conciertos de
los dos escenarios principales que empiezan entre las 21:30 y las 00:30, como
Moby, Zara Larsson, Kings Of Leon o Kasabian.

## `open_meteo_montaje_mad_cool_2026.json`

Igual que `open_meteo_mad_cool_2026.json`, pero de los 10 días de montaje
anteriores al festival (del 28 de junio al 7 de julio de 2026, con un día de
margen por cada lado). Con él se simula el WBGT que miden las estaciones
durante el montaje, para entrenar el primer modelo de previsión. Lo crea
`simulacion/datos_meteorologicos/descarga_open_meteo.py`.

## `previsiones_dia_anterior_mad_cool_2026.json`

Previsión horaria de Open-Meteo hecha el día anterior a cada hora (24 horas
antes), del 28 de junio al 13 de julio de 2026, tal como la devuelve la API de
previsiones anteriores (`https://previous-runs-api.open-meteo.com/v1/forecast`,
variables terminadas en `_previous_day1`), con las horas en UTC. Es la
previsión que usa el modo escenario en lugar de la de AEMET, que no guarda sus
previsiones antiguas. Lo crea
`prevision/datos_prevision/descarga_previsiones_dia_anterior.py`.

Variables: temperatura a 2 m, humedad relativa a 2 m, viento a 10 m (m/s) y
radiación de onda corta (media de la hora anterior).

## `parejas_prevision/` (no se guarda en el repositorio)

Un archivo CSV por zona (`parejas_z1.csv` … `parejas_z8.csv`) con las parejas
con las que aprende su modelo: la previsión de cada hora y el WBGT medido en
esa hora (media de las medidas de la hora que termina a esa hora).

| Columna | Contenido |
|---|---|
| `hora` | Hora de la pareja, en hora de Madrid (DD/MM/AAAA HH:MM) |
| `temperatura` | Temperatura prevista, en °C |
| `humedad` | Humedad relativa prevista, en % |
| `viento` | Velocidad del viento prevista a 10 m, en m/s |
| `radiacion` | Radiación solar prevista, en W/m² |
| `wbgt_medido` | WBGT medio medido en la hora, en °C |
| `origen` | `montaje` o `festival` |

## `modelos_prevision/` (no se guarda en el repositorio)

Un archivo JSON por zona (`modelo_z1.json` … `modelo_z8.json`) con su modelo
de regresión: el término independiente, el coeficiente de cada variable, el
número de parejas, la hora de la última pareja usada y el error en esas
parejas (error medio absoluto y RMSE, en °C).

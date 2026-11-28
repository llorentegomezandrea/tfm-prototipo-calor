# Datos del prototipo

Archivos de datos que usa el simulador. Se guardan en el repositorio para
que cada ejecución dé siempre los mismos resultados.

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

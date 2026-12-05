# Prototipo del TFM: gestión del riesgo por estrés térmico en festivales

Prototipo software del Trabajo Fin de Máster **«Diseño de una arquitectura IoT
para la gestión del riesgo por estrés térmico en festivales al aire libre»**.

- **Autora:** Andrea Llorente Gómez
- **Máster:** Máster Universitario en Industria 4.0, Universidad Internacional de La Rioja (UNIR)
- **Curso:** 2026-2027

## Qué hace

El prototipo calcula el nivel de alerta por estrés térmico de cada zona del
recinto Iberdrola Music (Madrid), actual y previsto para las 24 horas
siguientes, y genera los avisos para el director del Plan de Actuación en
Emergencias. Reproduce la parte del sistema que procesa los datos y gestiona
los avisos (apartados 4.2.4 y 4.2.5 del TFM). Las estaciones WBGT y las
cámaras se sustituyen por un programa de simulación (apartado 4.3.1).

## Componentes

- **Programa de simulación** (Python): genera las medidas de las 8 estaciones
  WBGT y de las 20 cámaras y las publica en el broker MQTT.
- **Programa de previsión** (Python): calcula el WBGT y el nivel previstos de
  cada zona con un modelo de regresión por zona, que aprende con la previsión
  y el WBGT medido de cada hora (versión 2).
- **Eclipse Mosquitto**: broker MQTT que recibe las medidas.
- **ThingsBoard 4.4**: plataforma IoT que calcula el nivel de alerta, genera
  los avisos y muestra el panel del director.

Mosquitto y ThingsBoard se ejecutan en contenedores de Docker.

## Versiones

| Versión | Contenido | Apartado del TFM |
|---|---|---|
| v1 | Nivel de alerta actual: programa de simulación y campos calculados | 4.3.2 |
| v2 | Nivel de alerta previsto: programa de previsión | 4.3.3 |
| v3 | Alarmas con histéresis, usuarios del festival y avisos al director y al técnico | 4.3.4 |

## Requisitos

- Python 3.14
- Docker Desktop

## Instalación

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```
## Programa de previsión (versión 2)

Antes del festival, el primer modelo de cada zona se entrena con los días de
montaje (apartado 4.2.4.2 del TFM):

```bash
python -m prevision.entrenar_modelo_inicial
```

Usa la previsión de Open-Meteo hecha el día anterior a cada hora y el WBGT que
miden las estaciones en el montaje, simulado con el mismo código que el
programa de simulación. Guarda las parejas de cada zona en
`datos/parejas_prevision/` y su modelo en `datos/modelos_prevision/` (ver
`datos/README.md`).

Durante el festival, el programa de previsión se ejecuta a la vez que la
simulación, en otra terminal. Escucha en Mosquitto las medidas de las
estaciones y, con cada hora en punto, guarda la pareja de esa hora, corrige la
previsión con lo medido, prevé el WBGT, la densidad y el nivel de las 24 horas
siguientes y los publica en Mosquitto (tema `prevision/zonas/Z1` …
`prevision/zonas/Z8`). A las 05:00 vuelve a entrenar el modelo de cada zona
con todas las parejas.

```bash
# Terminal 1 (después de entrenar el modelo inicial)
python -m prevision.ejecutar_prevision
# Terminal 2
python -m simulacion.ejecutar_simulacion --velocidad 30
```

Los valores del programa (corrección, hora del reentrenamiento, umbral de los
fallos…) están en `configuracion/prevision.py`, explicados uno a uno. Todo lo
previsto se guarda en `registros/previsiones_emitidas_<fecha>.csv`, para
medir después el error de la previsión.

### Resultados de la previsión

Después de una simulación completa, este programa compara lo previsto con lo
medido (apartado 4.3.5 del TFM). Por defecto usa el registro más reciente:

```bash
python -m prevision.analizar_resultados_prevision
```

Compara tres métodos: la previsión con la corrección de cada hora, la fórmula
sola y la persistencia («seguirá igual que ahora»), la previsión más simple.
Guarda en `resultados/<nombre del registro>/` las tablas en CSV (con punto y
coma y coma decimal, para Excel) y siete gráficos en PNG, cada uno con su
título. Cinco son generales (las ocho zonas juntas) y dos son por zona:

| Gráfico | Qué enseña |
|---|---|
| `error_segun_antelacion.png` | Error medio según las horas de antelación, con y sin corrección |
| `acierto_nivel_segun_antelacion.png` | Horas con el nivel por calor acertado, de los tres métodos |
| `sesgo_por_hora_del_dia.png` | En qué horas del día la fórmula se pasa o se queda corta |
| `error_por_dia_del_modelo.png` | Error del modelo de cada día, tras cada reentrenamiento (barras agrupadas) |
| `matriz_confusion_niveles.png` | Matriz de confusión de los niveles a 1 h y a 24 h: aciertos, falsas alarmas y avisos que faltan |
| `medido_y_previsto_z1.png` | WBGT medido y previsto 1 h y 24 h antes en una zona (por defecto Z1; otra con `--zona Z5`) |
| `medido_y_previsto_por_zona.png` | Lo mismo para las ocho zonas, en gráficos pequeños con la misma escala |

El nivel que se compara es solo el del calor, porque el CSV no guarda la
densidad medida.

## Alarmas, usuarios y avisos (versión 3)

Se configuran en ThingsBoard con tres programas, por la API REST, en este
orden (más detalle en `thingsboard/README.md`):

```bash
python -m thingsboard.configuracion_alarmas   # reglas de alarma
python -m thingsboard.configuracion_usuarios  # director y técnico
python -m thingsboard.configuracion_avisos    # avisos en la campana
```

- **Alarmas.** Tres por zona, una por umbral (amarillo, naranja y rojo),
  que se apagan con 0,5 °C de margen (histéresis); «Previsión menos fiable»
  en el activo «Recinto»; «Posible fallo de estación» en cada zona; y
  «Dato no válido» y «Equipo sin datos» en cada equipo de las estaciones.
- **Usuarios.** El director del PAE, con su panel, y el técnico de
  mantenimiento, sin panel, cada uno en su grupo y con un rol que solo
  tiene los permisos que necesita. Sus correos van en el `.env` (ver
  `.env.example`).
- **Avisos.** Al director, las alarmas del nivel y «Previsión menos
  fiable»; al técnico, las de los equipos.

Para probar los tres avisos al técnico (apartado 4.2.4.2), el simulador
puede simular tres fallos, cada uno con sus horas:

| Fallo | Opciones | Qué hace |
|---|---|---|
| Estación que se aleja de las demás | `--fallo-estacion Z3 --fallo-desde … [--fallo-hasta …]` | La THN de esa estación sube 4 °C (mecha seca del termómetro húmedo) |
| Dato no válido | `--dato-no-valido Z5 --dato-no-valido-en …` | Ese sensor de temperatura húmeda natural envía 120 °C en ese instante |
| Equipo sin datos | `--equipo-sin-datos Z6-TG --sin-datos-desde … --sin-datos-hasta …` | Ese equipo no envía nada en ese rato |

```bash
python -m thingsboard.configuracion_zonas --velocidad 30
python -m simulacion.ejecutar_simulacion --velocidad 30 \
    --fallo-estacion Z3 --fallo-desde "2026-07-09 15:00" \
    --fallo-hasta "2026-07-09 17:00" \
    --dato-no-valido Z5 --dato-no-valido-en "2026-07-09 20:00" \
    --equipo-sin-datos Z6-TG --sin-datos-desde "2026-07-09 21:00" \
    --sin-datos-hasta "2026-07-09 22:30"
```

El primer comando ajusta el tiempo de inactividad a la velocidad de la
simulación, porque ThingsBoard lo cuenta en hora real (ver
`thingsboard/README.md`).

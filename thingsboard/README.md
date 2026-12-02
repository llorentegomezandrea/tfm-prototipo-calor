# Configuración de ThingsBoard

Configuración de la plataforma ThingsBoard 4.4 del prototipo. Lo que se
configura en la interfaz web se describe aquí para poder repetirlo, y el código
que se pega en ThingsBoard se guarda en las subcarpetas.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del riesgo
por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez. Máster Universitario en Industria 4.0, UNIR, 2026.

Todo se configura con el administrador del tenant «Promotor festival».

## Conversor de subida

**Integrations → Data converters**

| Campo | Valor |
|---|---|
| Converter type | Uplink |
| Integration type | MQTT |
| Name | Conversor de subida de las estaciones y las cámaras |
| Main decoding configuration | TBEL, con el código de `conversores/conversor_subida_estaciones_y_camaras.tbel` |
| Update only keys list | `zona`, `devEui` (atributos que no cambian) |

Lo que devuelve para cada mensaje:

| Dispositivo | Tipo (perfil) | Telemetría |
|---|---|---|
| `Zn-THN` | Sensor de temperatura húmeda natural | `temperatura_humeda_natural`, `tension_bateria` |
| `Zn-TG` | Sensor de temperatura de globo | `temperatura_globo`, `tension_bateria` |
| `Zn-ATM` | Equipo meteorológico | `temperatura_aire`, `humedad_relativa`, `velocidad_viento`, `radiacion_solar`, `tension_bateria` |
| `Zn-CAMk` | Cámara | `personas` |

Todos llevan el atributo `zona` (de `Z1` a `Z8`), y los equipos de las
estaciones, también `devEui`. La telemetría se guarda con la hora del mensaje
(campo `time`), no con la hora de llegada.

## Integración MQTT

**Integrations → Integrations**

| Campo | Valor |
|---|---|
| Integration type | MQTT |
| Name | Integración MQTT de las estaciones y las cámaras |
| Enable integration | Sí |
| Allow create devices or assets | Sí (crea cada dispositivo con su primer mensaje) |
| Uplink data converter | Conversor de subida de las estaciones y las cámaras |
| Downlink data converter | Ninguno |
| Host | `mosquitto` (nombre del servicio en la red interna de Docker) |
| Port | `1883` (puerto dentro de la red de Docker; en el Mac es el 1884) |
| Credentials type | Anonymous (solo en el prototipo) |
| Topic filters | `application/+/device/+/event/up` (QoS 1) y `camaras/+/recuento` (QoS 1) |
| Client ID | `thingsboard-integracion` |
| Clean session | No (Mosquitto guarda los mensajes si ThingsBoard está parado) |

## Zonas

Las crea el programa `configuracion_zonas.py`, con la API REST de
ThingsBoard y la clave de API del archivo `.env` de la raíz:

```
python -m thingsboard.configuracion_zonas
```

| Elemento | Valor |
|---|---|
| Perfil de activo | `Zona` |
| Activos | `Z1` a `Z8`, con el nombre de la zona como etiqueta |
| Relaciones | `Contains`, de cada zona a sus 3 equipos de estación y sus cámaras (44 en total) |
| Atributo de servidor de cada cámara | `superficie_area_medida_m2` = 166,6 (500/3 redondeado hacia abajo, para que 500 personas den 3,0012 personas/m²) |
| Atributo de servidor de cada equipo de estación | `inactivityTimeout` = 1 800 000 ms (30 minutos) |

## Campos calculados

Los de la zona se configuran en **Devices & assets → Asset profiles → Zona →
Calculated fields**, así que sirven para las ocho zonas, y el de las cámaras
en el perfil de dispositivo «Cámara». Se encadenan: el de cada cámara
alimenta la densidad de la zona, los dos primeros de la zona guardan sus
valores en ella y el del nivel los usa.

### 1. Temperaturas de la zona

| Campo | Valor |
|---|---|
| Type | Related entities aggregation |
| Relation direction / Relation type | Down to child / `Contains` |
| Argumentos (Latest telemetry, valor por defecto −100) | `thn` ← `temperatura_humeda_natural`; `tg` ← `temperatura_globo`; `ta` ← `temperatura_aire` |
| Métricas (Maximum, sin filtro, Value source: Key) | `temperatura_humeda_natural` ← `thn`; `temperatura_globo` ← `tg`; `temperatura_aire` ← `ta` |
| Deduplication interval | 10 s (el mínimo) |
| Output | Time series, 2 decimales, Use latest timestamp activado |
| Strategy | Process right away, con las cuatro opciones activadas (también Send to Calculated fields) |

El valor por defecto es obligatorio. Se usa en los dispositivos que no
tienen la clave (por ejemplo, las cámaras no tienen `temperatura_globo`).
Con −100 °C nunca gana al máximo, y como cada zona tiene un solo equipo de
cada tipo, el máximo es el valor de ese equipo.

### 2. Densidad de la zona

La densidad se calcula en dos pasos, como en el apartado 4.2.4.2: primero
la de cada cámara y después la zona toma la más alta.

**2a. Densidad de la cámara**, en **Device profiles → Cámara → Calculated
fields**:

| Campo | Valor |
|---|---|
| Type | Script |
| Argumentos (entidad actual) | `personas` ← telemetría `personas` (Latest telemetry, por defecto 0); `superficie` ← atributo de servidor `superficie_area_medida_m2` (Attribute, por defecto 166.6) |
| Script | TBEL, con el código de `campos_calculados/densidad_camara.tbel` |
| Output | Time series, sin decimales fijados, Use latest timestamp desactivado (la hora la pone el script) |
| Strategy | Process right away, con las cuatro opciones activadas |

El script guarda `densidad` con la hora del recuento. Si se usara Use latest
timestamp, se guardaría con la hora del atributo de la superficie, que es la
del día en que se guardó, y no con la del recuento.

Prueba (Test script function): personas 500 a las 20:30 del 9 de julio y
superficie 166,6 dan 3,0012 personas/m² con la hora de las 20:30.

**2b. Densidad de la zona**, en el perfil Zona:

| Campo | Valor |
|---|---|
| Type | Related entities aggregation |
| Relation direction / Relation type | Down to child / `Contains` |
| Argumento | `densidad` ← telemetría `densidad` (Latest telemetry, por defecto 0) |
| Métrica | `densidad_maxima`: Maximum, sin filtro, Value source: Key, argumento `densidad` |
| Deduplication interval | 10 s |
| Output | Time series, 4 decimales, Use latest timestamp activado |
| Strategy | Process right away, con las cuatro opciones activadas |

El valor por defecto 0 es para los equipos de la estación, que no tienen
densidad. Con 4 decimales, 2,996 personas/m² no se guarda como 3 y no cuenta
como densidad alta. Sin decimales fijados, una zona sin público mostraba
4,9 × 10⁻³²⁴ (el valor inicial del máximo en ThingsBoard) en vez de 0.

### 3. Nivel de alerta actual

| Campo | Valor |
|---|---|
| Type | Script |
| Argumentos (Time series rolling, entidad actual, ventana de 1 hora) | `thn` ← `temperatura_humeda_natural`; `tg` ← `temperatura_globo`; `ta` ← `temperatura_aire` |
| Argumento (Latest telemetry, entidad actual, valor por defecto 0) | `densidad` ← `densidad_maxima` |
| Script | TBEL, con el código de `campos_calculados/nivel_alerta_actual.tbel` |
| Output | Time series (la hora la pone el script) |
| Strategy | Process right away |

Prueba del script (Test script function), con siete medidas del 9 de julio
de 14:00 a 15:00: THN de 20,10 a 20,74 °C, TG de 51,0 a 53,36 °C y TA de
33,6 a 35,1 °C. Resultado: 6 medidas en la media (la de las 14:00 queda
fuera), `wbgt` 28,7, `wbgt_media_hora` 28,38 y `nivel_actual` Naranja con
densidad 2,5; Rojo con densidad 3,2.

Guarda en la zona `wbgt`, `wbgt_media_hora`, `medidas_media_hora`,
`densidad_alta` y `nivel_actual` (Verde, Amarillo, Naranja o Rojo).

### Limitaciones de los campos calculados en el prototipo

- Los dos primeros campos se ejecutan como mucho cada 10 segundos reales.
  Calculan en cuanto llega el primer dato y vuelven a calcular 10 segundos
  después con todos. Para que esa segunda vuelta llegue antes del siguiente
  instante de las estaciones, el simulador se ejecuta con
  `--velocidad 30` o menos (10 minutos simulados = 20 segundos reales).
- Un campo con Use latest timestamp que tiene un atributo como argumento
  guarda sus resultados con la hora del atributo, si es más reciente que la
  telemetría. Por eso la densidad de cada cámara la calcula un script que
  pone la hora del recuento.
- ThingsBoard no sustituye un dato por otro más antiguo. Si se vuelve a
  enviar un periodo anterior al último enviado, los campos calculados no
  lo tienen en cuenta. Cada prueba se hace con un periodo posterior al de
  la anterior.

## Comprobación

Con el simulador:

```
python -m simulacion.ejecutar_simulacion --velocidad 600 --desde "2026-07-08 22:00" --hasta "2026-07-08 22:10"
```

Resultado del 28/11/2026: 268 mensajes procesados, 0 errores y 44 dispositivos
creados (24 equipos de estación y 20 cámaras).

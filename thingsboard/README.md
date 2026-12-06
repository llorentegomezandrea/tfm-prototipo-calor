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
| Activo `Zn` (versión 2) | Zona | Ver la tabla siguiente |
| Activo `Recinto` (versión 3) | Recinto | `prevision_menos_fiable`, con la hora del cálculo |

La previsión de cada zona (tema `prevision/zonas/Zn`, del programa de previsión)
se guarda en el activo de la zona, que ya existe (`assetName` y `assetType` en
lugar de `deviceName` y `deviceType`):

| Hora con la que se guarda | Telemetría |
|---|---|
| La del cálculo (cada hora en punto) | `peor_nivel_previsto` (código de 0 a 3) y `peor_nivel_previsto_texto` (p. ej., «Naranja 23:00»), el peor nivel de las 24 horas siguientes; `prevision_menos_fiable`; `posible_fallo_estacion`; `diferencia_medido_previsto` (si se pudo medir); `niveles_previstos_24h`, el nivel de cada una de las 24 horas siguientes con una letra por hora (p. ej., «AANNNAAVVV…»; letras y no cifras porque ThingsBoard guardaría un texto de solo cifras como número) |
| La de cada una de las 24 horas siguientes | `wbgt_previsto`, `nivel_previsto_codigo`, `densidad_prevista` |

Cada hora se vuelven a escribir las 24 horas siguientes, así que en cada hora
pasada queda lo que se previó una hora antes, y por delante, la última
previsión.

Desde la versión 3, cada mensaje de la previsión devuelve dos resultados:
el de la zona y el del activo `Recinto`, con `prevision_menos_fiable`. Ese
aviso es igual en las ocho zonas, porque se calcula con todas, así que en el
recinto queda un solo valor por hora y su alarma salta una sola vez.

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
| Topic filters | `application/+/device/+/event/up` (QoS 1), `camaras/+/recuento` (QoS 1) y `prevision/zonas/+` (QoS 1, versión 2) |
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
| Atributos de servidor de cada zona | `contorno_plano`: su contorno sobre el plano del panel; `etiqueta_x` y `etiqueta_y`: el punto de su etiqueta (de `configuracion/plano_recinto.py`) |
| Atributo de servidor de cada cámara | `superficie_area_medida_m2` = 166,6 (500/3 redondeado hacia abajo, para que 500 personas den 3,0012 personas/m²) |
| Atributo de servidor de cada equipo de estación | `inactivityTimeout` = 1 800 000 ms (30 minutos) |

**Tiempo de inactividad en las simulaciones (versión 3).** ThingsBoard
cuenta el tiempo sin datos en hora real. A velocidad 30, los 30 minutos del
diseño serían 15 horas simuladas. Para las simulaciones se ejecuta con la
velocidad, que divide ese tiempo entre ella:

```
python -m thingsboard.configuracion_zonas --velocidad 30
```

Así son 60 s reales, que a velocidad 30 son 30 minutos simulados. Al
terminar una simulación, todos los equipos de las estaciones pasan a
inactivos al cabo de un minuto y saltan sus alarmas «Equipo sin datos»; el
programa de borrado las borra antes de la siguiente.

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
| Argumentos (Time series rolling, entidad actual, ventana de 1 hora) | `thn` ← `temperatura_humeda_natural`; `tg` ← `temperatura_globo`; `ta` ← `temperatura_aire`; `densidad` ← `densidad_maxima` |
| Script | TBEL, con el código de `campos_calculados/nivel_alerta_actual.tbel` |
| Output | Time series (la hora la pone el script) |
| Strategy | Process right away |

Prueba del script (Test script function), con siete medidas del 9 de julio
de 14:00 a 15:00: THN de 20,10 a 20,74 °C, TG de 51,0 a 53,36 °C y TA de
33,6 a 35,1 °C. Resultado: 6 medidas en la media (la de las 14:00 queda
fuera), `wbgt` 28,7, `wbgt_media_hora` 28,38 y `nivel_actual` Naranja con
densidad 2,5; Rojo con densidad 3,2.

La densidad es del tipo Time series rolling y no Latest telemetry. Con
Latest telemetry, el campo guarda la hora del último valor y rechaza los
más antiguos. En la simulación del 3 al 4 de diciembre se quedó con una
hora posterior a julio y rechazó todas las densidades: la zona Z1 tenía
3,00 personas/m² a las 22:30 del 8 de julio y siguió en verde.

Guarda en la zona `wbgt`, `wbgt_media_hora`, `medidas_media_hora`,
`densidad_alta`, `nivel_actual` (Verde, Amarillo, Naranja o Rojo) y
`nivel_codigo` (el mismo nivel como número, de 0 a 3).

Desde la versión 3 guarda también `nivel_codigo_para_apagar`: el mismo
nivel, pero con los umbrales 0,5 °C más bajos (24,5, 27,5 y 30,5 °C). Lo
usan las reglas de alarma para apagarse (ver «Alarmas»).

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

## Alarmas

Versión 3. El programa `configuracion_alarmas.py` crea las reglas de alarma
(Alarms → Alarm rules). Las del perfil de activo «Zona» vigilan las ocho
zonas por separado, y la del perfil «Recinto», el activo «Recinto», que el
programa también crea:

| Regla | Gravedad | Salta con | Se apaga con |
|---|---|---|---|
| Nivel amarillo o superior | Warning | `nivel_codigo` ≥ 1 | `nivel_codigo_para_apagar` < 1 |
| Nivel naranja o superior | Major | `nivel_codigo` ≥ 2 | `nivel_codigo_para_apagar` < 2 |
| Nivel rojo | Critical | `nivel_codigo` ≥ 3 | `nivel_codigo_para_apagar` < 3 |
| Posible fallo de estación | Major | `posible_fallo_estacion` = true | `posible_fallo_estacion` = false |
| Previsión menos fiable (perfil «Recinto») | Minor | `prevision_menos_fiable` = true | `prevision_menos_fiable` = false |

Las dos últimas las calcula el programa de previsión. «Posible fallo de
estación» salta cuando el WBGT medido en una zona se aleja más de 2 °C de lo
que pasa en las demás; su aviso va al técnico. «Previsión menos fiable»
salta cuando todas las zonas se alejan más de 2 °C de lo previsto; su aviso
va al director.

En el perfil de cada tipo de equipo de las estaciones (versión 3), cada
equipo tiene además dos alarmas, también con aviso al técnico:

| Regla | Gravedad | Salta con | Se apaga con |
|---|---|---|---|
| Dato no válido | Major | la temperatura fuera del rango de medida del sensor | la temperatura dentro del rango |
| Equipo sin datos | Major | atributo `active` = false (ThingsBoard lo pone al pasar el tiempo de inactividad) | `active` = true (vuelve a enviar) |

Desde la versión 3.1, «Equipo sin datos» se pasa también a la zona del
equipo por la relación «Contains» (propagación de alarmas de ThingsBoard).
Así sale en la tabla de alarmas del director, en la fila de su zona: sin
datos, el nivel de la zona se queda con el último valor calculado y el
director debe saber que no está al día (apartado 4.2.4.2). «Dato no
válido» no se pasa, porque ese dato se descarta y el nivel sigue
calculándose con las demás medidas.

Rangos de medida (`configuracion/validez_datos.py`): temperatura húmeda
natural 0 … 80 °C (DMA122), de globo −5 … 95 °C (DL-BLG) y del aire −50 …
60 °C (DL-ATM41G2). El campo «Nivel de alerta actual» y el programa de
previsión no usan las medidas fuera de esos rangos.

```bash
python -m thingsboard.configuracion_alarmas
```

Se puede ejecutar varias veces: las reglas que ya existen se actualizan.

**Histéresis.** Una alarma salta al pasar el umbral (p. ej., 25,0 °C) y
solo se apaga cuando el WBGT medio baja 0,5 °C por debajo (24,5 °C). Sin
ese margen, con la media justo en un umbral, la alarma saltaría y se
apagaría cada pocos minutos, y cada vez sería un aviso. La densidad alta
sube un grado los dos niveles, sin margen.

**Por qué tres alarmas y no una.** ThingsBoard sube la gravedad de una
alarma encendida, pero nunca la baja (`AlarmCalculatedFieldState`,
versión 4.4.1). Con una sola alarma, una zona que llega a rojo seguiría
en rojo hasta volver a verde. Con tres, al bajar de rojo a naranja se
apaga «Nivel rojo» y siguen «Nivel naranja o superior» y «Nivel amarillo
o superior».

**Hora de la alarma.** La alarma empieza con la hora del dato que la hace
saltar (hora simulada de julio). La hora a la que se apaga es la hora
real, porque ThingsBoard la pone así.

**Antes de una prueba.** Las reglas, como los campos calculados,
rechazan los datos más antiguos que el último que han leído. La primera
vez se crean después del borrado y con la simulación ya en marcha: así
las de los niveles empiezan sin datos de julio y las de «Equipo sin
datos» ven los equipos activos (con la simulación parada, todos están
inactivos y saltarían 24 alarmas). En las simulaciones siguientes no hace
falta volver a crearlas, porque el borrado las reinicia.

## Plano del panel

`paneles/plano_recinto_mad_cool_2026.png` es la imagen de fondo del panel
del director (1040 × 840 px). Es el plano oficial del Mad Cool Festival 2026
(publicado en su cuenta de Instagram), recortado al recinto, sin los restos
del título y de los logotipos de los bordes, con el 15 % del color y
mezclado un 45 % con blanco, para que destaquen los colores de los niveles.

Los contornos de las zonas se pasaron a este plano desde la figura de la
ubicación de los dispositivos del apartado 4.2.2.3, que usa el mismo plano:
se buscaron los puntos comunes de las dos imágenes (908 coincidencias) y se
calculó la equivalencia entre ellas.

La etiqueta de cada zona va en el punto de dentro de la zona más alejado de
sus bordes (calculado con la biblioteca shapely, solo para preparar
`plano_recinto.py`). ThingsBoard pone la etiqueta de un polígono en su centro
geométrico, que en la Zona central caía sobre el borde con The Loop.

## Panel del director

`paneles/panel_del_director_del_pae.json` es el panel «Panel del director
del PAE», exportado de ThingsBoard, con todo lo de las versiones 1, 2 y 3. Se importa en
**Dashboards → + → Import dashboard**. Lleva dentro la imagen del plano, así
que no hay que subirla aparte. Necesita que existan las zonas y sus
atributos (`python -m thingsboard.configuracion_zonas`).

| Widget | Qué muestra |
|---|---|
| Hora de los datos (Markdown/HTML card) | La hora del último nivel calculado entre todas las zonas, para saber si los datos están al día, y el aviso «Previsión menos fiable» si alguna zona lo tiene (versión 2) |
| Nivel de alerta actual por zona (Image Map) | El plano con cada zona coloreada según `nivel_actual`, su código en una etiqueta y, al pulsarla, su nombre, nivel, WBGT medio, densidad máxima y peor nivel previsto en 24 h |
| Zonas del recinto (Entities table) | Una fila por zona: código, nombre, WBGT medio de la última hora, densidad máxima, nivel y, desde la versión 2, «Peor previsto (24 h)» (peor nivel previsto y la primera hora en que se alcanza, p. ej., «Naranja a las 23:00», o solo «Verde» si las 24 horas son verdes), los dos como etiqueta de color |
| Nivel previsto hora a hora (24 h) (Markdown/HTML card, versión 2) | Una fila por zona y una casilla por cada una de las 24 horas siguientes, del color del nivel previsto, con la hora del cálculo arriba. Una línea marca el cambio de día. Al pasar el ratón por una casilla se ven la zona, la hora y el nivel. Lee `niveles_previstos_24h`, una letra por hora (V, A, N, R) |
| WBGT medido y previsto (Line chart) | Una línea continua por zona, de su color, con el WBGT medio de la última hora y, desde la versión 2, una discontinua gris oscuro por zona con `wbgt_previsto` (lo previsto una hora antes y, por delante, las 24 horas siguientes). Eje de 15 a 35 °C y umbrales de la Tabla 3 (25, 28 y 31 °C). Es el nivel que tendría cada zona solo por calor. Las previstas van en gris oscuro porque las de las 8 zonas coinciden casi del todo, y del color de cada zona solo se vería la de la última (Z8, gris claro); en la leyenda salen una sola vez, como «Previsto (discontinua)» |
| Densidad máxima por zona (Line chart) | Una línea por zona con `densidad_maxima` y el umbral de 3 p/m², para ver cuándo la densidad sube un nivel |
| Alarmas activas (Alarms table, versión 3) | Las alarmas encendidas de las ocho zonas, con columnas cortas para que quepa junto al plano: zona (con su color), nivel («Amarillo», «Naranja» o «Rojo», como etiqueta de color), desde cuándo («08/07 10:02», hora del dato) y estado («Sin reconocer» o «Reconocida»). Las rojas van arriba, salvo «Posible fallo de estación», que va encima de todas (la tabla ordena por el nombre de la alarma, de la Z a la A). Sale como etiqueta morada «Fallo de estación», para que el director sepa que lo medido en esa zona puede no ser cierto. Desde la versión 3.1 salen también las alarmas «Equipo sin datos» que los equipos pasan a su zona, como etiqueta gris «Sin datos» (la tabla busca también las alarmas propagadas). En estas, «Desde» es la hora real y no la del festival, porque ThingsBoard marca los equipos como inactivos con su propio reloj. El director puede reconocer cada alarma y escribir un comentario; no puede apagarlas a mano, porque se apagan solas con la histéresis |

Distribución (24 columnas), para que el panel entero quepa en una
pantalla:

- A la izquierda (14 columnas), el plano (7 columnas, que es lo que ocupa
  la imagen) y, a su derecha, la tabla «Alarmas activas» (7 columnas, en
  el hueco que dejaba el plano en la versión 2). Debajo, el gráfico del
  WBGT (5 columnas) y el de la densidad (9 columnas), más ancho porque es
  en el que las zonas se separan.
- A la derecha (10 columnas), la hora de los datos, la tabla «Zonas del
  recinto» y las casillas del nivel previsto. La tabla y las casillas
  tienen el mismo tamaño y caben las ocho zonas sin barra de
  desplazamiento.

Detalles de la configuración:

- Alias `Zonas`: los activos del tipo `Zona` (las ocho).
- Polígonos: clave `contorno_plano` (atributo); color con una función de
  JavaScript según `nivel_actual`, con transparencia para que se vea el
  plano; borde gris oscuro de 2 px.
- Etiquetas: marcadores en `etiqueta_x` y `etiqueta_y` (atributos), con el
  icono transparente de 1 px y la etiqueta como función (recuadro blanco).
- Colores de los niveles: verde `#2EA043`, amarillo `#F5C800`, naranja
  `#F07814` y rojo `#D71E1E`.
- Cada zona tiene un color fijo, el mismo en los dos gráficos y en el
  recuadro de su código en la tabla: Z1 azul marino `#0D3B8C`, Z2 celeste
  `#64B5F6`, Z3 morado `#6A1B9A`, Z4 rosa `#F48FB1`, Z5 marrón `#8D6E63`,
  Z6 negro `#212121`, Z7 turquesa `#00ACC1` y Z8 gris claro `#BDBDBD`.
  Ninguno se parece a los colores de los niveles, para que el color de una
  zona no se confunda con una alerta, y alternan tonos oscuros y claros para
  que las líneas se distingan (la primera prueba, casi todos oscuros, no se
  distinguía). Para fijarlos, cada zona es una serie aparte con su propio
  alias (`Z1` a `Z8`, filtro por nombre de activo).
- La densidad de la tabla se trunca a 2 decimales, no se redondea. Así
  «3.00» solo sale cuando la densidad llega de verdad a 3 p/m² (2,9952 sale
  «2.99»; redondeada saldría «3.00» sin subir el nivel).
- El panel ocupa siempre el alto de la pantalla (Auto fill height), y la
  tabla tiene cabeceras cortas y filas de una línea, para que se vea bien
  también en la pantalla de un portátil.
- Periodo del panel: fijo, del 8 de julio de 2026 a las 00:00 al 12 de
  julio a las 03:00, el del festival simulado. Con el periodo por defecto
  (la última hora real) el gráfico saldría vacío.

Para tener en ThingsBoard las copias de cada versión, cada una se importa
con su número en el título. La de la versión 3.1, «Panel del director del
PAE v3.1», es el panel de inicio del director (`configuracion/usuarios.py`).

## Usuarios del festival

Versión 3. El programa `configuracion_usuarios.py` crea dos usuarios, cada
uno en su grupo:

| Usuario | Grupo | Recibe avisos de |
|---|---|---|
| Director del PAE | Director del PAE | Las alarmas del nivel y «Previsión menos fiable» |
| Técnico de mantenimiento | Técnicos de mantenimiento | «Posible fallo de estación», «Dato no válido» y «Equipo sin datos» |

```bash
python -m thingsboard.configuracion_usuarios
```

- Cada grupo tiene su rol, con solo los permisos que necesita (mínimo
  privilegio). «Director del festival»: leer el panel (widgets, imágenes y
  zonas) y gestionar las alarmas (reconocerlas y comentarlas) y sus avisos.
  «Técnico del festival»: leer las zonas y los equipos y gestionar las
  alarmas y sus avisos. Ninguno ve la configuración. Si se intenta abrir
  otra página, ThingsBoard responde «Permiso denegado».
- El director entra a su «Panel del director del PAE v3.1». El técnico no
  tiene panel (el panel es del director, apartado 4.2.5): entra a sus
  avisos y a la lista de alarmas. Los dos, con ThingsBoard en español.
- Los correos se leen del `.env` (`CORREO_DIRECTOR` y `CORREO_TECNICO`),
  para no publicar direcciones en el repositorio. Sirven alias del mismo
  correo, p. ej., `nombre+director@gmail.com`.
- El programa no pone contraseñas. Muestra un enlace para cada usuario; al
  abrirlo, el usuario pone la suya.

**Por qué usuarios propios.** El administrador lo ve y lo puede cambiar
todo. Con un usuario propio, el director ve sus avisos, no los del
técnico, y cuando reconoce una alarma queda su nombre (apartado 4.2.5).

## Avisos

Versión 3. El programa `configuracion_avisos.py` prepara los avisos que
llegan a la campana de ThingsBoard (Notification center):

| Regla de aviso | Alarmas | Destinatario |
|---|---|---|
| Nivel amarillo al director | Nivel amarillo o superior | Director del PAE |
| Nivel naranja al director | Nivel naranja o superior | Director del PAE |
| Nivel rojo al director | Nivel rojo | Director del PAE |
| Previsión menos fiable al director | Previsión menos fiable (activo «Recinto») | Director del PAE |
| Posible fallo de estación al técnico | Posible fallo de estación | Técnicos de mantenimiento |
| Dato no válido al técnico | Dato no válido (de cada equipo) | Técnicos de mantenimiento |
| Equipo sin datos al técnico | Equipo sin datos (de cada equipo) | Técnicos de mantenimiento |

```bash
python -m thingsboard.configuracion_avisos
```

- Avisan solo cuando la alarma salta, no cuando se apaga.
- El texto está en español. Desde la versión 3.1, cada aviso de nivel
  lleva, resumidas, las acciones que el criterio propone para ese nivel
  (Tabla 4 del TFM), p. ej., «Z1: nivel naranja. La zona Z1 pasa a
  naranja. Acciones (y las del amarillo). Público, más agua,
  nebulizadores, zonas verdes y más sanitarios. Trabajadores, turnos
  cortos. Artistas, pausas o cambio de horario. Anota cuáles aplicas al
  reconocerla.» ThingsBoard no admite textos de la campana de más de 250
  caracteres, así que el programa comprueba la longitud antes de crearlos.
  Las acciones están en `configuracion/avisos.py` (`ACCIONES_NIVELES`).
- La regla de la versión 3, «Nivel de alerta al director», queda
  desactivada al ejecutar el programa (no se borra), igual que la que trae
  ThingsBoard por defecto.
- El programa desactiva (no borra) la regla de aviso que trae ThingsBoard
  por defecto para las alarmas. Avisa de todas las alarmas a los usuarios
  con autoridad de tenant, y en ThingsBoard 4.4 el director y el técnico la
  tienen, así que les llegarían avisos repetidos y en inglés.

**«Previsión menos fiable».** El conversor guarda
`prevision_menos_fiable` también en el activo «Recinto», que crea
`configuracion_alarmas.py`. La regla de alarma de ese activo salta cuando
vale `true` y se apaga con `false`. Así salta una vez y no una por zona.

## Panel de análisis del festival

`paneles/panel_de_analisis_del_festival.json` es el mismo panel, pensado para
revisar el festival después y no para seguirlo en directo. Se importa igual
y tiene los mismos widgets, con estos cambios:

- El plano, la tabla y el recuadro de arriba enseñan el **periodo elegido**
  en el selector del periodo del panel, no el último valor. Sus claves
  llevan la agregación Max: en los widgets de últimos valores, ThingsBoard
  reduce cada clave a un valor del periodo. Si se elige, por ejemplo, del
  08/07 18:00 al 08/07 19:00, se ve el peor nivel de cada zona en esa hora;
  con el festival entero, el peor nivel de cada zona en todo el festival.
- El nivel se lee de `nivel_codigo` (0 verde, 1 amarillo, 2 naranja, 3
  rojo) y no de `nivel_actual`, porque el máximo de un texto sería
  alfabético («Verde» va después de «Rojo»).
- La tabla enseña el WBGT medio más alto, la densidad más alta y el peor
  nivel del periodo («WBGT medio máx.», «Densidad máx.», «Peor nivel»).
- El recuadro de arriba dice el periodo («Peor nivel entre las 18:00 del
  08/07/2026 y las 19:00 del 08/07/2026»).
- Los dos gráficos tienen su propio periodo, fijo, y enseñan siempre el
  festival entero. El del WBGT tiene también el previsto (discontinua gris
  oscuro), como en el panel del director, para comparar lo previsto con lo
  medido.

Necesita datos simulados con `nivel_codigo`, es decir, con el script del
nivel que lo incluye. Con datos anteriores, el plano sale gris y el peor
nivel, «—».

## Repetir una simulación

ThingsBoard no acepta datos más antiguos que los últimos que tiene. Para
volver a simular un periodo ya enviado, primero se borran los datos:

```
python -m thingsboard.borrado_datos_simulados --inicio "2026-07-08 00:00"
```

El programa pide escribir BORRAR. Los datos pasan por tres capas de campos
calculados (1: densidad de cada cámara; 2: temperaturas y densidad máxima
de cada zona, que agrupan los datos de sus dispositivos; 3: nivel de cada
zona), y el programa las limpia de abajo arriba, con una espera de 20
segundos tras cada borrado y cada reinicio:

1. Guarda un valor inicial de 0 en cada clave que usan los campos
   calculados, 2 horas antes del inicio.
2. Borra todos los datos posteriores de los 44 dispositivos y las 8 zonas.
   El último valor de cada clave pasa a ser ese valor inicial (opción
   `rewriteLatestIfDeleted` de la API).
3. Reinicia el campo de las cámaras y borra lo que haya quedado en los
   dispositivos.
4. Reinicia los campos de las zonas y borra lo que hayan escrito.
5. Reinicia el campo del nivel.
6. Comprueba que no queda ningún dato posterior. Si queda alguno, repite
   desde la capa más baja que lo tenga, como mucho tres veces.

Si después de eso sigue quedando algún dato, espera un minuto y repite la
limpieza entera desde el paso 1 (una «ronda»), como mucho tres rondas. En
las pruebas, la primera ronda casi siempre dejaba datos y la segunda salía
limpia.

Desde la versión 3 limpia también las alarmas (`limpieza_alarmas.py`):

7. Borra los datos del activo «Recinto» posteriores a la hora inicial.
8. Reinicia la memoria de las reglas de alarma, igual que los campos
   calculados: también rechazan los datos más antiguos que el último que
   han leído. Los valores por defecto se escriben de otra forma («0» →
   «0.0», «false» → «False») y después se restauran. Las reglas «Equipo sin
   datos» no se reinician: leen el atributo `active`, que tiene la hora
   real, y al reiniciarse con la simulación parada verían los equipos
   inactivos y saltarían 24 alarmas con su aviso al técnico.
9. Borra todas las alarmas, encendidas y apagadas. Va al final porque al
   reiniciar una regla puede volver a encender una alarma.

Cada ronda tarda unos tres minutos. Cada detalle responde a un fallo que apareció al
probarlo:

- **Primero el valor inicial y después el borrado.** Si una clave se queda
  sin valor, aunque sea un momento, ThingsBoard da a los campos calculados
  su valor por defecto con la hora actual; calculan resultados con esa hora
  y después rechazan los datos simulados, que son de julio, por ser más
  antiguos. La primera versión borraba todo y guardaba el valor inicial
  después, y dejó la densidad de las cámaras con la hora del día del
  borrado. Tampoco basta con borrar los datos desde la interfaz.
- **Las esperas.** Los campos de las zonas calculan como mucho una vez cada
  10 segundos y siguen escribiendo un rato después de cada cambio.
- **Cada campo se guarda dos veces.** ThingsBoard solo reinicia la memoria
  de un campo si cambian sus argumentos (método `hasStateChanges` de
  `CalculatedFieldCtx`); guardarlo sin cambios no hace nada. Por eso se
  guarda primero con los valores por defecto escritos de otra forma («0»
  pasa a «0.0», el mismo número) y después como estaba. Sin esto, el campo
  del nivel siguió con la densidad por defecto con la hora del borrado y Z1
  no pasó a amarillo con densidad alta.
- **De abajo arriba.** Borrar datos de una capa hace que la de encima
  calcule con la hora actual. En la quinta versión, al preparar el festival
  completo, el borrado del paso 2 dejó la densidad de las 20 cámaras con la
  hora actual y el programa ya no volvía a limpiar los dispositivos. Por
  eso ahora cada capa se reinicia y se limpia antes de pasar a la
  siguiente.
- **El nivel, al final y solo.** Al reiniciarse, los campos de las zonas
  guardan un resultado con la hora actual, y el campo del nivel calcula
  detrás. Por eso se borra lo que escriben y después se reinicia solo el
  campo del nivel, que no escribe datos que use otro campo.

## Recuento de avisos con y sin histéresis

Versión 3. Después de una simulación completa, el programa
`recuento_avisos_histeresis.py` lee de ThingsBoard `nivel_codigo` y
`nivel_codigo_para_apagar` de cada zona y cuenta cuántas veces habría
saltado cada alarma de nivel sin histéresis (se apaga en cuanto el nivel
baja del umbral) y con ella (lo que hace el prototipo). Guarda la tabla en
`resultados/avisos_histeresis.csv`.

```
python -m thingsboard.recuento_avisos_histeresis
```

## Gráficos de las alarmas

Versión 3. Se hacen en dos pasos, para poder repetir los gráficos sin
ThingsBoard:

1. `descarga_series_zonas.py` guarda en `resultados/series_zonas_festival.csv`
   los datos del festival con los que se encienden y se apagan las
   alarmas: de cada zona, `wbgt_media_hora`, `nivel_codigo`,
   `nivel_codigo_para_apagar` y `posible_fallo_estacion`, y del activo
   «Recinto», `prevision_menos_fiable`.
2. `graficos_alarmas.py` dibuja con ese CSV los gráficos en
   `resultados/alarmas/`.

```
python -m thingsboard.descarga_series_zonas
python -m thingsboard.graficos_alarmas
```

Las alarmas se reconstruyen con los mismos datos y las mismas reglas que
las de ThingsBoard (`analisis/estados_alarmas.py`, que usa también el
recuento), y no con las alarmas guardadas. ThingsBoard pone a cada alarma
la hora real a la que se apaga (diciembre), no la hora simulada, así que
con las alarmas guardadas no se sabría cuánto duró cada una en el
festival.

## Comprobación de la integración (versión 1)

Primera prueba de la integración, con diez minutos simulados:

```
python -m simulacion.ejecutar_simulacion --velocidad 600 --desde "2026-07-08 22:00" --hasta "2026-07-08 22:10"
```

Resultado del 28/11/2026: 268 mensajes procesados, 0 errores y 44 dispositivos
creados (24 equipos de estación y 20 cámaras).

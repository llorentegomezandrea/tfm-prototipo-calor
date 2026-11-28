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

## Comprobación

Con el simulador:

```
python -m simulacion.ejecutar_simulacion --velocidad 600 --desde "2026-07-08 22:00" --hasta "2026-07-08 22:10"
```

Resultado del 28/11/2026: 268 mensajes procesados, 0 errores y 44 dispositivos
creados (24 equipos de estación y 20 cámaras).

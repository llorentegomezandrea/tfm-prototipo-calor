"""
Ciclo de cada hora del programa de previsión.

Junta en orden los pasos que el programa hace cada vez que llegan las
medidas de una hora en punto (apartado 4.2.4.2 del TFM):

1. WBGT medido de la hora en cada zona (media de sus medidas).
2. Guarda la pareja de esa hora (previsión y WBGT medido), si la hora es
   válida.
3. Calcula la diferencia entre lo medido y lo que daba la fórmula.
4. Comprueba si una zona se aleja mucho más que las demás, o todas.
5. A las 05:00, vuelve a entrenar los modelos con todas las parejas.
6. Para cada una de las 24 horas siguientes: WBGT de la fórmula,
   corrección, WBGT previsto, densidad prevista y nivel previsto.
7. Publica la previsión de cada zona y la guarda en el registro.

Ejemplo de mensaje en la terminal a las 16:00 del 08/07/2026:

    16:00 Z1  medido 28.00 °C  fórmula 27.00 °C  diferencia +1.00 °C
          peor nivel en 24 h: Naranja (08/07/2026 23:00)

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

import logging
from datetime import datetime, timedelta

from configuracion.prevision import (
    DECIMALES_WBGT,
    HORAS_PREVISION,
    WBGT_MAXIMO_VALIDO_C,
    WBGT_MINIMO_VALIDO_C,
)
from configuracion.recinto import ZONAS
from prevision.ciclo_horario.correccion_con_lo_medido import (
    calcular_correccion,
    calcular_diferencia,
)
from prevision.ciclo_horario.densidad_prevista import DensidadPrevista
from prevision.ciclo_horario.deteccion_fallos import comprobar_diferencias
from prevision.ciclo_horario.nivel_previsto import (
    calcular_nivel_codigo,
    nombre_nivel,
)
from prevision.ciclo_horario.publicacion_prevision import (
    HoraPrevista,
    PrevisionZona,
    RegistroPrevisiones,
    crear_mensaje,
)
from prevision.ciclo_horario.reentrenamiento_nocturno import (
    reentrenar_modelos,
    toca_reentrenar,
)
from prevision.datos_prevision.descarga_previsiones_dia_anterior import (
    PrevisionHora,
)
from prevision.entrenamiento.modelo_regresion_zona import (
    ModeloZona,
    prever_wbgt,
)
from prevision.entrenamiento.parejas_prevision import (
    ORIGEN_FESTIVAL,
    anadir_pareja,
    formar_parejas,
)
from prevision.entrenamiento.wbgt_medido_por_hora import (
    MedidaWbgt,
    calcular_wbgt_medio_por_hora,
)
from simulacion.datos_meteorologicos.preparacion_datos_meteorologicos import (
    FORMATO_FECHA_HORA,
)

__author__ = "Andrea Llorente Gómez"

registro = logging.getLogger(__name__)

# Formato de la hora en los mensajes de la terminal, p. ej., «16:00».
FORMATO_HORA: str = "%H:%M"


def es_valido(wbgt_c: float) -> bool:
    """Indica si un WBGT medio es posible (no es un fallo del sensor)."""
    return WBGT_MINIMO_VALIDO_C <= wbgt_c <= WBGT_MAXIMO_VALIDO_C


class CicloHorario:
    """Hace el ciclo de cada hora con los modelos y la previsión."""

    def __init__(
        self,
        modelos: dict[str, ModeloZona],
        previsiones: dict[datetime, PrevisionHora],
        publicar,
    ) -> None:
        """Prepara el ciclo.

        Args:
            modelos: el modelo de cada zona.
            previsiones: la previsión del día anterior de cada hora.
            publicar: función que publica un mensaje (tema, texto).
        """
        self._modelos = modelos
        self._previsiones = previsiones
        self._publicar = publicar
        self._densidad = DensidadPrevista()
        self.registro_previsiones = RegistroPrevisiones()

    # --- Pasos 1 a 4: lo medido --------------------------------------------

    def _medido_y_diferencias(
        self, hora: datetime, medidas: list[MedidaWbgt],
    ) -> tuple[dict[str, float], dict[str, float]]:
        """WBGT medido válido de cada zona y su diferencia con la fórmula.

        También guarda la pareja de cada zona con hora válida.
        """
        medias = calcular_wbgt_medio_por_hora(medidas)
        prevision_hora = self._previsiones.get(hora)
        medidos, diferencias = {}, {}
        sin_medida = []
        for zona in ZONAS:
            medio = medias.get(zona.codigo, {}).get(hora)
            if medio is None or not es_valido(medio):
                sin_medida.append(zona.codigo)
                continue
            medidos[zona.codigo] = medio
            if prevision_hora is None:
                continue
            formula = prever_wbgt(self._modelos[zona.codigo], prevision_hora)
            diferencias[zona.codigo] = calcular_diferencia(medio, formula)
            for pareja in formar_parejas(
                {hora: prevision_hora}, {hora: medio}, ORIGEN_FESTIVAL,
            ):
                anadir_pareja(zona.codigo, pareja)
        if sin_medida:
            registro.warning(
                "%s: sin WBGT medido válido en %s; en esas zonas no se "
                "corrige ni se guarda la pareja",
                hora.strftime(FORMATO_HORA), ", ".join(sin_medida),
            )
        return medidos, diferencias

    # --- Paso 6: las 24 horas siguientes -----------------------------------

    def _prever_zona(
        self, codigo_zona: str, hora: datetime, diferencia: float | None,
    ) -> list[HoraPrevista]:
        """Prevé las 24 horas siguientes de una zona."""
        horas = []
        for horizonte in range(1, HORAS_PREVISION + 1):
            hora_prevista = hora + timedelta(hours=horizonte)
            prevision_hora = self._previsiones.get(hora_prevista)
            if prevision_hora is None:
                continue
            formula = round(
                prever_wbgt(self._modelos[codigo_zona], prevision_hora),
                DECIMALES_WBGT,
            )
            correccion = calcular_correccion(diferencia, horizonte)
            previsto = round(formula + correccion, DECIMALES_WBGT)
            densidad = self._densidad.densidad(codigo_zona, hora_prevista)
            horas.append(HoraPrevista(
                hora=hora_prevista,
                horizonte=horizonte,
                wbgt_formula_c=formula,
                correccion_c=correccion,
                wbgt_previsto_c=previsto,
                densidad_prevista=densidad,
                nivel_codigo=calcular_nivel_codigo(previsto, densidad),
            ))
        return horas

    # --- Ciclo completo ------------------------------------------------------

    def ejecutar(self, hora: datetime, medidas: list[MedidaWbgt]) -> None:
        """Hace el ciclo de una hora en punto.

        Args:
            hora: la hora en punto, en hora local.
            medidas: las medidas de la hora que termina a esa hora.
        """
        medidos, diferencias = self._medido_y_diferencias(hora, medidas)
        comprobacion = comprobar_diferencias(diferencias)
        if comprobacion.prevision_menos_fiable:
            registro.warning(
                "%s: todas las zonas se alejan de lo previsto; la "
                "previsión es menos fiable", hora.strftime(FORMATO_HORA),
            )
        for codigo in comprobacion.zonas_posible_fallo:
            registro.warning(
                "%s %s: se aleja de lo previsto mucho más que las demás "
                "zonas; posible fallo de su estación",
                hora.strftime(FORMATO_HORA), codigo,
            )

        if toca_reentrenar(hora):
            registro.info("%s: reentrenamiento de cada noche",
                          hora.strftime(FORMATO_HORA))
            self._modelos = reentrenar_modelos()

        for zona in ZONAS:
            diferencia = diferencias.get(zona.codigo)
            prevision = PrevisionZona(
                codigo_zona=zona.codigo,
                hora_calculo=hora,
                wbgt_medido_c=medidos.get(zona.codigo),
                diferencia_c=diferencia,
                prevision_menos_fiable=comprobacion.prevision_menos_fiable,
                posible_fallo_estacion=(
                    zona.codigo in comprobacion.zonas_posible_fallo
                ),
                horas=self._prever_zona(zona.codigo, hora, diferencia),
            )
            self._publicar(*crear_mensaje(prevision))
            self.registro_previsiones.guardar(prevision)
            self._mostrar_resumen(prevision)

    def _mostrar_resumen(self, prevision: PrevisionZona) -> None:
        """Muestra en la terminal una línea por zona."""
        hora = prevision.hora_calculo.strftime(FORMATO_HORA)
        if not prevision.horas:
            registro.info("%s %s  sin previsión para las horas siguientes",
                          hora, prevision.codigo_zona)
            return
        peor = max(prevision.horas, key=lambda h: h.nivel_codigo)
        medido = (f"{prevision.wbgt_medido_c:.2f} °C"
                  if prevision.wbgt_medido_c is not None else "—")
        diferencia = (f"{prevision.diferencia_c:+.2f} °C"
                      if prevision.diferencia_c is not None else "—")
        registro.info(
            "%s %s  medido %s  diferencia %s  peor nivel en 24 h: %s "
            "(%s)", hora, prevision.codigo_zona, medido, diferencia,
            nombre_nivel(peor.nivel_codigo),
            peor.hora.strftime(FORMATO_FECHA_HORA),
        )

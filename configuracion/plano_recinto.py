"""
Plano del recinto para el panel de ThingsBoard.

Imagen de fondo del panel y contorno de cada zona sobre ella. Contiene:

- El nombre del archivo de la imagen, guardado en thingsboard/paneles/.
- El contorno de cada zona, como uno o varios polígonos.
- El punto donde va la etiqueta de cada zona («Z1»…).

La imagen es el plano oficial del Mad Cool Festival 2026, recortado al
recinto, con menos color y más claro, para que se vean los colores de los
niveles. Los contornos se han pasado a este plano desde la figura de la
ubicación de los dispositivos del apartado 4.2.2.3, que usa el mismo plano.
La Zona central (Z6), que en esa figura solo tiene su etiqueta, es el
espacio que queda entre el Escenario 1, el Escenario 2, The Loop y los
accesos. Los Accesos (Z8) son tres rectángulos, uno por acceso.

Las coordenadas son las del widget Image Map de ThingsBoard: valores de 0 a
1 respecto a la imagen, con el (0, 0) en la esquina de arriba a la
izquierda y el (1, 1) en la de abajo a la derecha. Por ejemplo, (0.5, 0.5)
es el centro de la imagen.

Prototipo del TFM «Diseño de una arquitectura IoT para la gestión del
riesgo por estrés térmico en festivales al aire libre».
Autora: Andrea Llorente Gómez
Máster Universitario en Industria 4.0, UNIR, 2026
"""

__author__ = "Andrea Llorente Gómez"

# Un punto del plano: (x, y), de 0 a 1.
Punto = tuple[float, float]


# =============================================================================
# Imagen
# =============================================================================

# Imagen de fondo del panel, en thingsboard/paneles/. Mide 1040 × 840 px.
IMAGEN_PLANO: str = "plano_recinto_mad_cool_2026.png"


# =============================================================================
# Contornos de las zonas
# =============================================================================

# Número de la zona → sus polígonos. Cada polígono es una lista de puntos
# que se recorren en orden; el último se une con el primero.
CONTORNOS_ZONAS: dict[int, tuple[tuple[Punto, ...], ...]] = {
    # Z1 · Escenario 1 Region of Madrid
    1: (
        (
            (0.2409, 0.0145), (0.3942, 0.0115), (0.3942, 0.1026),
            (0.4969, 0.1116), (0.4969, 0.3955), (0.4775, 0.5195),
            (0.4075, 0.5747), (0.2916, 0.5747), (0.2022, 0.5105),
            (0.1527, 0.3656), (0.1527, 0.1250), (0.2372, 0.1221),
        ),
    ),
    # Z2 · Escenario 2 Orange
    2: (
        (
            (0.0126, 0.6195), (0.2928, 0.6195), (0.3012, 0.8840),
            (0.0126, 0.8840),
        ),
    ),
    # Z3 · The Loop Iberdrola
    3: (
        (
            (0.4787, 0.6405), (0.7384, 0.6196), (0.7987, 0.6853),
            (0.7468, 0.8197), (0.4787, 0.8422),
        ),
    ),
    # Z4 · Escenarios 4 y 5 Mahou
    4: (
        (
            (0.6587, 0.0817), (0.9605, 0.0818), (0.9533, 0.2117),
            (0.8712, 0.2117), (0.8555, 0.2894), (0.6756, 0.2894),
        ),
    ),
    # Z5 · Restauración
    5: (
        (
            (0.6756, 0.2894), (0.8555, 0.2894), (0.8712, 0.2117),
            (0.9521, 0.2117), (0.8917, 0.5225), (0.7118, 0.5224),
        ),
    ),
    # Z6 · Zona central
    6: (
        (
            (0.2928, 0.6195), (0.2916, 0.5747), (0.4075, 0.5747),
            (0.4775, 0.5195), (0.4981, 0.3745), (0.6019, 0.3745),
            (0.6888, 0.3745), (0.7118, 0.5224), (0.7384, 0.6196),
            (0.4787, 0.6405), (0.4787, 0.8422), (0.4256, 0.8765),
            (0.3266, 0.8765), (0.3012, 0.8840),
        ),
    ),
    # Z7 · VIP y The Club
    7: (
        (
            (0.4981, 0.1729), (0.6019, 0.1729), (0.6019, 0.3745),
            (0.4981, 0.3745),
        ),
    ),
    # Z8 · Accesos: Acceso 2 (el principal), Acceso 3 y Acceso 1. El Acceso 2
    # va primero porque el widget abre la ventana de la zona sobre el primero.
    8: (
        (
            (0.3266, 0.8765), (0.4256, 0.8765), (0.4256, 0.9378),
            (0.3266, 0.9378),
        ),
        (
            (0.0332, 0.8765), (0.1310, 0.8765), (0.1310, 0.9378),
            (0.0332, 0.9378),
        ),
        (
            (0.5246, 0.8765), (0.6224, 0.8765), (0.6224, 0.9378),
            (0.5246, 0.9378),
        ),
    ),
}

# =============================================================================
# Etiquetas de las zonas
# =============================================================================

# Número de la zona → punto donde va su etiqueta. Es el punto de dentro de
# la zona más alejado de sus bordes, para que la etiqueta no caiga sobre
# una línea. Los Accesos (Z8) tienen una sola etiqueta, en el Acceso 2, el
# principal, porque el widget pone una etiqueta por zona. Va algo más abajo
# del centro de su rectángulo, porque el widget dibuja la etiqueta un poco
# por encima de su punto y el rectángulo es bajo.
POSICIONES_ETIQUETAS: dict[int, Punto] = {
    1: (0.3252, 0.3157),  # Escenario 1
    2: (0.1194, 0.7518),  # Escenario 2
    3: (0.5781, 0.7332),  # The Loop
    4: (0.7607, 0.1863),  # Escenarios 4 y 5
    5: (0.8040, 0.4059),  # Restauración
    6: (0.5892, 0.5028),  # Zona central
    7: (0.5500, 0.3102),  # VIP y The Club
    8: (0.3761, 0.9450),  # Accesos, en el Acceso 2
}

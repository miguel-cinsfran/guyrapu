# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Medidas geométricas de las ventanas de la galería, sin wx ni ventanas."""

from __future__ import annotations


def ancho(rect):
    return rect[2]


def alto(rect):
    return rect[3]


def derecha(rect):
    return rect[0] + rect[2]


def abajo(rect):
    return rect[1] + rect[3]


def area(rect):
    return max(0, rect[2]) * max(0, rect[3])


def visibles(controles):
    return [c for c in controles if c["visible"]]


def controles_medibles(controles, tamano):
    """El árbol menos la ventana de nivel superior, que no es un control.

    La galería escribe primero la ventana y su rectángulo es el tamaño total.
    Sus hijos directos siguen teniendo `padre` nulo y se comparan contra
    `[0, 0, *cliente]`, no contra la ventana.
    """
    if (controles and controles[0]["padre"] is None
            and controles[0]["rect"] == [0, 0, *tamano]):
        return list(controles[1:])
    return list(controles)


def area_interseccion(a, b):
    comun_x = min(derecha(a), derecha(b)) - max(a[0], b[0])
    comun_y = min(abajo(a), abajo(b)) - max(a[1], b[1])
    return max(0, comun_x) * max(0, comun_y)


def cabe_dentro(rect, contenedor):
    return (rect[0] >= contenedor[0] and rect[1] >= contenedor[1]
            and derecha(rect) <= derecha(contenedor)
            and abajo(rect) <= abajo(contenedor))


def area_solape(a, b):
    """Área que se pisan dos hermanos.

    La caja de grupo es hermana de los controles que encierra y los contiene
    enteros, así que no cuenta como solape con ellos.
    """
    if (a["clase"] == "wxStaticBox" and b["clase"] != "wxStaticBox"
            and cabe_dentro(b["rect"], a["rect"])):
        return 0
    if (b["clase"] == "wxStaticBox" and a["clase"] != "wxStaticBox"
            and cabe_dentro(a["rect"], b["rect"])):
        return 0
    return area_interseccion(a["rect"], b["rect"])


# Viven fuera del área cliente: no se recortan contra ella ni dejan margen.
BARRAS_FUERA_DEL_CLIENTE = frozenset((
    "wxStatusBar", "wxToolBar", "wxMenuBar"))

# Sus hijos son piezas internas y el borde nativo las saca unos píxeles del
# padre. El control compuesto sí se mide. Medido el 20/11/2026.
CONTENEDORES = frozenset((
    "wxPanel", "wxFrame", "wxDialog", "wxWindow", "wxScrolledWindow",
    "wxScrolledCanvas", "wxStaticBox", "wxRadioBox",
    "wxNotebook", "wxListbook", "wxTreebook", "wxChoicebook",
    "wxAuiNotebook",
))

# La caja de grupo y la caja de opciones dibujan su título; los demás
# contenedores solo prestan su nombre accesible, que no se ve. Medido el
# 20/11/2026.
CONTENEDORES_SIN_TITULO = CONTENEDORES - {"wxStaticBox", "wxRadioBox"}

# La lista de pestañas o categorías de un libro es una pieza interna aunque
# el libro sea un contenedor. Medido el 20/11/2026.
LIBROS = frozenset((
    "wxNotebook", "wxListbook", "wxTreebook", "wxChoicebook",
    "wxAuiNotebook",
))
LISTAS_DE_LIBRO = frozenset((
    "wxListView", "wxListCtrl", "wxTreeCtrl", "wxChoice", "wxListBox",
))

# Lo que cuelga de estos se ve al desplazar: no está recortado y no guarda
# una distancia fija al borde del área cliente. Medido el 20/11/2026.
CONTENEDORES_CON_DESPLAZAMIENTO = frozenset((
    "wxScrolledWindow", "wxScrolledCanvas",
))


def medibles_de(ventana):
    """Controles medibles de una ventana: sin la raíz ni las barras."""
    controles = controles_medibles(ventana["controles"], ventana["tamano"])
    return [c for c in visibles(controles)
            if c["clase"] not in BARRAS_FUERA_DEL_CLIENTE]


def hermanos(controles):
    grupos = {}
    for c in visibles(controles):
        grupos.setdefault(c["padre"], []).append(c)
    return grupos


def hermanos_por_clase(controles):
    """Hermanos agrupados por clase, además de por padre.

    Un texto y un campo difieren uno o dos píxeles por el borde nativo del
    campo: eso no es una desalineación de quien diseñó la ventana.
    """
    grupos = {}
    for c in visibles(controles):
        grupos.setdefault((c["padre"], c["clase"]), []).append(c)
    return grupos


def columnas(controles):
    grupos = {}
    for c in visibles(controles):
        grupos.setdefault((c["padre"], c["rect"][0]), []).append(c)
    for grupo in grupos.values():
        grupo.sort(key=lambda c: c["rect"][1])
    return grupos


def huecos(columna):
    """Huecos entre consecutivos apilados; el solape lo mide otra regla."""
    return [siguiente["rect"][1] - abajo(anterior["rect"])
            for anterior, siguiente in zip(columna, columna[1:])
            if apilados(anterior["rect"], siguiente["rect"])]


def apilados(a, b):
    return abajo(a) <= b[1] or abajo(b) <= a[1]


def envolvente(controles):
    if not controles:
        return None
    izquierda = min(c["rect"][0] for c in controles)
    arriba = min(c["rect"][1] for c in controles)
    return [izquierda, arriba,
            max(derecha(c["rect"]) for c in controles) - izquierda,
            max(abajo(c["rect"]) for c in controles) - arriba]


def margen_exterior(controles, cliente):
    if not controles:
        return None
    return min(min(c["rect"][0], c["rect"][1],
                   cliente[0] - derecha(c["rect"]),
                   cliente[1] - abajo(c["rect"])) for c in controles)


def _por_id(controles):
    return {c["id"]: c for c in controles}


def _padre(control, por_id):
    if control["padre"] is None:
        return None
    return por_id.get(control["padre"])


def es_pieza_interna(control, por_id):
    """Si el control es parte de un compuesto y no un control suelto."""
    padre = _padre(control, por_id)
    if padre is None:
        return False
    if padre["clase"] not in CONTENEDORES:
        return True
    return (padre["clase"] in LIBROS
            and control["clase"] in LISTAS_DE_LIBRO)


def contenedor_medible(control, por_id, cliente):
    """El rectángulo que limita al control, o None si algún ancestro se desplaza."""
    padre = _padre(control, por_id)
    if padre is None:
        return [0, 0, *cliente]
    actual = padre
    while actual is not None:
        if actual["clase"] in CONTENEDORES_CON_DESPLAZAMIENTO:
            return None
        actual = _padre(actual, por_id)
    return padre["rect"]


def para_recorte(ventana):
    """Medibles de recorte y su índice por id, sin piezas internas."""
    medibles = medibles_de(ventana)
    por_id = _por_id(medibles)
    utiles = [c for c in medibles if not es_pieza_interna(c, por_id)]
    return utiles, por_id


def para_solape(ventana):
    """Controles de solape, sin las piezas internas de los compuestos."""
    controles = controles_medibles(ventana["controles"], ventana["tamano"])
    por_id = _por_id(controles)
    return [c for c in controles if not es_pieza_interna(c, por_id)]


def para_margen(ventana):
    """Controles sueltos de margen, sin los que cuelgan de un padre que se desplaza."""
    medibles = medibles_de(ventana)
    por_id = _por_id(medibles)
    cliente = ventana["cliente"]
    sueltos = [c for c in medibles if c["clase"] not in CONTENEDORES]
    return [c for c in sueltos
            if contenedor_medible(c, por_id, cliente) is not None]


def para_ritmo(ventana):
    """Columnas de controles sueltos, agrupadas por padre y borde izquierdo."""
    controles = controles_medibles(ventana["controles"], ventana["tamano"])
    por_id = _por_id(controles)
    utiles = [c for c in controles
              if c["clase"] not in CONTENEDORES
              and not es_pieza_interna(c, por_id)]
    return columnas(utiles)


# Al partir por palabras, cada renglón deja libre hasta una palabra.
APROVECHADO = 0.85


def texto_cabe(control, relleno):
    texto, alto_letra = control["texto_px"][:2]
    ancho, alto = control["rect"][2:]
    if texto + relleno <= ancho:
        return True
    if control["clase"] != "wxStaticText" or alto_letra <= 0:
        return False
    renglones = alto // alto_letra
    return renglones > 1 and texto <= renglones * ancho * APROVECHADO


BORDE_ESPERADO_PX = 24
CLASES_BORDE_EXCEPTUADAS = frozenset((
    "VentanaPrincipal", "VentanaBuscar", "CuadroMensaje"))
# El texto sin marco va sangrado 10 px dentro del marco que pinta la piel;
# las listas, 4 px. Se descuenta para medir el borde visible.
SANGRADO_BORDE = {
    "wxTextCtrl": (10, 0), "wxSpinCtrl": (10, 0),
    "wxSpinCtrlDouble": (10, 0),
    "wxListBox": (4, 4), "wxCheckListBox": (4, 4),
    "wxListCtrl": (4, 4), "wxListView": (4, 4),
}


def _ancestros(control, por_id):
    vistos = set()
    padre = control.get("padre")
    while padre is not None and padre not in vistos:
        vistos.add(padre)
        yield padre
        nodo = por_id.get(padre)
        padre = nodo.get("padre") if nodo else None


def _bandas(ventana):
    """Paneles a sangre arriba o abajo, con su rectángulo."""
    ancho, alto = ventana["cliente"]
    halladas = {}
    for c in ventana["controles"]:
        if not c["visible"] or c["clase"] != "wxPanel":
            continue
        x, y, w, h = c["rect"]
        if (x == 0 and w == ancho and 0 < h < alto
                and (y == 0 or y + h == alto)):
            halladas[c["id"]] = c
    return halladas


def _columna(ventana):
    """El borde final de la columna o dibujo de la izquierda, si lo hay."""
    ancho, alto = ventana["cliente"]
    columnas = [
        c for c in ventana["controles"]
        if c["visible"] and c["rect"][0] == 0 and c["rect"][1] == 0
        and 0 < c["rect"][2] < ancho - 50 and c["rect"][3] >= alto * 0.5]
    if not columnas:
        return None
    columna = max(columnas, key=lambda c: c["rect"][2] * c["rect"][3])
    return columna["rect"][0] + columna["rect"][2]


def _sangrado(clase):
    return SANGRADO_BORDE.get(clase, (0, 0))


def controles_de_borde(ventana):
    """Controles sueltos que cuentan para los bordes y el fondo a medir."""
    por_id = _por_id(ventana["controles"])
    bandas = _bandas(ventana)
    controles = []
    for c in para_margen(ventana):
        if c["id"] in bandas:
            continue
        if any(a in bandas for a in _ancestros(c, por_id)):
            continue
        controles.append(c)
    fondo = ventana["cliente"][1]
    for banda in bandas.values():
        if banda["rect"][1] > 0:
            fondo = min(fondo, banda["rect"][1])
    columna = _columna(ventana)
    if columna is not None:
        controles = [c for c in controles
                     if c["rect"][0] + c["rect"][2] > columna]
    return controles, fondo, columna


def _rect_de_borde(control):
    dx, dy = _sangrado(control["clase"])
    x, y, w, h = control["rect"]
    return x - dx, y - dy, w + 2 * dx, h + 2 * dy


def regla_bordes(ventana):
    """El contenido debe dejar 24 px a la izquierda, derecha y abajo."""
    if ventana.get("clase") in CLASES_BORDE_EXCEPTUADAS:
        return []
    controles, fondo, columna = controles_de_borde(ventana)
    if not controles:
        return []
    ancho = ventana["cliente"][0]
    medidos = [(c, *_rect_de_borde(c)) for c in controles]
    lados = [
        ("izquierdo", min(medidos, key=lambda item: item[1] - (columna or 0)),
         lambda item: item[1] - (columna or 0)),
    ]
    if columna is None:
        lados += [
            ("derecho", min(
                medidos, key=lambda item: ancho - item[1] - item[3]),
             lambda item: ancho - item[1] - item[3]),
            ("inferior", min(
                medidos, key=lambda item: fondo - item[2] - item[4]),
             lambda item: fondo - item[2] - item[4]),
        ]
    hallazgos = []
    for lado, elegido, distancia_de in lados:
        distancia = distancia_de(elegido)
        if distancia == BORDE_ESPERADO_PX:
            continue
        detalle = (f"a {distancia} px del borde {lado}, "
                   f"se esperan {BORDE_ESPERADO_PX} px")
        hallazgos.append({
            "gravedad": "aviso", "regla": "bordes",
            "muestra": ventana["muestra"], "pagina": ventana.get("pagina"),
            "control": elegido[0]["nombre"], "detalle": detalle,
        })
    return hallazgos

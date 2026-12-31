# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Lleva el foco a una opción de Preferencias, abriendo su categoría.

Las entradas salen del catálogo y de las categorías. `EXCEPCIONES` reúne
las pocas opciones sin un control con su nombre en la página. Si el control
existe pero está oculto o deshabilitado, el foco queda en otro visible y se
avisa que depende de otra opción de la categoría.
"""

from __future__ import annotations

import wx

from guyrapu.core import catalogo_ajustes
from guyrapu.core import categorias_preferencias
from guyrapu.core.avisos_tiktok import EVENTOS
from guyrapu.core.busqueda_opciones import Entrada, normalizar
from guyrapu.core.comando_clip import COMANDO as COMANDO_CLIP
from guyrapu.core.idioma import N_, _
from guyrapu.ui import formulario
from guyrapu.ui.accesibilidad import anunciar_con_sonido
from guyrapu.ui.preferencias_comun import nombre_de_etiqueta

# Traductores: opción oculta o deshabilitada; {opcion} es su nombre.
TEXTO_NO_DISPONIBLE = N_(
    "{opcion} no está disponible ahora. Depende de otra opción de esta "
    "categoría.")


_EVENTOS = ("superchat", "miembro", "entrada", "me_gusta", "seguir",
            "compartir", "cofre", "encuesta", "meta", "batalla", "comando")
_FUERA = ("youtube_privacidad", "youtube_latencia", "youtube_categoria",
          "youtube_ninos", "youtube_dvr")

# (tipo, dato, motivo). Las claves son las del catálogo de ajustes.
EXCEPCIONES = {
    ("transmision", "clips_chat"): (
        "alias", N_("Permitir {comando} en el chat"),
        "La página lo llama «!clip»; el resultado muestra ese nombre."),
    **{("eventos", clave): (
        "evento", clave, "Preferencias lo muestra en la lista Eventos.")
       for clave in _EVENTOS},
    **{("transmision", clave): (
        "omitir", "", "No está en Preferencias; se ajusta al transmitir.")
       for clave in _FUERA},
}


def _entrada_de(ajuste, categoria: str):
    excepcion = EXCEPCIONES.get((ajuste.seccion, ajuste.clave))
    if excepcion is not None:
        tipo, dato, _motivo = excepcion
        if tipo == "omitir":
            return None
        if tipo == "alias":
            nombre = _(dato).format(comando=COMANDO_CLIP)
            return Entrada(nombre, categoria,
                           ("opcion", ajuste.seccion, ajuste.clave))
        if tipo == "evento":
            return Entrada(_(ajuste.rotulo), categoria, ("evento", dato))
    return Entrada(_(ajuste.rotulo), categoria,
                   ("opcion", ajuste.seccion, ajuste.clave))


def entradas() -> list:
    """Opciones del catálogo y categorías, ya traducidas y en orden."""
    por_categoria = {}
    for ajuste in catalogo_ajustes.AJUSTES:
        por_categoria.setdefault(ajuste.categoria, []).append(ajuste)
    resultado = []
    for categoria in categorias_preferencias.CATEGORIAS:
        titulo = _(categoria)
        resultado.append(Entrada(titulo, titulo, ("categoria",)))
        for ajuste in por_categoria.get(categoria, ()):
            entrada = _entrada_de(ajuste, titulo)
            if entrada is not None:
                resultado.append(entrada)
    return resultado


def _clave_nombre(texto) -> str:
    return normalizar(nombre_de_etiqueta(str(texto or "")))


def _con_etiqueta_propia(control) -> bool:
    return isinstance(control, (
        wx.Button, wx.CheckBox, wx.RadioButton, wx.ToggleButton, wx.RadioBox))


def _controles_de(panel):
    etiqueta_previa = ""
    for hijo in panel.GetChildren():
        if isinstance(hijo, wx.StaticText):
            if getattr(hijo, "_titulo_pagina", False):
                continue
            if not formulario.es_titulo_de_seccion(hijo):
                etiqueta_previa = hijo.GetLabel()
            continue
        if not isinstance(hijo, wx.Control):
            continue
        claves = {_clave_nombre(hijo.GetName())}
        if _con_etiqueta_propia(hijo):
            claves.add(_clave_nombre(hijo.GetLabel()))
        elif etiqueta_previa:
            claves.add(_clave_nombre(etiqueta_previa))
        claves.discard("")
        yield hijo, claves


def _abrir_pagina(dialogo, titulo: str):
    for indice in range(dialogo.nb.GetPageCount()):
        if dialogo.nb.GetPageText(indice) != titulo:
            continue
        dialogo._libro_perezoso.construir(indice)
        if dialogo.nb.GetSelection() != indice:
            dialogo.nb.SetSelection(indice)
        panel = dialogo._libro_perezoso._paneles[indice]
        panel.Layout()
        return panel
    return None


def _control_para(panel, entrada):
    clave = _clave_nombre(entrada.nombre)
    for control, claves in _controles_de(panel):
        if clave in claves:
            return control
    return None


def _puede_recibir_foco(control) -> bool:
    return bool(control is not None
                and isinstance(control, wx.Control)
                and not isinstance(control, wx.StaticText)
                and control.IsShown() and control.IsEnabled()
                and control.AcceptsFocusFromKeyboard())


def _primer_control(panel):
    for control in panel.GetChildren():
        if _puede_recibir_foco(control):
            return control
    return None


def _foco_cercano(panel, control):
    controles = [hijo for hijo in panel.GetChildren()
                 if isinstance(hijo, wx.Control)
                 and not isinstance(hijo, wx.StaticText)]
    try:
        posicion = controles.index(control)
    except ValueError:
        posicion = len(controles)
    for previo in reversed(controles[:posicion]):
        if _puede_recibir_foco(previo):
            return previo
    return _primer_control(panel)


def _ir_a_evento(dialogo, entrada):
    panel = _abrir_pagina(dialogo, entrada.categoria)
    if panel is None:
        return
    pagina = getattr(dialogo, "pagina_eventos", None)
    if pagina is None:
        return
    lista = pagina.lista_eventos
    claves = [clave for clave, _fabrica in EVENTOS]
    if entrada.destino[1] not in claves:
        return
    indice = claves.index(entrada.destino[1])
    lista.Select(indice)
    lista.Focus(indice)
    lista.EnsureVisible(indice)
    evento = wx.ListEvent(wx.wxEVT_LIST_ITEM_SELECTED, lista.GetId())
    evento.SetEventObject(lista)
    evento.SetIndex(indice)
    lista.GetEventHandler().ProcessEvent(evento)
    lista.SetFocus()


def _ir_a_opcion(dialogo, entrada):
    panel = _abrir_pagina(dialogo, entrada.categoria)
    if panel is None:
        return
    control = _control_para(panel, entrada)
    if control is None:
        return
    if control.IsShown() and control.IsEnabled():
        control.SetFocus()
        return
    foco = _foco_cercano(panel, control)
    if foco is not None:
        foco.SetFocus()
    anunciar_con_sonido(
        _(TEXTO_NO_DISPONIBLE).format(opcion=entrada.nombre), "aviso")


def ir_a(dialogo, entrada) -> None:
    """Elige la categoría de la entrada y mueve el foco a su control."""
    tipo = entrada.destino[0] if entrada.destino else ""
    if tipo == "categoria":
        panel = _abrir_pagina(dialogo, entrada.nombre)
        if panel is not None:
            control = _primer_control(panel)
            if control is not None:
                control.SetFocus()
    elif tipo == "evento":
        _ir_a_evento(dialogo, entrada)
    else:
        _ir_a_opcion(dialogo, entrada)

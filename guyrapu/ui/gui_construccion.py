# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Construcción de la ventana principal y de sus páginas.

Única razón para cambiar: qué controles tiene la ventana principal y cómo se
acomodan. Las funciones reciben el marco, como `gui_menu.construir_menu(frame)`.
"""

from __future__ import annotations

import wx

from guyrapu.capture import chat_adicional
from guyrapu.capture import metadatos
from guyrapu.capture import redaccion
from guyrapu.core import diagnostico
from guyrapu.core.idioma import _
from guyrapu.ui import acomodo_principal
from guyrapu.ui import comando_directo
from guyrapu.ui import globo_de_fila, gui_cierre
from guyrapu.ui import icono_app
from guyrapu.ui import paleta
from guyrapu.ui import recientes_inicio as recientes
from guyrapu.ui import riel
from guyrapu.ui import tema
from guyrapu.ui.accesibilidad import (
    enlazar_anuncio_de_pestana, nombre_accesible)
from guyrapu.ui.barra_estado import anchos_barra_estado
from guyrapu.ui.busqueda_teclado import instalar_busqueda_tipo
from guyrapu.ui.campo_enlace import CampoEnlace
from guyrapu.ui.chat_vacio import filas_de_chat, poner_linea_vacia
from guyrapu.ui.chat_vivo import ControladorChat
from guyrapu.ui.gui_redactar import PanelRedactar
from guyrapu.ui.skin import barra_estado as piel_barra_estado
from guyrapu.ui import texto_a_medida
from guyrapu.ui.skin import filas, letra
from guyrapu.ui.tema import _T, _pintar, _tc, _titulo, poner_fuente_de_lista
from guyrapu.youtube import cuota_pagina

logger = diagnostico.obtener_logger(__name__)


def construir(frame):
    # Importes diferidos para evitar el ciclo (esos módulos importan de gui).
    from guyrapu.ui.gui_comentarios import ComentariosPanel
    from guyrapu.player.reproductor import ReproductorPanel
    from guyrapu.ui import gui as _gui

    panel = wx.Panel(frame, name="PanelPrincipal")
    vs = wx.BoxSizer(wx.VERTICAL)
    hs = wx.BoxSizer(wx.HORIZONTAL)

    _barra_superior(frame, panel)
    _zona_contenido(frame, panel, vs, ComentariosPanel, ReproductorPanel)
    frame._riel = riel.armar(frame, panel, hs, vs)
    frame._acomodo = acomodo_principal.Acomodo(
        panel, frame._titulo_enlace, frame._etiqueta_enlace, frame.txt_url,
        (frame.btn_conectar, frame._boton_directo.boton), frame.lbl_tipo,
        vs=vs, zona=frame._zona, cuaderno=frame.nb,
        reproductor=frame._rep_panel, recientes=frame._inicio, frame=frame,
        riel=frame._riel)

    panel.SetSizer(hs)
    frame._panel_principal = panel

    # Control de la música: nace sin tocar VLC ni el disco.
    from guyrapu.ui import gui_musica
    frame._musica = gui_musica.ControlMusica(frame)

    # Regiones que recorre F6 / Shift+F6.
    frame._region_idx = _gui.REG_CONTENIDO
    frame._regiones = [
        lambda: frame.txt_url.SetFocus(),
        frame._foco_contenido,
        frame._rep_panel.anclar_foco,
        frame._riel.anclar_foco,
    ]

    frame.sb = frame.CreateStatusBar(4, name="BarraEstado")
    if not tema.ALTO_CONTRASTE:
        frame.sb.SetFont(letra.fuente(15))
        frame.sb.SetStatusStyles([wx.SB_FLAT] * 4)
    _pintar(frame.sb, bg=_T.bg, fg=_T.dim)
    piel_barra_estado.vestir(frame.sb)
    frame.sb.SetStatusWidths(
        anchos_barra_estado(lambda t: frame.sb.GetTextExtent(t)[0]))
    frame._actualizar_sb()
    frame._set_conectado_ui(False)   # estado inicial: desconectado
    paleta.pintar_ventana(frame)
    frame._titulo_enlace.SetFont(letra.fuente(24, True))
    _pintar(frame._titulo_enlace, fg=_T.text)
    icono_app.poner(frame)


def _barra_superior(frame, panel):
    from guyrapu.ui import gui as _gui

    # ── Barra superior: URL + tipo + Conectar ──
    lbl = wx.StaticText(panel, label=_("&Enlace o ID:"), name="EtiquetaURL")
    _titulo(lbl)
    frame._etiqueta_enlace = lbl
    frame.txt_url = CampoEnlace(panel, style=wx.TE_PROCESS_ENTER, name=_("Enlace del directo o vídeo"))
    frame.txt_url.SetToolTip(
        _("Enlace de YouTube (directo o vídeo) o de un directo de TikTok "
          "(tiktok.com/@usuario/live). También vale el ID de 11 caracteres de "
          "YouTube. Pulsa Intro para conectar."))
    # Traductores: nombre accesible del botón para conectar.
    frame.btn_conectar = wx.Button(panel, label=_("&Conectar"), name=_("Conectar"))
    frame.btn_conectar.SetFont(frame.btn_conectar.GetFont().Bold())
    from guyrapu.ui.boton_directo import BotonDirecto
    frame._boton_directo = BotonDirecto(
        panel, frame.btn_conectar, frame, comando_directo.ComandoDirecto(frame))
    frame.lbl_tipo = wx.StaticText(panel, label=frame._texto_tipo, name="TipoVideo")
    _pintar(frame.lbl_tipo, fg=_T.dim)
    # Ancho mínimo fijo: si no, el mínimo del sizer (y el piso de la
    # ventana) seguiría al texto sin partir, es decir, al ancho actual.
    frame.lbl_tipo.SetMinSize((200, -1))
    frame.lbl_tipo.Wrap(_gui.ANCHO_DEFECTO - 40)
    # Traductores: título de la ventana principal sin conexión.
    frame._titulo_enlace = wx.StaticText(
        panel, label=_("Conectar a un directo o vídeo"), name="TituloEnlace")
    frame._titulo_enlace.SetFont(letra.fuente(24, True))
    _pintar(frame._titulo_enlace, fg=_T.text)


def _zona_contenido(frame, panel, vs, ComentariosPanel, ReproductorPanel):
    # ── Zona de contenido: notebook + reproductor. Se oculta hasta que hay
    # conexión y se vuelve a ocultar al desconectar (queda solo la barra
    # superior), para que no aparezca todo a medio cargar. ──
    frame._zona = wx.Panel(panel, name="ZonaContenido")
    zvs = wx.BoxSizer(wx.VERTICAL)

    # Traductores: cuaderno con los paneles.
    frame.nb = wx.Notebook(frame._zona, name=_("Paneles"))
    _tc(frame.nb, bg=_T.surface)
    frame._pag_chat = construir_pagina_chat(frame, frame.nb)
    frame._com_panel = ComentariosPanel(frame.nb, frame._cola, frame._config)
    frame.nb.AddPage(frame._pag_chat, _("Chat del directo"))
    # Traductores: pestaña de comentarios.
    frame.nb.AddPage(frame._com_panel, _("Comentarios"))
    # Pestaña de información del vídeo (solo lectura). Se añade SIEMPRE al
    # final, para no alterar los índices de Chat/Comentarios, y se puede
    # ocultar por preferencia. La rellena set_metadatos con lo de yt-dlp.
    frame._pag_info = construir_pagina_info(frame, frame.nb)
    frame._metadatos = {}
    if bool(frame._config.get("mostrar_metadatos", True)):
        # Traductores: pestaña con los datos del vídeo.
        frame.nb.AddPage(frame._pag_info, _("Información"))
    else:
        frame._pag_info.Hide()
    # Piso para que la lista del chat, los comentarios y la información no
    # queden aplastados por el reproductor en ventanas bajas: 170 dejaba
    # ver 2-3 mensajes; con esto se ven varios más sin tocar el reproductor.
    frame.nb.SetMinSize((-1, 260))
    zvs.Add(frame.nb, 1, wx.EXPAND | wx.BOTTOM, 10)

    # Con proporciones en los dos, wx divide el mínimo entre las partes y lo
    # infla: el reproductor manda el piso de toda la zona. Solo el cuaderno crece.
    frame._rep_panel = ReproductorPanel(frame._zona, frame._config)
    # Al alternar los botones del reproductor (desde su interruptor o el menú),
    # sincronizamos la casilla del menú y persistimos la preferencia.
    frame._rep_panel.on_botones_toggle = frame._on_botones_rep_cambio
    zvs.Add(frame._rep_panel, 0, wx.EXPAND)

    frame._zona.SetSizer(zvs)
    vs.Add(frame._zona, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)
    frame._zona.Hide()
    frame._inicio = recientes.armar(
        panel, vs, frame._zona, frame._reconectar_desde_historial)


def construir_pagina_chat(frame, parent) -> wx.Panel:
    from guyrapu.ui import gui as _gui

    pag = wx.Panel(parent, name="PaginaChat")
    vs = wx.BoxSizer(wx.VERTICAL)

    lbl = wx.StaticText(pag, label=_("Mensajes del chat:"), name="EtiquetaChat")
    _pintar(lbl, fg=_T.text)
    vs.Add(lbl, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)

    frame.lb_chat = wx.ListBox(
        pag, style=filas.estilo(), name=_("Chat del directo"))
    pt = int(frame._config.get("tamanio_fuente_chat", 12))
    poner_fuente_de_lista(frame.lb_chat, pt)
    frame.lb_chat.SetToolTip(
        _("Mensajes del chat. Intro copia el mensaje. "
          "La tecla de aplicaciones abre el menú contextual."))
    # msaa=False: ver el porqué en nombre_accesible() (lista dinámica).
    nombre_accesible(frame.lb_chat, _("Chat del directo"), msaa=False)
    frame.chat_vivo = ControladorChat(
        frame.lb_chat, _gui.MAX_ITEMS_CHAT,
        activo=lambda: frame._alive and frame._conectado,
        autor_oculto=lambda autor: frame._chat_acciones._autor_esta_oculto(autor),
        formatear=lambda *args: frame._chat_acciones._format_display(*args),
        al_superchat=frame._sumar_superchat,
        config=frame._config, varios_chats=chat_adicional.activo,
        al_registro=lambda registro: frame._riel.registrar_mensaje(registro))
    frame._chat_acciones.lb_chat = frame.lb_chat
    frame._chat_acciones.chat_vivo = frame.chat_vivo
    frame._boton_chat = frame._chat_acciones.poner_boton()
    frame._globo_chat = globo_de_fila.GloboDeFila(frame.lb_chat)
    poner_linea_vacia(frame.lb_chat, frame._conectado)
    vs.Add(frame.lb_chat, 1, wx.EXPAND | wx.ALL, 8)

    from guyrapu.ui import envio_redes
    frame._panel_redactar = PanelRedactar(
        pag, _("&Mensaje:"), redaccion.MAXIMO_CHAT, frame._enviar_live_redactado,
        al_preparar=lambda: envio_redes.preparar(frame),
        al_enfocar=lambda: envio_redes.refrescar(frame))
    vs.Add(frame._panel_redactar, 0,
           wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

    pag.SetSizer(vs)
    frame._actualizar_motivo_redaccion()
    # Mensajes recientes: lee con Ctrl+Mayús y un número, también fuera.
    # Nace acá, donde ya existe lb_chat.
    from guyrapu.ui import chat_recientes
    frame._recientes = chat_recientes.LecturaRecientes(
        frame, frame.lb_chat, frame._config, frame._cola, frame._chat_acciones)
    return pag


def construir_pagina_info(frame, parent) -> wx.Panel:
    pag = wx.Panel(parent, name="PaginaInfo")
    vs = wx.BoxSizer(wx.VERTICAL)

    lbl = wx.StaticText(pag, label=_("Información del vídeo:"), name="EtiquetaInfo")
    _titulo(lbl)
    vs.Add(lbl, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)

    # Solo lectura y multilínea. TE_AUTO_URL (con TE_RICH2, necesario en
    # Windows) hace clicables los enlaces de la descripción SIN romper la
    # lectura con NVDA, que recorre el cuadro como texto normal (flechas,
    # selección, copiar). Es la opción accesible frente a un wx.html.
    frame.txt_info = wx.TextCtrl(
        pag, value=metadatos.texto_vacio(False), name=_("Información del vídeo"),
        style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_AUTO_URL | wx.TE_RICH2)
    frame.txt_info.SetToolTip(
        _("Datos del vídeo: canal, vistas, descripción. Solo lectura. Para "
          "abrir un enlace, cópialo y pégalo en el navegador."))
    vs.Add(frame.txt_info, 0, wx.EXPAND | wx.ALL, 8)
    texto_a_medida.acomodar_info(frame.txt_info, pag, vs)

    pag.SetSizer(vs)
    frame.txt_info.Bind(wx.EVT_TEXT_URL, lambda event: on_info_url(frame, event))
    return pag


def on_info_url(frame, event):
    # TE_AUTO_URL dispara este evento para CADA movimiento del ratón sobre el
    # enlace; abrir solo al soltar el botón izquierdo (si no, abriría a cada
    # paso del cursor).
    mouse = event.GetMouseEvent()
    if mouse.LeftUp():
        url = frame.txt_info.GetRange(event.GetURLStart(), event.GetURLEnd())
        if url:
            import webbrowser
            webbrowser.open(url)
    else:
        event.Skip()


# ── Enlaces de eventos ───────────────────────────────────────────────────────

def enlazar_eventos(frame):
    from guyrapu.ui import gui_sesion
    frame.Bind(wx.EVT_CLOSE, lambda event: gui_cierre.on_close(frame, event))
    frame.Bind(wx.EVT_ACTIVATE, frame._on_activate)
    # En el panel, no en el frame: cuando el frame recibe EVT_SIZE el panel
    # aún tiene el tamaño viejo y cada Wrap iba un evento tarde.
    frame._panel_principal.Bind(
        wx.EVT_SIZE, lambda event: on_resize(frame, event))
    frame.btn_conectar.Bind(wx.EVT_BUTTON, frame._on_conectar)
    frame.txt_url.Bind(
        wx.EVT_TEXT_ENTER, lambda event: gui_sesion.on_enlace_enter(frame, event))
    enlazar_anuncio_de_pestana(frame.nb)
    frame.lb_chat.Bind(wx.EVT_LISTBOX_DCLICK,
                       lambda e: frame._chat_acciones._copiar_mensaje())
    enlazar_eventos_chat(frame)
    instalar_busqueda_tipo(frame.lb_chat, lambda: filas_de_chat(frame.lb_chat))


def enlazar_eventos_chat(frame):
    frame.lb_chat.Bind(wx.EVT_KEY_DOWN, frame._chat_acciones._on_chat_key)
    frame.lb_chat.Bind(wx.EVT_CHAR_HOOK, frame._chat_acciones._on_chat_char_hook)
    frame.lb_chat.Bind(wx.EVT_CONTEXT_MENU, frame._chat_acciones._on_chat_menu)


def on_resize(frame, event):
    # Primero el Wrap y luego Skip: así el Layout por defecto del panel ya
    # cuenta con la altura nueva de la etiqueta.
    ajustar_ancho_tipo(frame)
    event.Skip()
    _programar_alto_chat(frame)


def _programar_alto_chat(frame) -> None:
    if getattr(frame, "_alto_chat_pendiente", False):
        return
    frame._alto_chat_pendiente = True
    wx.CallAfter(ajustar_alto_chat, frame)


def ajustar_alto_chat(frame) -> None:
    """Agranda la ventana, sin salir de la pantalla, si el chat muestra menos de cinco filas."""
    frame._alto_chat_pendiente = False
    if not getattr(frame, "_alive", False) or frame.IsMaximized():
        return
    zona = getattr(frame, "_zona", None)
    lista = getattr(frame, "lb_chat", None)
    if zona is None or lista is None or not zona.IsShown() or not lista.IsShown():
        return
    filas = lista.GetCountPerPage()
    if filas <= 0 or filas >= 5:
        return
    cliente = lista.GetClientSize().height
    ancho, alto = frame.GetSize()
    tope = wx.Display(frame).GetClientArea().GetBottom() - frame.GetPosition().y
    if cliente <= 0 or alto >= tope:
        return
    alto_fila = _alto_fila_lista(lista)
    falta = 5 * alto_fila - cliente
    if falta <= 0:
        return
    frame.SetSize((ancho, min(alto + falta, tope)))


def _alto_fila_lista(lista) -> int:
    try:
        import ctypes
        from ctypes import wintypes
        u32 = ctypes.windll.user32
        u32.SendMessageW.argtypes = (wintypes.HWND, wintypes.UINT,
                                     wintypes.WPARAM, wintypes.LPARAM)
        u32.SendMessageW.restype = ctypes.c_ssize_t
        alto = int(u32.SendMessageW(lista.GetHandle(), 0x01A1, 0, 0))
        if alto > 0:
            return alto + 4
    except Exception as error:
        logger.debug("no se pudo medir la fila de la lista: %s", error)
    return max(1, lista.GetCharHeight())


def ajustar_ancho_tipo(frame) -> None:
    """Acomoda lbl_tipo junto al enlace o debajo, partido al ancho actual."""
    if not hasattr(frame, "lbl_tipo"):
        return
    try:
        acomodo = getattr(frame, "_acomodo", None)
        if acomodo is not None:
            acomodo._en_fila()
    except Exception as error:
        logger.debug("no se pudo ajustar el ancho del tipo de directo: %s", error)


def fijar_tipo(frame, texto: str) -> None:
    frame._texto_tipo = texto
    ajustar_ancho_tipo(frame)
    try:    frame._panel_principal.Layout()
    except Exception as error: logger.debug("no se pudo reajustar el panel: %s", error)


def ajustar_minimo_ventana(frame) -> None:
    """Piso real de la ventana: lo que pide el sizer (con el reproductor a
    la vista ronda los 850 px de alto, muy por encima de 640×480, y el
    vídeo quedaba cortado por abajo). Se limita a la pantalla y, si la
    ventana era más chica, se agranda para que quepa todo."""
    try:
        minimo = frame._panel_principal.GetSizer().GetMinSize()
        area = wx.Display(frame).GetClientArea()
        # Descontar título, menú, barra de estado y bordes.
        ancho = max(640, min(minimo.width, area.width - 40))
        alto = max(480, min(minimo.height, area.height - 110))
        frame.SetMinClientSize((ancho, alto))
        actual = frame.GetClientSize()
        if frame.IsMaximized() or (actual.width >= ancho and actual.height >= alto):
            return
        frame.SetClientSize((max(actual.width, ancho), max(actual.height, alto)))
        rect = frame.GetRect()
        x = max(area.x, min(rect.x, area.right - rect.width))
        y = max(area.y, min(rect.y, area.bottom - rect.height))
        if (x, y) != (rect.x, rect.y):
            frame.Move((x, y))
    except Exception as exc:
        logger.debug("ajustar mínimo de la ventana: %s", exc)


def iniciar_temporizadores(frame):
    from guyrapu.ui import gui as _gui
    from guyrapu.ui import gui_mcp

    gui_mcp.encender(frame)
    frame._timer = wx.Timer(frame)
    frame.Bind(wx.EVT_TIMER, frame._on_timer, frame._timer)
    frame._timer.Start(_gui.TIMER_STATUS_MS)
    frame._diagnostico_timer = wx.Timer(frame)
    frame.Bind(wx.EVT_TIMER, frame._on_diagnostico_timer, frame._diagnostico_timer)
    frame._diagnostico_timer.Start(_gui.TIMER_DIAGNOSTICO_MS)
    cuota_pagina.actualizar_en_segundo_plano()

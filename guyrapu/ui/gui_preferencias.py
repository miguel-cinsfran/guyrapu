# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Diálogo de Preferencias por categorías (accesible).

Cada categoría se construye recién al elegirla. Guardar escribe solo las
construidas con `config.guardar_opciones` y actualiza la config en memoria.
"""

from __future__ import annotations

import wx

from guyrapu.core import avisos_preferencias
from guyrapu.core import catalogo_ajustes
from guyrapu.core import categorias_preferencias
from guyrapu.core import diagnostico
from guyrapu.core import config as cfg
from guyrapu.core import config_mcp
from guyrapu.core import paths
from guyrapu.core.ini_tipado import separar_por_comas
from guyrapu.core.idioma import N_, _
from guyrapu.ui import (atajos_captura, ayuda_manual, confirmar, formulario,
                        recordar_lugar)
from guyrapu.ui import entradas_preferencias
from guyrapu.ui import gui_aplicar_preferencias
from guyrapu.ui import preferencias_buscar, preferencias_ir_a
from guyrapu.voice import sound_player as _snd
from guyrapu.ui.gui import _T, _tc, nombre_accesible
from guyrapu.ui.libro_perezoso import LibroPerezoso
from guyrapu.ui import paleta, tema
from guyrapu.ui.preferencias_comun import (
    ajustar_ancho_categorias, acomodar_preferencias, armar_dialogo,
    poner_titulo)
from guyrapu.ui.preferencias_general import OPCIONES_GENERAL, ofrecer_reinicio
from guyrapu.ui.preferencias_musica import OPCIONES_MUSICA
from guyrapu.ui.preferencias_lectura import OPCIONES_LECTURA
from guyrapu.ui.preferencias_eventos import OPCIONES_EVENTOS
from guyrapu.ui.preferencias_interfaz import OPCIONES_INTERFAZ
from guyrapu.ui.preferencias_guy import OPCIONES_GUY
from guyrapu.ui.preferencias_cola import OPCIONES_COLA
from guyrapu.ui.preferencias_conexion import OPCIONES_CONEXION
from guyrapu.ui.preferencias_mcp import OPCIONES_MCP
from guyrapu.ui.preferencias_reproductor import OPCIONES_REPRODUCTOR
from guyrapu.ui.skin import lienzo
from guyrapu.ui.skin.columna import PieDeColumna

logger = diagnostico.obtener_logger(__name__)

# Traductores: nombre de la categoría de Preferencias con la sesión de YouTube.
CATEGORIA_YOUTUBE = categorias_preferencias.YOUTUBE
# Traductores: rótulo del botón que abre la búsqueda de opciones.
BOTON_BUSCAR = N_("Buscar una opción…")

# Opciones que se guardan y se cargan con el mismo molde (leer el control,
# escribir el texto en el ini y copiar el valor a la config en memoria; y al
# revés, volcar la config en el control). Lo que no sigue ese molde va a mano
# en `_on_guardar`. Cada fila nombra el control, la sección y la clave del
# ini; el nombre en memoria, el tipo y el valor de fábrica salen del
# catálogo. El de fábrica es el que se escribe en el control cuando la config
# no trae la clave o la trae ilegible, y `test_preferencias_tabla` lo compara
# con el de `config_predeterminada` para que no se separen.
_FILAS_SIMPLES = (
    OPCIONES_INTERFAZ
    + OPCIONES_GUY
    + OPCIONES_REPRODUCTOR
) + OPCIONES_GENERAL + OPCIONES_LECTURA + OPCIONES_EVENTOS + (
    OPCIONES_COLA
    + OPCIONES_CONEXION
    + (
        ("sp_puerto_overlay", "overlay", "puerto"),
        ("cho_diseno_chat", "overlay", "diseno_chat"),
        ("chk_avisar_sobrecarga", "transmision", "avisar_sobrecarga"),
        ("chk_titulo_estado_obs", "transmision", "titulo_estado_obs"),
    )
) + OPCIONES_MUSICA + OPCIONES_MCP
_PUERTO_FABRICA = catalogo_ajustes.fabrica(catalogo_ajustes.ajuste("overlay", "puerto"))
_OPCIONES_SIMPLES = tuple(
    catalogo_ajustes.fila(*fila) for fila in _FILAS_SIMPLES)


class PreferenciasDialog(wx.Dialog):

    def __init__(self, parent, config: dict, perezosa: bool = False):
        # Redimensionable: quien ve poco puede agrandarlo; las páginas se
        # desplazan solas si no caben.
        super().__init__(parent, title=_("Preferencias"), size=(960, min(
            720, wx.Display().GetClientArea().height)),
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
                         name="DialogoPreferencias")
        self._config = config
        # [mcp] no se carga en `config.cargar_configuracion`; el canal la relee
        # del ini en cada pedido. Se vuelca acá para que la tabla común muestre
        # el estado real de los controles de Aplicaciones de IA.
        self._config.setdefault("mcp_activo", config_mcp.activo())
        self._config.setdefault("mcp_solo_mirar", config_mcp.solo_mirar())
        self._config.setdefault(
            "mcp_fuentes_en_vivo", config_mcp.fuentes_en_vivo())
        self._config.setdefault("mcp_avisos", config_mcp.avisos())
        self._ruta = paths.config_ini()
        self._cambios = False
        self._pendientes = []
        self._filas_cargadas = set()
        self.avisos = []
        self._build_ui(perezosa)
        self.nb.Bind(wx.EVT_LISTBOOK_PAGE_CHANGED,
                     lambda evento: (evento.Skip(), self._ajustar_minimo()))
        ayuda_manual.enlazar(self, "preferencias")
        self.Bind(wx.EVT_CHAR_HOOK, self._tecla_busqueda)
        # La letra nueva cambia lo que mide cada página: se viste antes de medir.
        paleta.pintar_ventana(self)
        self._ajustar_minimo()
        recordar_lugar.poner(self, "preferencias", self.Centre)

    def _build_ui(self, perezosa):
        panel = wx.Panel(self, name="PanelPreferencias")
        vs = wx.BoxSizer(wx.VERTICAL)

        # La lista se anuncia sola al recorrerla, a diferencia de las pestañas.
        self.nb = wx.Listbook(panel, name=_("Categorías de preferencias"))
        self.lista_categorias = self.nb.GetListView()
        # Traductores: nombre accesible de la lista de categorías.
        nombre_accesible(self.lista_categorias, _("Categorías"))
        _tc(self.lista_categorias, bg=_T.surface)
        self._libro_perezoso = LibroPerezoso(
            self.nb, self._entradas(), perezosa)
        ajustar_ancho_categorias(self.nb, self.lista_categorias)
        # Mínimo explícito: si no, el libro pide el «mejor tamaño» de la página
        # más alta (Atajos, más de 1200 px) y el sizer lo desbordaría en vez
        # de dejar que la página se desplace.
        self.nb.SetMinSize((320, 240))
        vs.Add(self.nb, 1, wx.EXPAND)

        self.btn_buscar = wx.Button(
            panel, label=_(BOTON_BUSCAR), name=_(BOTON_BUSCAR))
        self.btn_buscar.SetToolTip(_("Buscar una opción (Ctrl+F)"))
        paleta.tema.boton_secundario(self.btn_buscar)
        row = wx.BoxSizer(wx.HORIZONTAL)
        btn_guardar = wx.Button(panel, wx.ID_OK, _("&Guardar"), name="GuardarPreferencias")
        btn_cancelar = wx.Button(panel, wx.ID_CANCEL, _("&Cancelar"), name="CancelarPreferencias")
        paleta.tema.boton_principal(btn_guardar)
        row.Add(btn_guardar, 0, wx.RIGHT, 8)
        row.Add(btn_cancelar, 0)
        barra = wx.SystemSettings.GetMetric(wx.SYS_VSCROLL_X)
        derecha = wx.BoxSizer(wx.HORIZONTAL)
        derecha.Add(
            row, 0, wx.RIGHT, self.FromDIP(formulario.BORDE_LISTBOOK) + barra)
        abajo = wx.BoxSizer(wx.HORIZONTAL)
        abajo.Add(PieDeColumna(panel, self.lista_categorias), 0, wx.EXPAND)
        self._hueco_pie = abajo.AddSpacer(self.FromDIP(12))
        abajo.Add(self.btn_buscar, 0,
                  wx.TOP | wx.BOTTOM | wx.ALIGN_CENTER_VERTICAL,
                  self.FromDIP(12))
        abajo.AddStretchSpacer()
        abajo.Add(derecha, 0, wx.TOP | wx.BOTTOM, self.FromDIP(12))
        vs.Add(abajo, 0, wx.EXPAND)

        armar_dialogo(self, panel, vs)
        lienzo.lienzo(panel, self._pintar_separador)
        btn_guardar.Bind(wx.EVT_BUTTON, self._on_guardar)
        self.btn_buscar.Bind(wx.EVT_BUTTON, self._abrir_busqueda)
        self._cargar_opciones_simples()
        self._perezoso = perezosa
        self.lista_categorias.SetFocus()

    def _abrir_busqueda(self, _evento=None):
        preferencias_buscar.abrir(self)

    def _tecla_busqueda(self, evento):
        if (evento.ControlDown() and not evento.AltDown()
                and not evento.ShiftDown()
                and evento.GetKeyCode() in (ord("F"), ord("f"))):
            self._abrir_busqueda()
            return
        evento.Skip()

    def _pintar_separador(self, _dc, gc, tamano):
        if tema.ALTO_CONTRASTE:
            return
        y = self.nb.GetPosition().y + self.nb.GetSize().height
        if y <= 0:
            return
        x_columna = self.lista_categorias.GetSize().width
        if tamano.x > x_columna:
            gc.SetPen(wx.TRANSPARENT_PEN)
            gc.SetBrush(wx.Brush(_T.field))
            gc.DrawRectangle(
                x_columna, y, tamano.x - x_columna, tamano.y - y)
        gc.SetPen(wx.Pen(_T.edge, self.FromDIP(1)))
        gc.StrokeLine(0, y, tamano.x, y)

    def _entradas(self):
        return entradas_preferencias.entradas(self)

    def _envolver(self, titulo, fabrica):
        def armar(parent):
            panel = poner_titulo(fabrica(parent), titulo)
            for hijo in panel.GetChildren():
                if getattr(hijo, "_titulo_pagina", False):
                    item = panel.GetSizer().GetItem(hijo)
                    if item is not None:
                        item.SetBorder(formulario.BORDE_LISTBOOK)
                    break
            if getattr(self, "_perezoso", False):
                self._cargar_opciones_simples()
                wx.CallAfter(self._ajustar_minimo)
            return panel
        return armar

    def _cargar_opciones_simples(self):
        """Vuelca la config en los controles de la tabla. El valor por
        defecto de cada fila es el de fábrica, y se usa tanto si la config no
        trae la clave como si el valor no se puede convertir al tipo."""
        for atributo, _seccion, _clave, en_memoria, tipo, por_defecto in _OPCIONES_SIMPLES:
            if atributo in self._filas_cargadas or not hasattr(self, atributo):
                continue
            control = getattr(self, atributo)
            try:
                valor = tipo(self._config.get(en_memoria, por_defecto))
            except (TypeError, ValueError):
                valor = por_defecto
            control.SetValue(valor)
            self._filas_cargadas.add(atributo)

    def _paginas(self):
        return (self.nb.GetPage(i) for i in range(self.nb.GetPageCount()))

    def _ajustar_minimo(self):
        """Ancho mínimo para que la página elegida entre entera.

        El alto no sigue a la página, que se desplaza sola: la ventana no
        cambia de tamaño al pasar de una categoría a otra.
        """
        try:
            actual = self.GetSize()
            alto = acomodar_preferencias(self)
            real = self._libro_perezoso._paneles[0]
            x = (real.GetScreenPosition().x - self.ClientToScreen((0, 0)).x
                 + self.FromDIP(formulario.BORDE_LISTBOOK)
                 - self.lista_categorias.GetSize().width)
            if x > 0 and self._hueco_pie.GetSpacer().width != x:
                self._hueco_pie.AssignSpacer((x, 0))
                acomodar_preferencias(self)
            self.Layout()
            visible = self.nb.GetPage(0).GetClientSize().width
            necesario = max(p.GetSizer().GetMinSize().width
                            for i, p in enumerate(self._paginas())
                            if self._libro_perezoso.construida(i))
            barra = wx.SystemSettings.GetMetric(wx.SYS_VSCROLL_X)
            # Solo agranda: una página construida después puede pedir más ancho.
            ancho = max(self.GetSize().width - visible + necesario + barra,
                        self.GetMinSize().width)
            self.SetMinSize((ancho, alto))
            if actual.width < ancho or actual.height < alto:
                self.SetSize((max(actual.width, ancho), max(actual.height, alto)))
        except Exception as exc:
            logger.debug("mínimo del diálogo de preferencias: %s", exc)

    def _pagina_de(self, atributo, clase, argumentos, parent):
        # La página vive en su módulo (composición); el diálogo conserva
        # los atributos públicos de los controles para las pruebas y la tabla.
        pagina = clase(*argumentos)
        setattr(self, atributo, pagina)
        panel = pagina.construir(parent)
        for nombre in tuple(f[0] for f in _OPCIONES_SIMPLES) + (
                "cho_tema", "txt_palabras", "txt_usuarios"):
            if hasattr(pagina, nombre):
                setattr(self, nombre, getattr(pagina, nombre))
        return panel

    def _set(self, seccion, clave, valor):
        self._pendientes.append((seccion, clave, valor))
        self._cambios = True

    def _volcar_controles(self, c):
        """Vuelca los controles y las páginas en la config y en los pendientes.

        Devuelve si el motor de voz elegido no está disponible."""
        for atributo, seccion, clave, en_memoria, tipo, _por_defecto in _OPCIONES_SIMPLES:
            if not hasattr(self, atributo):
                continue
            control = getattr(self, atributo)
            valor = control.GetValue() if tipo in (bool, str) else int(control.GetValue())
            texto = ("true" if valor else "false") if tipo is bool else str(valor)
            self._set(seccion, clave, texto)
            c[en_memoria] = valor

        if hasattr(self, "pagina_sonidos") and self.pagina_sonidos.tema_cambiado():
            self._cambios = True
        motor_no_disponible = False
        if hasattr(self, "pagina_voz"):
            motor_no_disponible = self.pagina_voz.guardar(self._set, c)
        for nombre in ("pagina_transmision", "pagina_camara", "pagina_musica",
                       "pagina_estado", "pagina_eventos"):
            pagina = getattr(self, nombre, None)
            if pagina is not None:
                pagina.guardar(self._set, c)
        if hasattr(self, "pagina_descargas"):
            self.pagina_descargas.guardar()

        self._volcar_controles_manuales(c)

        # Los atajos ya vienen validados desde la captura (área + conflicto), así
        # que aquí solo se guardan; no hace falta revalidar por escritura.
        if hasattr(self, "pagina_atajos"):
            self.pagina_atajos.guardar(self._set, c)
        if hasattr(self, "pagina_ia"):
            self._pendientes.extend(self.pagina_ia._cambios_ia())
        if hasattr(self, "pagina_general"):
            self._pendientes.extend(self.pagina_general.cambios_canal())
        return motor_no_disponible

    def _volcar_controles_manuales(self, c):
        if hasattr(self, "txt_palabras"):
            palabras = self.txt_palabras.GetValue().strip()
            self._set("filtros", "palabras_silenciadas", palabras)
            c["palabras_silenciadas"] = separar_por_comas(palabras)
            usuarios = self.txt_usuarios.GetValue().strip()
            self._set("filtros", "usuarios_silenciados", usuarios)
            c["usuarios_silenciados"] = separar_por_comas(usuarios)

    def _on_guardar(self, event):
        c = self._config
        self._pendientes = []
        self._fallo_guardado = False
        registro_detallado_inicial = bool(c.get("registro_detallado", True))
        puerto_anterior = int(c.get("overlay_puerto", _PUERTO_FABRICA))
        motor_no_disponible = self._volcar_controles(c)

        if hasattr(self, "pagina_sonidos") and not self.pagina_sonidos.guardar():
            self._fallo_guardado = True
        if not cfg.guardar_opciones(self._ruta, self._pendientes):
            self._fallo_guardado = True

        _snd.reproducir("error" if self._fallo_guardado else "copiar")

        cambiados = []
        if c.get("registro_detallado", True) != registro_detallado_inicial:
            cambiados.append(("diagnostico", "registro_detallado"))
        if c.get("overlay_puerto", _PUERTO_FABRICA) != puerto_anterior:
            cambiados.append(("overlay", "puerto"))
        self.avisos = avisos_preferencias.avisos_al_guardar(
            self._fallo_guardado, motor_no_disponible, cambiados, c)
        self.EndModal(wx.ID_OK)

    def hubo_cambios(self) -> bool:
        return self._cambios


_ETIQUETAS_ATAJO = atajos_captura.ETIQUETAS
_mostrar_atajo = atajos_captura.mostrar_atajo
etiqueta_de_accion = atajos_captura.etiqueta_de_accion


def abrir_preferencias(parent, config: dict, pagina=None, avisos=None,
                        entrada=None) -> bool:
    """Devuelve True si se guardaron cambios (para aplicarlos en caliente).

    Si `pagina` coincide con una pestaña (p. ej. "YouTube"), esa queda elegida;
    sin `pagina`, igual. Una lista en `avisos` suma sus avisos para que la
    ventana principal los diga al recuperar el foco. Con `entrada`, el foco
    queda en esa opción cuando el cuadro termina de abrirse.
    """
    idioma_previo = config.get("idioma")
    dlg = PreferenciasDialog(parent, config, perezosa=True)
    gui_aplicar_preferencias.marcar_preferencias(True)
    try:
        if pagina:
            try:
                for i in range(dlg.nb.GetPageCount()):
                    if dlg.nb.GetPageText(i) == _(pagina):
                        dlg.nb.SetSelection(i)
                        break
            except Exception as exc:
                logger.debug("abrir_preferencias: no se pudo elegir página: %s", exc)
        if entrada is not None:
            # El foco se mueve cuando el cuadro ya está abierto; si no, Windows
            # lo pisa al mostrarlo.
            wx.CallAfter(preferencias_ir_a.ir_a, dlg, entrada)
        res = dlg.ShowModal()
        if res == wx.ID_OK and avisos is not None:
            avisos.extend(dlg.avisos)
    finally:
        gui_aplicar_preferencias.marcar_preferencias(False)
        dlg.Destroy()
    if res == wx.ID_OK and config.get("idioma") != idioma_previo:
        ofrecer_reinicio(parent)
    return res == wx.ID_OK and dlg.hubo_cambios()


def ofrecer_iniciar_sesion(parent, config) -> bool:
    """Ofrece abrir Preferencias en la pestaña de sesión tras caducar el token.

    Devuelve lo que devuelva `abrir_preferencias` si el usuario acepta, o
    False si no quiere.
    """
    if not confirmar.preguntar(
            parent, _("Tu sesión de YouTube caducó. ¿Abrir Preferencias para "
                      "volver a iniciar sesión?"),
            _("Sesión caducada"), _("&Abrir Preferencias"), _("Ahora &no"), predeterminado_si=True):
        return False
    return abrir_preferencias(parent, config, pagina=CATEGORIA_YOUTUBE)

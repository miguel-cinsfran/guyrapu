# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Fuentes de la pestaña Escena: la lista y las acciones sobre una fuente."""

from __future__ import annotations

from types import SimpleNamespace

import wx

from guyrapu.core.idioma import N_, _
from guyrapu.obs import (
    aplicar_diseno, catalogo_disenos, chat_en_video, consultas_transmision,
    disenos_fabrica, disenos_guardados, disposiciones_propias,
    estado_panel, obs_disposicion, orden_unica, ultimo_diseno)
from guyrapu.ui import (
    botonera, confirmar, disenos_nombres, escena_acciones_fuente,
    escena_agregar_fuente, escena_disenos, escena_menu_fuente,
    escena_version_vertical, fila_obs, fila_del_mouse, lista_acciones,
    menu_de_fila, menu_lista)
from guyrapu.ui.accesibilidad import anunciar, nombre_accesible
from guyrapu.ui.lista_acciones import Accion
from guyrapu.ui.preferencias_comun import boton, nombre_de_etiqueta
from guyrapu.ui.skin import filas

# Traductores: fila de una escena sin fuentes; «Agregar fuente…» es el botón.
VACIO = N_(
    "No hay fuentes en esta escena. Aquí aparecen las fuentes de la escena "
    "elegida en OBS. Usa Agregar fuente… para agregar una.")


def _boton_obs(pagina, etiqueta):
    control = boton(pagina, etiqueta, nombre_de_etiqueta(etiqueta))
    control._etiqueta_base = etiqueta
    return control


class PaginaFuentes(wx.Panel):

    def __init__(self, parent, ventana, gestor, operaciones, registro,
                 escena_elegida):
        super().__init__(parent, name="PaginaFuentes")
        self._ventana = ventana
        self._gestor = gestor
        self._operaciones = operaciones
        self._registro = registro
        self._escena_elegida = escena_elegida
        self._filas = ()
        self._crear_controles()
        self.acciones_fuente = escena_acciones_fuente.AccionesFuente(self)
        self._mover = self.acciones_fuente.mover
        self.acciones = (self.btn_agregar, self.btn_diseno, self.btn_mas)
        self._enlazar_eventos()

    @property
    def en_ajuste(self):
        return self._mover.en_curso

    def _crear_controles(self):
        exterior = wx.BoxSizer(wx.VERTICAL)
        caja = wx.BoxSizer(wx.VERTICAL)
        self._crear_lista(caja)
        self._crear_botones(caja)
        exterior.Add(caja, 1, wx.EXPAND | wx.TOP | wx.BOTTOM, 12)
        self.SetSizer(exterior)

    def _crear_lista(self, caja):
        self.rotulo_fuentes = wx.StaticText(self, label=_("&Fuentes:"))
        self.lst_fuentes = wx.ListBox(
            self, name=nombre_de_etiqueta(_("&Fuentes:")))
        nombre_accesible(self.lst_fuentes, self.lst_fuentes.GetName())
        filas.poner(self.lst_fuentes, self._fila_dibujada)
        self.lst_fuentes.SetMinSize((-1, 120))
        self.lista_vacia = lista_acciones.ListaConVacio(
            self.lst_fuentes, _(VACIO))
        caja.Add(self.rotulo_fuentes, 0)
        caja.AddSpacer(4)
        caja.Add(self.lst_fuentes, 1, wx.EXPAND)

    def _crear_botones(self, caja):
        self.btn_agregar = boton(
            self, _("Ag&regar…"),
            nombre_de_etiqueta(_("Agregar f&uente…")))
        self.btn_agregar._etiqueta_base = _("Ag&regar…")
        self.btn_agregar._nombre_base = nombre_de_etiqueta(
            _("Agregar f&uente…"))
        self.btn_diseno = _boton_obs(self, _("&Aplicar diseño…"))
        self._acciones_menu = (
            Accion("guardar", _("Guardar &disposición…"),
                   self._guardar_disposicion, necesita_elemento=False),
            Accion("restaurar", _("Deshacer todos los cambi&os"),
                   self._restaurar, necesita_elemento=False))
        self._lista_botones = SimpleNamespace(
            ejecutar=self._ejecutar_accion, abrir_mas=self._abrir_mas)
        self.btn_mas = botonera._crear_boton_mas(
            self, self._lista_botones, self._acciones_menu)
        self.btn_mas._etiqueta_base = _("Más accio&nes")
        fila = wx.WrapSizer(wx.HORIZONTAL, flags=0)
        for indice, control in enumerate(
                (self.btn_agregar, self.btn_diseno, self.btn_mas)):
            ancho = control.GetBestSize().width
            if getattr(control, "_abre_menu", False):
                ancho += control.FromDIP(16)
            minimo = max(botonera.ANCHO_MINIMO, ancho)
            control.SetMinSize((minimo, -1))
            control._ancho_fijo = minimo
            if indice:
                fila.AddSpacer(botonera.HUECO)
            fila.Add(control, 0)
        caja.AddSpacer(12)
        caja.Add(fila, 0, wx.EXPAND)

    def _ejecutar_accion(self, clave):
        for accion in self._acciones_menu:
            if accion.clave == clave:
                accion.manejador()
                return

    def _foco_tras_menu(self):
        if not self.lst_fuentes.HasFocus():
            self.btn_mas.SetFocus()

    def _abrir_mas(self, boton, claves):
        if not self._operaciones.puede_correr():
            return
        acciones = tuple(accion for accion in self._acciones_menu
                         if accion.clave in claves)
        elegida = False

        def ejecutar(clave):
            nonlocal elegida
            elegida = True
            self._ejecutar_accion(clave)

        menu = menu_lista.construir_menu(
            acciones, {accion.clave: True for accion in acciones}, ejecutar)
        try:
            menu_de_fila.abrir_en_boton(boton, menu)
        finally:
            menu.Destroy()
        if not elegida or not self.lst_fuentes.HasFocus():
            boton.SetFocus()

    def _enlazar_eventos(self):
        self.lst_fuentes.Bind(wx.EVT_KEY_DOWN, self._tecla_fuente)
        self.lst_fuentes.Bind(wx.EVT_CONTEXT_MENU, self._menu_contextual)
        self.btn_diseno.Bind(wx.EVT_BUTTON, self._aplicar_diseno)
        self.btn_agregar.Bind(wx.EVT_BUTTON, self._agregar_fuente)

    def cargar(self, filas, fuente):
        self._filas = tuple(filas or ())
        indice = next((i for i, fila in enumerate(self._filas)
                       if fila.nombre == fuente), None)
        self.lista_vacia.fijar(
            [fila.texto for fila in self._filas], indice)

    def fijar_vacio(self, vacio):
        # Sin conexión, la lista no dibuja la flor: el texto dice cómo conectar.
        self.lst_fuentes._vacio_sin_flor = vacio == estado_panel.texto_lista(
            estado_panel.CONEXION_SIN_CONEXION, estado_panel.LUGAR_FUENTES)
        if not self._filas:
            self.lista_vacia.fijar([], vacio=vacio)

    def fuente(self):
        indice = self.lista_vacia.indice()
        if indice is not None:
            return self._filas[indice].nombre
        return ""

    def _fila(self):
        indice = self.lista_vacia.indice()
        if indice is not None:
            return self._filas[indice]
        return None

    def _fila_dibujada(self, indice):
        if not 0 <= indice < len(self._filas):
            return None
        return fila_obs.fuente(self._filas[indice])

    def _escena(self):
        return self._escena_elegida()

    def _destino(self):
        return self._escena(), self.fuente()

    def _tecla_fuente(self, event):
        if self.acciones_fuente.tecla(event):
            return
        tecla = event.GetKeyCode()
        if (tecla == wx.WXK_WINDOWS_MENU
                or (tecla == wx.WXK_F10 and event.ShiftDown())):
            self._mostrar_menu_fuente(self.lst_fuentes)
            return
        event.Skip()

    def _menu_contextual(self, event):
        fila_del_mouse.preparar(self.lst_fuentes, event)
        self._mostrar_menu_fuente(self.lst_fuentes, event)

    def _mostrar_menu_fuente(self, ancla, evento=None):
        fila = self._fila()
        if fila is None:
            self.lista_vacia.sin_elemento()
            return
        menu = escena_menu_fuente.menu_de_fuente(
            fila, self.acciones_fuente)
        menu_de_fila.abrir_en_lista(ancla, menu, evento)
        menu.Destroy()

    def _posicion_tamano(self):
        self.acciones_fuente.posicion_tamano()

    def _ordenar(self, movimiento):
        self.acciones_fuente.ordenar(
            "frente" if movimiento == "cima" else movimiento)

    def _mostrar_snap(self, snap, filas=None):
        if filas is not None:
            self.cargar(filas, self.fuente())

    def _anunciar_snap(self, snap):
        anunciar(self._descripcion_corta(snap))

    def _descripcion_corta(self, snap):
        return obs_disposicion.describir_fuente(
            self.fuente(), snap, obs_disposicion.ACTIVOS_DEFECTO)

    def _aplicar_diseno(self, _event=None):
        if not self._operaciones.puede_correr():
            return
        escena = self._escena()
        if not escena:
            anunciar(_("Sin selección"))
            return
        if (escena_version_vertical.es_gemela_con_original(self, escena)
                and escena_version_vertical.perfil_vertical(self)):
            escena_version_vertical.aplicar_a_gemela(self, escena)
            return
        self._operaciones.en_hilo(
            lambda: self._leer_para_diseno(escena),
            lambda datos: self._abrir_disenos(escena, *datos))

    def _leer_para_diseno(self, escena):
        with orden_unica.tomar(orden_unica.DISENO):
            return aplicar_diseno.fuentes_y_lienzo(self._gestor, escena)

    def _abrir_disenos(self, escena, fuentes, vertical):
        if not any(fuente.tipo != "chat" for fuente in fuentes):
            anunciar(_("La escena no tiene fuentes para un diseño."))
            return
        guardados = disenos_guardados.cargar()
        disposiciones = disposiciones_propias.cargar()
        elegido = escena_disenos.pedir_diseno(
            self, fuentes, guardados, vertical,
            disposiciones=disposiciones)
        self.btn_diseno.SetFocus()
        if elegido is None:
            return
        if isinstance(elegido, catalogo_disenos.EntradaDiseno):
            self._operaciones.en_hilo(
                lambda: self._aplicar_disposicion_elegida(escena, elegido),
                lambda datos: self._disposicion_aplicada(
                    elegido.nombre, datos))
            return
        nombre, diseno = elegido
        self._operaciones.en_hilo(
            lambda: self._aplicar_diseno_elegido(escena, nombre, diseno),
            lambda datos: self._diseno_aplicado(nombre, datos))

    def _aplicar_diseno_elegido(self, escena, nombre, diseno):
        config = getattr(getattr(self._ventana, "_principal", None),
                         "_config", None) or {}
        puerto = chat_en_video.puerto_del_panel(config)
        resultado = aplicar_diseno.aplicar_diseno(
            self._gestor, self._registro, escena, diseno, puerto)
        ultimo_diseno.recordar(escena, nombre, diseno)
        return resultado, consultas_transmision.leer_filas(
            self._gestor, escena)

    def _diseno_aplicado(self, nombre, datos):
        resultado, filas = datos
        self.cargar(filas, self.fuente())
        anunciar(disenos_fabrica.resumen(
            nombre, resultado[0], sin_mover=resultado[1]))

    def _aplicar_disposicion_elegida(self, escena, entrada):
        with orden_unica.tomar(orden_unica.DISENO):
            actuales = set(self._gestor.fuentes(escena))
            for fuente in entrada.disposicion["fuentes"]:
                if fuente["nombre"] in actuales:
                    self._registro.guardar(
                        self._gestor, escena, fuente["nombre"])
            saltadas, sin_foto = disposiciones_propias.aplicar(
                self._gestor, entrada.disposicion, escena)
            ultimo_diseno.olvidar(escena)
            return saltadas, sin_foto, consultas_transmision.leer_filas(
                self._gestor, escena)

    def _disposicion_aplicada(self, nombre, datos):
        saltadas, sin_foto, filas = datos
        self.cargar(filas, self.fuente())
        partes = [_("Disposición aplicada: {nombre}.").format(nombre=nombre)]
        if saltadas:
            partes.append(_("No están en la escena: {fuentes}.").format(
                fuentes=", ".join(saltadas)))
        if sin_foto:
            partes.append(_("Quedaron como estaban: {fuentes}.").format(
                fuentes=", ".join(sin_foto)))
        anunciar(" ".join(partes))

    def _guardar_disposicion(self, _event=None):
        if not self._operaciones.puede_correr():
            return
        escena = self._escena()
        if not escena:
            anunciar(_("Sin selección"))
            return
        nombre = disenos_nombres.pedir_nombre(self, escena)
        self._foco_tras_menu()
        if nombre is None:
            return
        nombre = disenos_guardados.normalizar_nombre(nombre)
        if not nombre:
            return
        guardados = disenos_guardados.cargar()
        disposiciones = disposiciones_propias.cargar()
        if catalogo_disenos.ocupado(
                nombre, guardados=guardados, con_disposiciones=False):
            anunciar(_("Ese nombre ya lo usa un diseño. Elige otro."))
            return
        if catalogo_disenos.ocupado(
                nombre, guardados=guardados, disposiciones=disposiciones):
            if not self._preguntar_reemplazo_disposicion(nombre):
                return
        self._operaciones.en_hilo(
            lambda: self._guardar_disposicion_en_hilo(escena, nombre),
            lambda _datos: self._disposicion_guardada(nombre))

    def _preguntar_reemplazo_disposicion(self, nombre):
        return confirmar.preguntar(
            self,
            _("Ya hay una disposición llamada {nombre}. ¿Quieres "
              "reemplazarla?").format(nombre=nombre),
            _("Guardar disposición"), _("&Sí"), _("&No"),
            predeterminado_si=False)

    def _guardar_disposicion_en_hilo(self, escena, nombre):
        foto = disposiciones_propias.capturar(self._gestor, escena)
        return disposiciones_propias.guardar(nombre, foto)

    def _disposicion_guardada(self, nombre):
        self._foco_tras_menu()
        anunciar(_("Disposición guardada: {nombre}.").format(nombre=nombre))

    def _agregar_fuente(self, _event=None):
        escena_agregar_fuente.mostrar_menu(self, self.btn_agregar)

    def _releer_filas(self, escena, fuente):
        self._operaciones.en_hilo(
            lambda: consultas_transmision.leer_filas(self._gestor, escena),
            lambda filas: self._cargar_filas(filas, fuente))

    def _cargar_filas(self, filas, fuente):
        nombres = [fila.nombre for fila in filas]
        if fuente in nombres:
            self.cargar(filas, fuente)
        else:
            self.cargar(filas, nombres[0] if nombres else "")

    def _restaurar(self, _event=None):
        if not self._operaciones.puede_correr():
            return
        escena, fuente = self._destino()
        self._operaciones.en_hilo(
            lambda: self._restaurar_y_leer(escena, fuente),
            lambda datos: self._restaurado(datos, fuente))

    def _restaurar_y_leer(self, escena, fuente):
        snap = consultas_transmision.restaurar(
            self._gestor, self._registro, escena, fuente)
        return snap, consultas_transmision.leer_filas(self._gestor, escena)

    def _restaurado(self, datos, fuente):
        _snap, filas = datos
        self.cargar(filas, fuente)
        self._foco_tras_menu()
        anunciar(_("Cambios deshechos"))

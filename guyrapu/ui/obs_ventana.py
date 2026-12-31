# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Panel de OBS: reúne en pestañas lo que se ve, se oye y se graba en OBS."""

from __future__ import annotations

import wx

from guyrapu.capture import redaccion
from guyrapu.core.idioma import N_, _
from guyrapu.obs import consultas_transmision
from guyrapu.obs import escenas_obs
from guyrapu.obs import estado_panel
from guyrapu.obs import obs_cliente
from guyrapu.obs import obs_general
from guyrapu.obs import obs_lanzador
from guyrapu.obs.obs_destinos import DESTINOS
from guyrapu.obs.obs_panel import GestorPanelObs
from guyrapu.obs.restablecimiento import RegistroRestablecimiento
from guyrapu.ui import (aviso_importante, ayuda_manual, boton_motivo,
                        comando_cerrar_obs, dialogo_prueba_equipo,
                        gui_microfono, obs_preparar, paleta, tecla_escape,
                        ventana_independiente)
from guyrapu.ui.accesibilidad import (
    anunciar, anunciar_con_sonido, enlazar_anuncio_de_pestana)
from guyrapu.ui.escena_pagina_audio import PaginaAudio
from guyrapu.ui.escena_pagina_escena import PaginaEscena
from guyrapu.ui.gui_transmision import PaginaTransmision
from guyrapu.ui.obs_franja import FranjaEstado
from guyrapu.ui.obs_pagina_grabacion import PaginaGrabacion
from guyrapu.ui.obs_pagina_general import PaginaGeneral, TEXTO_SIN_CONEXION
from guyrapu.ui.obs_pagina_perfiles import PaginaPerfiles
from guyrapu.ui.operaciones_obs import OperacionesObs, OperacionesPanelObs
from guyrapu.ui.preferencias_comun import boton, nombre_de_etiqueta

PESTANA_GENERAL = 0
PESTANA_ESCENA = 1
PESTANA_TRANSMISION = 2
PESTANA_AUDIO = 3
PESTANA_GRABACION = 4
PESTANA_PERFILES = 5
TEXTO_YA_ABIERTO = N_("El Panel de OBS ya está abierto")


def abierta() -> bool:
    """Dice si el Panel de OBS está en uso para el guardián del diseño."""
    return ventana_independiente.en_uso("obs")


class VentanaObs(wx.Dialog):

    def __init__(self, parent, principal, gestor=None,
                 pestana=PESTANA_ESCENA, preparar=False):
        super().__init__(None, title=_("Panel de OBS"), size=(680, 600),
                         style=wx.DEFAULT_DIALOG_STYLE | wx.MINIMIZE_BOX,
                         name="DialogoObs")
        self._principal = principal
        self._preparar = preparar
        self._propio = gestor is None
        self._gestor = gestor or GestorPanelObs()
        self._restablecimiento = RegistroRestablecimiento()
        self._asegurar = obs_lanzador.asegurar_obs
        self._operaciones: OperacionesObs = OperacionesPanelObs(
            self, self._fijar_motivos, self._escribir_fallo,
            self._anotar_trabajo, self._anotar_trabajo,
            lambda: self._gestor.conectado)
        self._pestana_inicial = (
            pestana if 0 <= pestana < 6 else PESTANA_ESCENA)
        self._crear_controles()
        self._en_hilo(self._cargar_inicial, self._inicial_cargada)

    def _crear_controles(self):
        panel = wx.Panel(self, name="PanelObs")
        exterior = wx.BoxSizer(wx.VERTICAL)
        caja = wx.BoxSizer(wx.VERTICAL)
        self._franja = FranjaEstado(panel)
        exterior.Add(self._franja, 0, wx.EXPAND)
        self.nb = wx.Notebook(panel, name="PestanasObs")
        self._crear_paginas()
        self.nb.SetSelection(self._pestana_inicial)
        caja.Add(self.nb, 1, wx.EXPAND)
        self._crear_pie(panel, caja)
        exterior.Add(caja, 1, wx.EXPAND | wx.ALL, 12)
        panel.SetSizer(exterior)
        self._enlazar_eventos()
        self.SetMinSize((620, -1))
        paleta.pintar_ventana(self)
        # La franja es el primer hijo: sin esto, el foco cae en ella, que no
        # dice nada, hasta que OBS contesta.
        self.nb.GetCurrentPage().SetFocus()

    def _crear_paginas(self):
        self._pagina_transmision = PaginaTransmision(
            self.nb, self._principal, self._gestor, self._operaciones,
            self._refrescar_general)
        self._pagina_escena = PaginaEscena(
            self.nb, self, self._gestor, self._operaciones,
            self._restablecimiento, self._escena_elegida, self._elegir_escena)
        self._pagina_fuentes = self._pagina_escena.pagina_fuentes
        self._pagina_audio = PaginaAudio(
            self.nb, self._principal, self._gestor, self._operaciones)
        self._pagina_grabacion = PaginaGrabacion(
            self.nb, self._principal, self._gestor, self._operaciones,
            self._refrescar_grabacion)
        self._pagina_perfiles = PaginaPerfiles(
            self.nb, self._principal, self._gestor, self._operaciones)
        self._pagina_general = PaginaGeneral(
            self.nb, self._actualizar_general, self._mostrar_obs,
            self._cerrar_obs, self._probar_equipo, self._probar_conexion)
        self.nb.AddPage(self._pagina_general, _("General"))
        self.nb.AddPage(self._pagina_escena, _("Escena"))
        self.nb.AddPage(self._pagina_transmision, _("Transmisión"))
        self.nb.AddPage(self._pagina_audio, _("Audio"))
        self.nb.AddPage(self._pagina_grabacion, _("Grabación"))
        self.nb.AddPage(self._pagina_perfiles, _("Perfiles"))

    def _crear_pie(self, panel, caja):
        self.btn_cerrar = boton(panel, _("Cerrar"), _("Cerrar"), wx.ID_CANCEL)
        fila = wx.BoxSizer(wx.HORIZONTAL)
        fila.AddStretchSpacer(1)
        fila.Add(self.btn_cerrar, 0)
        caja.AddSpacer(12)
        caja.Add(fila, 0, wx.EXPAND)

    def _enlazar_eventos(self):
        enlazar_anuncio_de_pestana(self.nb)
        self.nb.Bind(wx.EVT_NOTEBOOK_PAGE_CHANGED, self._al_cambiar_pestana)
        self.btn_cerrar.Bind(wx.EVT_BUTTON, self._cerrar)
        self.Bind(wx.EVT_CHAR_HOOK, self._al_tecla)

    def _al_cambiar_pestana(self, evento):
        seleccion = evento.GetSelection()
        if self.nb.GetPage(seleccion) is self._pagina_grabacion:
            self._pagina_grabacion.releer_lista()
        if self.nb.GetPage(seleccion) is self._pagina_perfiles:
            self._pagina_perfiles.releer()
        if seleccion == PESTANA_GENERAL:
            self._refrescar_general()
            self._pagina_general.txt_estado.SetFocus()
        evento.Skip()

    def _preferido(self):
        return gui_microfono.microfono_preferido(self._principal)

    def _cargar_inicial(self):
        self._asegurar(
            lambda: self._gestor.conectar(),
            al_anunciar=lambda frase: ventana_independiente.anunciar_diferido(
                self, frase, anunciar))
        if not self._gestor.conectado:
            self._gestor.conectar()
        escenas = self._gestor.escenas()
        al_aire = self._gestor.escena_al_aire()
        escena = al_aire if al_aire in escenas else (escenas[0] if escenas else "")
        inventario = escenas_obs.inventario(self._gestor, escenas)
        leida = consultas_transmision.leer_escena(self._gestor, escena)
        perfil = self._gestor.perfil_actual()
        destino = perfil if perfil in DESTINOS else ""
        estado = consultas_transmision.leer_estado(
            self._gestor, destino, self._preferido())
        estadisticas = self._gestor.estadisticas()
        return inventario, escena, al_aire, leida, estado, estadisticas

    def _poner_datos(self, datos):
        inventario, escena, al_aire, leida, estado, estadisticas = datos
        self._pagina_escena.cargar(
            inventario, escena, al_aire, leida.filas, leida.fuente)
        self._pagina_audio.fijar(estado.silenciado)
        self._pagina_grabacion.aplicar(estado)
        self._pagina_transmision.cargar(estado)
        self._mostrar_general(estado, estadisticas)
        return leida

    def _inicial_cargada(self, datos):
        leida = self._poner_datos(datos)
        if self.nb.GetSelection() == self._pestana_inicial:
            self._enfocar_inicial(leida)
        if self._preparar:
            eleccion = None if self._preparar is True else self._preparar
            self._preparar = False
            obs_preparar.preparar_al_quedar_libre(
                self._operaciones,
                lambda: self._pagina_perfiles.preparar_perfiles(eleccion))

    def _enfocar_inicial(self, leida):
        if self._pestana_inicial == PESTANA_TRANSMISION:
            self._pagina_transmision.enfocar_inicial()
        elif self._pestana_inicial == PESTANA_GRABACION:
            self._pagina_grabacion._grabacion.boton.SetFocus()
        elif self._pestana_inicial == PESTANA_PERFILES:
            self._pagina_perfiles.releer()
            self._pagina_perfiles.lista.SetFocus()
        elif self._pestana_inicial == PESTANA_ESCENA:
            if leida.descripcion:
                anunciar(leida.descripcion)
            self._pagina_escena.lst_escenas.SetFocus()
        elif self._pestana_inicial == PESTANA_GENERAL:
            self._pagina_general.txt_estado.SetFocus()
        elif self._pestana_inicial == PESTANA_AUDIO:
            self._pagina_audio.chk_silenciar.SetFocus()

    def _conectada_cargada(self, datos):
        self._poner_datos(datos)
        anunciar_con_sonido(_("Conectado con OBS."), "listo")

    def _escena_elegida(self):
        return self._pagina_escena.escena()

    def _elegir_escena(self, escena):
        if self._operaciones.motivo_para_no_correr():
            return
        self._en_hilo(
            lambda: consultas_transmision.leer_escena(self._gestor, escena),
            lambda leida: self._escena_leida(escena, leida))

    def _escena_leida(self, escena, leida):
        if self._pagina_escena.escena() not in ("", escena):
            return self._elegir_escena(self._pagina_escena.escena())
        self._pagina_fuentes.cargar(leida.filas, leida.fuente)
        if leida.descripcion:
            anunciar(leida.descripcion.splitlines()[0])

    def _refrescar_grabacion(self):
        self._en_hilo(
            lambda: consultas_transmision.leer_estado(
                self._gestor, "", self._preferido()),
            self._grabacion_leida)

    def _grabacion_leida(self, datos):
        self._pagina_grabacion.aplicar(datos)
        self._pagina_transmision.sincronizar_chat(datos)
        self._refrescar_general()

    def _mostrar_general(self, estado, estadisticas):
        resumen = estado_panel.resumir(
            self._pagina_transmision.destino_actual(), estado.transmision,
            estado.grabacion, estado.escena, estado.microfono,
            estado.silenciado, estado.problemas)
        conectado = getattr(self._gestor, "conectado", True)
        self._franja.mostrar(resumen, estado.transmision, conectado)
        lineas = obs_general.resumen(resumen, estado.perfil, estadisticas)
        self._pagina_general.mostrar(estado_panel.EstadoPanel(
            resumen.titular, resumen.tono, tuple(lineas[1:])))

    def _refrescar_general(self):
        if self._operaciones.en_vuelo or self._operaciones.cerrando:
            return
        destino = self._pagina_transmision.destino_actual()
        self._en_hilo(lambda: self._leer_general(destino), self._general_leida)

    def _actualizar_general(self):
        if not self._operaciones.puede_correr(necesita_conexion=False):
            return
        if not bool(self._gestor.conectado):
            self._en_hilo(self._cargar_inicial, self._conectada_cargada)
            return
        destino = self._pagina_transmision.destino_actual()
        self._en_hilo(lambda: self._leer_general(destino),
                      self._general_actualizada)

    def _leer_general(self, destino=""):
        estado = consultas_transmision.leer_estado(
            self._gestor, destino, self._preferido())
        return estado, self._gestor.estadisticas()

    def _general_leida(self, datos):
        self._mostrar_general(*datos)
        self._pagina_transmision.sincronizar_chat(datos[0])

    def _general_actualizada(self, datos):
        self._mostrar_general(*datos)
        self._pagina_transmision.sincronizar_chat(datos[0])
        anunciar(self._pagina_general.texto())

    def _mostrar_obs(self):
        from guyrapu.obs import obs_ventana as ventana_obs
        texto = ventana_obs.mostrar()
        if texto:
            anunciar(texto)

    def ir_a_pestana(self, pestana, preparar=False):
        if 0 <= pestana < self.nb.GetPageCount():
            self.nb.SetSelection(pestana)
        self._preparar = preparar
        anunciar(_(TEXTO_YA_ABIERTO))

    def _cerrar_obs(self):
        comando_cerrar_obs.cerrar(anunciar)

    def _cliente_obs(self):
        cliente = getattr(self._gestor, "_cliente", None)
        if cliente is None:
            raise obs_cliente.ObsError(_("OBS no está disponible."))
        return cliente

    def _probar_equipo(self):
        if not self._operaciones.puede_correr(necesita_conexion=False):
            return
        dialogo_prueba_equipo.PruebaEquipoPanel(
            self, self._en_hilo, self._cliente_obs(), self._refrescar_general,
            self._anunciar_equipo, self._escribir_fallo).empezar()

    def _anunciar_equipo(self, texto, error=False):
        self._pagina_general.mostrar([texto])
        if error:
            aviso_importante.avisar(texto, "error", error=True)
        else:
            anunciar(texto)

    def _probar_conexion(self):
        if not self._operaciones.puede_correr(necesita_conexion=False):
            return
        from guyrapu.ui import dialogo_prueba_conexion
        from guyrapu.youtube import credenciales, youtube_api
        dialogo_prueba_conexion.PruebaConexionPanel(
            self, self._en_hilo, self._cliente_obs(),
            youtube_api.ClienteYouTube(credenciales.efectivas()),
            credenciales.hay_sesion(), self._refrescar_general,
            self._anunciar_equipo, self._escribir_fallo).empezar()

    def _fijar_motivos(self):
        conectado = bool(self._gestor.conectado)
        motivo = "" if conectado else _("Sin conexión con OBS")
        vacio = None if conectado else _(TEXTO_SIN_CONEXION)
        paginas = (self._pagina_transmision, self._pagina_escena,
                   self._pagina_audio, self._pagina_grabacion,
                   self._pagina_perfiles, self._pagina_fuentes,
                   self._pagina_general)
        for pagina in paginas:
            fijar_vacio = getattr(pagina, "fijar_vacio", None)
            if fijar_vacio is not None:
                fijar_vacio(vacio)
            for control in pagina.acciones:
                if control is self._pagina_general.btn_actualizar:
                    continue
                base = getattr(control, "_etiqueta_base", None)
                if base is None:
                    continue
                control._motivo = motivo
                if isinstance(control, wx.Button):
                    boton_motivo.poner(control, base, motivo)
                    etiqueta = control.GetLabel()
                else:
                    etiqueta = redaccion.etiqueta_con_motivo(base, motivo)
                    control.SetLabel(etiqueta)
                control.SetName(nombre_de_etiqueta(etiqueta))
        self._pagina_general.fijar_conexion(conectado)

    def _escribir_fallo(self, mensaje):
        self._pagina_general.mostrar([mensaje])

    def _anotar_trabajo(self, _resultado=None):
        ventana_independiente.anotar_trabajo(
            self, self._operaciones.en_vuelo)

    def _en_hilo(self, funcion, al_terminar=None):
        self._operaciones.en_hilo(funcion, al_terminar)

    def _al_tecla(self, evento):
        if ayuda_manual.atender_f1(self, evento, "panel_obs"):
            return
        if evento.GetKeyCode() == wx.WXK_F5:
            self._actualizar_general()
            return
        if tecla_escape.es_escape(evento.GetKeyCode()):
            if self._pagina_fuentes.en_ajuste:
                evento.Skip()
                return
            self._cerrar(evento)
            return
        evento.Skip()

    def _limpiar(self):
        if self._operaciones.cerrando:
            return
        self._pagina_transmision.cerrar_directo()
        self._franja.detener()
        self._operaciones.cerrar()
        if self._propio:
            ventana_independiente.cerrar_en_hilo(
                self._gestor.cerrar, "CerrarPanelOBS")

    def _cerrar(self, event):
        ventana_independiente.cerrar(self)


def abrir_obs(padre, principal, gestor=None, pestana=PESTANA_ESCENA,
              preparar=False):
    return ventana_independiente.abrir(
        "obs",
        lambda: VentanaObs(padre, principal, gestor, pestana,
                           preparar=preparar),
        principal=principal,
        al_traer=lambda ventana: ventana.ir_a_pestana(pestana, preparar))

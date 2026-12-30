# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Página Transmisión del diálogo de Preferencias.

Dueña de sus controles y de su guardado propio. El diálogo la construye
por composición y copia solo los controles que lee su tabla de opciones
simples.
"""

from __future__ import annotations

import wx

from guyrapu.core import catalogo_ajustes
from guyrapu.core import diagnostico
from guyrapu.core import rutas_escena
from guyrapu.core.comando_clip import COMANDO as COMANDO_CLIP
from guyrapu.core.diagnostico import crear_hilo as _crear_hilo
from guyrapu.core.idioma import N_, _
from guyrapu.obs import disenos_chat
from guyrapu.obs import disenos_chat_propios
from guyrapu.obs import obs_activacion
from guyrapu.obs import obs_cliente
from guyrapu.obs import overlay_servidor
from guyrapu.ui import confirmar
from guyrapu.ui import disenos_nombres
from guyrapu.ui import formulario
from guyrapu.ui import tema
from guyrapu.ui.accesibilidad import ContadorAccesible, anunciar
from guyrapu.ui.preferencias_comun import EleccionTexto, crear_panel, fila_label


logger = diagnostico.obtener_logger(__name__)

OPCIONES_CLIPS = (
    (0, N_("Desactivados")),
    (30, N_("30 segundos")),
    (60, N_("60 segundos")),
)

PERFIL_ACTUAL = N_("El perfil que tenga OBS")


class PaginaTransmision:
    """Página Transmisión: aviso de sobrecarga, puerto y micrófono de OBS."""

    def __init__(self, ventana, config):
        self._ventana = ventana
        self._config = config

    def _casillas_de_aviso(self, p, vs):
        avisar = wx.CheckBox(
            p, label=_("A&visar si OBS se sobrecarga"),
            name="AvisarSobrecargaObs")
        formulario.agregar_casillas(vs, (avisar,))
        titulo = wx.CheckBox(
            p, label=_("Mostrar en el &título de la ventana si se transmite o se graba"),
            name="TituloEstadoObs")
        formulario.agregar_casillas(vs, (titulo,))
        return avisar, titulo

    def _agregar_lista_perfil(self, p, vs, rotulo, nombre, clave):
        """Agrega una lista de perfiles de OBS con su valor guardado."""
        rotulo = fila_label(p, rotulo)
        guardado = str(self._config.get(clave, "") or "")
        opciones = [_(PERFIL_ACTUAL)]
        if guardado:
            opciones.append(guardado)
        lista = wx.Choice(p, choices=opciones, name=nombre)
        lista.SetSelection(1 if guardado else 0)
        formulario.agregar_fila(vs, rotulo, lista)
        return lista

    def _agregar_perfiles(self, p, vs):
        """Lista los perfiles de OBS para transmitir y para grabar."""
        self.cho_perfil_horizontal = self._agregar_lista_perfil(
            p, vs, _("Perfil para transmitir en horiz&ontal:"),
            _("Perfil para transmitir en horizontal"), "perfil_horizontal")
        self.cho_perfil_vertical = self._agregar_lista_perfil(
            p, vs, _("Perfil para transmitir en v&ertical:"),
            _("Perfil para transmitir en vertical"), "perfil_vertical")
        self.cho_perfil_grabar = self._agregar_lista_perfil(
            p, vs, _("Perfil para gra&bar:"), _("Perfil para grabar"),
            "perfil_grabar")
        _crear_hilo(
            self._leer_perfiles_obs, "PerfilesGrabarObs").start()

    def _leer_perfiles_obs(self):
        """Lee los perfiles de OBS sin abrirlo; si no responde, no hace nada."""
        gestor = None
        try:
            # Import local: obs_panel importa módulos que usan wx.
            from guyrapu.obs.obs_panel import GestorPanelObs
            gestor = GestorPanelObs()
            gestor.conectar()
            respuesta = gestor._cliente.pedir("GetProfileList")
            datos = (respuesta or {}).get("responseData", respuesta or {})
            perfiles = [str(nombre) for nombre in (datos.get("profiles") or [])]
        except Exception as exc:
            logger.debug("no se pudieron leer los perfiles de OBS: %s", exc)
            return
        finally:
            if gestor is not None:
                try:
                    gestor.cerrar()
                except Exception as exc:
                    logger.debug("no se pudo cerrar el gestor de OBS: %s", exc)
        wx.CallAfter(self._sumar_perfiles, perfiles)

    def _sumar_perfiles(self, perfiles):
        """Agrega los perfiles que falten sin mover el foco ni la selección."""
        for lista in (self.cho_perfil_horizontal, self.cho_perfil_vertical,
                      self.cho_perfil_grabar):
            self._sumar_en_lista(lista, perfiles)

    def _sumar_en_lista(self, lista, perfiles):
        try:
            seleccion = lista.GetSelection()
            opciones = [lista.GetString(i)
                        for i in range(lista.GetCount())]
            for nombre in perfiles:
                if nombre and nombre not in opciones:
                    lista.Append(nombre)
                    opciones.append(nombre)
            if seleccion != wx.NOT_FOUND:
                lista.SetSelection(seleccion)
        except Exception as exc:
            logger.debug("no se pudieron agregar los perfiles de OBS: %s", exc)

    def _agregar_clips(self, p, vs):
        """Lista la duración del búfer que OBS prepara al iniciar el directo."""
        rotulo = fila_label(p, _("C&lips:"))
        self.cho_clips = wx.Choice(
            p, choices=[_(texto) for _segundos, texto in OPCIONES_CLIPS],
            name=_("Clips"))
        valores = [segundos for segundos, _texto in OPCIONES_CLIPS]
        try:
            guardado = int(self._config.get("clips", 30))
        except (TypeError, ValueError):
            guardado = 30
        self.cho_clips.SetSelection(
            valores.index(guardado) if guardado in valores else 1)
        formulario.agregar_fila(vs, rotulo, self.cho_clips)

        self.chk_clips_chat = wx.CheckBox(
            p,
            label=_("Permitir {comando} en el c&hat").format(
                comando=COMANDO_CLIP),
            name=_("Permitir {comando} en el chat").format(
                comando=COMANDO_CLIP))
        self.chk_clips_chat.SetValue(bool(self._config.get("clips_chat", True)))
        formulario.agregar_casillas(vs, (self.chk_clips_chat,))

        rotulo = fila_label(p, _("Espe&ra entre clips del chat (minutos):"))
        self.sp_clips_chat_espera = ContadorAccesible(
            p, min=1, max=60,
            name=_("Espera entre clips del chat"))
        try:
            minutos = int(self._config.get("clips_chat_espera", 1))
        except (TypeError, ValueError):
            minutos = 1
        self.sp_clips_chat_espera.SetValue(min(60, max(1, minutos)))
        formulario.agregar_fila(vs, rotulo, self.sp_clips_chat_espera,
                                numerico=True)

    def _agregar_escenas(self, p, vs):
        self.chk_seguir_ventana = wx.CheckBox(
            p, label=_("Captura de ventana que &sigue la ventana activa"),
            name=_("Captura de ventana que sigue la ventana activa"))
        self.chk_seguir_ventana.SetValue(
            bool(self._config.get("seguir_ventana_activa", False)))
        formulario.agregar_casillas(vs, (self.chk_seguir_ventana,))

        self.chk_mantener_diseno = wx.CheckBox(
            p, label=_("&Mantener diseño de la escena al aire"),
            name=_("Mantener diseño de la escena al aire"))
        self.chk_mantener_diseno.SetValue(
            bool(self._config.get("mantener_diseno", False)))
        formulario.agregar_casillas(vs, (self.chk_mantener_diseno,))

    def _agregar_puerto(self, p, vs):
        rotulo = fila_label(p, _("&Puerto del chat en el vídeo:"))
        minimo, maximo = catalogo_ajustes.rango("overlay", "puerto")
        self.sp_puerto_overlay = ContadorAccesible(
            p, min=minimo, max=maximo,
            name=_("Puerto del chat en el vídeo"))
        formulario.agregar_fila(vs, rotulo, self.sp_puerto_overlay,
                                numerico=True)

    def _agregar_diseno_chat(self, p, vs):
        self._propios = self._cargar_propios()
        rotulo = fila_label(p, _("&Diseño del chat en el vídeo:"))
        self.cho_diseno_chat = EleccionTexto(
            p, [(diseno.clave, _(diseno.nombre))
                for diseno in disenos_chat.todos(self._propios)],
            name=_("Diseño del chat en el vídeo"))
        self.cho_diseno_chat.SetValue(
            self._config.get("overlay_diseno_chat"))
        formulario.agregar_fila(vs, rotulo, self.cho_diseno_chat)
        rotulo_aspecto = fila_label(p, _("Aspecto para el público:"))
        self.txt_aspecto_chat = wx.TextCtrl(
            p, style=wx.TE_MULTILINE | wx.TE_READONLY,
            name=_("Aspecto para el público"))
        self.txt_aspecto_chat.SetMinSize(
            (-1, 4 * self.txt_aspecto_chat.GetCharHeight() + 8))
        formulario.agregar_fila(vs, rotulo_aspecto, self.txt_aspecto_chat)
        self.cho_diseno_chat.Bind(wx.EVT_CHOICE, self._al_cambiar_diseno)
        self._actualizar_aspecto()
        self.btn_renombrar_propio = wx.Button(
            p, label=_("Cambiar &nombre del diseño propio"),
            name=_("Cambiar nombre del diseño propio"))
        self.btn_renombrar_propio.Bind(
            wx.EVT_BUTTON, self._renombrar_propio)
        formulario.agregar_fila(
            vs, None, self.btn_renombrar_propio, expandir=False)
        self.btn_eliminar_propio = wx.Button(
            p, label=_("El&iminar diseño propio"),
            name=_("Eliminar diseño propio"))
        self.btn_eliminar_propio.Bind(wx.EVT_BUTTON, self._eliminar_propio)
        tema.boton_peligro(self.btn_eliminar_propio)
        formulario.agregar_fila(
            vs, None, self.btn_eliminar_propio, expandir=False)

    def _cargar_propios(self):
        return disenos_chat_propios.cargar(rutas_escena.disenos_chat_propios())

    def _poner_lista(self, seleccion):
        self._propios = self._cargar_propios()
        disenos = disenos_chat.todos(self._propios)
        self.cho_diseno_chat.fijar_opciones(
            [(d.clave, _(d.nombre)) for d in disenos])
        self.cho_diseno_chat.SetValue(seleccion)

    def _actualizar_aspecto(self):
        diseno = disenos_chat.por_clave(
            self.cho_diseno_chat.GetValue(), self._propios)
        self.txt_aspecto_chat.SetValue(_(diseno.descripcion))

    def _al_cambiar_diseno(self, event):
        self._actualizar_aspecto()
        anunciar(self.txt_aspecto_chat.GetValue())

    def _propio_elegido(self):
        """El diseño propio elegido, o None avisando si es de fábrica."""
        clave = self.cho_diseno_chat.GetValue()
        propio = next((p for p in self._propios if p["clave"] == clave), None)
        if propio is None:
            anunciar(_("Los diseños de fábrica no se pueden cambiar de nombre "
                       "ni eliminar"))
        return propio

    def _renombrar_propio(self, event):
        propio = self._propio_elegido()
        if propio is None:
            return
        nombre = disenos_nombres.pedir_nombre(
            self._ventana, propio["nombre"],
            _("Cambiar nombre del diseño propio"))
        if nombre is None:
            return
        motivo = disenos_chat_propios.renombrar(
            rutas_escena.disenos_chat_propios(), propio["clave"], nombre)
        if motivo:
            anunciar(motivo)
            return
        self._poner_lista(propio["clave"])
        anunciar(_("Nombre cambiado a {nombre}").format(
            nombre=str(nombre).strip()))
        self.btn_renombrar_propio.SetFocus()

    def _eliminar_propio(self, event):
        propio = self._propio_elegido()
        if propio is None:
            return
        nombre = str(propio["nombre"])
        if not confirmar.preguntar(
                self._ventana,
                _("¿Eliminar el diseño «{nombre}»? No se puede recuperar.").format(
                    nombre=nombre),
                _("Eliminar diseño propio"), _("&Eliminar"), _("&Cancelar"),
                predeterminado_si=False, peligro=True):
            self.btn_eliminar_propio.SetFocus()
            return
        motivo = disenos_chat_propios.eliminar(
            rutas_escena.disenos_chat_propios(), propio["clave"])
        if motivo:
            anunciar(motivo)
            return
        self._poner_lista(disenos_chat.POR_DEFECTO)
        self._actualizar_aspecto()
        overlay_servidor.cambiar_diseno(
            self._config.get("overlay_diseno_chat"))
        anunciar(_("Diseño {nombre} eliminado").format(nombre=nombre))
        self.cho_diseno_chat.SetFocus()

    def construir(self, parent):
        p = crear_panel(parent, "PagTransmision")
        vs = wx.BoxSizer(wx.VERTICAL)

        transmision = formulario.agregar_seccion(vs, p, _("Transmisión"))
        (self.chk_avisar_sobrecarga,
         self.chk_titulo_estado_obs) = self._casillas_de_aviso(
             p, transmision)
        self._agregar_perfiles(p, transmision)

        clips = formulario.agregar_seccion(vs, p, _("Clips"))
        self._agregar_clips(p, clips)

        escenas = formulario.agregar_seccion(vs, p, _("Escenas"))
        self._agregar_escenas(p, escenas)

        chat = formulario.agregar_seccion(vs, p, _("Chat en el vídeo"))
        self._agregar_puerto(p, chat)
        self._agregar_diseno_chat(p, chat)

        conexion = formulario.agregar_seccion(vs, p, _("Conexión con OBS"))
        self.btn_activar_servidor_websocket_obs = wx.Button(
            p, label=_("&Activar servidor WebSocket de OBS"),
            name=_("Activar servidor WebSocket de OBS"))
        formulario.agregar_fila(conexion, None,
                                self.btn_activar_servidor_websocket_obs,
                                expandir=False)
        self.btn_activar_servidor_websocket_obs.Bind(
            wx.EVT_BUTTON, self._activar_servidor_websocket_obs)

        formulario.armar_pagina(p, vs)
        return p

    def _activar_servidor_websocket_obs(self, event):
        def activar():
            try:
                accion, mensaje = obs_activacion.decidir_activacion(
                    obs_activacion.obs_esta_en_ejecucion(),
                    obs_cliente.leer_ajustes())
                if accion == obs_activacion.ACTIVAR:
                    mensaje = obs_activacion.activar_servidor(
                        obs_cliente.RUTA_CONFIG_OBS)
            except Exception as exc:
                logger.warning("No se pudo activar el servidor websocket de OBS: %s", exc)
                mensaje = _("No se pudo activar el servidor WebSocket de OBS: {exc}").format(exc=exc)
            wx.CallAfter(anunciar, mensaje)

        diagnostico.crear_hilo(activar, "ActivarWebsocketObs").start()

    def guardar(self, fijar, en_memoria):
        segundos = OPCIONES_CLIPS[max(0, self.cho_clips.GetSelection())][0]
        fijar("transmision", "clips", str(segundos))
        en_memoria["clips"] = segundos
        indice = self.cho_perfil_horizontal.GetSelection()
        perfil = "" if indice <= 0 else self.cho_perfil_horizontal.GetStringSelection()
        fijar("transmision", "perfil_horizontal", perfil)
        en_memoria["perfil_horizontal"] = perfil
        indice = self.cho_perfil_vertical.GetSelection()
        perfil = "" if indice <= 0 else self.cho_perfil_vertical.GetStringSelection()
        fijar("transmision", "perfil_vertical", perfil)
        en_memoria["perfil_vertical"] = perfil
        indice = self.cho_perfil_grabar.GetSelection()
        perfil = "" if indice <= 0 else self.cho_perfil_grabar.GetStringSelection()
        fijar("transmision", "perfil_grabar", perfil)
        en_memoria["perfil_grabar"] = perfil
        clips_chat = self.chk_clips_chat.GetValue()
        fijar("transmision", "clips_chat", "true" if clips_chat else "false")
        en_memoria["clips_chat"] = clips_chat
        seguir = self.chk_seguir_ventana.GetValue()
        fijar("transmision", "seguir_ventana_activa",
              "true" if seguir else "false")
        en_memoria["seguir_ventana_activa"] = seguir
        mantener = self.chk_mantener_diseno.GetValue()
        fijar("transmision", "mantener_diseno",
              "true" if mantener else "false")
        en_memoria["mantener_diseno"] = mantener
        minutos = int(self.sp_clips_chat_espera.GetValue())
        fijar("transmision", "clips_chat_espera", str(minutos))
        en_memoria["clips_chat_espera"] = minutos

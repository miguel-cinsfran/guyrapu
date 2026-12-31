# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Ventana del Asistente de configuración inicial: los pasos iniciales."""

from __future__ import annotations

import wx

from guyrapu.core import asistente_avance, diagnostico, paths, primera_vez
from guyrapu.core.idioma import _
from guyrapu.ui import (formulario, paleta, preparar_paso, preparar_pasos,
                        tecla_escape, tema, texto_partido, usos_de_perfiles)
from guyrapu.ui.accesibilidad import anunciar, nombre_accesible
from guyrapu.ui.guy import estampa
from guyrapu.ui.preferencias_comun import nombre_de_etiqueta
from guyrapu.ui.skin import letra
from guyrapu.voice import sound_player as _snd

logger = diagnostico.obtener_logger(__name__)


class VentanaPreparar(wx.Dialog):
    """Ventana corta por pasos que deja elegido lo básico al empezar."""

    def __init__(self, parent, frame=None):
        self._main = parent if frame is None else frame
        super().__init__(parent, title=_(preparar_pasos.TITULO_VENTANA),
                         name="VentanaPreparar")
        self._contexto = preparar_pasos.Contexto(self._main)
        self._clases = tuple(preparar_pasos.PASOS)
        avance = asistente_avance.leer(
            paths.config_ini(), [clase.id for clase in self._clases])
        self._contexto.transmitir = (
            avance.uso == asistente_avance.TRANSMITIR)
        self._contexto.recomendada = avance.camino != asistente_avance.PASO
        self._objetos = {}
        self._omitidos = set()
        self._paneles = {}
        self.pasos = []
        self._indice = 0
        self._terminada = False
        self._etiqueta_siguiente = ""
        self.estampa = None
        self._crear_controles()
        self._abrir_en(avance.paso)
        paleta.pintar_ventana(self)
        area = wx.Display(self).GetClientArea()
        marco = self.GetSize().height - self.GetClientSize().height
        self.SetClientSize((preparar_pasos.ANCHO_VENTANA,
                            preparar_pasos.alto_interior(area.height, marco)))
        self.Layout()
        self.Centre()
        self.Bind(wx.EVT_CHAR_HOOK, self._al_tecla)
        self.Bind(wx.EVT_CLOSE, self._al_cerrar)
        self.Bind(wx.EVT_SHOW, self._al_mostrar)

    def _crear_controles(self):
        self._panel = wx.Panel(self, name="PanelPreparar")
        horizontal = wx.BoxSizer(wx.HORIZONTAL)
        if not tema.ALTO_CONTRASTE:
            self.estampa = estampa.EstampaGuy(self._panel)
            horizontal.Add(self.estampa, 0, wx.EXPAND)
        self._derecha = wx.Panel(self._panel, name="PanelDerechaPreparar")
        horizontal.Add(self._derecha, 1, wx.EXPAND)
        self._panel.SetSizer(horizontal)

        vs = wx.BoxSizer(wx.VERTICAL)
        self.lbl_paso = self._texto(_("Paso"), letra.fuente(15), tema._T.dim)
        vs.Add(self.lbl_paso, 0, wx.EXPAND)
        self.lbl_titulo = self._texto("", letra.fuente(20, True),
                                      tema._T.text)
        vs.Add(self.lbl_titulo, 0, wx.EXPAND | wx.TOP,
               formulario.ETIQUETA_A_CONTROL)
        self.lbl_frase = self._texto("", letra.fuente(16), tema._T.text)
        vs.Add(self.lbl_frase, 0, wx.EXPAND | wx.TOP,
               formulario.ETIQUETA_A_CONTROL)

        self._cuerpo = wx.Panel(self._derecha, name="CuerpoPreparar")
        self._cuerpo_sizer = wx.BoxSizer(wx.VERTICAL)
        self._cuerpo.SetSizer(self._cuerpo_sizer)

        self.btn_atras = self._boton(_("A&trás"), self._al_atras)
        self.btn_siguiente = self._boton(_("&Siguiente"), self._al_siguiente)
        self.btn_omitir = self._boton(_("&Omitir"), self._al_omitir)
        self.btn_siguiente.SetDefault()
        tema.boton_principal(self.btn_siguiente)
        pie = wx.BoxSizer(wx.VERTICAL)
        formulario.agregar_pie(
            pie, [self.btn_atras, self.btn_siguiente, self.btn_omitir])

        self._derecha.SetSizer(preparar_paso.acomodar(
            vs, self._cuerpo, pie, preparar_pasos.MARGEN))

    def _texto(self, texto, fuente, color):
        control = wx.StaticText(self._derecha, label=texto, name=texto)
        control.SetFont(fuente)
        control.SetForegroundColour(color)
        return control

    @staticmethod
    def _poner_texto(control, texto):
        control.SetLabel(texto)
        control.SetName(texto)

    def _boton(self, etiqueta, manejador):
        boton = wx.Button(self._derecha, label=etiqueta,
                          name=nombre_de_etiqueta(etiqueta))
        self._poner_etiqueta(boton, etiqueta)
        boton.Bind(wx.EVT_BUTTON, manejador)
        return boton

    @staticmethod
    def _poner_etiqueta(boton, etiqueta):
        boton.SetLabel(etiqueta)
        nombre = nombre_de_etiqueta(etiqueta)
        boton.SetToolTip(nombre)
        nombre_accesible(boton, nombre)

    def _texto_anuncio(self, paso, indice):
        cuenta = _("Paso {n} de {total}").format(
            n=indice + 1, total=len(self.pasos))
        texto = f"{cuenta}. {paso.titulo}"
        if paso.frase:
            texto += f". {paso.frase}"
        estado = getattr(paso, "estado", "")
        if estado:
            texto += f". {estado}"
        return texto

    def _abrir_en(self, paso_id):
        self._actualizar_visibles()
        indice = next((i for i, paso in enumerate(self.pasos)
                       if paso.id == paso_id), 0)
        if self.pasos:
            self._mostrar_paso(indice, anunciar_ahora=True)

    def _actualizar_visibles(self):
        if self._contexto.recomendada:
            self._contexto.eleccion = (
                usos_de_perfiles.recomendada()
                if self._contexto.transmitir else None)
            if (self._contexto.transmitir
                    and self._contexto.obs_instalado is None):
                from guyrapu.obs import obs_lanzador
                self._contexto.obs_instalado = bool(obs_lanzador.ruta_obs())
        self.pasos = preparar_pasos.actualizar_pasos(
            self._clases, self._objetos, self._omitidos, self._contexto)

    def _recalcular(self):
        actual = self.pasos[self._indice].id if self.pasos else ""
        self._actualizar_visibles()
        return actual

    def _indice_de(self, paso_id):
        for indice, paso in enumerate(self.pasos):
            if paso.id == paso_id:
                return indice
        return -1

    def _mostrar_paso(self, indice, anunciar_ahora=False):
        if not self.pasos:
            return
        paso = self.pasos[indice]
        preparar_pasos.cortar_pruebas(self._objetos, paso.id)
        panel = self._paneles.get(paso.id)
        if panel is None:
            panel = paso.construir(self._cuerpo)
            self._paneles[paso.id] = panel
            self._cuerpo_sizer.Add(panel, 1, wx.EXPAND)
            self._cuerpo.Layout()
            panel.Layout()
            paleta.pintar_ventana(panel)
        for otro_id, otro in self._paneles.items():
            otro.Show(otro_id == paso.id)
        self._indice = indice
        paso.refrescar()

        self._poner_texto(self.lbl_paso, _("Paso {n} de {total}").format(
            n=indice + 1, total=len(self.pasos)))
        self._poner_texto(self.lbl_titulo, paso.titulo)
        self._poner_texto(self.lbl_frase, paso.frase)
        texto_partido.partir(
            self.lbl_frase, paso.frase,
            self.FromDIP(preparar_pasos.ANCHO_VENTANA
                         - preparar_pasos.ANCHO_FRANJA
                         - 2 * preparar_pasos.MARGEN))
        self.SetTitle(_("Paso {n} de {total}, {nombre}. {app}").format(
            n=indice + 1, total=len(self.pasos), nombre=paso.nombre,
            app=_(preparar_pasos.TITULO_VENTANA)))

        ultimo = indice == len(self.pasos) - 1
        self.btn_atras.Show(indice > 0)
        self.btn_omitir.Show(not ultimo)
        self._acomodar_separacion_pie(ultimo)
        # Primero el foco: NVDA dice el nombre nuevo del botón que lo tiene.
        self._enfocar_paso()
        etiqueta = _("&Finalizar") if ultimo else _("&Siguiente")
        if etiqueta != self._etiqueta_siguiente:
            self._poner_etiqueta(self.btn_siguiente, etiqueta)
            self._etiqueta_siguiente = etiqueta
        self._cuerpo.Layout()
        self._derecha.Layout()
        panel.Layout()
        if isinstance(panel, wx.ScrolledWindow):
            panel.Scroll(0, 0)
        if anunciar_ahora:
            anunciar(self._texto_anuncio(paso, indice))

    def _acomodar_separacion_pie(self, ultimo: bool) -> None:
        fila = self.btn_siguiente.GetContainingSizer()
        if fila is None:
            return
        elemento = fila.GetItem(self.btn_siguiente)
        if elemento is not None:
            elemento.SetBorder(0 if ultimo else formulario.ENTRE_BOTONES)

    def _enfocar_paso(self):
        if not self.pasos:
            return
        control = self.pasos[self._indice].primer_control()
        if control is not None:
            try:
                control.SetFocus()
            except Exception as exc:
                logger.debug("no se pudo enfocar el primer control: %s", exc)

    def _al_mostrar(self, evento):
        if evento.IsShown():
            self._enfocar_paso()
        evento.Skip()

    def _al_tecla(self, evento):
        codigo = evento.GetKeyCode()
        if tecla_escape.es_escape(codigo):
            self._cerrar_con_aviso()
            return
        evento.Skip()

    def _al_atras(self, evento=None):
        if self._indice > 0:
            actual = self._recalcular()
            indice = self._indice_de(actual)
            if indice < 0:
                indice = self._indice
            self._mostrar_paso(max(0, indice - 1), anunciar_ahora=True)

    def _al_siguiente(self, evento=None):
        if not self.pasos:
            return
        paso = self.pasos[self._indice]
        if not paso.guardar():
            return
        self._omitidos.discard(paso.id)
        uso = (asistente_avance.TRANSMITIR if self._contexto.transmitir
               else asistente_avance.LEER)
        asistente_avance.guardar_uso(paths.config_ini(), uso)
        camino = (asistente_avance.PASO if not self._contexto.recomendada
                  else asistente_avance.RECOMENDADA)
        asistente_avance.guardar_camino(paths.config_ini(), camino)
        if self._indice == len(self.pasos) - 1:
            self._empezar()
            return
        actual = self._recalcular()
        indice = self._indice_de(actual)
        if indice < 0:
            indice = 0
        self._mostrar_paso(min(indice + 1, len(self.pasos) - 1),
                           anunciar_ahora=True)

    def _al_omitir(self, evento=None):
        if not self.pasos or self._es_ultimo():
            return
        paso = self.pasos[self._indice]
        if paso.omitido_cuenta():
            self._omitidos.add(paso.id)
        self._destruir_panel(paso)
        actual = self._recalcular()
        indice = self._indice_de(actual)
        if indice < 0:
            indice = self._indice
        self._mostrar_paso(min(indice + 1, len(self.pasos) - 1),
                           anunciar_ahora=True)

    def _destruir_panel(self, paso):
        panel = self._paneles.pop(paso.id, None)
        if panel is not None:
            self._cuerpo_sizer.Detach(panel)
            panel.Destroy()

    def _es_ultimo(self):
        return bool(self.pasos) and self._indice == len(self.pasos) - 1

    def _cerrar_a_mitad(self):
        self._guardar_parada()
        self._marcar_hecha()
        anunciar(_("Puedes seguir donde lo dejaste desde el menú Ayuda."))

    def _cerrar_con_aviso(self):
        if self._es_ultimo():
            self._empezar()
            return
        self._cerrar_a_mitad()
        if self.IsModal():
            self.EndModal(wx.ID_CANCEL)
        else:
            self.Hide()

    def _guardar_parada(self):
        if not self.pasos:
            return
        paso = self.pasos[self._indice]
        if not asistente_avance.guardar_paso(paths.config_ini(), paso.id):
            logger.warning("No se pudo guardar el paso del asistente.")

    def _empezar(self):
        self._marcar_hecha()
        if not asistente_avance.guardar_paso(paths.config_ini(), ""):
            logger.warning("No se pudo borrar el paso guardado del asistente.")
        if self.IsModal():
            self.EndModal(wx.ID_OK)
        else:
            self.Hide()
        try:
            self._main.txt_url.SetFocus()
        except Exception as exc:
            logger.debug("no se pudo enfocar el campo de dirección: %s", exc)

    def _al_cerrar(self, evento):
        if self._terminada:
            evento.Skip()
            return
        if self._es_ultimo():
            modal = self.IsModal()
            self._empezar()
            if not modal:
                evento.Skip()
            return
        self._cerrar_a_mitad()
        if self.IsModal():
            self.EndModal(wx.ID_CANCEL)
        else:
            evento.Skip()

    def _marcar_hecha(self):
        if self._terminada:
            return
        preparar_pasos.cortar_pruebas(self._objetos)
        self._terminada = True
        try:
            if not primera_vez.marcar_hecha(paths.config_ini()):
                logger.warning("No se pudo marcar la preparación como hecha.")
        except Exception as exc:
            logger.warning("No se pudo marcar la preparación como hecha: %s",
                           exc)
        try:
            self._main._config["preparacion"] = primera_vez.HECHA
        except Exception as exc:
            logger.debug("no se pudo actualizar preparación en memoria: %s",
                         exc)


def abrir(frame, con_sonido: bool = False):
    """Abre la ventana modal y, si se empezó, enfoca el campo de dirección."""
    if con_sonido:
        _snd.reproducir("aviso")
    ventana = VentanaPreparar(frame)
    try:
        resultado = ventana.ShowModal()
    finally:
        ventana.Destroy()
    if resultado != wx.ID_OK:
        return
    contexto = ventana._contexto
    omitidos = tuple(getattr(contexto, "omitidos_ids", ()))
    omitido_obs = preparar_pasos.preparar_obs.ID in omitidos
    omitido_equipo = preparar_pasos.preparar_equipo.ID in omitidos
    eleccion = getattr(contexto, "eleccion", None)
    if omitido_equipo and eleccion is not None:
        eleccion = usos_de_perfiles.Eleccion(
            list(eleccion[0]), bool(eleccion[1]))
    con_equipo = bool(eleccion is not None and len(eleccion) > 3
                      and (eleccion[2] or eleccion[3]))
    if contexto.transmitir and (not omitido_obs or con_equipo):
        from guyrapu.obs import obs_lanzador
        from guyrapu.ui import instalar_obs, obs_ventana
        if obs_lanzador.ruta_obs():
            if omitido_obs:
                eleccion = usos_de_perfiles.Eleccion(
                    [], False, eleccion[2], eleccion[3])
            obs_ventana.abrir_obs(
                frame, frame, pestana=obs_ventana.PESTANA_PERFILES,
                preparar=True if eleccion is None else eleccion)
            return
        if not omitido_obs:
            instalar_obs.abrir(frame, empezar=True, eleccion=eleccion)
            return
    try:
        frame.txt_url.SetFocus()
    except Exception as exc:
        logger.debug("no se pudo enfocar el campo de dirección: %s", exc)

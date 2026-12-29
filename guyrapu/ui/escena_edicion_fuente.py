# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cambiar nombre, duplicar y eliminar una fuente de la pestaña Escena."""

from __future__ import annotations

from guyrapu.core.idioma import _
from guyrapu.obs import chat_en_video, consultas_transmision, fuente_chat, fuentes_obs
from guyrapu.ui import confirmar, preferencias_camara
from guyrapu.ui.accesibilidad import anunciar
from guyrapu.ui.pedir_texto import pedir_texto


class AccionesEdicion:
    """Las acciones que cambian la vida de la fuente, no su forma."""

    def __init__(self, pagina, pila):
        self._pagina = pagina
        self._gestor = pagina._gestor
        self._operaciones = pagina._operaciones
        self._pila = pila

    def renombrar(self):
        escena, fuente = self._destino()
        if not fuente:
            self._sin_seleccion()
            return
        if self._operaciones.en_vuelo:
            return
        nuevo = self._pedir_nombre_libre(fuente)
        if nuevo is None:
            return
        self._operaciones.en_hilo(
            lambda: self._renombrar_en_hilo(escena, fuente, nuevo),
            lambda filas: self._renombrado(filas, fuente, nuevo))

    def _pedir_nombre_libre(self, actual):
        def validar(texto):
            nombre = texto.strip()
            if not nombre:
                return _("Escribe un nombre.")
            if nombre != actual and self._nombre_ocupado(nombre):
                return _("Ya hay una fuente con ese nombre.")
            return ""

        nuevo = self._pedir_nombre(actual, validar)
        self._enfocar()
        if nuevo is None:
            return None
        nuevo = nuevo.strip()
        if nuevo == actual:
            return None
        return nuevo

    def _pedir_nombre(self, actual, validar=None):
        return pedir_texto(
            self._pagina, _("Cambiar nombre"), _("&Nombre nuevo:"), actual,
            accion=_("Cambiar &nombre"), validar=validar)

    def _nombre_ocupado(self, nombre):
        buscado = nombre.casefold()
        return any(
            fila.nombre.casefold() == buscado
            for fila in self._pagina._filas)

    def _renombrar_en_hilo(self, escena, fuente, nuevo):
        fuentes_obs.renombrar(self._gestor, escena, fuente, nuevo)
        return consultas_transmision.leer_filas(self._gestor, escena)

    def _renombrado(self, filas, antes, nuevo):
        self._pila.cambiar_nombre(antes, nuevo)
        preferencias_camara.recordar_cambio_de_nombre(
            self._principal(), antes, nuevo)
        self._pagina.cargar(filas, nuevo)
        self._enfocar()
        anunciar(_("{antes} cambiada a {nombre}. El nombre cambia en todas "
                   "las escenas que la usan.").format(
                       antes=antes, nombre=nuevo))

    def duplicar(self):
        escena, fuente = self._destino()
        if not fuente:
            self._sin_seleccion()
            return
        if self._operaciones.en_vuelo:
            return
        fila = self._fila()
        nombres = self._nombres_chat()
        motivo = fuentes_obs.motivo_para_no_duplicar(
            fuente, fila.tipo if fila is not None else "", nombres)
        if motivo:
            anunciar(motivo)
            return
        self._operaciones.en_hilo(
            lambda: self._duplicar_en_hilo(escena, fuente, fila, nombres),
            lambda datos: self._duplicado(datos, fuente))

    def _duplicar_en_hilo(self, escena, fuente, fila, nombres):
        nombre = fuentes_obs.duplicar(
            self._gestor, escena, fuente,
            tipo=fila.tipo if fila is not None else "",
            nombres_chat=nombres)
        return nombre, consultas_transmision.leer_filas(
            self._gestor, escena)

    def _nombres_chat(self):
        return fuente_chat.nombres_del_chat(
            self._gestor._pedir, chat_en_video.puertos_conocidos())

    def _duplicado(self, datos, fuente):
        nombre, filas = datos
        self._pagina.cargar(filas, nombre)
        self._enfocar()
        anunciar(_("{fuente} duplicada como {copia}.").format(
            fuente=fuente, copia=nombre))

    def eliminar(self):
        escena, fuente = self._destino()
        if not fuente:
            self._sin_seleccion()
            return
        if self._operaciones.en_vuelo:
            return
        siguiente = self._fuente_siguiente()
        if not self._confirmar_eliminar(fuente):
            self._enfocar()
            return
        self._operaciones.en_hilo(
            lambda: self._eliminar_en_hilo(escena, fuente),
            lambda filas: self._eliminado(filas, escena, fuente, siguiente))

    def _fuente_siguiente(self):
        indice = self._pagina.lst_fuentes.GetSelection()
        filas = self._pagina._filas
        if 0 <= indice + 1 < len(filas):
            return filas[indice + 1].nombre
        if 0 <= indice - 1 < len(filas):
            return filas[indice - 1].nombre
        return ""

    def _confirmar_eliminar(self, fuente):
        return confirmar.preguntar(
            self._pagina,
            _("¿Eliminar {fuente} de esta escena?").format(fuente=fuente),
            _("Eliminar fuente"), _("&Eliminar"), _("&Cancelar"),
            predeterminado_si=False, peligro=True)

    def _eliminar_en_hilo(self, escena, fuente):
        fuentes_obs.eliminar(self._gestor, escena, fuente)
        return consultas_transmision.leer_filas(self._gestor, escena)

    def _eliminado(self, filas, escena, fuente, siguiente):
        self._pila.olvidar(escena, fuente)
        self._pagina.cargar(filas, siguiente)
        self._enfocar()
        anunciar(_("{fuente} eliminada de la escena.").format(fuente=fuente))

    def _destino(self):
        return self._pagina._destino()

    def _fila(self):
        return self._pagina._fila()

    def _principal(self):
        return getattr(self._pagina._ventana, "_principal", None)

    def _enfocar(self):
        self._pagina.lst_fuentes.SetFocus()

    def _sin_seleccion(self):
        self._pagina.lista_vacia.sin_elemento()

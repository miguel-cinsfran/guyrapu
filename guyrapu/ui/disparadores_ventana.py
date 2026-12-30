# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La lista de disparadores y sus acciones.

El panel se puede poner dentro de cualquier ventana. Cada cambio se guarda
al momento.
"""

from __future__ import annotations

from guyrapu.core import paths
from guyrapu.core.idioma import N_, _, ngettext
from guyrapu.interaction import disparadores, disparadores_guardados
from guyrapu.interaction import descripcion_disparador
from guyrapu.ui import disparador_cuadro, fila_interaccion
from guyrapu.ui.accesibilidad import anunciar
from guyrapu.ui.lista_acciones import Accion
from guyrapu.ui.panel_de_coleccion import PanelDeColeccion

VACIO = N_(
    "No hay alertas. Una alerta muestra una tarjeta o un medio en el vídeo "
    "cuando llega un regalo, Super Chat, miembro o seguidor. "
    "Usa Agregar para crear una.")


class PanelDisparadores(PanelDeColeccion):
    """La lista de disparadores, sus botones y sus acciones."""

    NOMBRE_PANEL = "PanelDisparadores"
    ROTULO = N_("Lista de &alertas:")
    NOMBRE_LISTA = "ListaDisparadores"
    NOMBRE_ACCESIBLE = N_("Alertas guardadas")
    VACIO = VACIO
    BOTONES = ("agregar", "editar", "pausar")
    ALMACEN = disparadores_guardados
    TIPO_PAQUETE = "disparadores"
    TEXTO_AGREGADO = N_("Alerta agregada")
    TEXTO_GUARDADO = N_("Alerta guardada")
    TEXTO_RENOMBRADO = N_("Nombre cambiado")
    TEXTO_DUPLICADO = N_("Alerta duplicada")
    TEXTO_ELIMINADO = N_("Alerta eliminada")
    TEXTO_ACTIVO = N_("Activo")
    TEXTO_PAUSADO = N_("Pausado")
    TEXTO_SIN_EXPORTAR = N_("No hay alertas para exportar.")
    TITULO_EXPORTAR = N_("Exportar alertas")
    TITULO_IMPORTAR = N_("Importar alertas")
    PREGUNTA_ELIMINAR = N_("¿Quieres eliminar la alerta «{nombre}»?")
    TITULO_ELIMINAR = N_("Eliminar alerta")
    TITULO_NOMBRE = N_("Cambiar nombre")
    ROTULO_NOMBRE = N_("&Nombre:")
    ACCION_NOMBRE = N_("Cambiar &nombre")
    PREGUNTA_REEMPLAZO = N_(
        "Ya hay alertas llamadas {nombres}. ¿Quieres reemplazarlos?")

    def __init__(self, padre):
        super().__init__(padre)
        self._ruta = paths.disparadores()
        self._elementos = disparadores_guardados.cargar(self._ruta)
        self.crear_controles()

    def _armar_acciones(self):
        return (
            Accion("agregar", _("A&gregar"), self.agregar,
                   necesita_elemento=False),
            Accion("editar", _("&Editar"), self.editar, tecla="intro"),
            Accion("renombrar", _("Cambiar n&ombre"), self.renombrar,
                   tecla="f2"),
            Accion("duplicar", _("&Duplicar"), self.duplicar, tecla="ctrl+d"),
            Accion("pausar", _("&Pausar o reanudar"), self.pausar),
            Accion("escuchar", _("Escuc&har"), self._escuchar),
            Accion("eliminar", _("E&liminar"), self.eliminar,
                   tecla="suprimir"),
            Accion("exportar", _("Expo&rtar"), self.exportar,
                   necesita_elemento=False),
            Accion("importar", _("&Importar"), self.importar,
                   necesita_elemento=False),
        )

    def _textos(self):
        return [
            descripcion_disparador.fila(
                disparadores_guardados.a_disparador(disparador))
            for disparador in self._elementos]

    def _fila_dibujada(self, indice):
        if not 0 <= indice < len(self._elementos):
            return None
        return fila_interaccion.disparador(
            disparadores_guardados.a_disparador(
                self._elementos[indice]))

    def _abrir_cuadro(self, actual, otros):
        return disparador_cuadro.abrir(self, actual, otros)

    def _validar_nombre(self, actual, texto, otros):
        prueba = disparadores_guardados.a_disparador(
            {**actual, "nombre": texto.strip()})
        return disparadores.validar(
            prueba, [disparadores_guardados.a_disparador(otro)
                     for otro in otros])

    def _nombre_renombrado(self, actual, nombre):
        return disparadores_guardados.a_disparador(
            {**actual, "nombre": nombre.strip()}).nombre

    def _elemento_importado(self, elemento, _extra):
        disparador = disparadores_guardados.normalizar(elemento)
        disparador["activo"] = False
        return disparador

    def _texto_importado(self, cantidad):
        return ngettext("Se importó una alerta.",
                        "Se importaron {n} alertas.",
                        cantidad).format(n=cantidad)

    def _escuchar(self):
        indice = self.elegido()
        if indice is None:
            return
        disparador = disparadores_guardados.a_disparador(
            self._elementos[indice])
        anunciar(descripcion_disparador.escuchar(disparador))

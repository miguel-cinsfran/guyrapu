# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La página de las encuestas guardadas y sus acciones.

El panel se puede poner dentro de cualquier ventana. Cada cambio se guarda
al momento.
"""

from __future__ import annotations

from guyrapu.core import paths
from guyrapu.core.idioma import N_, _, ngettext
from guyrapu.interaction import coleccion, encuestas_guardadas
from guyrapu.ui import confirmar, encuesta_cuadro, encuesta_en_vivo
from guyrapu.ui import fila_interaccion
from guyrapu.ui.accesibilidad import anunciar, anunciar_con_sonido
from guyrapu.ui.lista_acciones import Accion
from guyrapu.ui.panel_de_coleccion import PanelDeColeccion

VACIO = N_(
    "No hay encuestas. Aquí aparecen las encuestas listas para iniciar en el "
    "directo. El público vota con un número precedido de un signo de "
    "exclamación, como 1 o 2. Usa Agregar para crear una.")


def _ventana(panel):
    """La ventana principal, aunque el panel viva dentro del cuadro Interacción."""
    ventana = panel.GetTopLevelParent()
    padre = ventana.GetParent()
    return padre if padre is not None else ventana


class PanelEncuestas(PanelDeColeccion):
    """La lista de encuestas, sus botones y sus acciones."""

    NOMBRE_PANEL = "PanelEncuestas"
    ROTULO = N_("Lista de enc&uestas:")
    NOMBRE_LISTA = "ListaEncuestas"
    NOMBRE_ACCESIBLE = N_("Encuestas guardadas")
    VACIO = VACIO
    BOTONES = ("agregar", "editar", "iniciar")
    ALMACEN = encuestas_guardadas
    TIPO_PAQUETE = "encuestas"
    TEXTO_AGREGADO = N_("Encuesta agregada")
    TEXTO_GUARDADO = N_("Encuesta guardada")
    TEXTO_DUPLICADO = N_("Encuesta duplicada")
    TEXTO_ELIMINADO = N_("Encuesta eliminada")
    TEXTO_SIN_EXPORTAR = N_("No hay encuestas para exportar.")
    TITULO_EXPORTAR = N_("Exportar encuestas")
    TITULO_IMPORTAR = N_("Importar encuestas")
    PREGUNTA_ELIMINAR = N_("¿Quieres eliminar la encuesta «{pregunta}»?")
    TITULO_ELIMINAR = N_("Eliminar encuesta")
    PREGUNTA_REEMPLAZO = N_(
        "Ya hay encuestas llamadas {nombres}. ¿Quieres reemplazarlas?")

    def __init__(self, padre):
        super().__init__(padre)
        self._ruta = paths.encuestas()
        self._elementos = encuestas_guardadas.cargar(self._ruta)
        self.crear_controles()

    def _armar_acciones(self):
        return (
            Accion("agregar", _("A&gregar"), self.agregar,
                   necesita_elemento=False),
            Accion("editar", _("&Editar"), self.editar, tecla="intro"),
            Accion("iniciar", _("Inici&ar"), self._iniciar),
            Accion("duplicar", _("&Duplicar"), self.duplicar, tecla="ctrl+d"),
            Accion("escuchar", _("Escuc&har"), self._escuchar),
            Accion("eliminar", _("E&liminar"), self.eliminar,
                   tecla="suprimir"),
            Accion("exportar", _("Expo&rtar"), self.exportar,
                   necesita_elemento=False),
            Accion("importar", _("&Importar"), self.importar,
                   necesita_elemento=False),
        )

    def _textos(self):
        return [encuestas_guardadas.fila(encuesta)
                for encuesta in self._elementos]

    def _fila_dibujada(self, indice):
        if not 0 <= indice < len(self._elementos):
            return None
        return fila_interaccion.encuesta(self._elementos[indice])

    def _abrir_cuadro(self, actual, _otros):
        return encuesta_cuadro.abrir(self, actual)

    def _elemento_nuevo(self, datos):
        return encuestas_guardadas.normalizar(datos)

    def _preparar_copia(self, elemento):
        copia = dict(elemento)
        nombre = coleccion.nombre_de_copia(
            copia.get("pregunta", ""), self._elementos)
        copia["pregunta"] = nombre
        copia["nombre"] = nombre
        return copia

    def _elemento_importado(self, elemento, _extra):
        return encuestas_guardadas.normalizar(elemento)

    def _al_incorporar(self):
        for encuesta in self._elementos:
            encuesta["pregunta"] = encuesta["nombre"]

    def _nombre_para_eliminar(self, elemento):
        return elemento.get("pregunta", "")

    def _texto_importado(self, cantidad):
        return ngettext("Se importó una encuesta.",
                        "Se importaron {n} encuestas.",
                        cantidad).format(n=cantidad)

    def _iniciar(self):
        indice = self.elegido()
        if indice is None:
            return
        ventana = _ventana(self)
        motivo = encuesta_en_vivo.motivo_para_no_iniciar(ventana)
        if motivo:
            anunciar_con_sonido(motivo, "aviso")
            return
        if encuesta_en_vivo.abierta(ventana):
            if not confirmar.preguntar(
                    self,
                    _("Ya hay una encuesta abierta. ¿Quieres cerrarla y abrir "
                      "la nueva?"),
                    _("Iniciar encuesta"), _("&Sí"), _("&No"),
                    predeterminado_si=False):
                return
            encuesta_en_vivo.cerrar(ventana)
        encuesta_en_vivo.iniciar(ventana, self._elementos[indice])

    def _escuchar(self):
        indice = self.elegido()
        if indice is None:
            return
        anunciar(encuestas_guardadas.escuchar(self._elementos[indice]))

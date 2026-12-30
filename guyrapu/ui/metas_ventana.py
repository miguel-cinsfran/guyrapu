# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La lista de metas del directo y sus acciones.

El panel se puede poner dentro de cualquier ventana. Cada cambio se guarda
al momento.
"""

from __future__ import annotations

from guyrapu.core import paths
from guyrapu.core.idioma import N_, _, ngettext
from guyrapu.interaction import descripcion_meta, metas, metas_guardadas
from guyrapu.obs import estilo_segun_chat, estilos_aviso
from guyrapu.ui import fila_interaccion, meta_cuadro
from guyrapu.ui.accesibilidad import anunciar
from guyrapu.ui.lista_acciones import Accion
from guyrapu.ui.panel_de_coleccion import PanelDeColeccion

VACIO = N_(
    "No hay metas. Aquí aparecen las metas del directo, como 50 seguidores, "
    "con su avance en el vídeo. Usa Agregar para crear una.")


class PanelMetas(PanelDeColeccion):
    """La lista de metas, sus botones y sus acciones."""

    NOMBRE_PANEL = "PanelMetas"
    ROTULO = N_("Lista de met&as:")
    NOMBRE_LISTA = "ListaMetas"
    NOMBRE_ACCESIBLE = N_("Metas guardadas")
    VACIO = VACIO
    BOTONES = ("agregar", "editar", "pausar")
    ALMACEN = metas_guardadas
    TIPO_PAQUETE = "metas"
    CAMPO_ACTIVO = "activa"
    ACTIVO_POR_DEFECTO = True
    TEXTO_AGREGADO = N_("Meta agregada")
    TEXTO_GUARDADO = N_("Meta guardada")
    TEXTO_RENOMBRADO = N_("Nombre cambiado")
    TEXTO_DUPLICADO = N_("Meta duplicada")
    TEXTO_ELIMINADO = N_("Meta eliminada")
    TEXTO_ACTIVO = N_("Activa")
    TEXTO_PAUSADO = N_("Pausada")
    TEXTO_SIN_EXPORTAR = N_("No hay metas para exportar.")
    TITULO_EXPORTAR = N_("Exportar metas")
    TITULO_IMPORTAR = N_("Importar metas")
    PREGUNTA_ELIMINAR = N_("¿Quieres eliminar la meta «{nombre}»?")
    TITULO_ELIMINAR = N_("Eliminar meta")
    TITULO_NOMBRE = N_("Cambiar nombre")
    ROTULO_NOMBRE = N_("&Nombre:")
    ACCION_NOMBRE = N_("Cambiar &nombre")
    PREGUNTA_REEMPLAZO = N_(
        "Ya hay metas llamadas {nombres}. ¿Quieres reemplazarlas?")

    def __init__(self, padre):
        super().__init__(padre)
        self._ruta = paths.metas()
        self._elementos = metas_guardadas.cargar(self._ruta)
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
        return [descripcion_meta.fila(metas_guardadas.a_meta(meta))
                for meta in self._elementos]

    def _fila_dibujada(self, indice):
        if not 0 <= indice < len(self._elementos):
            return None
        return fila_interaccion.meta(
            metas_guardadas.a_meta(self._elementos[indice]))

    def _abrir_cuadro(self, actual, otros):
        return meta_cuadro.abrir(self, actual, otros)

    def _validar_nombre(self, actual, texto, otros):
        prueba = metas_guardadas.a_meta(
            {**actual, "nombre": texto.strip()})
        return metas.validar(
            prueba, [metas_guardadas.a_meta(otro) for otro in otros])

    def _nombre_renombrado(self, actual, nombre):
        return metas_guardadas.a_meta(
            {**actual, "nombre": nombre.strip()}).nombre

    def _elemento_importado(self, elemento, _extra):
        meta = metas_guardadas.desde_meta(
            metas_guardadas.a_meta(elemento))
        meta["activa"] = False
        return meta

    def _texto_importado(self, cantidad):
        return ngettext("Se importó una meta.",
                        "Se importaron {n} metas.",
                        cantidad).format(n=cantidad)

    def _escuchar(self):
        indice = self.elegido()
        if indice is None:
            return
        meta = metas_guardadas.a_meta(self._elementos[indice])
        anunciar(descripcion_meta.escuchar(
            meta, self._nombre_del_estilo(meta.estilo)))

    def _nombre_del_estilo(self, clave):
        usuario = estilos_aviso.cargar_estilos(paths.estilos_avisos())
        por_tipo = estilo_segun_chat.predeterminados()
        return _(estilos_aviso.buscar_para(
            clave, "meta", usuario, por_tipo)["nombre"])

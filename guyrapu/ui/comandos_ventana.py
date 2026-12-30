# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La lista de comandos del chat y sus acciones.

El panel se puede poner dentro de cualquier ventana. Cada cambio se guarda
al momento.
"""

from __future__ import annotations

from guyrapu.core import paths
from guyrapu.core.idioma import N_, _, ngettext
from guyrapu.interaction import comandos, comandos_guardados
from guyrapu.interaction import descripcion_comando
from guyrapu.obs import estilo_segun_chat, estilos_aviso
from guyrapu.ui import comando_cuadro, fila_interaccion
from guyrapu.ui.accesibilidad import anunciar
from guyrapu.ui.lista_acciones import Accion
from guyrapu.ui.panel_de_coleccion import PanelDeColeccion

VACIO = N_(
    "No hay comandos. Aquí aparecen las palabras que el público escribe en "
    "el chat con un signo de exclamación delante, como hola. "
    "También aparece lo que responde cada una. Usa Agregar para crear uno.")


class PanelComandos(PanelDeColeccion):
    """La lista de comandos, sus botones y sus acciones."""

    NOMBRE_PANEL = "PanelComandos"
    ROTULO = N_("Lista de c&omandos:")
    NOMBRE_LISTA = "ListaComandos"
    NOMBRE_ACCESIBLE = N_("Comandos del chat guardados")
    VACIO = VACIO
    BOTONES = ("agregar", "editar", "pausar")
    ALMACEN = comandos_guardados
    TIPO_PAQUETE = "comandos"
    TEXTO_AGREGADO = N_("Comando agregado")
    TEXTO_GUARDADO = N_("Comando guardado")
    TEXTO_RENOMBRADO = N_("Palabra cambiada")
    TEXTO_DUPLICADO = N_("Comando duplicado")
    TEXTO_ELIMINADO = N_("Comando eliminado")
    TEXTO_ACTIVO = N_("Activo")
    TEXTO_PAUSADO = N_("Pausado")
    TEXTO_SIN_EXPORTAR = N_("No hay comandos para exportar.")
    TITULO_EXPORTAR = N_("Exportar comandos")
    TITULO_IMPORTAR = N_("Importar comandos")
    PREGUNTA_ELIMINAR = N_("¿Quieres eliminar el comando «{nombre}»?")
    TITULO_ELIMINAR = N_("Eliminar comando")
    TITULO_NOMBRE = N_("Cambiar palabra")
    ROTULO_NOMBRE = N_("&Palabra:")
    ACCION_NOMBRE = N_("Cambiar &palabra")
    PREGUNTA_REEMPLAZO = N_(
        "Ya hay comandos llamados {nombres}. ¿Quieres reemplazarlos?")
    MOTIVO_LISTA = N_(
        "La lista de comandos no se puede eliminar ni duplicar")

    def __init__(self, padre):
        super().__init__(padre)
        self._ruta = paths.comandos()
        self._elementos = comandos_guardados.cargar(self._ruta)
        self.crear_controles()

    def _armar_acciones(self):
        return (
            Accion("agregar", _("A&gregar"), self.agregar,
                   necesita_elemento=False),
            Accion("editar", _("&Editar"), self.editar, tecla="intro"),
            Accion("renombrar", _("Cambiar p&alabra"), self.renombrar,
                   tecla="f2"),
            Accion("duplicar", _("&Duplicar"), self.duplicar, tecla="ctrl+d",
                   motivo_indices=self._motivo_lista),
            Accion("pausar", _("&Pausar o reanudar"), self.pausar),
            Accion("escuchar", _("Escuc&har"), self._escuchar),
            Accion("eliminar", _("E&liminar"), self.eliminar,
                   tecla="suprimir", motivo_indices=self._motivo_lista),
            Accion("exportar", _("Expo&rtar"), self.exportar,
                   necesita_elemento=False),
            Accion("importar", _("&Importar"), self.importar,
                   necesita_elemento=False),
        )

    def _textos(self):
        return [descripcion_comando.fila(comandos_guardados.a_comando(comando))
                for comando in self._elementos]

    def _fila_dibujada(self, indice):
        if not 0 <= indice < len(self._elementos):
            return None
        return fila_interaccion.comando(
            comandos_guardados.a_comando(self._elementos[indice]))

    def _abrir_cuadro(self, actual, otros):
        return comando_cuadro.abrir(self, actual, otros)

    def _motivo_lista(self, indices):
        if any(0 <= indice < len(self._elementos)
               and self._elementos[indice].get("especial")
               == comandos.ESPECIAL_LISTA
               for indice in indices):
            return _(self.MOTIVO_LISTA)
        return ""

    def _validar_nombre(self, actual, texto, otros):
        prueba = comandos_guardados.a_comando(
            {**actual, "nombre": texto.strip()})
        return comandos.validar(
            prueba, [comandos_guardados.a_comando(otro)
                     for otro in otros])

    def _nombre_renombrado(self, actual, nombre):
        return comandos_guardados.a_comando(
            {**actual, "nombre": nombre.strip()}).nombre

    def _elemento_importado(self, elemento, _extra):
        comando = comandos_guardados.normalizar(elemento)
        comando["activo"] = False
        comando["especial"] = ""
        return comando

    def _nombre_para_eliminar(self, elemento):
        return "!" + str(elemento.get("nombre", ""))

    def _texto_importado(self, cantidad):
        return ngettext("Se importó un comando.",
                        "Se importaron {n} comandos.",
                        cantidad).format(n=cantidad)

    def _escuchar(self):
        indice = self.elegido()
        if indice is None:
            return
        comando = comandos_guardados.a_comando(self._elementos[indice])
        estilo = ""
        if comando.destino in ("video", "ambos"):
            estilos = estilos_aviso.cargar_estilos(paths.estilos_avisos())
            por_tipo = estilo_segun_chat.predeterminados()
            elegido = estilos_aviso.buscar_para(
                comando.estilo, "comando", estilos, por_tipo)
            estilo = _(elegido.get("nombre", ""))
        anunciar(descripcion_comando.escuchar(comando, estilo))

# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La página de la biblioteca de medios y sus acciones.

El panel se puede poner dentro de cualquier ventana. Cada cambio se guarda
al momento. La escucha previa suena con libVLC, sin vídeo.
"""

from __future__ import annotations

import os
import threading

import wx

from guyrapu.core import datos_guardados, paths
from guyrapu.core.idioma import N_, _, ngettext
from guyrapu.interaction import (
    ajustes_interaccion, coleccion, comandos_guardados, medios,
    medios_guardados, paquetes, usos_de_medio)
from guyrapu.ui import comando_cuadro, confirmar, medio_cuadro, medios_medicion
from guyrapu.ui import fila_interaccion
from guyrapu.ui.accesibilidad import anunciar
from guyrapu.ui.deslizador import deslizador_accesible
from guyrapu.ui.lista_acciones import Accion
from guyrapu.ui.medio_escucha import EscuchaPrevia
from guyrapu.ui.pagina_de_lista import (
    BORDE_LISTA, ESPACIO_LISTA_BOTONES, ESPACIO_ROTULO_LISTA)
from guyrapu.ui.panel_de_coleccion import PanelDeColeccion
from guyrapu.ui.preferencias_comun import fila_label, nombre_de_etiqueta
from guyrapu.voice import sound_player

VACIO = N_(
    "No hay medios. Aquí aparecen las imágenes, los GIF, los vídeos y los sonidos de la carpeta "
    "Medios, junto a la aplicación. Los comandos y las alertas los muestran o los hacen "
    "sonar en el vídeo. Copia archivos en esa carpeta o usa Agregar.")


class PanelMedios(PanelDeColeccion):
    """La lista de medios, sus botones y sus acciones."""

    NOMBRE_PANEL = "PanelMedios"
    ROTULO = N_("Lista de &medios:")
    NOMBRE_LISTA = "ListaMedios"
    NOMBRE_ACCESIBLE = N_("Medios guardados")
    VACIO = VACIO
    BOTONES = ("agregar", "editar", "escuchar")
    ALMACEN = medios_guardados
    TIPO_PAQUETE = "medios"
    TEXTO_AGREGADO = N_("Medio agregado")
    TEXTO_GUARDADO = N_("Medio guardado")
    TEXTO_DUPLICADO = N_("Medio duplicado")
    TEXTO_ELIMINADO = N_("Medio eliminado")
    TEXTO_SIN_EXPORTAR = N_("No hay medios para exportar.")
    TITULO_EXPORTAR = N_("Exportar medios")
    TITULO_IMPORTAR = N_("Importar medios")
    PREGUNTA_ELIMINAR = N_(
        "¿Quieres eliminar el medio «{nombre}»? "
        "También se elimina su archivo de la carpeta Medios.")
    TITULO_ELIMINAR = N_("Eliminar medio")
    PREGUNTA_REEMPLAZO = N_(
        "Ya hay medios llamados {nombres}. ¿Quieres reemplazarlos?")

    def __init__(self, padre):
        super().__init__(padre)
        self._ruta = paths.medios()
        self._carpeta = paths.carpeta_medios()
        self._elementos = medios_guardados.cargar(self._ruta)
        self._escucha = EscuchaPrevia()
        self.crear_controles()
        self.Bind(wx.EVT_SHOW, self._al_mostrarse)
        self.GetTopLevelParent().Bind(wx.EVT_ACTIVATE, self._al_activarse)

    def _armar_acciones(self):
        return (
            Accion("agregar", _("A&gregar"), self.agregar,
                   necesita_elemento=False),
            Accion("editar", _("&Editar"), self.editar, tecla="intro"),
            Accion("duplicar", _("&Duplicar"), self.duplicar, tecla="ctrl+d"),
            Accion("escuchar", _("Escuc&har"), self._escuchar),
            Accion("crear_comando", _("Crear c&omando"), self._crear_comando),
            Accion("eliminar", _("E&liminar"), self.eliminar,
                   tecla="suprimir"),
            Accion("exportar", _("Expo&rtar"), self.exportar,
                   necesita_elemento=False),
            Accion("importar", _("&Importar"), self.importar,
                   necesita_elemento=False),
            Accion("abrir_carpeta", _("&Abrir carpeta"), self._abrir_carpeta,
                   necesita_elemento=False),
        )

    def _despues_de_lista(self, vs):
        etiqueta_volumen = _("&Volumen de los medios en el vídeo:")
        vs.AddSpacer(ESPACIO_LISTA_BOTONES)
        vs.Add(fila_label(self, etiqueta_volumen), 0,
               wx.LEFT | wx.RIGHT, BORDE_LISTA)
        vs.AddSpacer(ESPACIO_ROTULO_LISTA)
        self.sp_volumen = deslizador_accesible(
            self, minimo=0, maximo=100, paso=1,
            inicial=ajustes_interaccion.cargar_volumen(paths.interaccion()),
            nombre=nombre_de_etiqueta(etiqueta_volumen))
        self.sp_volumen.Bind(wx.EVT_SLIDER, self._al_cambiar_volumen)
        vs.Add(self.sp_volumen, 0, wx.LEFT | wx.RIGHT, BORDE_LISTA)

    def _abrir_cuadro(self, actual, _otros):
        if actual is None:
            return self._medio_nuevo()
        return medio_cuadro.abrir(
            self, actual, editar=True,
            ruta=medios_guardados.archivo_de(self._carpeta, actual))

    def _medio_nuevo(self):
        origen = self._elegir_archivo()
        if not origen:
            return None
        tipo = medios.tipo_de(origen)
        duracion = (medios_medicion.duracion_de(origen)
                    if medios.suena(tipo) else 0)
        datos = medio_cuadro.abrir(
            self, medios_guardados.provisional(origen, duracion), ruta=origen)
        if datos is None:
            return None
        return medios_guardados.agregar(self._carpeta, origen, datos)

    def _elemento_nuevo(self, datos):
        return medios_guardados.normalizar(datos)

    def _despues_de_agregar(self, elemento):
        self._medir(elemento)

    def _preparar_copia(self, elemento):
        nombre = coleccion.nombre_de_copia(elemento["nombre"],
                                           self._elementos)
        return medios_guardados.duplicar(self._carpeta, elemento, nombre)

    def _despues_de_editar(self, anterior, nuevo):
        anterior_nombre = datos_guardados.texto_limpio(anterior.get("nombre"))
        nuevo_nombre = datos_guardados.texto_limpio(nuevo.get("nombre"))
        if not anterior_nombre or anterior_nombre == nuevo_nombre:
            return
        if any(datos_guardados.texto_limpio(medio.get("nombre"))
               == anterior_nombre
               for medio in self._elementos if medio is not nuevo):
            return
        claves = usos_de_medio.renombrar(anterior_nombre, nuevo_nombre)
        recargar = getattr(self.GetTopLevelParent(), "recargar", None)
        if claves and recargar is not None:
            recargar(claves)

    def _nombre_para_eliminar(self, elemento):
        return elemento["nombre"]

    def _aviso_eliminar(self, elemento):
        nombre = datos_guardados.texto_limpio(elemento.get("nombre"))
        if not nombre:
            return ""
        if any(datos_guardados.texto_limpio(medio.get("nombre")) == nombre
               for medio in self._elementos if medio is not elemento):
            return ""
        cantidad = usos_de_medio.contar(nombre)
        if not cantidad:
            return ""
        return ngettext(
            "Lo usa un elemento de Interacción, que deja de mostrarlo.",
            "Lo usan {n} elementos de Interacción, que dejan de mostrarlo.",
            cantidad).format(n=cantidad)

    def _antes_de_eliminar(self, elemento):
        medios_guardados.eliminar(self._carpeta, elemento)

    def _archivos_a_exportar(self):
        return medios_guardados.rutas(self._carpeta, self._elementos)

    def _extensiones_importar(self):
        return medios.EXTENSIONES

    def _preparar_importar(self, ruta, paquete):
        return paquetes.extraer_archivos(ruta, paquete, self._carpeta)

    def _elemento_importado(self, elemento, extra):
        copia = dict(elemento)
        copia["archivo"] = extra.get(copia.get("archivo"),
                                     copia.get("archivo"))
        return medios_guardados.normalizar(copia)

    def _despues_de_incorporar(self, anteriores):
        for medio in self._elementos:
            if id(medio) not in anteriores:
                self._medir(medio)

    def _texto_importado(self, cantidad):
        return ngettext("Se importó un medio.",
                        "Se importaron {n} medios.",
                        cantidad).format(n=cantidad)

    def _abrir_carpeta(self):
        try:
            self._carpeta.mkdir(parents=True, exist_ok=True)
            os.startfile(str(self._carpeta))  # noqa: S606
        except Exception as exc:
            sound_player.reproducir("error")
            confirmar.avisar(
                self, _("No se pudo abrir la carpeta de medios:\n\n{exc}").format(exc=exc),
                _("Carpeta de medios"), _("Aceptar"),
                icono=confirmar.ICON_ERROR)

    def _al_mostrarse(self, evento):
        if evento.IsShown():
            self._actualizar()
        evento.Skip()

    def _al_activarse(self, evento):
        if evento.Active:
            self._actualizar()
        evento.Skip()

    def _actualizar(self):
        anterior = self.elegido()
        archivo = (self._elementos[anterior]["archivo"]
                   if anterior is not None else None)
        anteriores = {medio["archivo"] for medio in self._elementos}
        actualizados = medios_guardados.sincronizar(
            self._elementos,
            medios_guardados.nombres_en_carpeta(self._carpeta))
        nuevos = [medio for medio in actualizados
                  if medio["archivo"] not in anteriores]
        if actualizados != self._elementos:
            self._elementos = actualizados
            self.guardar()
        indice = next((posicion
                       for posicion, medio in enumerate(self._elementos)
                       if medio["archivo"] == archivo), None)
        self.lista_acciones.fijar(self._textos(), indice)
        self._medir_nuevos(nuevos)

    def _medir_nuevos(self, nuevos):
        pendientes = [m for m in nuevos
                      if medios.suena(m["tipo"])
                      and (not m["duracion"] or m["ganancia_db"] is None)]
        if not pendientes:
            return

        def trabajo():
            for medio in pendientes:
                ruta = medios_guardados.archivo_de(self._carpeta, medio)
                duracion = (medios_medicion.duracion_de(ruta)
                            if not medio["duracion"] else 0)
                wx.CallAfter(self._medir, medio, duracion)

        threading.Thread(target=trabajo, daemon=True).start()

    def _textos(self):
        return [medios.fila(medio) for medio in self._elementos]

    def _fila_dibujada(self, indice):
        if not 0 <= indice < len(self._elementos):
            return None
        return fila_interaccion.medio(self._elementos[indice])

    def _al_cambiar_volumen(self, _evento):
        ajustes_interaccion.guardar_volumen(
            paths.interaccion(), self.sp_volumen.GetValue())

    def _medir(self, medio, duracion=0):
        if not medios.suena(medio["tipo"]):
            return
        archivo = medio["archivo"]

        def al_terminar(ganancia):
            if ganancia is None and not duracion:
                return
            indice = medios_guardados.indice_de_archivo(
                self._elementos, archivo)
            if indice is None:
                return
            if duracion:
                self._elementos[indice]["duracion"] = duracion
            if ganancia is not None:
                self._elementos[indice]["ganancia_db"] = ganancia
            self.guardar()

        if medio.get("ganancia_db") is None:
            medios_medicion.medir(
                medios_guardados.archivo_de(self._carpeta, medio),
                al_terminar)
        elif duracion:
            self.guardar()

    def _escuchar(self):
        indice = self.elegido()
        if indice is None:
            return
        if self._escucha.sonando():
            self._escucha.detener()
            return
        medio = self._elementos[indice]
        anunciar(medios.escuchar(medio))
        if not medios.suena(medio["tipo"]):
            return
        volumen = ajustes_interaccion.cargar_volumen(paths.interaccion())
        ganancia = ajustes_interaccion.ganancia_aplicada(
            medio.get("ganancia_db"), volumen, medio.get("volumen", 100))
        ruta = medios_guardados.archivo_de(self._carpeta, medio)
        if self._escucha.reproducir(ruta, ganancia):
            return
        sound_player.reproducir("error")
        confirmar.avisar(
            self, _("No se pudo reproducir el medio."),
            _("Escuchar medio"), _("Aceptar"),
            icono=confirmar.ICON_ERROR)

    def _crear_comando(self):
        indice = self.elegido()
        if indice is None:
            return
        medio = self._elementos[indice]["nombre"]
        otros = comandos_guardados.cargar(paths.comandos())
        datos = comando_cuadro.abrir(
            self, {"nombre": f"!{medio.lower().replace(' ', '')}",
                   "medio": medio}, otros)
        if datos is None:
            return
        otros.append(datos)
        comandos_guardados.guardar(paths.comandos(), otros)
        self.GetTopLevelParent().recargar(["comandos"])
        self.fijar(indice)
        anunciar(_("Comando agregado"))

    def detener_escucha(self) -> bool:
        """Detiene la escucha previa y dice si había algo sonando."""
        if not self._escucha.sonando():
            return False
        self._escucha.detener()
        return True

    def soltar(self) -> None:
        """Suelta el reproductor de la escucha previa al cerrar la ventana."""
        self._escucha.detener()

    def _elegir_archivo(self):
        dialogo = wx.FileDialog(
            self, _("Agregar medio"), wildcard=medios.comodin(),
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST)
        try:
            if dialogo.ShowModal() != wx.ID_OK:
                return None
            return dialogo.GetPath()
        finally:
            dialogo.Destroy()

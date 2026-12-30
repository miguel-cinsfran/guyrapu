# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Lo común de una página que guarda una colección con nombre.

La página declara sus textos, su almacén y su tipo de paquete; de acá salen
agregar, editar, cambiar el nombre, duplicar, pausar, eliminar, exportar e
importar.
"""

from __future__ import annotations

from guyrapu.core.idioma import _
from guyrapu.interaction import coleccion, paquetes
from guyrapu.ui import confirmar, paquetes_ventana
from guyrapu.ui.accesibilidad import anunciar
from guyrapu.ui.panel_de_lista import PanelDeLista
from guyrapu.ui.pedir_texto import pedir_texto


class PanelDeColeccion(PanelDeLista):
    """Una página de lista que guarda sus elementos en un archivo."""

    ALMACEN = None
    TIPO_PAQUETE = ""
    CAMPO_ACTIVO = "activo"
    ACTIVO_POR_DEFECTO = False

    def __init__(self, padre):
        self._ruta = None
        self._elementos = []
        super().__init__(padre)

    def _cargar(self):
        return self.ALMACEN.cargar(self._ruta)

    def _textos(self):
        raise NotImplementedError

    def guardar(self):
        self.ALMACEN.guardar(self._ruta, self._elementos)

    def recargar(self):
        elegido = self.elegido()
        self._elementos = self._cargar()
        self.lista_acciones.fijar(self._textos(), elegido)

    def _otros(self, indice):
        return [elemento for posicion, elemento in enumerate(self._elementos)
                if posicion != indice]

    def agregar(self):
        datos = self._abrir_cuadro(None, self._elementos)
        if datos is None:
            return
        elemento = self._elemento_nuevo(datos)
        self._elementos.append(elemento)
        self.guardar()
        self.fijar(len(self._elementos) - 1)
        self._despues_de_agregar(elemento)
        anunciar(_(self.TEXTO_AGREGADO))

    def editar(self):
        indice = self.elegido()
        if indice is None:
            return
        actual = self._elementos[indice]
        datos = self._abrir_cuadro(actual, self._otros(indice))
        if datos is None:
            return
        nuevo = self._elemento_editado(actual, datos)
        self._elementos[indice] = nuevo
        self.guardar()
        self._despues_de_editar(actual, nuevo)
        self.fijar(indice)
        anunciar(_(self.TEXTO_GUARDADO))

    def renombrar(self):
        indice = self.elegido()
        if indice is None:
            return
        actual = self._elementos[indice]
        nombre = self._pedir_nombre(actual, self._otros(indice))
        if nombre is None:
            return
        self._elementos[indice]["nombre"] = self._nombre_renombrado(
            actual, nombre)
        self.guardar()
        self.fijar(indice)
        anunciar(_(self.TEXTO_RENOMBRADO))

    def _pedir_nombre(self, actual, otros):
        def validar(texto):
            return self._validar_nombre(actual, texto, otros)

        nombre = pedir_texto(
            self, _(self.TITULO_NOMBRE), _(self.ROTULO_NOMBRE),
            actual["nombre"], accion=_(self.ACCION_NOMBRE),
            validar=validar)
        if nombre is None:
            return None
        return nombre.strip()

    def duplicar(self):
        indice = self.elegido()
        if indice is None:
            return
        copia = self._preparar_copia(self._elementos[indice])
        self._elementos.insert(indice + 1, copia)
        self.guardar()
        self.fijar(indice + 1)
        anunciar(_(self.TEXTO_DUPLICADO))

    def _nombre_renombrado(self, _actual, nombre):
        return nombre.strip()

    def _preparar_copia(self, elemento):
        copia = dict(elemento)
        copia["nombre"] = coleccion.nombre_de_copia(
            copia.get("nombre", ""), self._elementos)
        return copia

    def pausar(self):
        indice = self.elegido()
        if indice is None:
            return
        elemento = self._elementos[indice]
        elemento[self.CAMPO_ACTIVO] = not elemento.get(
            self.CAMPO_ACTIVO, self.ACTIVO_POR_DEFECTO)
        self.guardar()
        self.fijar(indice)
        anunciar(_(self.TEXTO_ACTIVO) if elemento[self.CAMPO_ACTIVO]
                 else _(self.TEXTO_PAUSADO))

    def eliminar(self):
        indice = self.elegido()
        if indice is None:
            return
        elemento = self._elementos[indice]
        nombre = self._nombre_para_eliminar(elemento)
        pregunta = _(self.PREGUNTA_ELIMINAR).format(
            nombre=nombre, pregunta=nombre)
        aviso = self._aviso_eliminar(elemento)
        if aviso:
            pregunta += "\n\n" + aviso
        if not confirmar.preguntar(
                self, pregunta,
                _(self.TITULO_ELIMINAR), _("&Eliminar"), _("&Cancelar"),
                predeterminado_si=False, peligro=True):
            return
        self._antes_de_eliminar(elemento)
        self._elementos.pop(indice)
        self.guardar()
        self.fijar(min(indice, len(self._elementos) - 1))
        anunciar(_(self.TEXTO_ELIMINADO))

    def exportar(self):
        if not self._elementos:
            anunciar(_(self.TEXTO_SIN_EXPORTAR))
            return
        ruta = self._pedir_ruta(guardar=True)
        if not ruta:
            return
        paquetes_ventana.escribir(
            self, ruta, self.TIPO_PAQUETE, self._elementos,
            _(self.TITULO_EXPORTAR), self._archivos_a_exportar())

    def importar(self):
        ruta = self._pedir_ruta(guardar=False)
        if not ruta:
            return
        paquete = paquetes_ventana.leer(
            self, ruta, self.TIPO_PAQUETE, _(self.TITULO_IMPORTAR),
            self._extensiones_importar())
        if paquete is None:
            return
        extra = self._preparar_importar(ruta, paquete)
        self._incorporar(paquete.elementos, extra)

    def _incorporar(self, elementos, extra=None):
        nuevos = [self._elemento_importado(elemento, extra)
                  for elemento in elementos]
        repetidos = paquetes.repetidos(nuevos, self._elementos)
        reemplazar = bool(repetidos) and self._preguntar_reemplazo(repetidos)
        anteriores = {id(elemento) for elemento in self._elementos}
        self._elementos = coleccion.combinar(
            self._elementos, nuevos, reemplazar)
        self._al_incorporar()
        self.guardar()
        self._despues_de_incorporar(anteriores)
        indice = coleccion.primero_nuevo(self._elementos, anteriores)
        self.fijar(indice)
        anunciar(self._texto_importado(len(nuevos)))

    def _preguntar_reemplazo(self, repetidos):
        return confirmar.preguntar(
            self, _(self.PREGUNTA_REEMPLAZO).format(
                nombres=", ".join(repetidos)),
            _(self.TITULO_IMPORTAR), _("&Sí"), _("&No"),
            predeterminado_si=False)

    def _pedir_ruta(self, guardar):
        return paquetes_ventana.pedir_ruta(
            self, _(self.TITULO_EXPORTAR) if guardar
            else _(self.TITULO_IMPORTAR), guardar)

    def _abrir_cuadro(self, _actual, _otros):
        raise NotImplementedError

    def _validar_nombre(self, _actual, _texto, _otros):
        raise NotImplementedError

    def _texto_importado(self, _cantidad):
        raise NotImplementedError

    def _elemento_nuevo(self, datos):
        return datos

    def _elemento_editado(self, _actual, datos):
        return self._elemento_nuevo(datos)

    def _despues_de_agregar(self, _elemento):
        pass

    def _despues_de_editar(self, _anterior, _nuevo):
        pass

    def _nombre_para_eliminar(self, elemento):
        return str(elemento.get("nombre", ""))

    def _aviso_eliminar(self, _elemento):
        return ""

    def _antes_de_eliminar(self, _elemento):
        pass

    def _archivos_a_exportar(self):
        return None

    def _extensiones_importar(self):
        return None

    def _preparar_importar(self, _ruta, _paquete):
        return None

    def _elemento_importado(self, elemento, _extra):
        return elemento

    def _al_incorporar(self):
        pass

    def _despues_de_incorporar(self, _anteriores):
        pass

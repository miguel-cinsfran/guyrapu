# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La escena propia de Guyrapu en OBS: la tarjeta entera, sin wx.

La tarjeta es una imagen que dibuja `dibujo_tarjeta`. Hay dos entradas de
imagen que se alternan: la nueva se carga en la que no se ve y, cuando OBS
informa su tamaño, reemplaza a la otra. Así nunca se ve la anterior entrar
ni parpadea al cambiar los votos.
"""

from __future__ import annotations

import base64
import time
from collections import namedtuple

from guyrapu.core import esperas, paths
from guyrapu.core.tiempo import resolver_tiempo
from guyrapu.interaction import zonas
from guyrapu.obs import dibujo_tarjeta, estilos_aviso, fuentes_windows
from guyrapu.obs import obs_cliente
from guyrapu.obs import tipos_obs
from guyrapu.obs.fondo_guardado import borrar, guardar_fondo

# Fijos, sin traducir: son identificadores dentro de OBS. `TEXTO` es la fuente
# de texto de una versión anterior: solo se busca para quitarla.
ESCENA, TARJETA, TEXTO, FONDO, FONDO_2, OPACIDAD = (
    "Guyrapu", "Guyrapu tarjeta", "Guyrapu texto", "Guyrapu fondo",
    "Guyrapu fondo 2", "Guyrapu opacidad")
FONDOS = (FONDO, FONDO_2)
_ESPERA_TAMANO = 2

Tarjeta = namedtuple("Tarjeta", "x y ancho alto escena aviso_fuente")


def _no_existe(error) -> bool:
    return str(getattr(error, "codigo", "")) == "600"


class EscenaGuyrapu:
    """Arma, muestra y quita la capa propia de Guyrapu dentro de OBS."""

    def __init__(self, cliente):
        self._cliente = cliente
        self._escena = ""
        self._visible = None

    def _pedir(self, tipo, datos=None, parada=None):
        respuesta = self._cliente.pedir(tipo, datos, parada)
        return (respuesta or {}).get("responseData", respuesta or {})

    def _escenas(self, parada) -> list:
        return [escena.get("sceneName", "") for escena in
                self._pedir("GetSceneList", parada=parada).get("scenes", ())]

    def _items(self, escena, parada) -> list:
        return self._pedir("GetSceneItemList", {"sceneName": escena},
                           parada).get("sceneItems", ())

    def _item(self, escena, nombre, parada):
        return next((item for item in self._items(escena, parada)
                     if item.get("sourceName") == nombre), None)

    def _quitar(self, escena, fuente, parada) -> None:
        try:
            item = self._item(escena, fuente, parada)
            if item is not None:
                self._pedir("RemoveSceneItem", {
                    "sceneName": escena,
                    "sceneItemId": item["sceneItemId"]}, parada)
        except obs_cliente.ObsError as error:
            if not _no_existe(error):
                raise

    def _borrar_entrada(self, nombre, parada) -> None:
        try:
            self._pedir("RemoveInput", {"inputName": nombre}, parada)
        except obs_cliente.ObsError as error:
            if not _no_existe(error):
                raise

    def preparar(self, parada=None) -> None:
        """Deja las escenas, entradas y filtro propios, sin duplicarlos."""
        escenas = set(self._escenas(parada))
        if TARJETA not in escenas:
            self._pedir("CreateScene", {"sceneName": TARJETA}, parada)
        if ESCENA not in escenas:
            self._pedir("CreateScene", {"sceneName": ESCENA}, parada)
        for nombre in self._escenas(parada):
            if nombre not in (ESCENA, TARJETA):
                self._quitar(nombre, ESCENA, parada)
            self._quitar(nombre, TEXTO, parada)
        self._borrar_entrada(TEXTO, parada)
        self._asegurar_entradas(parada)
        self._asegurar_tarjeta(parada)
        self._asegurar_filtro(parada)
        self._apagar(parada)

    def _asegurar_entradas(self, parada) -> None:
        entradas = {entrada.get("inputName", "") for entrada in
                    self._pedir("GetInputList",
                                parada=parada).get("inputs", ())}
        for nombre in FONDOS:
            if nombre not in entradas:
                self._pedir("CreateInput", {
                    "sceneName": TARJETA, "inputName": nombre,
                    "inputKind": tipos_obs.IMAGEN, "inputSettings": {}},
                    parada)
            elif self._item(TARJETA, nombre, parada) is None:
                self._pedir("CreateSceneItem", {
                    "sceneName": TARJETA, "sourceName": nombre}, parada)
        items = {item.get("sourceName"): item
                 for item in self._items(TARJETA, parada)}
        for indice, nombre in enumerate(FONDOS):
            item = items.get(nombre)
            if item is not None and item.get("sceneItemIndex") != indice:
                self._pedir("SetSceneItemIndex", {
                    "sceneName": TARJETA,
                    "sceneItemId": item["sceneItemId"],
                    "sceneItemIndex": indice}, parada)

    def _asegurar_tarjeta(self, parada) -> None:
        item = self._item(ESCENA, TARJETA, parada)
        if item is None:
            datos = self._pedir("CreateSceneItem", {
                "sceneName": ESCENA, "sourceName": TARJETA}, parada)
            identificador = datos.get("sceneItemId")
        else:
            identificador = item["sceneItemId"]
        self._pedir("SetSceneItemTransform", {
            "sceneName": ESCENA, "sceneItemId": identificador,
            "sceneItemTransform": {
                "positionX": 0, "positionY": 0, "alignment": 5,
                "scaleX": 1, "scaleY": 1}}, parada)
        self._pedir("SetSceneItemEnabled", {
            "sceneName": ESCENA, "sceneItemId": identificador,
            "sceneItemEnabled": True}, parada)

    def _visible_tarjeta(self, visible, parada) -> None:
        item = self._item(ESCENA, TARJETA, parada)
        self._pedir("SetSceneItemEnabled", {
            "sceneName": ESCENA, "sceneItemId": item["sceneItemId"],
            "sceneItemEnabled": visible}, parada)

    def _asegurar_filtro(self, parada) -> None:
        filtros = self._pedir("GetSourceFilterList", {"sourceName": TARJETA},
                              parada).get("filters", ())
        if not any(filtro.get("filterName") == OPACIDAD
                   for filtro in filtros):
            self._pedir("CreateSourceFilter", {
                "sourceName": TARJETA, "filterName": OPACIDAD,
                "filterKind": "color_filter_v2",
                "filterSettings": {"opacity": 1}}, parada)
        self._pedir("SetSourceFilterSettings", {
            "sourceName": TARJETA, "filterName": OPACIDAD,
            "filterSettings": {"opacity": 1}}, parada)

    def armar(self, partes, estilo, parada=None,
              esperar=time.sleep) -> Tarjeta:
        """Deja la tarjeta lista en la imagen que no se ve, sin ponerla al frente."""
        lienzo = self._pedir("GetVideoSettings", parada=parada)
        ancho = int(lienzo.get("baseWidth") or 0)
        alto = int(lienzo.get("baseHeight") or 0)
        fuente, aviso = estilos_aviso.fuente_para(
            estilo, fuentes_windows.familias())
        dibujo = dibujo_tarjeta.dibujar(partes, estilo, fuente, ancho, alto)
        x, y = zonas.posicion(
            str(estilo.get("zona", "automatica")), ancho, alto,
            dibujo.ancho_tarjeta, dibujo.alto_tarjeta)
        nueva = FONDO_2 if self._visible == FONDO else FONDO
        ruta = guardar_fondo(dibujo.png)
        self._pedir("SetInputSettings", {
            "inputName": nueva, "inputSettings": {"file": str(ruta)}},
            parada)
        self._esperar_tamano(nueva, dibujo, parada, esperar)
        self._ubicar(nueva, x - dibujo.x_tarjeta, y - dibujo.y_tarjeta,
                     parada)
        self._habilitar(nueva, True, parada)
        anterior, self._visible = self._visible, nueva
        if anterior is not None:
            self._vaciar(anterior, parada)
        return Tarjeta(x, y, dibujo.ancho_tarjeta, dibujo.alto_tarjeta, "",
                       aviso)

    def _esperar_tamano(self, fuente, dibujo, parada, esperar) -> None:
        """Espera a que OBS informe el tamaño de la imagen nueva.

        OBS descarga el archivo antes de informarlo. Si en el plazo no llega,
        se sigue igual, como se hacía con el texto.
        """
        item = self._item(TARJETA, fuente, parada)

        def consultar():
            datos = self._pedir("GetSceneItemTransform", {
                "sceneName": TARJETA,
                "sceneItemId": item["sceneItemId"]}, parada)
            transformacion = datos.get("sceneItemTransform", {})
            return (int(round(float(transformacion.get("sourceWidth") or 0))),
                    int(round(float(transformacion.get("sourceHeight") or 0))))

        esperas.esperar(
            consultar, lambda medida: medida == (dibujo.ancho, dibujo.alto),
            cadencia=esperas.Fija(0.02), plazo=_ESPERA_TAMANO, parada=parada,
            tiempo=resolver_tiempo(None, esperar))

    def mostrar(self, partes, estilo, parada=None,
                esperar=time.sleep) -> Tarjeta:
        """Arma la tarjeta con el estilo y la pone encima de lo que está al aire."""
        tarjeta = self.armar(partes, estilo, parada, esperar)
        self._visible_tarjeta(True, parada)
        escena = self._al_frente(parada)
        self._escena = escena
        return tarjeta._replace(escena=escena)

    def mostrar_sin_tarjeta(self, parada=None) -> None:
        """Pone la escena al frente con el elemento de la tarjeta apagado."""
        self._visible_tarjeta(False, parada)
        self._escena = self._al_frente(parada)

    def _habilitar(self, fuente, visible, parada) -> None:
        item = self._item(TARJETA, fuente, parada)
        if item is None:
            return
        self._pedir("SetSceneItemEnabled", {
            "sceneName": TARJETA, "sceneItemId": item["sceneItemId"],
            "sceneItemEnabled": visible}, parada)

    def _ubicar(self, fuente, x, y, parada) -> None:
        item = self._item(TARJETA, fuente, parada)
        self._pedir("SetSceneItemTransform", {
            "sceneName": TARJETA, "sceneItemId": item["sceneItemId"],
            "sceneItemTransform": {
                "positionX": int(x), "positionY": int(y),
                "alignment": 5, "scaleX": 1, "scaleY": 1}}, parada)

    def _vaciar(self, fuente, parada) -> None:
        """Apaga una imagen y la deja sin archivo, para que no se vea lo anterior."""
        try:
            self._habilitar(fuente, False, parada)
            self._pedir("SetInputSettings", {
                "inputName": fuente, "inputSettings": {"file": ""}}, parada)
        except obs_cliente.ObsError as error:
            if not _no_existe(error):
                raise

    def _apagar(self, parada) -> None:
        for fuente in FONDOS:
            self._vaciar(fuente, parada)
        self._visible = None

    def en_el_programa(self, parada=None) -> bool:
        """Si la escena de Guyrapu está puesta en la que sale al aire."""
        programa = self._pedir("GetSceneList", parada=parada).get(
            "currentProgramSceneName", "") or ""
        if programa in (ESCENA, TARJETA):
            return True
        return any(item.get("sourceName") == ESCENA
                   for item in self._items(programa, parada))

    def _al_frente(self, parada) -> str:
        programa = self._pedir("GetCurrentProgramScene", parada=parada).get(
            "currentProgramSceneName", "") or ""
        if programa in (ESCENA, TARJETA):
            return ""
        items = list(self._items(programa, parada))
        item = next((candidato for candidato in items
                     if candidato.get("sourceName") == ESCENA), None)
        if item is None:
            self._pedir("CreateSceneItem", {
                "sceneName": programa, "sourceName": ESCENA}, parada)
        else:
            self._pedir("SetSceneItemIndex", {
                "sceneName": programa,
                "sceneItemId": item["sceneItemId"],
                "sceneItemIndex": len(items) - 1}, parada)
        return programa

    def ocultar(self, parada=None) -> None:
        """Saca la escena de Guyrapu de donde la puso `mostrar` y vacía las imágenes."""
        escena = self._escena
        self._escena = ""
        if escena:
            self._quitar(escena, ESCENA, parada)
        self._apagar(parada)

    def quitar_todo(self, parada=None, esperar=time.sleep) -> None:
        """Deja OBS como si Guyrapu nunca hubiera mostrado nada."""
        # Import diferido: medio_obs toma ESCENA de este módulo.
        from guyrapu.obs import medio_obs
        self._escena = ""
        self._visible = None
        for escena in self._escenas(parada):
            self._quitar(escena, ESCENA, parada)
        for tipo, datos in (
                ("RemoveScene", {"sceneName": ESCENA}),
                ("RemoveScene", {"sceneName": TARJETA})):
            try:
                self._pedir(tipo, datos, parada)
            except obs_cliente.ObsError as error:
                if not _no_existe(error):
                    raise
        for nombre in (TEXTO, FONDO, FONDO_2, medio_obs.IMAGEN, medio_obs.MEDIO):
            self._borrar_entrada(nombre, parada)
        carpeta = paths.fondos_de_avisos()
        if carpeta.is_dir():
            for ruta in carpeta.glob("*.png"):
                borrar(ruta, esperar)

    def captura(self, parada=None) -> bytes:
        """El PNG de la escena de Guyrapu."""
        datos = self._pedir("GetSourceScreenshot", {
            "sourceName": ESCENA, "imageFormat": "png"}, parada)
        imagen = str(datos.get("imageData", "") or "")
        if "," in imagen:
            imagen = imagen.split(",", 1)[1]
        return base64.b64decode(imagen)

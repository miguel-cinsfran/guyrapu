# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la escena propia de Guyrapu, con un cliente falso de OBS."""

import base64
import os
import struct
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from guyrapu.core import paths
from guyrapu.interaction import zonas
from guyrapu.obs import (dibujo_tarjeta, escena_guyrapu, estilos_aviso,
                         fondo_guardado, fuentes_windows, medio_obs)
from guyrapu.obs.obs_cliente import ObsError


TEXTO = escena_guyrapu.TEXTO
FONDO = escena_guyrapu.FONDO
FONDO_2 = escena_guyrapu.FONDO_2
TARJETA = escena_guyrapu.TARJETA
ESCENA = escena_guyrapu.ESCENA
OPACIDAD = escena_guyrapu.OPACIDAD


def _png(ancho, alto, extra=b""):
    """Un PNG de cabecera real: OBS y el cliente falso leen su tamaño."""
    cabecera = (b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR"
                + struct.pack(">II", ancho, alto) + b"\x08\x06\x00\x00\x00")
    return cabecera + b"\x00" * 4 + extra


class ClienteFalso:
    """Guarda cada pedido y responde como OBS, con escenas y entradas.

    `retraso` cuenta cuántas consultas de tamaño responden 0 después de que
    se cambia el archivo de una imagen, como hace OBS al descargarlo. Al
    quitar una entrada deja sus elementos en las escenas, como OBS cuando
    siguen en otra escena.
    """

    def __init__(self, ancho=1000, alto=1000, programa="Juego"):
        self.ancho = ancho
        self.alto = alto
        self.programa = programa
        self.escenas = {"Juego": []}
        self.entradas = {}
        self.filtros = {}
        self.llamadas = []
        self.retraso = 0
        self.pendientes = {}
        self.fondo_consultas = 0
        self._siguiente = 1

    def pedir(self, tipo, datos=None, parada=None):
        datos = dict(datos or {})
        self.llamadas.append((tipo, datos))
        manejador = getattr(self, "_" + tipo, None)
        return {"responseData": manejador(datos) if manejador else {}}

    def pedidos(self, tipo):
        return [datos for llamado, datos in self.llamadas if llamado == tipo]

    def agregar_item(self, escena, fuente):
        item = self._item(fuente)
        self.escenas[escena].append(item)
        return item

    def fuentes_de(self, escena):
        return [item["sourceName"] for item in self.escenas[escena]]

    def id_de(self, escena, fuente):
        return next(item["sceneItemId"] for item in self.escenas[escena]
                    if item["sourceName"] == fuente)

    def _item(self, fuente):
        item = {
            "sceneItemId": self._siguiente,
            "sceneItemIndex": 0,
            "sourceName": fuente,
            "sceneItemEnabled": True,
            "sceneItemTransform": {
                "positionX": 0, "positionY": 0, "alignment": 5,
                "scaleX": 1, "scaleY": 1},
        }
        self._siguiente += 1
        return item

    @staticmethod
    def _renumerar(items):
        for indice, item in enumerate(items):
            item["sceneItemIndex"] = indice

    def _buscar(self, datos):
        for item in self.escenas.get(datos.get("sceneName", ""), ()):
            if item["sceneItemId"] == datos.get("sceneItemId"):
                return item
        raise ObsError("no existe", 600)

    def _medida(self, fuente):
        if self.pendientes.get(fuente, 0) > 0:
            self.pendientes[fuente] -= 1
            return 0, 0
        ruta = self.entradas[fuente]["inputSettings"].get("file", "")
        if not ruta:
            return 0, 0
        with open(ruta, "rb") as archivo:
            cabecera = archivo.read(24)
        return struct.unpack(">II", cabecera[16:24])

    def _GetSceneList(self, datos):
        return {"scenes": [{"sceneName": nombre}
                           for nombre in self.escenas],
                "currentProgramSceneName": self.programa}

    def _GetCurrentProgramScene(self, datos):
        return {"currentProgramSceneName": self.programa}

    def _GetVideoSettings(self, datos):
        return {"baseWidth": self.ancho, "baseHeight": self.alto}

    def _CreateScene(self, datos):
        nombre = datos["sceneName"]
        if nombre in self.escenas:
            raise ObsError("ya existe", 601)
        self.escenas[nombre] = []
        return {}

    def _RemoveScene(self, datos):
        nombre = datos["sceneName"]
        if nombre not in self.escenas:
            raise ObsError("no existe", 600)
        del self.escenas[nombre]
        self.filtros.pop(nombre, None)
        for items in self.escenas.values():
            items[:] = [item for item in items
                        if item["sourceName"] != nombre]
            self._renumerar(items)
        return {}

    def _GetSceneItemList(self, datos):
        nombre = datos["sceneName"]
        if nombre not in self.escenas:
            raise ObsError("no existe", 600)
        items = sorted(self.escenas[nombre],
                       key=lambda item: item["sceneItemIndex"])
        return {"sceneItems": [dict(item) for item in items]}

    def _CreateSceneItem(self, datos):
        escena = datos["sceneName"]
        if escena not in self.escenas:
            raise ObsError("no existe", 600)
        item = self._item(datos["sourceName"])
        item["sceneItemIndex"] = len(self.escenas[escena])
        self.escenas[escena].append(item)
        return {"sceneItemId": item["sceneItemId"]}

    def _RemoveSceneItem(self, datos):
        escena = datos["sceneName"]
        if escena not in self.escenas:
            raise ObsError("no existe", 600)
        item = self._buscar(datos)
        self.escenas[escena].remove(item)
        self._renumerar(self.escenas[escena])
        return {}

    def _SetSceneItemIndex(self, datos):
        escena = datos["sceneName"]
        item = self._buscar(datos)
        self.escenas[escena].remove(item)
        self.escenas[escena].insert(datos["sceneItemIndex"], item)
        self._renumerar(self.escenas[escena])
        return {}

    def _SetSceneItemEnabled(self, datos):
        self._buscar(datos)["sceneItemEnabled"] = datos["sceneItemEnabled"]
        return {}

    def _SetSceneItemTransform(self, datos):
        self._buscar(datos)["sceneItemTransform"].update(
            datos["sceneItemTransform"])
        return {}

    def _GetSceneItemTransform(self, datos):
        item = self._buscar(datos)
        transformacion = dict(item["sceneItemTransform"])
        if item["sourceName"] in escena_guyrapu.FONDOS:
            ancho, alto = self._medida(item["sourceName"])
            transformacion["sourceWidth"] = ancho
            transformacion["sourceHeight"] = alto
        return {"sceneItemTransform": transformacion}

    def _CreateInput(self, datos):
        nombre = datos["inputName"]
        if nombre in self.entradas:
            raise ObsError("ya existe", 601)
        self.entradas[nombre] = {
            "inputKind": datos.get("inputKind", ""),
            "inputSettings": dict(datos.get("inputSettings") or {}),
        }
        escena = datos.get("sceneName")
        if escena:
            item = self._item(nombre)
            item["sceneItemIndex"] = len(self.escenas[escena])
            self.escenas[escena].append(item)
            return {"sceneItemId": item["sceneItemId"]}
        return {}

    def _GetInputList(self, datos):
        return {"inputs": [{"inputName": nombre,
                            "inputKind": entrada["inputKind"]}
                           for nombre, entrada in self.entradas.items()]}

    def _SetInputSettings(self, datos):
        entrada = self.entradas.get(datos["inputName"])
        if entrada is None:
            raise ObsError("no existe", 600)
        entrada["inputSettings"].update(datos["inputSettings"])
        if datos["inputSettings"].get("file"):
            self.pendientes[datos["inputName"]] = self.retraso
        return {}

    def _RemoveInput(self, datos):
        nombre = datos["inputName"]
        if nombre not in self.entradas:
            raise ObsError("no existe", 600)
        del self.entradas[nombre]
        self.filtros.pop(nombre, None)
        return {}

    def _GetSourceFilterList(self, datos):
        return {"filters": [dict(filtro) for filtro in
                            self.filtros.get(datos["sourceName"], ())]}

    def _CreateSourceFilter(self, datos):
        self.filtros.setdefault(datos["sourceName"], []).append({
            "filterName": datos["filterName"],
            "filterKind": datos["filterKind"],
            "filterSettings": dict(datos.get("filterSettings") or {}),
            "filterEnabled": True,
        })
        return {}

    def _SetSourceFilterSettings(self, datos):
        for filtro in self.filtros.get(datos["sourceName"], ()):
            if filtro["filterName"] == datos["filterName"]:
                filtro["filterSettings"].update(datos["filterSettings"])
        return {}

    def _GetSourceScreenshot(self, datos):
        return {"imageData": "data:image/png;base64,"
                + base64.b64encode(b"PNG").decode("ascii")}


def _estilo(**cambios):
    base = dict(estilos_aviso.clasico(), zona="arriba_izquierda")
    base.update(cambios)
    return base


class Base(unittest.TestCase):
    def setUp(self):
        self.temporal = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporal.cleanup)
        self.carpeta = Path(self.temporal.name) / "fondos-avisos"
        for objetivo, atributo, valor in (
                (paths, "fondos_de_avisos", self.carpeta),
                (fuentes_windows, "familias", ["Segoe UI", "Arial"])):
            parche = mock.patch.object(objetivo, atributo,
                                       return_value=valor)
            parche.start()
            self.addCleanup(parche.stop)
        self.dibujar = mock.Mock(side_effect=self._dibujo)
        parche = mock.patch.object(dibujo_tarjeta, "dibujar", self.dibujar)
        parche.start()
        self.addCleanup(parche.stop)
        self.cliente = ClienteFalso()
        self.capa = escena_guyrapu.EscenaGuyrapu(self.cliente)

    @staticmethod
    def _dibujo(partes, estilo, fuente, ancho, alto):
        # La tarjeta mide 200 por 80 y va en (20, 15) dentro de la imagen.
        return dibujo_tarjeta.Dibujo(
            _png(ancho, alto, repr(partes).encode()), ancho, alto,
            20, 15, 200, 80)

    def sin_espera(self, _segundos):
        return None

    def mostrar(self, texto="Hola", estilo=None):
        return self.capa.mostrar((texto,), estilo or _estilo(),
                                 esperar=self.sin_espera)

    def armar(self, texto="Hola", estilo=None):
        return self.capa.armar((texto,), estilo or _estilo(),
                               esperar=self.sin_espera)


class TestPreparar(Base):
    def test_p1_arma_escenas_entradas_y_filtro_una_sola_vez(self):
        self.capa.preparar()
        self.cliente.filtros[TARJETA][0]["filterSettings"]["opacity"] = 0
        self.capa.preparar()
        self.assertEqual(self.cliente.fuentes_de(ESCENA), [TARJETA])
        self.assertEqual(self.cliente.fuentes_de(TARJETA), [FONDO, FONDO_2])
        filtros = self.cliente.filtros[TARJETA]
        self.assertEqual(len(filtros), 1)
        self.assertEqual(filtros[0]["filterName"], OPACIDAD)
        self.assertEqual(filtros[0]["filterKind"], "color_filter_v2")
        self.assertEqual(filtros[0]["filterSettings"]["opacity"], 1)
        self.assertEqual(len(self.cliente.pedidos("CreateScene")), 2)
        self.assertEqual(len(self.cliente.pedidos("CreateInput")), 2)
        self.assertEqual(len(self.cliente.pedidos("CreateSceneItem")), 1)
        self.assertEqual(len(self.cliente.pedidos("CreateSourceFilter")), 1)
        item = self.cliente.escenas[ESCENA][0]
        self.assertEqual(item["sceneItemTransform"]["positionX"], 0)
        self.assertEqual(item["sceneItemTransform"]["positionY"], 0)
        self.assertEqual(item["sceneItemTransform"]["alignment"], 5)
        self.assertTrue(item["sceneItemEnabled"])

    def test_p2_saca_la_escena_de_una_escena_del_usuario(self):
        self.cliente.agregar_item("Juego", ESCENA)
        self.capa.preparar()
        self.assertNotIn(ESCENA, self.cliente.fuentes_de("Juego"))

    def test_p12_quita_la_fuente_de_texto_de_una_version_anterior(self):
        self.capa.preparar()
        self.cliente.entradas[TEXTO] = {
            "inputKind": "text_gdiplus_v3", "inputSettings": {}}
        self.cliente.agregar_item(TARJETA, TEXTO)
        self.cliente.agregar_item("Juego", TEXTO)
        self.capa.preparar()
        self.assertNotIn(TEXTO, self.cliente.entradas)
        for escena in self.cliente.escenas:
            self.assertNotIn(TEXTO, self.cliente.fuentes_de(escena))


class TestArmar(Base):
    def test_armar_no_pone_la_escena_al_frente(self):
        self.capa.preparar()
        self.armar()
        self.assertEqual(self.cliente.fuentes_de("Juego"), [])
        self.assertEqual(self.cliente.pedidos("SetSceneItemIndex"), [])

    def test_p3_carga_el_archivo_en_la_imagen_nueva_y_la_muestra(self):
        self.capa.preparar()
        self.mostrar()
        ajuste = next(d for d in self.cliente.pedidos("SetInputSettings")
                      if d["inputSettings"].get("file"))
        self.assertEqual(ajuste["inputName"], FONDO)
        ruta = Path(ajuste["inputSettings"]["file"])
        self.assertEqual(ruta.parent, self.carpeta)
        self.assertTrue(ruta.name.startswith("fondo-"))
        self.assertTrue(ruta.exists())
        self.assertTrue(self.cliente.escenas[TARJETA][0]["sceneItemEnabled"])

    def test_p6_ubica_la_imagen_en_la_zona_y_descuenta_el_borde_de_la_tarjeta(self):
        self.capa.preparar()
        x, y = zonas.posicion("arriba_izquierda", 1000, 1000, 200, 80)
        self.mostrar()
        ubicacion = self.cliente.pedidos("SetSceneItemTransform")[-1]
        transformacion = ubicacion["sceneItemTransform"]
        self.assertEqual(transformacion["positionX"], x - 20)
        self.assertEqual(transformacion["positionY"], y - 15)

    def test_p10_la_imagen_nueva_entra_antes_de_vaciar_la_anterior(self):
        self.capa.preparar()
        self.mostrar("Primera")
        self.mostrar("Segunda")
        llamadas = self.cliente.llamadas
        carga = next(i for i, (t, d) in enumerate(llamadas)
                     if t == "SetInputSettings"
                     and d["inputName"] == FONDO_2
                     and d["inputSettings"].get("file"))
        encendido = next(i for i, (t, d) in enumerate(llamadas)
                         if t == "SetSceneItemEnabled"
                         and d["sceneItemId"] == self.cliente.id_de(
                             TARJETA, FONDO_2)
                         and d["sceneItemEnabled"] is True
                         and i > carga)
        vaciado = next(i for i, (t, d) in enumerate(llamadas)
                       if t == "SetInputSettings" and i > carga
                       and d["inputName"] == FONDO
                       and d["inputSettings"].get("file") == "")
        self.assertLess(carga, encendido)
        self.assertLess(encendido, vaciado)

    def test_p10_espera_el_tamano_que_informa_OBS_antes_de_ubicar(self):
        self.capa.preparar()
        self.cliente.retraso = 2
        self.mostrar()
        consultas = [d for t, d in self.cliente.llamadas
                     if t == "GetSceneItemTransform"]
        self.assertEqual(len(consultas), 3)
        ubicaciones = [i for i, (t, d) in enumerate(self.cliente.llamadas)
                       if t == "SetSceneItemTransform"
                       and "positionX" in d["sceneItemTransform"]]
        ultima_consulta = max(
            i for i, (t, d) in enumerate(self.cliente.llamadas)
            if t == "GetSceneItemTransform")
        self.assertGreater(ubicaciones[-1], ultima_consulta)

    def test_p10_si_OBS_no_informa_el_tamano_igual_se_muestra(self):
        self.capa.preparar()
        self.cliente.retraso = 10 ** 6
        with mock.patch.object(escena_guyrapu, "_ESPERA_TAMANO", 0):
            self.mostrar()
        visible = [item["sourceName"] for item in self.cliente.escenas[TARJETA]
                   if item["sceneItemEnabled"]]
        self.assertEqual(visible, [FONDO])

    def test_p10_la_imagen_anterior_queda_apagada_y_vacia(self):
        self.capa.preparar()
        self.mostrar("Primera")
        self.mostrar("Segunda")
        anterior = next(item for item in self.cliente.escenas[TARJETA]
                        if item["sourceName"] == FONDO)
        self.assertFalse(anterior["sceneItemEnabled"])
        self.assertEqual(
            self.cliente.entradas[FONDO]["inputSettings"]["file"], "")


class TestMostrarSinTarjeta(Base):
    def test_p3_apaga_la_tarjeta_y_pone_la_escena_al_frente(self):
        self.capa.preparar()
        self.mostrar()
        self.capa.mostrar_sin_tarjeta()
        item = self.cliente.escenas[ESCENA][0]
        self.assertFalse(item["sceneItemEnabled"])
        self.assertEqual(self.cliente.escenas["Juego"][0]["sourceName"],
                         ESCENA)

    def test_p3_mostrar_vuelve_a_habilitar_la_tarjeta(self):
        self.capa.preparar()
        self.capa.mostrar_sin_tarjeta()
        self.mostrar()
        self.assertTrue(self.cliente.escenas[ESCENA][0]["sceneItemEnabled"])


class TestEnElPrograma(Base):
    def test_p3_dice_si_la_escena_esta_en_la_del_programa(self):
        self.capa.preparar()
        self.assertFalse(self.capa.en_el_programa())
        self.cliente.agregar_item("Juego", ESCENA)
        self.assertTrue(self.capa.en_el_programa())

    def test_p3_la_propia_escena_al_aire_cuenta(self):
        self.cliente.programa = ESCENA
        self.assertTrue(self.capa.en_el_programa())


class TestOcultarYQuitar(Base):
    def test_p8_quita_la_escena_de_donde_la_puso(self):
        self.capa.preparar()
        self.mostrar()
        self.capa.ocultar()
        self.assertNotIn(ESCENA, self.cliente.fuentes_de("Juego"))

    def test_p8_si_la_escena_ya_no_existe_no_falla(self):
        self.capa.preparar()
        self.mostrar()
        del self.cliente.escenas["Juego"]
        self.capa.ocultar()

    def test_p8_ocultar_apaga_y_vacia_las_dos_imagenes(self):
        self.capa.preparar()
        self.mostrar("Primera")
        self.mostrar("Segunda")
        self.capa.ocultar()
        for item in self.cliente.escenas[TARJETA]:
            self.assertFalse(item["sceneItemEnabled"])
        for nombre in (FONDO, FONDO_2):
            self.assertEqual(
                self.cliente.entradas[nombre]["inputSettings"]["file"], "")

    def test_p9_quita_escenas_entradas_y_png(self):
        self.capa.preparar()
        self.mostrar()
        self.capa.quitar_todo(esperar=self.sin_espera)
        self.assertNotIn(ESCENA, self.cliente.escenas)
        self.assertNotIn(TARJETA, self.cliente.escenas)
        self.assertNotIn(TEXTO, self.cliente.entradas)
        self.assertNotIn(FONDO, self.cliente.entradas)
        self.assertNotIn(FONDO_2, self.cliente.entradas)
        self.assertEqual(self.cliente.filtros, {})
        self.assertEqual(list(self.carpeta.glob("*.png")), [])

    def test_p12_al_quitar_todo_no_queda_ninguna_fuente_de_guyrapu(self):
        self.capa.preparar()
        self.cliente.entradas[TEXTO] = {
            "inputKind": "text_gdiplus_v3", "inputSettings": {}}
        self.cliente.agregar_item("Juego", ESCENA)
        self.capa.quitar_todo(esperar=self.sin_espera)
        self.assertEqual(self.cliente.escenas, {"Juego": []})
        self.assertEqual(self.cliente.entradas, {})

    def test_p9_quita_tambien_las_entradas_del_medio(self):
        self.capa.preparar()
        self.cliente.entradas[medio_obs.IMAGEN] = {
            "inputKind": "image_source", "inputSettings": {}}
        self.cliente.entradas[medio_obs.MEDIO] = {
            "inputKind": "ffmpeg_source", "inputSettings": {}}
        self.capa.quitar_todo(esperar=self.sin_espera)
        self.assertNotIn(medio_obs.IMAGEN, self.cliente.entradas)
        self.assertNotIn(medio_obs.MEDIO, self.cliente.entradas)

    def test_p9_reintenta_el_borrado_del_png_hasta_lograrlo(self):
        self.capa.preparar()
        self.mostrar()
        ruta = next(self.carpeta.glob("*.png"))
        real = Path.unlink
        intentos = []
        esperas = []

        def unlink(objetivo, *args, **kwargs):
            intentos.append(1)
            if len(intentos) <= 2:
                raise PermissionError(32, "tomado")
            return real(objetivo, *args, **kwargs)

        with mock.patch.object(Path, "unlink", unlink):
            self.capa.quitar_todo(esperar=esperas.append)
        self.assertEqual(len(intentos), 3)
        self.assertEqual(esperas, [fondo_guardado._ESPERA_BORRADO] * 2)
        self.assertFalse(ruta.exists())

    def test_p9_si_el_png_sigue_tomado_no_falla(self):
        self.capa.preparar()
        self.mostrar()
        ruta = next(self.carpeta.glob("*.png"))
        intentos = []
        esperas = []

        def unlink(_objetivo, *_args, **_kwargs):
            intentos.append(1)
            raise PermissionError(32, "tomado")

        with mock.patch.object(Path, "unlink", unlink):
            self.capa.quitar_todo(esperar=esperas.append)
        self.assertEqual(len(intentos), fondo_guardado._INTENTOS_BORRADO)
        self.assertEqual(len(esperas), fondo_guardado._INTENTOS_BORRADO)
        self.assertTrue(ruta.exists())

    def test_p10_captura_devuelve_el_png_de_la_escena(self):
        self.capa.preparar()
        self.assertEqual(self.capa.captura(), b"PNG")
        pedido = self.cliente.pedidos("GetSourceScreenshot")[0]
        self.assertEqual(pedido["sourceName"], ESCENA)
        self.assertEqual(pedido["imageFormat"], "png")


class TestArchivos(Base):
    def test_p11_reusa_el_mismo_archivo_si_el_dibujo_es_igual(self):
        self.capa.preparar()
        self.mostrar()
        ruta = next(self.carpeta.glob("*.png"))
        ruta.write_bytes(_png(1000, 1000, b"viejo"))
        os.utime(ruta, (1, 1))
        self.mostrar()
        self.assertEqual(list(self.carpeta.glob("*.png")), [ruta])
        self.assertEqual(ruta.read_bytes(), _png(1000, 1000, b"viejo"))
        self.assertGreater(ruta.stat().st_mtime, 1)

    def test_p11_un_dibujo_distinto_cambia_el_archivo(self):
        self.capa.preparar()
        self.mostrar("Uno")
        primero = set(self.carpeta.glob("*.png"))
        self.mostrar("Dos")
        self.assertEqual(len(set(self.carpeta.glob("*.png")) - primero), 1)

    def test_p11_guarda_como_mucho_veinte_y_no_borra_el_puesto(self):
        self.carpeta.mkdir(parents=True)
        futuro = time.time() + 1000
        for numero in range(20):
            ruta = self.carpeta / f"fondo-viejo{numero:02d}.png"
            ruta.write_bytes(b"viejo")
            os.utime(ruta, (futuro, futuro))
        anteriores = set(self.carpeta.glob("*.png"))
        self.capa.preparar()
        self.mostrar("Nueva")
        actuales = set(self.carpeta.glob("*.png"))
        nuevos = actuales - anteriores
        self.assertEqual(len(actuales), 20)
        self.assertEqual(len(nuevos), 1)
        self.assertTrue(next(iter(nuevos)).exists())

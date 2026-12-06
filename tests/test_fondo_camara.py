# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de cómo se pone, se lee y se mide el fondo de una cámara en OBS.

Sin ventanas: todo pasa por un cliente falso que guarda los pedidos.
"""

import base64
import os
import tempfile
import unittest

from guyrapu.obs import fondo_camara, fondo_lectura, formas_fondo, obs_cliente
from tests.png_prueba import png_plano

CAMARA = "Cámara"
OTRA = "Otra"
UUID = "uuid-camara"


def _item(identificador, nombre, indice, visible=True):
    return {
        "sceneItemId": identificador,
        "sceneItemIndex": indice,
        "sourceName": nombre,
        "sceneItemEnabled": visible,
        "sceneItemTransform": {
            "positionX": 0.0, "positionY": 0.0,
            "sourceWidth": 800.0, "sourceHeight": 600.0,
            "width": 800.0, "height": 600.0,
            "scaleX": 1.0, "scaleY": 1.0,
            "rotation": 0.0, "alignment": 5,
            "boundsType": "OBS_BOUNDS_NONE", "boundsAlignment": 0,
            "boundsWidth": 0.0, "boundsHeight": 0.0,
            "cropLeft": 0.0, "cropRight": 0.0, "cropTop": 0.0,
            "cropBottom": 0.0, "cropToBounds": False,
        },
    }


class Doble:
    """OBS de mentira con escenas, entradas, filtros y captura."""

    def __init__(self, escenas=("Escena", "Otra"), kinds=None, defaults=None,
                 captura_png=None):
        self.llamadas = []
        self.entradas = {
            CAMARA: {"inputKind": "dshow_input", "inputSettings": {},
                     "inputUuid": UUID},
            OTRA: {"inputKind": "image_source", "inputSettings": {},
                   "inputUuid": "uuid-otra"},
        }
        self.escenas = {nombre: [] for nombre in escenas}
        self.kinds = list(kinds if kinds is not None else
                          ("background_removal", "chroma_key_filter",
                           "nv_greenscreen_filter",
                           "nv_background_blur_filter"))
        self.defaults = dict(defaults if defaults is not None else
                             {"background_removal": {"v2_PipelineId": 0}})
        self.filtros = {CAMARA: []}
        self.captura_png = captura_png
        self.siguiente_id = 100
        for nombre in escenas:
            self._agregar(nombre, CAMARA)
        self.silenciadas = {}
        self.monitorizacion = {}

    def pedir(self, tipo, datos=None, parada=None):
        datos = dict(datos or {})
        self.llamadas.append((tipo, datos))
        manejador = getattr(self, "_" + tipo, None)
        resultado = manejador(datos) if manejador else {}
        return {"responseData": resultado}

    def pedidos(self, tipo):
        return [datos for llamado, datos in self.llamadas if llamado == tipo]

    def _agregar(self, escena, nombre, visible=True):
        elemento = _item(self.siguiente_id, nombre,
                         len(self.escenas[escena]), visible)
        self.siguiente_id += 1
        self.escenas[escena].append(elemento)
        return elemento

    def _renumerar(self, escena):
        for indice, elemento in enumerate(self.escenas[escena]):
            elemento["sceneItemIndex"] = indice

    def _item_de(self, escena, identificador):
        for elemento in self.escenas[escena]:
            if elemento["sceneItemId"] == identificador:
                return elemento
        raise obs_cliente.ObsError("no existe", 600)

    def _GetInputList(self, datos):
        return {"inputs": [
            {"inputName": nombre, "inputKind": entrada["inputKind"],
             "inputUuid": entrada["inputUuid"]}
            for nombre, entrada in self.entradas.items()]}

    def _GetInputSettings(self, datos):
        entrada = self.entradas.get(datos.get("inputName", ""))
        if entrada is None:
            raise obs_cliente.ObsError("no existe", 600)
        return {"inputSettings": dict(entrada["inputSettings"]),
                "inputKind": entrada["inputKind"]}

    def _GetSceneList(self, datos):
        return {"scenes": [{"sceneName": nombre} for nombre in self.escenas]}

    def _GetSceneItemList(self, datos):
        escena = datos.get("sceneName", "")
        elementos = sorted(self.escenas.get(escena, ()),
                           key=lambda elemento: elemento["sceneItemIndex"])
        return {"sceneItems": [dict(elemento) for elemento in elementos]}

    def _GetSourceFilterKindList(self, datos):
        return {"sourceFilterKinds": list(self.kinds)}

    def _GetSourceFilterDefaultSettings(self, datos):
        return {"defaultFilterSettings": dict(
            self.defaults.get(datos.get("filterKind", ""), {}))}

    def _GetSourceFilterList(self, datos):
        return {"filters": [
            {"filterName": filtro["filterName"],
             "filterKind": filtro["filterKind"],
             "filterEnabled": filtro.get("filterEnabled", True)}
            for filtro in self.filtros.get(datos.get("sourceName", ""), ())]}

    def _GetSourceFilter(self, datos):
        for filtro in self.filtros.get(datos.get("sourceName", ""), ()):
            if filtro["filterName"] == datos.get("filterName"):
                return {"filterName": filtro["filterName"],
                        "filterKind": filtro["filterKind"],
                        "filterEnabled": filtro.get("filterEnabled", True),
                        "filterSettings": dict(filtro["filterSettings"])}
        raise obs_cliente.ObsError("no existe", 600)

    def _CreateSourceFilter(self, datos):
        self.filtros.setdefault(datos.get("sourceName", ""), []).append({
            "filterName": datos["filterName"],
            "filterKind": datos["filterKind"],
            "filterSettings": dict(datos.get("filterSettings") or {}),
            "filterEnabled": True})
        return {}

    def _SetSourceFilterSettings(self, datos):
        for filtro in self.filtros.get(datos.get("sourceName", ""), ()):
            if filtro["filterName"] == datos.get("filterName"):
                filtro["filterSettings"].update(datos.get("filterSettings") or {})
                return {}
        raise obs_cliente.ObsError("no existe", 600)

    def _RemoveSourceFilter(self, datos):
        self.filtros[datos.get("sourceName", "")] = [
            filtro for filtro in self.filtros.get(datos.get("sourceName", ""), ())
            if filtro["filterName"] != datos.get("filterName")]
        return {}

    def _CreateInput(self, datos):
        nombre = datos.get("inputName", "")
        if nombre in self.entradas:
            raise obs_cliente.ObsError("ya existe", 601)
        self.entradas[nombre] = {
            "inputKind": datos.get("inputKind", ""),
            "inputSettings": dict(datos.get("inputSettings") or {}),
            "inputUuid": f"uuid-{self.siguiente_id}"}
        elemento = self._agregar(datos.get("sceneName", ""), nombre,
                                 datos.get("sceneItemEnabled", True))
        return {"sceneItemId": elemento["sceneItemId"],
                "inputUuid": self.entradas[nombre]["inputUuid"]}

    def _CreateSceneItem(self, datos):
        elemento = self._agregar(datos.get("sceneName", ""),
                                 datos.get("sourceName", ""))
        return {"sceneItemId": elemento["sceneItemId"]}

    def _SetSceneItemIndex(self, datos):
        escena = datos.get("sceneName", "")
        elemento = self._item_de(escena, datos.get("sceneItemId"))
        self.escenas[escena].remove(elemento)
        self.escenas[escena].insert(datos.get("sceneItemIndex", 0), elemento)
        self._renumerar(escena)
        return {}

    def _SetSceneItemEnabled(self, datos):
        elemento = self._item_de(datos.get("sceneName", ""),
                                 datos.get("sceneItemId"))
        elemento["sceneItemEnabled"] = datos.get("sceneItemEnabled", True)
        return {}

    def _RemoveSceneItem(self, datos):
        escena = datos.get("sceneName", "")
        elemento = self._item_de(escena, datos.get("sceneItemId"))
        self.escenas[escena].remove(elemento)
        self._renumerar(escena)
        return {}

    def _RemoveInput(self, datos):
        nombre = datos.get("inputName", "")
        self.entradas.pop(nombre, None)
        for escena in self.escenas:
            self.escenas[escena] = [elemento for elemento in self.escenas[escena]
                                    if elemento["sourceName"] != nombre]
            self._renumerar(escena)
        return {}

    def _SetInputMute(self, datos):
        self.silenciadas[datos["inputName"]] = datos.get("inputMuted")
        return {}

    def _SetInputAudioMonitorType(self, datos):
        self.monitorizacion[datos["inputName"]] = datos.get("monitorType")
        return {}

    def _GetSourceScreenshot(self, datos):
        if self.captura_png is None:
            raise obs_cliente.ObsError("no se pudo capturar")
        texto = "data:image/png;base64," + base64.b64encode(
            self.captura_png).decode("ascii")
        return {"imageData": texto}

    def fondo_de(self, uuid=UUID):
        for nombre, entrada in self.entradas.items():
            if entrada["inputSettings"].get(fondo_camara.CLAVE_CAMARA) == uuid:
                return nombre
        return None

    def indice(self, escena, nombre):
        for elemento in self.escenas[escena]:
            if elemento["sourceName"] == nombre:
                return elemento["sceneItemIndex"]
        return None


class DobleOBSReal(Doble):
    """Como el OBS medido: RemoveInput solo saca la entrada de la escena al aire.

    La entrada y el elemento de las demás escenas siguen (medido el 05/12/2026
    contra OBS 33.0.3). Solo desaparecen del todo con RemoveSceneItem en cada
    escena y después RemoveInput.
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.al_aire = next(iter(self.escenas))

    def _RemoveInput(self, datos):
        nombre = datos.get("inputName", "")
        self.escenas[self.al_aire] = [
            elemento for elemento in self.escenas[self.al_aire]
            if elemento["sourceName"] != nombre]
        self._renumerar(self.al_aire)
        if not any(elemento["sourceName"] == nombre
                   for elementos in self.escenas.values()
                   for elemento in elementos):
            self.entradas.pop(nombre, None)
        return {}

    def _GetCurrentProgramScene(self, datos):
        return {"currentProgramSceneName": self.al_aire}


class Base(unittest.TestCase):
    def setUp(self):
        self.carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(self.carpeta.cleanup)

    def archivo(self, nombre):
        ruta = os.path.join(self.carpeta.name, nombre)
        with open(ruta, "wb") as salida:
            salida.write(b"contenido")
        return ruta


class AplicarFiltroTest(Base):

    def test_quitar_pone_un_filtro_de_guyrapu_con_los_ajustes_de_la_forma(self):
        doble = Doble()
        fondo_camara.aplicar(doble, CAMARA, "quitar", None, "ia", 60)
        creado = doble.pedidos("CreateSourceFilter")
        self.assertEqual(len(creado), 1)
        self.assertEqual(creado[0]["sourceName"], CAMARA)
        self.assertEqual(creado[0]["filterName"], fondo_camara.FILTRO)
        self.assertEqual(creado[0]["filterKind"], "background_removal")
        self.assertEqual(creado[0]["filterSettings"],
                         formas_fondo.ajustes(
                             formas_fondo.forma("ia"), "quitar", 60,
                             {"v2_PipelineId": 0}))

    def test_desenfocar_pone_el_filtro_de_desfoque(self):
        doble = Doble()
        fondo_camara.aplicar(doble, CAMARA, "desenfocar", None, "nvidia", 40)
        creado = doble.pedidos("CreateSourceFilter")
        self.assertEqual(creado[0]["filterKind"], "nv_background_blur_filter")
        self.assertAlmostEqual(creado[0]["filterSettings"]["intensity"], 0.4)

    def test_si_cambia_la_forma_se_quita_y_se_crea(self):
        doble = Doble()
        fondo_camara.aplicar(doble, CAMARA, "quitar", None, "tela_verde", 50)
        fondo_camara.aplicar(doble, CAMARA, "quitar", None, "ia", 50, )
        self.assertEqual(doble.pedidos("RemoveSourceFilter")[0]["filterName"],
                         fondo_camara.FILTRO)
        self.assertEqual(len(doble.pedidos("CreateSourceFilter")), 2)

    def test_si_la_forma_sigue_igual_solo_cambian_los_ajustes(self):
        doble = Doble()
        fondo_camara.aplicar(doble, CAMARA, "quitar", None, "ia", 20)
        fondo_camara.aplicar(doble, CAMARA, "quitar", None, "ia", 80)
        self.assertEqual(len(doble.pedidos("CreateSourceFilter")), 1)
        self.assertEqual(len(doble.pedidos("RemoveSourceFilter")), 0)
        ajustes = doble.pedidos("SetSourceFilterSettings")[-1]
        self.assertEqual(ajustes["filterName"], fondo_camara.FILTRO)
        self.assertAlmostEqual(ajustes["filterSettings"]["v2_BlurBg_Factor"],
                               16.0)

    def test_ninguno_sin_filtro_ni_fondo(self):
        doble = Doble()
        fondo_camara.aplicar(doble, CAMARA, "ninguno")
        self.assertEqual(doble.pedidos("CreateSourceFilter"), [])
        self.assertEqual(doble.pedidos("CreateInput"), [])
        self.assertEqual(doble.filtros[CAMARA], [])

    def test_ninguno_quita_el_fondo_de_todas_las_escenas_y_la_entrada(self):
        # OBS no borra la entrada con RemoveInput si sigue en una escena: solo
        # desaparece de la escena al aire (medido el 05/12/2026).
        doble = DobleOBSReal()
        ruta = self.archivo("fondo.png")
        fondo_camara.aplicar(doble, CAMARA, "imagen", ruta, "tela_verde", 50)
        nombre = doble.fondo_de()
        self.assertIsNotNone(nombre)
        fondo_camara.aplicar(doble, CAMARA, "ninguno")
        self.assertNotIn(nombre, doble.entradas)
        for escena in doble.escenas:
            nombres = [elemento["sourceName"]
                       for elemento in doble.escenas[escena]]
            self.assertNotIn(nombre, nombres, escena)


class AplicarImagenVideoTest(Base):

    def test_imagen_pone_el_filtro_en_quitar_y_el_fondo_detras(self):
        doble = Doble()
        ruta = self.archivo("fondo.png")
        fondo_camara.aplicar(doble, CAMARA, "imagen", ruta, "tela_verde", 50)
        filtro = doble.pedidos("CreateSourceFilter")[0]
        self.assertEqual(filtro["filterKind"], "chroma_key_filter")
        creado = doble.pedidos("CreateInput")
        self.assertEqual(len(creado), 1)
        self.assertEqual(creado[0]["inputKind"], "image_source")
        self.assertEqual(creado[0]["inputSettings"]["file"], ruta)
        self.assertEqual(creado[0]["inputSettings"][fondo_camara.CLAVE_CAMARA],
                         UUID)
        nombre = doble.fondo_de()
        self.assertEqual(doble.indice("Escena", nombre),
                         doble.indice("Escena", CAMARA) - 1)
        self.assertEqual(doble.indice("Otra", nombre),
                         doble.indice("Otra", CAMARA) - 1)

    def test_video_va_en_bucle_silenciado_y_sin_monitorizacion(self):
        doble = Doble()
        ruta = self.archivo("fondo.mp4")
        fondo_camara.aplicar(doble, CAMARA, "video", ruta, "tela_verde", 50)
        creado = doble.pedidos("CreateInput")[0]
        self.assertEqual(creado["inputKind"], "ffmpeg_source")
        ajustes = creado["inputSettings"]
        self.assertIs(ajustes["looping"], True)
        self.assertIs(ajustes["is_local_file"], True)
        self.assertEqual(ajustes["local_file"], ruta)
        nombre = doble.fondo_de()
        self.assertIs(doble.silenciadas[nombre], True)
        self.assertEqual(doble.monitorizacion[nombre],
                         "OBS_MONITORING_TYPE_NONE")

    def test_pasar_de_imagen_a_video_quita_la_entrada_y_crea_otra(self):
        doble = Doble()
        imagen = self.archivo("fondo.png")
        video = self.archivo("fondo.mp4")
        fondo_camara.aplicar(doble, CAMARA, "imagen", imagen, "tela_verde", 50)
        nombre = doble.fondo_de()
        fondo_camara.aplicar(doble, CAMARA, "video", video, "tela_verde", 50)
        self.assertEqual(doble.pedidos("RemoveInput")[0]["inputName"], nombre)
        clase_video = [datos for datos in doble.pedidos("CreateInput")
                       if datos["inputKind"] == "ffmpeg_source"]
        self.assertEqual(len(clase_video), 1)
        self.assertEqual(doble.entradas[doble.fondo_de()]["inputKind"],
                         "ffmpeg_source")

    def test_cambiar_el_archivo_del_mismo_tipo_usa_los_ajustes(self):
        doble = Doble()
        primero = self.archivo("uno.png")
        segundo = self.archivo("dos.png")
        fondo_camara.aplicar(doble, CAMARA, "imagen", primero, "tela_verde", 50)
        fondo_camara.aplicar(doble, CAMARA, "imagen", segundo, "tela_verde", 50)
        self.assertEqual(len(doble.pedidos("CreateInput")), 1)
        ajustes = doble.pedidos("SetInputSettings")[-1]
        self.assertEqual(ajustes["inputSettings"]["file"], segundo)

    def test_ninguno_despues_de_imagen_limpia_el_filtro_y_el_fondo(self):
        doble = Doble()
        ruta = self.archivo("fondo.png")
        fondo_camara.aplicar(doble, CAMARA, "imagen", ruta, "tela_verde", 50)
        nombre = doble.fondo_de()
        fondo_camara.aplicar(doble, CAMARA, "ninguno")
        self.assertEqual(doble.filtros[CAMARA], [])
        self.assertIsNone(doble.fondo_de())
        self.assertIn(nombre, [datos["inputName"]
                               for datos in doble.pedidos("RemoveInput")])

    def test_un_archivo_que_no_existe_se_rechaza(self):
        doble = Doble()
        with self.assertRaises(obs_cliente.ObsError) as contexto:
            fondo_camara.aplicar(doble, CAMARA, "imagen",
                                 os.path.join(self.carpeta.name, "no.png"),
                                 "tela_verde", 50)
        self.assertTrue(str(contexto.exception).strip())

    def test_una_extension_que_no_es_del_modo_se_rechaza(self):
        doble = Doble()
        ruta = self.archivo("fondo.png")
        with self.assertRaises(obs_cliente.ObsError):
            fondo_camara.aplicar(doble, CAMARA, "video", ruta, "tela_verde", 50)

    def test_el_fondo_no_se_repite_entre_escenas(self):
        doble = Doble()
        ruta = self.archivo("fondo.png")
        fondo_camara.aplicar(doble, CAMARA, "imagen", ruta, "tela_verde", 50)
        fondo_camara.aplicar(doble, CAMARA, "imagen", ruta, "tela_verde", 50)
        self.assertEqual(len(doble.pedidos("CreateInput")), 1)
        self.assertEqual(doble.fondo_de(), doble.fondo_de())
        for escena in doble.escenas:
            nombres = [elemento["sourceName"] for elemento in doble.escenas[escena]]
            self.assertEqual(nombres.count(doble.fondo_de()), 1)


class FormaPorDefectoTest(Base):

    def test_elige_la_primera_forma_que_ofrece_obs(self):
        doble = Doble(kinds=("chroma_key_filter", "background_removal"))
        fondo_camara.aplicar(doble, CAMARA, "quitar")
        self.assertEqual(doble.pedidos("CreateSourceFilter")[0]["filterKind"],
                         "background_removal")

    def test_si_solo_hay_tela_verde_la_elige(self):
        doble = Doble(kinds=("chroma_key_filter",))
        fondo_camara.aplicar(doble, CAMARA, "quitar")
        self.assertEqual(doble.pedidos("CreateSourceFilter")[0]["filterKind"],
                         "chroma_key_filter")

    def test_sin_ninguna_forma_dice_que_falta(self):
        doble = Doble(kinds=())
        with self.assertRaises(obs_cliente.ObsError) as contexto:
            fondo_camara.aplicar(doble, CAMARA, "quitar")
        self.assertIn("complemento", str(contexto.exception))

    def test_desenfocar_sin_forma_de_desfoque_dice_que_falta(self):
        doble = Doble(kinds=("chroma_key_filter",))
        with self.assertRaises(obs_cliente.ObsError):
            fondo_camara.aplicar(doble, CAMARA, "desenfocar")


class EstadoTest(Base):

    def test_sin_filtro_ni_fondo_es_ninguno(self):
        doble = Doble()
        estado = fondo_camara.estado(doble, CAMARA)
        self.assertEqual(estado.modo, "ninguno")
        self.assertEqual(estado.archivo, "")

    def test_lee_lo_que_dejo_quitar(self):
        doble = Doble()
        fondo_camara.aplicar(doble, CAMARA, "quitar", None, "tela_verde", 30)
        estado = fondo_camara.estado(doble, CAMARA)
        self.assertEqual(estado.modo, "quitar")
        self.assertEqual(estado.forma, "tela_verde")
        self.assertAlmostEqual(estado.intensidad, 30, delta=1)

    def test_lee_lo_que_dejo_desenfocar(self):
        doble = Doble()
        fondo_camara.aplicar(doble, CAMARA, "desenfocar", None, "nvidia", 40)
        estado = fondo_camara.estado(doble, CAMARA)
        self.assertEqual(estado.modo, "desenfocar")
        self.assertEqual(estado.forma, "nvidia")
        self.assertAlmostEqual(estado.intensidad, 40, delta=1)

    def test_lee_el_archivo_de_la_imagen(self):
        doble = Doble()
        ruta = self.archivo("fondo.png")
        fondo_camara.aplicar(doble, CAMARA, "imagen", ruta, "tela_verde", 50)
        estado = fondo_camara.estado(doble, CAMARA)
        self.assertEqual(estado.modo, "imagen")
        self.assertEqual(estado.archivo, ruta)


class MedirTest(Base):

    def test_devuelve_la_medida_y_la_frase(self):
        png = png_plano(4, 4, (10, 20, 30, 255))
        doble = Doble(captura_png=png)
        medida, frase = fondo_camara.medir(doble, CAMARA)
        self.assertIsNotNone(medida)
        self.assertEqual(frase, fondo_lectura.frase(medida))
        captura = doble.pedidos("GetSourceScreenshot")[0]
        self.assertEqual(captura["sourceName"], CAMARA)
        self.assertEqual(captura["imageFormat"], "png")

    def test_sin_imagen_medible_la_medida_es_none_y_lo_dice(self):
        doble = Doble(captura_png=None)
        medida, frase = fondo_camara.medir(doble, CAMARA)
        self.assertIsNone(medida)
        self.assertIn("no se puede saber", frase)


if __name__ == "__main__":
    unittest.main()

# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del seguidor que mantiene cada fondo detrás de su cámara."""

import time
import unittest
from unittest import mock

from guyrapu.obs import fondo_camara, fondo_geometria, seguidor_fondo
from guyrapu.obs.seguidor_fondo import SeguidorFondo

CAMARA = "Cámara"
FONDO = "Fondo de Cámara"
UUID = "uuid-camara"


def _transformacion(**cambios):
    datos = {
        "positionX": 100.0, "positionY": 100.0,
        "sourceWidth": 400.0, "sourceHeight": 200.0,
        "width": 400.0, "height": 200.0,
        "scaleX": 1.0, "scaleY": 1.0,
        "rotation": 0.0, "alignment": 5,
        "boundsType": "OBS_BOUNDS_NONE", "boundsAlignment": 0,
        "boundsWidth": 0.0, "boundsHeight": 0.0,
        "cropLeft": 0.0, "cropRight": 0.0, "cropTop": 0.0,
        "cropBottom": 0.0, "cropToBounds": False,
    }
    datos.update(cambios)
    return datos


class GestorFalso:
    def __init__(self, elementos=(), escena="Escena", con_fondo_registrado=True):
        self.conectado = True
        self.escena = escena
        self.elementos_ = [dict(elemento) for elemento in elementos]
        self.pedidos_ = []
        self.falla = False
        self.cerrado = False
        self.entradas = {FONDO: {"inputKind": "image_source",
                                "inputSettings": {fondo_camara.CLAVE_CAMARA:
                                                  UUID}}} if con_fondo_registrado else {}
        self.siguiente = 500

    def conectar(self, parada=None):
        self.conectado = True

    def cerrar(self):
        self.cerrado = True
        self.conectado = False

    def escena_al_aire(self, parada=None):
        return self.escena

    def _pedir(self, tipo, datos=None, parada=None):
        datos = dict(datos or {})
        self.pedidos_.append((tipo, datos))
        if self.falla:
            raise RuntimeError("OBS no contesta")
        manejador = getattr(self, "_" + tipo, None)
        return manejador(datos) if manejador else {}

    def pedidos(self, tipo):
        return [datos for llamado, datos in self.pedidos_ if llamado == tipo]

    def _GetInputList(self, datos):
        return {"inputs": [{"inputName": nombre, "inputKind": entrada["inputKind"],
                            "inputUuid": "uuid-fondo"}
                           for nombre, entrada in self.entradas.items()]}

    def _GetInputSettings(self, datos):
        entrada = self.entradas.get(datos.get("inputName", ""), {})
        return {"inputSettings": dict(entrada.get("inputSettings", {}))}

    def _GetSceneItemList(self, datos):
        elementos = sorted(self.elementos_,
                           key=lambda e: e.get("sceneItemIndex", 0))
        return {"sceneItems": [dict(e) for e in elementos]}

    def _CreateSceneItem(self, datos):
        elemento = {
            "sourceName": datos["sourceName"], "sourceUuid": "uuid-fondo",
            "sceneItemId": self.siguiente,
            "sceneItemIndex": len(self.elementos_),
            "sceneItemEnabled": True,
            "sceneItemTransform": _transformacion(),
        }
        self.siguiente += 1
        self.elementos_.append(elemento)
        return {"sceneItemId": elemento["sceneItemId"]}

    def _SetSceneItemTransform(self, datos):
        for elemento in self.elementos_:
            if elemento["sceneItemId"] == datos["sceneItemId"]:
                elemento["sceneItemTransform"] = dict(
                    datos["sceneItemTransform"])
        return {}

    def _SetSceneItemIndex(self, datos):
        elemento = next(e for e in self.elementos_
                        if e["sceneItemId"] == datos["sceneItemId"])
        self.elementos_.remove(elemento)
        self.elementos_.insert(datos["sceneItemIndex"], elemento)
        for indice, item in enumerate(self.elementos_):
            item["sceneItemIndex"] = indice
        return {}

    def _SetSceneItemEnabled(self, datos):
        for elemento in self.elementos_:
            if elemento["sceneItemId"] == datos["sceneItemId"]:
                elemento["sceneItemEnabled"] = datos["sceneItemEnabled"]
        return {}

    def item(self, nombre):
        return next(e for e in self.elementos_ if e["sourceName"] == nombre)


def _camara(visible=True, **cambios):
    return {"sourceName": CAMARA, "sourceUuid": UUID, "sceneItemId": 1,
            "sceneItemIndex": 1, "sceneItemEnabled": visible,
            "sceneItemTransform": _transformacion(**cambios)}


def _fondo(indice=0, visible=True, transformacion=None):
    return {"sourceName": FONDO, "sourceUuid": "uuid-fondo", "sceneItemId": 2,
            "sceneItemIndex": indice, "sceneItemEnabled": visible,
            "sceneItemTransform": transformacion or _transformacion()}


class RelojFalso:
    def __init__(self, ahora=0.0):
        self.ahora = ahora

    def __call__(self):
        return self.ahora

    def avanzar(self, segundos):
        self.ahora += segundos


class TestAlineado(unittest.TestCase):

    def test_pone_el_fondo_justo_debajo_de_la_camara(self):
        gestor = GestorFalso([_camara(), _fondo(indice=5)])
        seguidor = SeguidorFondo(crear_gestor=lambda: gestor)
        seguidor._ronda(mock.Mock(), gestor)
        self.assertEqual(gestor.item(FONDO)["sceneItemIndex"],
                         gestor.item(CAMARA)["sceneItemIndex"] - 1)

    def test_corrige_el_indice_si_otra_fuente_quedo_en_medio(self):
        medio = {"sourceName": "Juego", "sourceUuid": "uuid-juego",
                 "sceneItemId": 3, "sceneItemIndex": 1,
                 "sceneItemEnabled": True,
                 "sceneItemTransform": _transformacion()}
        gestor = GestorFalso([_fondo(indice=0), medio, _camara()])
        seguidor = SeguidorFondo(crear_gestor=lambda: gestor)
        seguidor._ronda(mock.Mock(), gestor)
        self.assertEqual(gestor.item(FONDO)["sceneItemIndex"],
                         gestor.item(CAMARA)["sceneItemIndex"] - 1)

    def test_corrige_el_tamano_con_la_transformacion_de_la_camara(self):
        camara = _camara(sourceWidth=800, sourceHeight=600,
                         boundsType="OBS_BOUNDS_SCALE_INNER",
                         boundsWidth=1600, boundsHeight=900)
        gestor = GestorFalso([_fondo(indice=0), camara])
        seguidor = SeguidorFondo(crear_gestor=lambda: gestor)
        seguidor._ronda(mock.Mock(), gestor)
        esperada = fondo_geometria.transformacion_fondo(
            camara["sceneItemTransform"])
        actual = gestor.item(FONDO)["sceneItemTransform"]
        self.assertEqual(actual["boundsType"], esperada["boundsType"])
        self.assertTrue(fondo_geometria.alineado(
            camara["sceneItemTransform"], actual))

    def test_copia_la_visibilidad_de_la_camara(self):
        gestor = GestorFalso([_camara(visible=False),
                              _fondo(indice=0, visible=True)])
        seguidor = SeguidorFondo(crear_gestor=lambda: gestor)
        seguidor._ronda(mock.Mock(), gestor)
        self.assertFalse(gestor.item(FONDO)["sceneItemEnabled"])

    def test_agrega_el_fondo_a_una_escena_que_no_lo_tenia(self):
        gestor = GestorFalso([_camara()])
        gestor.elementos_ = [_camara()]
        seguidor = SeguidorFondo(crear_gestor=lambda: gestor)
        seguidor._ronda(mock.Mock(), gestor)
        self.assertEqual(gestor.pedidos("CreateSceneItem")[0]["sourceName"],
                         FONDO)
        self.assertEqual(gestor.item(FONDO)["sceneItemIndex"], 0)

    def test_sin_fondos_solo_pide_la_escena_actual(self):
        gestor = GestorFalso([_camara()], con_fondo_registrado=False)
        reloj = RelojFalso()
        seguidor = SeguidorFondo(crear_gestor=lambda: gestor, reloj=reloj)
        seguidor._ronda(mock.Mock(), gestor)
        gestor.pedidos_.clear()
        reloj.avanzar(1)
        seguidor._ronda(mock.Mock(), gestor)
        self.assertEqual([tipo for tipo, _d in gestor.pedidos_],
                         ["GetSceneItemList"])

    def test_no_escribe_si_ya_esta_alineado(self):
        camara = _camara()
        transformacion = fondo_geometria.transformacion_fondo(
            camara["sceneItemTransform"])
        gestor = GestorFalso([_fondo(indice=0, transformacion=transformacion),
                              camara])
        seguidor = SeguidorFondo(crear_gestor=lambda: gestor)
        seguidor._ronda(mock.Mock(), gestor)
        self.assertEqual(
            [tipo for tipo, _d in gestor.pedidos_ if tipo.startswith("Set")],
            [])


class TestRefresco(unittest.TestCase):

    def test_no_relee_los_ajustes_cada_segundo(self):
        gestor = GestorFalso([_camara(), _fondo(indice=0)])
        reloj = RelojFalso()
        seguidor = SeguidorFondo(crear_gestor=lambda: gestor, reloj=reloj)
        seguidor._ronda(mock.Mock(), gestor)
        reloj.avanzar(1)
        seguidor._ronda(mock.Mock(), gestor)
        self.assertEqual(len(gestor.pedidos("GetInputSettings")), 1)

    def test_si_la_camara_esta_en_otra_escena_no_hace_refrescar(self):
        gestor = GestorFalso([_camara(), _fondo(indice=0)])
        reloj = RelojFalso()
        seguidor = SeguidorFondo(crear_gestor=lambda: gestor, reloj=reloj)
        seguidor._ronda(mock.Mock(), gestor)
        gestor.escena = "Otra"
        gestor.elementos_ = [{"sourceName": "Juego", "sourceUuid": "uuid-juego",
                              "sceneItemId": 9, "sceneItemIndex": 0,
                              "sceneItemEnabled": True,
                              "sceneItemTransform": _transformacion()}]
        reloj.avanzar(1)
        seguidor._ronda(mock.Mock(), gestor)
        self.assertEqual(len(gestor.pedidos("GetInputSettings")), 1)

    def test_refresca_a_los_diez_segundos(self):
        gestor = GestorFalso([_camara(), _fondo(indice=0)])
        reloj = RelojFalso()
        seguidor = SeguidorFondo(crear_gestor=lambda: gestor, reloj=reloj)
        seguidor._ronda(mock.Mock(), gestor)
        reloj.avanzar(seguidor_fondo.REFRESCO)
        seguidor._ronda(mock.Mock(), gestor)
        self.assertEqual(len(gestor.pedidos("GetInputSettings")), 2)

    def test_si_no_hay_fondos_los_vuelve_a_buscar(self):
        gestor = GestorFalso([_camara()], con_fondo_registrado=False)
        reloj = RelojFalso()
        seguidor = SeguidorFondo(crear_gestor=lambda: gestor, reloj=reloj)
        seguidor._ronda(mock.Mock(), gestor)
        self.assertEqual(len(gestor.pedidos("GetInputSettings")), 0)
        gestor.entradas[FONDO] = {
            "inputKind": "image_source",
            "inputSettings": {fondo_camara.CLAVE_CAMARA: UUID}}
        reloj.avanzar(seguidor_fondo.REFRESCO)
        seguidor._ronda(mock.Mock(), gestor)
        self.assertEqual(len(gestor.pedidos("GetInputSettings")), 1)
        self.assertIsNotNone(gestor.item(FONDO))


class TestFallo(unittest.TestCase):

    def test_un_fallo_se_anota_y_no_corta(self):
        gestor = GestorFalso([_camara()])
        gestor.falla = True
        seguidor = SeguidorFondo(crear_gestor=lambda: gestor)
        logger = mock.Mock()
        seguidor._ronda(logger, gestor)
        logger.debug.assert_called()
        logger.warning.assert_not_called()
        self.assertTrue(gestor.cerrado)

    def test_detener_termina_el_hilo(self):
        gestor = GestorFalso([_camara()], con_fondo_registrado=False)
        seguidor = SeguidorFondo(crear_gestor=lambda: gestor)
        self.addCleanup(seguidor.detener)
        with mock.patch.object(seguidor_fondo, "INTERVALO_SEGUIMIENTO", 0.01):
            seguidor.iniciar()
            time.sleep(0.05)
            self.assertTrue(seguidor._hilo.is_alive())
            seguidor.detener()
        self.assertFalse(seguidor._hilo.is_alive())


class TestArranque(unittest.TestCase):

    def _frame(self, activos=(), titulo=False, vigilante=None, fondo=None):
        from types import SimpleNamespace
        return SimpleNamespace(
            _config={"estado_toggles": set(activos),
                     "titulo_estado_obs": titulo,
                     "seguir_ventana_activa": False,
                     "mantener_diseno": False},
            _obs_vigilante=vigilante,
            _seguidor_ventana=None,
            _seguidor_fondo=fondo,
            _guardian_diseno=None,
        )

    def test_con_el_vigilante_encendido_arranca_el_seguidor_de_fondo(self):
        from guyrapu.ui import gui_vigilancia_obs

        frame = self._frame(activos=("obs_transmision",))
        with mock.patch.object(
                gui_vigilancia_obs.obs_vigilante, "VigilanteObs"), \
                mock.patch.object(gui_vigilancia_obs.seguidor_fondo,
                                  "SeguidorFondo") as clase:
            gui_vigilancia_obs.actualizar(frame)

        clase.return_value.iniciar.assert_called_once_with()
        self.assertIs(frame._seguidor_fondo, clase.return_value)

    def test_sin_vigilante_detiene_el_seguidor_de_fondo(self):
        from guyrapu.ui import gui_vigilancia_obs

        fondo = mock.Mock()
        frame = self._frame(fondo=fondo)
        gui_vigilancia_obs.actualizar(frame)

        fondo.detener.assert_called_once_with()
        self.assertIsNone(frame._seguidor_fondo)

    def test_el_cierre_detiene_el_seguidor_de_fondo(self):
        from guyrapu.ui import gui_cierre

        fondo = mock.Mock()
        frame = self._frame(fondo=fondo)
        frame._seguidor_ventana = None
        frame._guardian_diseno = None
        gui_cierre.actualizar_vigilante_obs_cierre(frame)

        fondo.detener.assert_called_once_with()
        self.assertIsNone(frame._seguidor_fondo)


if __name__ == "__main__":
    unittest.main()

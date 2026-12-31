# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del guardián que mantiene el diseño de la escena al aire."""

import threading
import time
import unittest
from types import SimpleNamespace
from unittest import mock

from guyrapu.obs import (
    disenos_escena, guardian_diseno, orden_unica, ultimo_diseno)
from guyrapu.obs.fuente_chat import NOMBRE_FUENTE

DISENO = disenos_escena.Diseno(clase="pantalla_completa", principal="Juego")
DISENO_CON_CHAT = disenos_escena.Diseno(
    clase="pantalla_completa", principal="Juego", chat="superpuesto")


def _colocacion():
    fuentes = [disenos_escena.Fuente("Juego", "captura", 1280, 720)]
    return disenos_escena.calcular(1600, 900, fuentes, DISENO)[0]


def _elemento(tipo="image_source", **cambios):
    colocacion = _colocacion()
    transformacion = {clave: valor for clave, valor in colocacion.items()
                      if clave not in ("nombre", "estado", "ancho", "alto")}
    transformacion.update(cambios)
    return {"sourceName": "Juego", "sceneItemIndex": 0,
            "inputKind": tipo, "sceneItemId": 1,
            "sceneItemTransform": transformacion}


class GestorFalso:
    def __init__(self, elementos, escena="Escena", lienzo=(1600, 900)):
        self.conectado = True
        self.escena = escena
        self.elementos_ = list(elementos)
        self.lienzo = lienzo
        self.aplicaciones = 0
        self.conexiones = 0
        self.cerrado = False
        self.falla = False

    def conectar(self, parada=None):
        self.conectado = True
        self.conexiones += 1

    def cerrar(self):
        self.cerrado = True
        self.conectado = False

    def escena_al_aire(self, parada=None):
        return self.escena

    def elementos(self, escena, parada=None):
        if self.falla:
            raise RuntimeError("OBS no contesta")
        return [dict(elemento) for elemento in self.elementos_]

    def _pedir(self, tipo, datos=None, parada=None):
        if tipo != "GetInputList":
            return {}
        return {"inputs": [
            {"inputName": elemento["sourceName"],
             "inputKind": elemento["inputKind"]}
            for elemento in self.elementos_]}

    def instantanea(self, escena, parada=None, *, fuente=None):
        return SimpleNamespace(lienzo_ancho=self.lienzo[0],
                               lienzo_alto=self.lienzo[1])

    def transformar(self, escena, transformacion, parada=None, *, fuente=None):
        self.aplicaciones += 1
        for elemento in self.elementos_:
            if elemento["sourceName"] == fuente:
                elemento["sceneItemTransform"].update(transformacion)

    def posicionar(self, escena, x, y, alineacion, parada=None, *, fuente=None):
        self.aplicaciones += 1

    def redimensionar(self, escena, ancho, alto, parada=None):
        self.aplicaciones += 1

    def al_frente(self, escena, parada=None, *, fuente=None):
        pass


class RelojFalso:
    def __init__(self, ahora=0.0):
        self.ahora = ahora

    def __call__(self):
        return self.ahora

    def avanzar(self, segundos):
        self.ahora += segundos


def _guardian(gestor, ventana_abierta=None, seguir_ventana=None,
              al_avisar=None, reloj=time.monotonic):
    return guardian_diseno.GuardianDiseno(
        crear_gestor=lambda: gestor,
        ventana_obs_abierta=ventana_abierta,
        seguir_ventana=seguir_ventana,
        al_avisar=al_avisar,
        reloj=reloj)


def _mover(gestor, desplazamiento=2):
    gestor.elementos_[0]["sceneItemTransform"]["positionX"] += desplazamiento


def _elementos_con_chat(desplazamiento=2):
    fuentes = [
        disenos_escena.Fuente("Juego", "captura", 1280, 720),
        disenos_escena.Fuente(NOMBRE_FUENTE, "chat", 460, 620),
    ]
    colocaciones = disenos_escena.calcular(1600, 900, fuentes, DISENO_CON_CHAT)
    elementos = []
    for indice, colocacion in enumerate(colocaciones):
        tipo = ("browser_source" if colocacion["nombre"] == NOMBRE_FUENTE
                else "image_source")
        transformacion = {clave: valor for clave, valor in colocacion.items()
                          if clave not in ("nombre", "estado", "ancho", "alto")}
        if colocacion["nombre"] == "Juego":
            transformacion["positionX"] += desplazamiento
        elementos.append({
            "sourceName": colocacion["nombre"],
            "sceneItemIndex": 10 - indice,
            "inputKind": tipo,
            "sceneItemId": indice + 1,
            "sceneItemTransform": transformacion})
    return elementos


def _ronda(guardian, gestor, recordado=("Uno", DISENO), logger=None):
    with mock.patch.object(ultimo_diseno, "ultimo", return_value=recordado):
        guardian._ronda(logger or mock.Mock(), gestor)


def _aviso(escena="Escena"):
    return guardian_diseno._(guardian_diseno.FRASE_DISPUTA).format(
        escena=escena)


class TestMantenerDiseno(unittest.TestCase):

    def test_aplica_una_vez_y_no_repite_si_nada_cambio(self):
        gestor = GestorFalso([_elemento()])
        guardian = _guardian(gestor)
        _ronda(guardian, gestor)
        self.assertEqual(gestor.aplicaciones, 0)

        gestor.elementos_[0]["sceneItemTransform"]["positionX"] += 2
        _ronda(guardian, gestor)
        self.assertEqual(gestor.aplicaciones, 1)

        _ronda(guardian, gestor)
        self.assertEqual(gestor.aplicaciones, 1)

    def test_con_el_seguidor_encendido_el_recorte_no_cuenta(self):
        gestor = GestorFalso([_elemento("monitor_capture", cropLeft=4)])
        guardian = _guardian(gestor, seguir_ventana=lambda: True)
        _ronda(guardian, gestor)
        self.assertEqual(gestor.aplicaciones, 0)

    def test_con_el_seguidor_apagado_el_recorte_cuenta(self):
        gestor = GestorFalso([_elemento("monitor_capture", cropLeft=4)])
        guardian = _guardian(gestor, seguir_ventana=lambda: False)
        _ronda(guardian, gestor)
        self.assertEqual(gestor.aplicaciones, 1)

    def test_el_puerto_inyectado_llega_a_aplicar_diseno(self):
        gestor = GestorFalso(_elementos_con_chat())
        guardian = guardian_diseno.GuardianDiseno(
            crear_gestor=lambda: gestor, puerto=lambda: 9000)
        with mock.patch.object(
                ultimo_diseno, "ultimo",
                return_value=("Uno", DISENO_CON_CHAT)), \
                mock.patch.object(guardian_diseno.aplicar_diseno,
                                  "aplicar_diseno",
                                  return_value=([], [])) as aplicar:
            guardian._ronda(mock.Mock(), gestor)
        aplicar.assert_called_once()
        self.assertEqual(aplicar.call_args.args[4], 9000)


class TestNoHaceNada(unittest.TestCase):

    def test_p5_con_una_orden_en_marcha_se_saltea_sin_cerrar_ni_contar(self):
        gestor = GestorFalso([_elemento(positionX=9)])
        avisos = []
        guardian = _guardian(gestor, al_avisar=avisos.append)
        logger = mock.Mock()
        salida = []

        def _trabajar():
            try:
                _ronda(guardian, gestor, logger=logger)
                salida.append("ok")
            except Exception as error:
                salida.append(error)

        with orden_unica.tomar(orden_unica.DISENO):
            hilo = threading.Thread(target=_trabajar)
            hilo.start()
            hilo.join(5)
        self.assertEqual(salida, ["ok"])
        self.assertEqual(gestor.aplicaciones, 0)
        self.assertFalse(gestor.cerrado)
        self.assertEqual(guardian._intentos, {})
        self.assertEqual(avisos, [])
        logger.debug.assert_not_called()


    def test_sin_diseno_recordado(self):
        gestor = GestorFalso([_elemento()])
        guardian = _guardian(gestor)
        _ronda(guardian, gestor, recordado=None)
        self.assertEqual(gestor.aplicaciones, 0)

    def test_si_falta_una_fuente_del_diseno(self):
        gestor = GestorFalso([])
        guardian = _guardian(gestor)
        _ronda(guardian, gestor)
        self.assertEqual(gestor.aplicaciones, 0)

    def test_mientras_la_ventana_de_obs_esta_abierta(self):
        gestor = GestorFalso([_elemento(positionX=9)])
        gestor.conectado = False
        guardian = _guardian(gestor, ventana_abierta=lambda: True)
        _ronda(guardian, gestor)
        self.assertEqual(gestor.aplicaciones, 0)
        self.assertEqual(gestor.conexiones, 0)


class TestFallo(unittest.TestCase):

    def test_un_fallo_se_anota_y_no_anuncia(self):
        gestor = GestorFalso([_elemento()])
        gestor.falla = True
        guardian = _guardian(gestor)
        logger = mock.Mock()
        with mock.patch.object(ultimo_diseno, "ultimo",
                               return_value=("Uno", DISENO)):
            guardian._ronda(logger, gestor)
        logger.debug.assert_called()
        logger.warning.assert_not_called()
        logger.info.assert_not_called()
        self.assertTrue(gestor.cerrado)

    def test_detener_termina_el_hilo(self):
        gestor = GestorFalso([_elemento()])
        guardian = _guardian(gestor)
        self.addCleanup(guardian.detener)
        with mock.patch.object(guardian_diseno, "INTERVALO_GUARDIA", 0.01), \
                mock.patch.object(ultimo_diseno, "ultimo", return_value=None):
            guardian.iniciar()
            time.sleep(0.05)
            self.assertTrue(guardian._hilo.is_alive())
            guardian.detener()
        self.assertFalse(guardian._hilo.is_alive())

    def test_un_fallo_no_corta_el_hilo(self):
        gestor = GestorFalso([_elemento()])
        gestor.falla = True
        guardian = _guardian(gestor)
        self.addCleanup(guardian.detener)
        logger = mock.Mock()
        with mock.patch.object(guardian_diseno, "INTERVALO_GUARDIA", 0.01), \
                mock.patch.object(ultimo_diseno, "ultimo",
                                  return_value=("Uno", DISENO)), \
                mock.patch.object(guardian_diseno.diagnostico, "obtener_logger",
                                  return_value=logger):
            guardian.iniciar()
            time.sleep(0.05)
            vivo = guardian._hilo.is_alive()
            guardian.detener()
        self.assertTrue(vivo)
        logger.warning.assert_not_called()


class TestFreno(unittest.TestCase):

    def test_cuatro_rondas_en_30_segundos_frenan_y_avisan_una_vez(self):
        gestor = GestorFalso([_elemento()])
        reloj = RelojFalso()
        avisos = []
        logger = mock.Mock()
        guardian = _guardian(gestor, al_avisar=avisos.append, reloj=reloj)

        for _indice in range(4):
            _mover(gestor)
            _ronda(guardian, gestor, logger=logger)
            reloj.avanzar(1)

        self.assertEqual(gestor.aplicaciones, 3)
        self.assertEqual(avisos, [_aviso()])
        logger.info.assert_called_once()
        _formato, escena, veces = logger.info.call_args.args[:3]
        self.assertEqual(escena, "Escena")
        self.assertEqual(veces, 4)

        _mover(gestor)
        _ronda(guardian, gestor, logger=logger)
        reloj.avanzar(1)

        self.assertEqual(gestor.aplicaciones, 3)
        self.assertEqual(avisos, [_aviso()])
        logger.info.assert_called_once()

    def test_rondas_espaciadas_11_segundos_nunca_frenan(self):
        gestor = GestorFalso([_elemento()])
        reloj = RelojFalso()
        avisos = []
        guardian = _guardian(gestor, al_avisar=avisos.append, reloj=reloj)

        for _indice in range(4):
            _mover(gestor)
            _ronda(guardian, gestor)
            reloj.avanzar(11)

        self.assertEqual(gestor.aplicaciones, 4)
        self.assertEqual(avisos, [])

    def test_al_cambiar_la_marca_vuelve_a_aplicar(self):
        gestor = GestorFalso([_elemento()])
        reloj = RelojFalso()
        marco = [None]
        guardian = _guardian(gestor, al_avisar=lambda frase: None,
                             reloj=reloj)

        with mock.patch.object(ultimo_diseno, "marca",
                               side_effect=lambda escena: marco[0]):
            for _indice in range(4):
                _mover(gestor)
                _ronda(guardian, gestor)
                reloj.avanzar(1)
            self.assertEqual(gestor.aplicaciones, 3)

            marco[0] = 123.0
            _mover(gestor)
            _ronda(guardian, gestor)

        self.assertEqual(gestor.aplicaciones, 4)

    def test_otra_escena_no_frenada_sigue_aplicando(self):
        gestor = GestorFalso([_elemento()])
        reloj = RelojFalso()
        guardian = _guardian(gestor, al_avisar=lambda frase: None,
                             reloj=reloj)

        for _indice in range(4):
            _mover(gestor)
            _ronda(guardian, gestor)
            reloj.avanzar(1)
        self.assertEqual(gestor.aplicaciones, 3)

        gestor.escena = "Otra"
        _mover(gestor)
        _ronda(guardian, gestor)

        self.assertEqual(gestor.aplicaciones, 4)


class TestArranque(unittest.TestCase):

    def _frame(self, config, guardian=None):
        return SimpleNamespace(
            _config={"estado_toggles": set(), **config},
            _obs_vigilante=None,
            _seguidor_ventana=None,
            _guardian_diseno=guardian,
        )

    def test_encender_la_casilla_arranca_el_guardian(self):
        from guyrapu.ui import gui_vigilancia_obs

        with mock.patch.object(
                gui_vigilancia_obs.guardian_diseno, "GuardianDiseno") as clase, \
                mock.patch.object(
                    gui_vigilancia_obs.chat_en_video, "puerto_del_panel",
                    return_value=9123) as puerto:
            frame = self._frame({"mantener_diseno": True})
            gui_vigilancia_obs.actualizar(frame)
            inyectado = clase.call_args.kwargs["puerto"]()

        clase.return_value.iniciar.assert_called_once_with()
        self.assertIs(frame._guardian_diseno, clase.return_value)
        self.assertEqual(inyectado, 9123)
        puerto.assert_called_once_with(frame._config)

    def test_el_guardian_avisa_por_la_interfaz_con_el_sonido_aviso(self):
        from guyrapu.ui import gui_vigilancia_obs

        frame = self._frame({"mantener_diseno": True})
        with mock.patch.object(
                gui_vigilancia_obs.guardian_diseno.GuardianDiseno, "iniciar"), \
                mock.patch.object(
                    gui_vigilancia_obs, "anunciar_con_sonido") as anunciar:
            gui_vigilancia_obs.actualizar(frame)
            frame._guardian_diseno._al_avisar("Frase de prueba")

        anunciar.assert_called_once_with("Frase de prueba", "aviso")

    def test_apagar_la_casilla_detiene_el_guardian(self):
        from guyrapu.ui import gui_vigilancia_obs

        guardian = mock.Mock()
        frame = self._frame({"mantener_diseno": False}, guardian=guardian)

        gui_vigilancia_obs.actualizar(frame)

        guardian.detener.assert_called_once_with()
        self.assertIsNone(frame._guardian_diseno)

    def test_el_cierre_detiene_el_guardian(self):
        from guyrapu.ui import gui_cierre

        guardian = mock.Mock()
        frame = self._frame({}, guardian=guardian)

        gui_cierre.actualizar_vigilante_obs_cierre(frame)

        guardian.detener.assert_called_once_with()
        self.assertIsNone(frame._guardian_diseno)


if __name__ == "__main__":
    unittest.main()

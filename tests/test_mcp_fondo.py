# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las herramientas MCP del fondo de la cámara.

Sin ventanas: un OBS de mentira guarda los pedidos y responde como el de
verdad. La casilla de fuentes en vivo se escribe en el config.ini temporal,
como la lee la app.
"""

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from guyrapu.core.idioma import _
from guyrapu.mcp import atender
from guyrapu.mcp import fondo_mcp
from guyrapu.mcp import fuentes_mcp
from guyrapu.obs import (fondo_camara, formas_fondo, galeria_fondos,
                         obs_cliente, obs_panel)
from tests.png_prueba import png_plano
from tests.rutas_temporales import redirigir_rutas
from tests.test_fondo_camara import CAMARA, Doble as _DobleBase


class Doble(_DobleBase):
    """El OBS de prueba del fondo, con escena al aire y transmisión."""

    def __init__(self, escena="Escena", transmitiendo=False, **kwargs):
        kwargs.setdefault("captura_png", png_plano(4, 4, (10, 20, 30, 255)))
        super().__init__(**kwargs)
        self.escena = escena
        self.transmitiendo = transmitiendo
        self.conectado = True

    def conectar(self, parada=None):
        pass

    def cerrar(self):
        pass

    def fuera_de(self, escena, nombre):
        """Quita la fuente de esa escena, sin borrar su entrada de OBS."""
        self.escenas[escena] = [elemento for elemento in self.escenas[escena]
                                if elemento["sourceName"] != nombre]
        self._renumerar(escena)

    def pedir(self, tipo, datos=None, parada=None):
        datos = dict(datos or {})
        if tipo == "GetCurrentProgramScene":
            self.llamadas.append((tipo, datos))
            return {"responseData": {"currentProgramSceneName": self.escena}}
        if tipo == "GetStreamStatus":
            self.llamadas.append((tipo, datos))
            return {"responseData": {"outputActive": self.transmitiendo}}
        return super().pedir(tipo, datos, parada)


def _fabricante(doble):
    return lambda: obs_panel.GestorPanelObs(doble)


def _texto(partes):
    return partes[0]["text"]


def _json(partes):
    return json.loads(_texto(partes))


class Base(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self._redirigir = redirigir_rutas(Path(self._tmp.name))
        self._redirigir.__enter__()
        self.addCleanup(self._redirigir.__exit__, None, None, None)
        self.avisos = []
        carpeta = Path(self._tmp.name) / "fondos"
        carpeta.mkdir(parents=True)
        for fondo in galeria_fondos.FONDOS:
            (carpeta / fondo.archivo).write_bytes(b"fondo")

    def _config(self, fuentes_en_vivo):
        (Path(self._tmp.name) / "config.ini").write_text(
            "[mcp]\nfuentes_en_vivo = "
            + ("true" if fuentes_en_vivo else "false") + "\n",
            encoding="utf-8")

    def _contexto(self, cliente_ia=None):
        contexto = {"avisar": self.avisos.append}
        if cliente_ia is not None:
            contexto["client"] = cliente_ia
        return contexto

    def _leer(self, doble, camara=CAMARA):
        return fondo_mcp.leer(
            {"camera": camara}, self._contexto(), fabricante=_fabricante(doble))

    def _cambiar(self, doble, datos, cliente_ia=None):
        return fondo_mcp.cambiar(
            datos, self._contexto(cliente_ia), fabricante=_fabricante(doble))


class LeerTest(Base):

    def test_p1_dice_el_fondo_la_medida_las_formas_y_la_galeria(self):
        doble = Doble()
        fondo_camara.aplicar(doble, CAMARA, "quitar", None, "tela_verde", 30)
        datos = _json(self._leer(doble))
        self.assertEqual(datos["camera"], CAMARA)
        self.assertEqual(datos["background"]["mode"], "remove")
        self.assertEqual(datos["background"]["method"], "green")
        self.assertAlmostEqual(datos["background"]["intensity"], 30, delta=1)
        self.assertEqual(datos["background"]["file"], "")
        self.assertEqual(
            datos["measure"], fondo_camara.medir(doble, CAMARA)[1])
        self.assertEqual(datos["methods"], ["ai", "green", "nvidia"])
        self.assertEqual(
            [fondo["id"] for fondo in datos["gallery"]],
            [fondo.id for fondo in galeria_fondos.FONDOS])
        for fondo, fondo_datos in zip(galeria_fondos.FONDOS, datos["gallery"]):
            self.assertEqual(fondo_datos["mode"], fondo.modo)
            self.assertEqual(fondo_datos["name"], _(fondo.nombre))
            self.assertEqual(fondo_datos["description"], _(fondo.descripcion))

    def test_p1_una_camara_que_no_existe_se_rechaza(self):
        doble = Doble()
        with self.assertRaises(obs_cliente.ObsError) as error:
            self._leer(doble, "No existe")
        self.assertIn("No existe", str(error.exception))
        self.assertIn(CAMARA, str(error.exception))

    def test_las_herramientas_estan_declaradas_y_cableadas(self):
        herramientas = {entrada["name"]: entrada
                        for entrada in fondo_mcp.REGISTRO}
        self.assertIs(herramientas["camera_background_get"]["lectura"], True)
        self.assertIs(herramientas["camera_background_set"]["lectura"], False)
        self.assertIn("camera_background_get", atender.ATENDER)
        self.assertIn("camera_background_set", atender.ATENDER)


class CambiarTest(Base):

    def test_p2_cambia_la_imagen_y_trae_el_fondo_anterior(self):
        doble = Doble()
        fondo_camara.aplicar(doble, CAMARA, "quitar", None, "tela_verde", 30)
        datos = _json(self._cambiar(
            doble, {"camera": CAMARA, "gallery": "azul-de-noche",
                    "method": "green", "intensity": 40}))
        self.assertEqual(datos["previous"]["mode"], "remove")
        self.assertEqual(datos["previous"]["method"], "green")
        self.assertEqual(datos["background"]["mode"], "image")
        self.assertTrue(datos["background"]["file"].endswith(
            "azul-de-noche.png"))
        self.assertEqual(datos["measure"],
                         fondo_camara.medir(doble, CAMARA)[1])
        estado = fondo_camara.estado(doble, CAMARA)
        self.assertEqual(estado.modo, "imagen")
        self.assertTrue(estado.archivo.endswith("azul-de-noche.png"))

    def test_p2_la_galeria_por_identificador_pone_su_archivo_y_su_modo(self):
        doble = Doble()
        datos = _json(self._cambiar(
            doble, {"camera": CAMARA, "gallery": "aurora"}))
        elegido = galeria_fondos.fondo("aurora")
        self.assertEqual(datos["background"]["mode"], "video")
        self.assertEqual(
            datos["background"]["file"], str(galeria_fondos.ruta(elegido)))
        self.assertEqual(fondo_camara.estado(doble, CAMARA).modo, "video")

    def test_p2_sin_mode_conserva_el_actual_y_solo_cambia_la_intensidad(self):
        doble = Doble()
        fondo_camara.aplicar(doble, CAMARA, "quitar", None, "ia", 20)
        datos = _json(self._cambiar(
            doble, {"camera": CAMARA, "intensity": 80}))
        self.assertEqual(datos["previous"]["mode"], "remove")
        self.assertEqual(datos["background"]["mode"], "remove")
        self.assertAlmostEqual(datos["background"]["intensity"], 80, delta=1)

    def test_p2_quitar_el_fondo_dice_el_anterior(self):
        doble = Doble()
        fondo_camara.aplicar(doble, CAMARA, "imagen", self._archivo("fondo.png"),
                             "tela_verde", 50)
        datos = _json(self._cambiar(
            doble, {"camera": CAMARA, "mode": "none"}))
        self.assertEqual(datos["previous"]["mode"], "image")
        self.assertEqual(datos["background"]["mode"], "none")
        self.assertEqual(fondo_camara.estado(doble, CAMARA).modo, "ninguno")

    def test_p2_espera_a_que_obs_dibuje_antes_de_medir(self):
        doble = Doble()
        llamadas = []
        original = fondo_camara.estado

        def estado_tardio(cliente, camara):
            llamadas.append(camara)
            estado = original(cliente, camara)
            if len(llamadas) < 3:
                return fondo_camara.Estado("ninguno")
            return estado

        with mock.patch.object(fondo_camara, "estado", estado_tardio):
            datos = _json(self._cambiar(
                doble, {"camera": CAMARA, "mode": "remove",
                        "method": "ai"}))
        self.assertGreaterEqual(len(llamadas), 3)
        self.assertEqual(datos["background"]["mode"], "remove")

    def _archivo(self, nombre):
        ruta = Path(self._tmp.name) / nombre
        ruta.write_bytes(b"contenido")
        return str(ruta)


class EnVivoTest(Base):

    def test_p3_en_vivo_en_la_escena_al_aire_con_la_casilla_marcada_cambia(self):
        self._config(True)
        doble = Doble(transmitiendo=True)
        self._cambiar(doble, {"camera": CAMARA, "mode": "remove",
                              "method": "ai"})
        self.assertEqual(len(doble.pedidos("CreateSourceFilter")), 1)

    def test_p3_en_vivo_con_la_casilla_desmarcada_rechaza_con_el_mismo_motivo(self):
        self._config(False)
        doble = Doble(transmitiendo=True)
        with self.assertRaises(obs_cliente.ObsError) as error:
            self._cambiar(doble, {"camera": CAMARA, "mode": "remove",
                                  "method": "ai"})
        self.assertEqual(str(error.exception), fuentes_mcp.NO_EN_VIVO)
        self.assertEqual(doble.pedidos("CreateSourceFilter"), [])

    def test_p3_en_vivo_con_la_camara_fuera_de_la_escena_al_aire_cambia(self):
        self._config(False)
        doble = Doble(escenas=("Escena", "Otra"), transmitiendo=True)
        doble.fuera_de("Escena", CAMARA)
        self._cambiar(doble, {"camera": CAMARA, "mode": "remove",
                              "method": "ai"})
        self.assertEqual(len(doble.pedidos("CreateSourceFilter")), 1)


class SinFormasTest(Base):

    def test_p4_sin_formas_la_lectura_dice_que_falta_el_complemento(self):
        doble = Doble(kinds=())
        datos = _json(self._leer(doble))
        self.assertEqual(datos["methods"], [])
        self.assertEqual(datos["missing"], _(fondo_mcp.SIN_FORMA))
        self.assertIn("Guyrapu", datos["missing"])

    def test_p4_sin_formas_el_cambio_se_rechaza_sin_instalar_nada(self):
        doble = Doble(kinds=())
        with self.assertRaises(obs_cliente.ObsError) as error:
            self._cambiar(doble, {"camera": CAMARA, "mode": "remove",
                                  "method": "ai"})
        self.assertEqual(str(error.exception), fondo_mcp.SIN_FORMA)
        self.assertEqual(doble.pedidos("CreateSourceFilter"), [])

    def test_sin_formas_quitar_el_fondo_sigue_funcionando(self):
        doble = Doble(kinds=())
        self._cambiar(doble, {"camera": CAMARA, "mode": "none"})
        self.assertEqual(fondo_camara.estado(doble, CAMARA).modo, "ninguno")


class AvisoTest(Base):

    def test_p5_el_cambio_se_anuncia_con_el_nombre_de_la_aplicacion(self):
        doble = Doble()
        self._cambiar(doble, {"camera": CAMARA, "mode": "remove",
                              "method": "ai"}, cliente_ia="claude-code")
        self.assertEqual(
            self.avisos[-1],
            "Claude Code cambió el fondo de la cámara " + CAMARA + ".")


class RechazosTest(Base):

    def test_archivo_y_galeria_juntos_se_rechazan(self):
        doble = Doble()
        with self.assertRaises(obs_cliente.ObsError):
            self._cambiar(doble, {"camera": CAMARA,
                                  "file": "C:/fondo.png",
                                  "gallery": "aurora"})
        self.assertEqual(doble.pedidos("CreateInput"), [])

    def test_una_galeria_desconocida_se_rechaza(self):
        doble = Doble()
        with self.assertRaises(obs_cliente.ObsError):
            self._cambiar(doble, {"camera": CAMARA, "gallery": "no-existe"})

    def test_un_archivo_de_tipo_no_soportado_se_rechaza(self):
        doble = Doble()
        with self.assertRaises(obs_cliente.ObsError):
            self._cambiar(doble, {"camera": CAMARA, "file": "C:/notas.txt"})

    def test_el_modo_imagen_sin_archivo_se_rechaza(self):
        doble = Doble()
        with self.assertRaises(obs_cliente.ObsError):
            self._cambiar(doble, {"camera": CAMARA, "mode": "image"})

    def test_un_archivo_con_un_modo_que_no_lo_usa_se_rechaza(self):
        doble = Doble()
        ruta = self._archivo_png()
        with self.assertRaises(obs_cliente.ObsError):
            self._cambiar(doble, {"camera": CAMARA, "mode": "remove",
                                  "file": ruta})

    def test_sin_nada_que_cambiar_es_error_y_nombra_los_campos(self):
        doble = Doble()
        with self.assertRaises(obs_cliente.ObsError) as contexto:
            self._cambiar(doble, {"camera": CAMARA})
        texto = str(contexto.exception)
        self.assertTrue(texto.startswith("Nothing to change."))
        for campo in ("mode", "file", "gallery", "method", "intensity"):
            self.assertIn(campo, texto)

    def test_una_camara_que_no_existe_se_rechaza(self):
        doble = Doble()
        with self.assertRaises(obs_cliente.ObsError):
            self._cambiar(doble, {"camera": "No existe", "mode": "none"})

    def _archivo_png(self):
        ruta = Path(self._tmp.name) / "fondo.png"
        ruta.write_bytes(b"contenido")
        return str(ruta)


if __name__ == "__main__":
    unittest.main()

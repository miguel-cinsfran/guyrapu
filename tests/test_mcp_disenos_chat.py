# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la herramienta MCP que mira el diseño del chat en el vídeo.

Sin ventanas: un OBS de mentira guarda los pedidos y devuelve escenas,
estado de salida y captura. La vista previa del servidor se sustituye por un
registro de entradas y salidas.
"""

import base64
import contextlib
import json
import unittest
from unittest import mock

from guyrapu.core.idioma import _
from guyrapu.mcp import atender
from guyrapu.mcp import disenos_chat_mcp
from guyrapu.mcp import familias_mcp
from guyrapu.mcp import herramientas
from guyrapu.obs import disenos_chat
from guyrapu.obs import fuente_chat
from guyrapu.obs import obs_cliente
from guyrapu.obs import overlay_servidor
from tests.test_mcp_obs_lectura import _fabricante
from tests.test_obs_captura_ia import armar_bmp, dato_imagen
from tests.test_obs_panel import DobleObs, elemento

BLANCA = armar_bmp(16, 9, [(x, y) for y in range(9) for x in range(16)])


class Doble(DobleObs):
    """OBS de prueba con una lista de fuentes por escena y captura JPEG."""

    def __init__(self, *, escena="Juego", por_escena=None, transmitiendo=False,
                 grabando=False, jpeg=b"JPEG", falla_captura=False, **kwargs):
        self.por_escena = por_escena or {escena: []}
        kwargs.setdefault("entradas", [
            {"inputName": fuente_chat.NOMBRE_FUENTE,
             "inputKind": fuente_chat.TIPO_FUENTE},
            {"inputName": "Juego", "inputKind": "game_capture"},
        ])
        super().__init__(escena=escena, escenas=tuple(self.por_escena),
                         elementos=self.por_escena[escena], **kwargs)
        self.transmitiendo = transmitiendo
        self.grabando = grabando
        self.jpeg = jpeg
        self.falla_captura = falla_captura

    def pedir(self, tipo, datos=None, parada=None):
        datos = dict(datos or {})
        if tipo == "GetSceneItemList":
            self.llamadas.append((tipo, datos, parada))
            return {"responseData": {"sceneItems": list(
                self.por_escena.get(datos.get("sceneName"), ()))}}
        if tipo in ("GetStreamStatus", "GetRecordStatus"):
            self.llamadas.append((tipo, datos, parada))
            activo = self.transmitiendo if tipo == "GetStreamStatus" \
                else self.grabando
            return {"responseData": {"outputActive": activo}}
        if tipo == "GetSourceScreenshot":
            self.llamadas.append((tipo, datos, parada))
            if self.falla_captura:
                raise RuntimeError("la captura falló")
            formato = datos.get("imageFormat")
            imagen = self.jpeg if formato == "jpg" else BLANCA
            return {"responseData": {"imageData": dato_imagen(imagen, formato)}}
        return super().pedir(tipo, datos, parada)


class Base(unittest.TestCase):
    def setUp(self):
        self.vistos = []
        parches = (
            (overlay_servidor, "vista_previa", self._vista),
            (overlay_servidor, "esta_encendido",
             mock.Mock(return_value=True)),
            (overlay_servidor, "cuantos_miran", mock.Mock(return_value=1)),
            (overlay_servidor, "diseno_actual",
             mock.Mock(return_value="tarjetas")),
            (disenos_chat_mcp, "ESPERA_DIBUJO", 0),
        )
        for modulo, nombre, valor in parches:
            parche = mock.patch.object(modulo, nombre, valor)
            parche.start()
            self.addCleanup(parche.stop)

    @contextlib.contextmanager
    def _vista(self, clave, propios=None):
        self.vistos.append(("entra", clave))
        try:
            yield
        finally:
            self.vistos.append(("sale", None))

    def _llamar(self, doble, argumentos=None):
        return disenos_chat_mcp.previsualizar(
            argumentos or {}, {}, fabricante=_fabricante(doble))

    def _con_chat(self, **kwargs):
        return Doble(por_escena={"Juego": [
            elemento(1, fuente_chat.NOMBRE_FUENTE, 0)]}, **kwargs)


class TestRegistro(unittest.TestCase):
    def test_p1_la_herramienta_esta_al_final_y_va_en_el_hilo_de_trabajo(self):
        entrada = herramientas.buscar("chat_design_preview")
        self.assertIsNotNone(entrada)
        self.assertEqual([e["name"] for e in herramientas.REGISTRO][-1],
                         "chat_design_preview")
        self.assertIs(disenos_chat_mcp, familias_mcp.FAMILIAS[-1])
        self.assertIn("chat_design_preview", atender.ATENDER)
        self.assertIs(entrada["lectura"], False)
        self.assertEqual(herramientas.anotaciones(entrada),
                         {"readOnlyHint": False, "destructiveHint": False})
        self.assertEqual(entrada["hilo"], herramientas.HILO_TRABAJO)

    def test_p1_el_enum_es_el_registro_de_disenos_y_design_es_opcional(self):
        esquema = herramientas.buscar(
            "chat_design_preview")["input_schema"]
        propiedad = esquema["properties"]["design"]
        self.assertNotIn("enum", propiedad)
        self.assertIn("saved design", propiedad["description"])
        self.assertTrue(propiedad["description"].strip())
        self.assertIs(esquema["additionalProperties"], False)
        self.assertNotIn("design", esquema.get("required", ()))
        self.assertIsNone(atender._validar(esquema, {"design": "propio-7"}))

    def test_p8_la_descripcion_dice_que_muestra_y_cuando_se_rechaza(self):
        descripcion = herramientas.buscar(
            "chat_design_preview")["description"]
        self.assertIn("example chat messages", descripcion)
        self.assertIn("streaming or recording", descripcion)
        self.assertIn("settings_set", descripcion)
        self.assertIn("overlay.diseno_chat", descripcion)


class TestRespuesta(Base):
    def test_p2_trae_la_imagen_y_todo_el_json_de_los_disenos(self):
        partes = self._llamar(self._con_chat(), {"design": "burbujas"})
        self.assertEqual(partes[0]["mime"], "image/jpeg")
        self.assertEqual(base64.b64decode(partes[0]["image"]), b"JPEG")
        datos = json.loads(partes[1]["text"])
        self.assertEqual(datos["design"], "burbujas")
        self.assertEqual(datos["name"], _("Burbujas"))
        self.assertEqual(datos["description"],
                         _(disenos_chat.por_clave("burbujas").descripcion))
        self.assertEqual(datos["current"], "tarjetas")
        self.assertEqual(datos["scene"], "Juego")
        self.assertEqual([d["key"] for d in datos["designs"]],
                         list(disenos_chat.CLAVES))
        for diseno in disenos_chat.DISENOS:
            entrada = next(d for d in datos["designs"]
                           if d["key"] == diseno.clave)
            self.assertEqual(entrada["name"], _(diseno.nombre))
            self.assertEqual(entrada["description"], _(diseno.descripcion))
        self.assertIn("settings_set", datos["how_to_choose"])
        self.assertIn("overlay.diseno_chat", datos["how_to_choose"])

    def test_p2_sin_design_muestra_el_vigente_y_entra_y_sale_una_vez(self):
        datos = json.loads(self._llamar(self._con_chat())[1]["text"])
        self.assertEqual(datos["design"], "tarjetas")
        self.assertEqual(self.vistos,
                         [("entra", "tarjetas"), ("sale", None)])

    def test_p4_si_la_captura_falla_la_vista_previa_termina(self):
        doble = self._con_chat(falla_captura=True)
        with self.assertRaises(Exception):
            self._llamar(doble, {"design": "subtitulos"})
        self.assertEqual(self.vistos,
                         [("entra", "subtitulos"), ("sale", None)])

    def test_p7_no_cambia_el_diseno_vigente_ni_lo_guardado(self):
        with mock.patch.object(overlay_servidor, "cambiar_diseno") as cambiar, \
                mock.patch.object(overlay_servidor, "fijar_diseno") as fijar:
            self._llamar(self._con_chat(), {"design": "burbujas"})
        cambiar.assert_not_called()
        fijar.assert_not_called()

    def test_p7_la_vista_previa_acepta_y_lista_los_propios(self):
        import tempfile
        from guyrapu.core import rutas_escena
        from guyrapu.obs import disenos_chat_propios
        from tests.rutas_temporales import redirigir_rutas

        with tempfile.TemporaryDirectory() as tmp:
            with redirigir_rutas(tmp):
                clave, motivo = disenos_chat_propios.crear(
                    rutas_escena.disenos_chat_propios(), "Azul",
                    "Fondo azul", "tarjetas", {"radio": 20})
                self.assertEqual(motivo, "")
                datos = json.loads(
                    self._llamar(self._con_chat(),
                                 {"design": clave})[1]["text"])
        self.assertEqual(datos["design"], clave)
        self.assertEqual(datos["name"], "Azul")
        self.assertEqual(datos["description"], "Fondo azul")
        designs = [d["key"] for d in datos["designs"]]
        self.assertEqual(designs, list(disenos_chat.CLAVES) + [clave])
        propio = datos["designs"][-1]
        self.assertEqual(propio["name"], "Azul")
        self.assertEqual(propio["description"], "Fondo azul")
        self.assertEqual(self.vistos,
                         [("entra", clave), ("sale", None)])


class TestRechazos(Base):
    def _rechazado(self, doble, texto):
        with self.assertRaises(obs_cliente.ObsError) as contexto:
            self._llamar(doble)
        self.assertIn(texto, str(contexto.exception))
        self.assertEqual(self.vistos, [])

    def test_p5_servidor_apagado(self):
        with mock.patch.object(overlay_servidor, "esta_encendido",
                               return_value=False):
            self._rechazado(self._con_chat(), disenos_chat_mcp.SIN_SERVIDOR)

    def test_p5_sin_paginas_conectadas(self):
        with mock.patch.object(overlay_servidor, "cuantos_miran",
                               return_value=0):
            self._rechazado(self._con_chat(), disenos_chat_mcp.SIN_PAGINAS)

    def test_p5_transmitiendo_o_grabando(self):
        self._rechazado(self._con_chat(transmitiendo=True),
                        disenos_chat_mcp.EN_VIVO)
        self.vistos.clear()
        self._rechazado(self._con_chat(grabando=True),
                        disenos_chat_mcp.EN_VIVO)

    def test_p5_sin_escena_con_el_chat(self):
        doble = Doble(por_escena={"Juego": [
            elemento(1, "Juego", 0)]})
        self._rechazado(doble, disenos_chat_mcp.SIN_ESCENA)


class TestEscena(Base):
    def test_p6_la_escena_al_aire_si_tiene_el_chat(self):
        doble = Doble(escena="Juego", por_escena={
            "Juego": [elemento(1, fuente_chat.NOMBRE_FUENTE, 0)],
            "Chat": [elemento(1, fuente_chat.NOMBRE_FUENTE, 1)]})
        datos = json.loads(self._llamar(doble)[1]["text"])
        self.assertEqual(datos["scene"], "Juego")

    def test_p6_si_no_la_primera_escena_del_registro_que_lo_tiene(self):
        doble = Doble(escena="Juego", por_escena={
            "Juego": [elemento(1, "Juego", 0)],
            "Chat": [elemento(1, fuente_chat.NOMBRE_FUENTE, 0)],
            "Otra": [elemento(1, fuente_chat.NOMBRE_FUENTE, 0)]})
        datos = json.loads(self._llamar(doble)[1]["text"])
        self.assertEqual(datos["scene"], "Chat")
        capturas = [d for (tipo, d, _p) in doble.llamadas
                    if tipo == "GetSourceScreenshot"
                    and d.get("imageFormat") == "jpg"]
        self.assertEqual(capturas[0]["sourceName"], "Chat")


if __name__ == "__main__":
    unittest.main()

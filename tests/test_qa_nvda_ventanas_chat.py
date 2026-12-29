# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las entradas del carril para las ventanas del chat.

No abren ventanas: comprueban la tabla, la preparación, el estado con
mensajes inventados y la vuelta sin conexión.
"""

import unittest
from unittest import mock

from qa.nvda import preparaciones, recorrido, ventanas_app, ventanas_principal


NOMBRES = ("chat_buscar", "chat_participacion")


def _entrada(nombre):
    return next(entrada for entrada in ventanas_app.VENTANAS
                if entrada["nombre"] == nombre)


def _llamadas_de_mensajes():
    entrada = _entrada("chat_buscar")
    estado = entrada["preparar"][0]["nombre"]
    ventana = mock.Mock()
    ventana.conectar_chat_adicional.return_value = True
    with (
        mock.patch.object(ventanas_principal, "_sesion_falsa") as sesion,
        mock.patch.object(ventanas_principal, "instalar_dobles") as dobles,
        mock.patch.object(ventanas_principal, "_limpiar") as limpiar,
        mock.patch.object(ventanas_principal, "_poner_directo") as directo,
    ):
        ventanas_principal.ESTADOS[estado](ventana)
    sesion.assert_called_once_with(True)
    dobles.assert_called_once_with()
    limpiar.assert_called_once_with(ventana)
    directo.assert_called_once_with(ventana)
    ventana.conectar_chat_adicional.assert_called_once_with(
        f"https://www.tiktok.com/@{ventanas_principal.CUENTA_TIKTOK}/live")
    ventana.chat_vivo.volcar_ya.assert_called_once_with()
    ventana._actualizar_estado_online.assert_called_once_with()
    return [
        (llamada.args[0], llamada.args[1], llamada.args[2],
         llamada.kwargs.get("plataforma"))
        for llamada in ventana.agregar_mensaje_chat.call_args_list
    ]


class TestEntradasDeChat(unittest.TestCase):

    def test_la_tabla_tiene_las_dos_entradas_con_su_menu_titulo_y_primero(self):
        por_nombre = {entrada["nombre"]: entrada
                      for entrada in ventanas_app.VENTANAS}
        esperadas = {
            "chat_buscar": (
                "Chat > Buscar en el chat…", "Buscar en el chat",
                "Buscar en el chat"),
            "chat_participacion": (
                "Chat > Participación en el chat…",
                "Participación en el chat", "Ana (YouTube): 2 mensajes"),
        }
        for nombre, (menu, titulo, primero) in esperadas.items():
            with self.subTest(nombre=nombre):
                self.assertIn(nombre, por_nombre)
                entrada = por_nombre[nombre]
                self.assertEqual(entrada["menu"], menu)
                self.assertEqual(entrada["titulo"], titulo)
                self.assertEqual(entrada["primero"], primero)
        self.assertEqual(
            [entrada["nombre"] for entrada in ventanas_principal.VENTANAS[-2:]],
            list(NOMBRES))

    def test_la_validacion_acepta_la_preparacion_de_las_dos_entradas(self):
        for nombre in NOMBRES:
            with self.subTest(nombre=nombre):
                entrada = _entrada(nombre)
                self.assertEqual(entrada["preparar"][0]["clase"], "estado")
                self.assertEqual(entrada["deshacer"][0]["clase"], "estado")
                preparaciones.validar(entrada)

    def test_las_dos_salen_con_escape_y_vuelven_al_control_de_la_principal(self):
        for nombre in NOMBRES:
            with self.subTest(nombre=nombre):
                entrada = _entrada(nombre)
                accion = entrada["acciones"][-1]
                self.assertEqual(accion["gesto"], "escape")
                self.assertTrue(accion["cierra"])
                self.assertIn("Enlace del directo o vídeo", accion["espera"])
                self.assertIsNone(recorrido.ventana_a_cerrar(entrada))

    def test_las_dos_preparan_el_mismo_chat_y_lo_sueltan_por_igual(self):
        self.assertEqual(_entrada("chat_buscar")["preparar"],
                         _entrada("chat_participacion")["preparar"])
        self.assertEqual(_entrada("chat_buscar")["deshacer"],
                         _entrada("chat_participacion")["deshacer"])

    def test_el_estado_arma_un_chat_inventado_y_determinista(self):
        from qa.nvda import ventanas_chat

        primero = _llamadas_de_mensajes()
        segundo = _llamadas_de_mensajes()
        self.assertEqual(primero, segundo)
        autores = {autor for autor, _texto, _hora, _red in primero}
        self.assertEqual(len(autores), 3)
        self.assertLess(len(autores), len(primero))
        self.assertEqual({red for _autor, _texto, _hora, red in primero},
                         {"youtube", "tiktok"})
        self.assertEqual({hora for _autor, _texto, hora, _red in primero},
                         {ventanas_chat.HORA_MENSAJE})

    def test_deshacer_limpia_la_participacion_y_deja_la_principal_sin_conexion(self):
        for nombre in NOMBRES:
            with self.subTest(nombre=nombre):
                paso = _entrada(nombre)["deshacer"][0]
                ventana = mock.Mock()
                ventana.chat_vivo.participacion = mock.Mock()
                orden = []
                ventana.chat_vivo.participacion.limpiar.side_effect = (
                    lambda: orden.append("limpiar"))
                with mock.patch.object(
                        ventanas_principal, "_sin_conexion",
                        side_effect=lambda _ventana: orden.append(
                            "sin_conexion")) as sin:
                    ventanas_principal.ESTADOS[paso["nombre"]](ventana)
                sin.assert_called_once_with(ventana)
                self.assertEqual(orden, ["limpiar", "sin_conexion"])


if __name__ == "__main__":
    unittest.main()

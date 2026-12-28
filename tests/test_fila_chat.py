# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la fila dibujada del chat, sin wx."""

import unittest
from unittest import mock

from guyrapu.core.config import (
    TIPO_COMPARTIR, TIPO_COFRE, TIPO_ENTRADA, TIPO_ME_GUSTA, TIPO_MIEMBRO,
    TIPO_SEGUIR, TIPO_STICKER, TIPO_SUPERCHAT, TIPO_TEXTO,
)
from guyrapu.core.sonidos_eventos import (
    ROL_MIEMBRO, ROL_MODERADOR, ROL_PROPIETARIO, ROL_VERIFICADO,
)
from guyrapu.core.tipos_mensaje import (
    TIPO_BATALLA, TIPO_BATALLA_FIN, TIPO_ENCUESTA, TIPO_ENCUESTA_FIN,
    TIPO_META, VARIANTE_REGALO, VARIANTE_SUPERFANS,
)
from guyrapu.translation.proveedores.base import Traduccion
from guyrapu.ui import chat_vivo
from guyrapu.ui.chat_vivo import ControladorChat
from guyrapu.ui.fila_chat import fila_de
from guyrapu.ui.lista_chat import MensajeChat
from guyrapu.ui.skin import filas
from guyrapu.ui.skin.filas import Fila


def _registro(tipo=TIPO_TEXTO, autor="Ana", texto="hola",
              hora="12:00:07", monto="", rol="", plataforma="youtube"):
    return MensajeChat(plataforma=plataforma, autor=autor,
                       identificador="C", texto=texto, hora=hora, tipo=tipo,
                       monto=monto, rol=rol)


def _fila(registro, texto=None, con_plataforma=False):
    return fila_de(registro, registro.texto if texto is None else texto,
                   con_plataforma)


class TestFilaDe(unittest.TestCase):

    def test_mensaje_comun_sin_rol(self):
        self.assertEqual(
            _fila(_registro(texto="hola")),
            Fila("Ana", "hola", "12:00"))

    def test_mensaje_comun_con_rol_propietario(self):
        self.assertEqual(
            _fila(_registro(rol=ROL_PROPIETARIO)),
            Fila("Ana", "hola", "12:00", "shield-check", "acento",
                 "Propietario"))

    def test_mensaje_comun_con_rol_moderador(self):
        self.assertEqual(
            _fila(_registro(rol=ROL_MODERADOR)),
            Fila("Ana", "hola", "12:00", "shield", "acento", "Moderador"))

    def test_mensaje_comun_con_rol_verificado(self):
        self.assertEqual(
            _fila(_registro(rol=ROL_VERIFICADO)),
            Fila("Ana", "hola", "12:00", "check-circle", "", "Verificado"))

    def test_mensaje_comun_con_rol_miembro(self):
        self.assertEqual(
            _fila(_registro(rol=ROL_MIEMBRO)),
            Fila("Ana", "hola", "12:00", "star", "", "Miembro"))

    def test_superchat_con_monto(self):
        self.assertEqual(
            _fila(_registro(tipo=TIPO_SUPERCHAT, texto="gracias", monto="$5")),
            Fila("Ana", "gracias", "12:00", "coin", "dinero", "$5"))

    def test_superchat_sin_monto_es_mensaje_comun(self):
        self.assertEqual(
            _fila(_registro(tipo=TIPO_SUPERCHAT, texto="gracias", monto="")),
            Fila("Ana", "gracias", "12:00"))

    def test_sticker_con_monto(self):
        self.assertEqual(
            _fila(_registro(tipo=TIPO_STICKER, texto="lo que sea", monto="$5")),
            Fila("Ana", "Envió un sticker", "12:00", "coin", "dinero", "$5"))

    def test_sticker_sin_monto_es_mensaje_comun(self):
        self.assertEqual(
            _fila(_registro(tipo=TIPO_STICKER, texto="hola", monto="")),
            Fila("Ana", "hola", "12:00"))

    def test_miembro_nuevo(self):
        self.assertEqual(
            _fila(_registro(tipo=TIPO_MIEMBRO)),
            Fila("Ana", "", "12:00", "star", "miembro", "Miembro nuevo"))

    def test_suscripcion_de_regalo(self):
        self.assertEqual(
            _fila(_registro(tipo=TIPO_MIEMBRO, monto=VARIANTE_REGALO)),
            Fila("Ana", "", "12:00", "gift", "miembro",
                 "Suscripción de regalo"))

    def test_entrada_sola(self):
        self.assertEqual(
            _fila(_registro(tipo=TIPO_ENTRADA, monto="")),
            Fila("Ana", "Entró al directo", "12:00"))

    def test_entrada_agrupada(self):
        self.assertEqual(
            _fila(_registro(tipo=TIPO_ENTRADA, autor="Ana, Beto y Caro",
                            monto="3")),
            Fila("Ana, Beto y Caro", "Entraron al directo", "12:00"))

    def test_seguimiento(self):
        self.assertEqual(
            _fila(_registro(tipo=TIPO_SEGUIR)),
            Fila("Ana", "Sigue el canal", "12:00", "user-plus"))

    def test_compartido(self):
        self.assertEqual(
            _fila(_registro(tipo=TIPO_COMPARTIR)),
            Fila("Ana", "Compartió el directo", "12:00"))

    def test_cofre(self):
        self.assertEqual(
            _fila(_registro(tipo=TIPO_COFRE)),
            Fila("Ana", "Envió un cofre", "12:00", "gift"))

    def test_caja_de_superfans(self):
        self.assertEqual(
            _fila(_registro(tipo=TIPO_COFRE, monto=VARIANTE_SUPERFANS)),
            Fila("Ana", "Envió una caja de superfans", "12:00", "gift"))

    def test_me_gusta_uno(self):
        self.assertEqual(
            _fila(_registro(tipo=TIPO_ME_GUSTA, monto="1")),
            Fila("Ana", "Dio 1 me gusta", "12:00", "heart"))

    def test_me_gusta_varios(self):
        self.assertEqual(
            _fila(_registro(tipo=TIPO_ME_GUSTA, monto="7")),
            Fila("Ana", "Dio 7 me gusta", "12:00", "heart"))

    def test_me_gusta_sin_monto_cuenta_uno(self):
        self.assertEqual(
            _fila(_registro(tipo=TIPO_ME_GUSTA, monto="")),
            Fila("Ana", "Dio 1 me gusta", "12:00", "heart"))

    def test_avisos_sin_nombre_van_en_un_renglon(self):
        self.assertEqual(
            _fila(_registro(tipo=TIPO_SEGUIR, autor="")),
            Fila("Sigue el canal", "", "12:00", "user-plus"))

    def test_encuesta_meta_y_batalla_van_como_principal(self):
        for tipo in (TIPO_ENCUESTA, TIPO_ENCUESTA_FIN, TIPO_META,
                     TIPO_BATALLA, TIPO_BATALLA_FIN):
            with self.subTest(tipo=tipo):
                frase = f"Frase de {tipo}"
                self.assertEqual(
                    _fila(_registro(tipo=tipo, autor="", texto=frase)),
                    Fila(frase, "", "12:00"))

    def test_hora_sin_segundos_y_plataforma_con_varios_chats(self):
        registro = _registro(hora="20:15:09", plataforma="youtube")
        self.assertEqual(_fila(registro).derecha, "20:15")
        self.assertEqual(_fila(registro, con_plataforma=True).derecha,
                         "YouTube 20:15")
        self.assertEqual(
            _fila(_registro(hora="20:15:09", plataforma="tiktok"),
                  con_plataforma=True).derecha,
            "TikTok 20:15")


class _Lista:
    def __init__(self):
        self.filas = []
        self.seleccion = -1

    def GetCount(self):
        return len(self.filas)

    def GetString(self, indice):
        return self.filas[indice]

    def Append(self, texto):
        self.filas.append(texto)

    def Delete(self, indice):
        del self.filas[indice]

    def SetString(self, indice, texto):
        self.filas[indice] = texto

    def Clear(self):
        self.filas.clear()

    def SetSelection(self, indice):
        self.seleccion = indice

    def GetSelection(self):
        return self.seleccion


def _controlador(lista, maximo=500, config=None):
    return ControladorChat(
        lista, maximo, activo=lambda: True,
        autor_oculto=lambda autor: False,
        formatear=lambda autor, texto, hora, tipo, monto: (
            f"{autor}: {texto}, {hora}"),
        al_superchat=mock.Mock(), config=config)


class PedidoLista:
    def __init__(self):
        self.destino = "es"
        self.resultado = None
        self._callbacks = []

    def al_terminar(self, funcion):
        self._callbacks.append(funcion)

    def terminar(self, resultado):
        self.resultado = resultado
        for funcion in self._callbacks:
            funcion()


class TestFilaDibujada(unittest.TestCase):

    def test_al_nacer_queda_conectada_la_funcion_de_la_lista(self):
        lista = _Lista()
        control = _controlador(lista)
        self.assertEqual(filas.funcion(lista), control.fila_dibujada)

    def test_la_linea_de_vacio_devuelve_none(self):
        lista = _Lista()
        lista.Append("No hay mensajes en el chat.")
        control = _controlador(lista)
        self.assertIsNone(control.fila_dibujada(0))

    def test_la_traduccion_de_la_lista_se_ve_en_la_fila(self):
        config = {"traducir_chat": True, "traducir_que": "voz_lista",
                  "traducir_idioma_original": "completo"}
        control = _controlador(_Lista(), config=config)
        pedido = PedidoLista()
        registro = _registro(texto="hola")
        with mock.patch.object(chat_vivo._snd, "reproducir"):
            control._procesar(registro)
        self.assertEqual(control.fila_dibujada(0).detalle, "hola")
        pedido.resultado = Traduccion("HELLO", "en")
        with mock.patch.object(chat_vivo.wx, "CallAfter",
                               side_effect=lambda funcion, *args:
                               funcion(*args)):
            control._traduccion_lista(registro, pedido)
        self.assertEqual(control.fila_dibujada(0).detalle,
                         "HELLO (del inglés)")

    def test_despues_de_recortar_la_fila_sigue_siendo_la_de_su_mensaje(self):
        control = _controlador(_Lista(), maximo=2)
        with mock.patch.object(chat_vivo._snd, "reproducir"):
            for texto in ("uno", "dos", "tres"):
                control._procesar(_registro(texto=texto))
        self.assertEqual(control.fila_dibujada(0).detalle, "dos")
        self.assertEqual(control.fila_dibujada(1).detalle, "tres")
        self.assertIsNone(control.fila_dibujada(2))


if __name__ == "__main__":
    unittest.main()

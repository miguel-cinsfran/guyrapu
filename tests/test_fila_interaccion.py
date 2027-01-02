# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las filas dibujadas de las listas de Interacción, sin interfaz."""

import unittest

from guyrapu.interaction import (
    comandos, disparadores, metas, preguntas)
from guyrapu.obs import estilos_aviso
from guyrapu.ui import fila_interaccion
from guyrapu.ui.skin.filas import Fila
from tests.dobles import en_ingles


def _disparador(**cambios):
    datos = {"nombre": "regalo", "cuando": "evento",
             "evento": "superchat"}
    datos.update(cambios)
    return disparadores.Disparador(**datos)


def _meta(**cambios):
    datos = {"nombre": "Viaje", "que_cuenta": "me_gusta",
             "objetivo": 100}
    datos.update(cambios)
    return metas.Meta(**datos)


def _pregunta(**cambios):
    datos = {"id": 1, "plataforma": "youtube", "autor_id": "A",
             "autor": "Ana", "texto": "¿Cómo va el directo?",
             "instante": 1.0, "identidad": ("youtube", "A")}
    datos.update(cambios)
    return preguntas.Pregunta(**datos)


def _estilo(nombre, clave):
    return dict(estilos_aviso.FABRICA[0], nombre=nombre, clave=clave)


class TestComando(unittest.TestCase):

    def test_p1_p2_p3_con_todos_los_datos(self):
        comando = comandos.Comando(
            "grito", (), "Hola", medio="fuegos", destino="ambos",
            ubicacion="cualquiera", permiso="lista",
            nombres=("Ana", "Beto"), atajo=3, activo=False)
        self.assertEqual(
            fila_interaccion.comando(comando),
            Fila(
                "grito",
                "En cualquier parte del mensaje, en el vídeo y en el chat, "
                "con el medio fuegos, una lista de nombres: Ana, Beto",
                "Ctrl+Alt+Mayús+3", "", "", "Pausado"))

    def test_p1_p3_sin_los_datos_optativos(self):
        comando = comandos.Comando("discord", (), "Hola")
        self.assertEqual(
            fila_interaccion.comando(comando),
            Fila("!discord", "En el vídeo, todos", "", "", "", ""))


class TestDisparador(unittest.TestCase):

    def test_p1_p2_p3_con_minimo_regalo_y_pausa(self):
        disparador = _disparador(
            regalo="Lion", minimo=5, destino="chat", activo=False)
        self.assertEqual(
            fila_interaccion.disparador(disparador),
            Fila("regalo",
                 "Al recibir el regalo Lion desde 5, en el chat",
                 "", "", "", "Pausado"))

    def test_p1_sin_los_datos_optativos(self):
        disparador = disparadores.Disparador(
            "Aplausos", evento="cofre", destino="video")
        self.assertEqual(
            fila_interaccion.disparador(disparador),
            Fila("Aplausos", "Al recibir Cofres, en el vídeo",
                 "", "", "", ""))


class TestMensaje(unittest.TestCase):

    def test_p1_p2_p3_con_nombre_intervalo_y_texto_de_varias_lineas(self):
        mensaje = {"nombre": "Saludo",
                   "texto": "Hola,\nseguidores del canal",
                   "minutos_min": 10, "minutos_max": 15,
                   "activo": False}
        self.assertEqual(
            fila_interaccion.mensaje(mensaje),
            Fila("Saludo", "Hola, seguidores del canal",
                 "entre 10 y 15 minutos", "", "", "Pausado"))

    def test_p1_p3_sin_nombre_y_con_un_solo_intervalo(self):
        mensaje = {"texto": "sígueme en redes", "minutos_min": 1,
                   "minutos_max": 1, "activo": True}
        self.assertEqual(
            fila_interaccion.mensaje(mensaje),
            Fila("sígueme en redes", "Sígueme en redes",
                 "cada 1 minuto", "", "", ""))


class TestEncuesta(unittest.TestCase):

    def test_p1_p3_con_opciones_y_duracion(self):
        encuesta = {"pregunta": "¿Qué pizza?",
                    "opciones": ["muzzarella", "napolitana"],
                    "segundos": 120}
        self.assertEqual(
            fila_interaccion.encuesta(encuesta),
            Fila("¿Qué pizza?", "Muzzarella, napolitana", "2 minutos"))

    def test_p1_p3_sin_opciones(self):
        encuesta = {"pregunta": "¿Seguimos?", "opciones": [],
                    "segundos": 45}
        self.assertEqual(
            fila_interaccion.encuesta(encuesta),
            Fila("¿Seguimos?", "", "45 segundos"))


class TestPregunta(unittest.TestCase):

    def test_p1_p3_con_autor_texto_y_plataforma(self):
        self.assertEqual(
            fila_interaccion.pregunta(_pregunta()),
            Fila("Ana", "¿Cómo va el directo?", "YouTube"))

    def test_p1_p3_con_plataforma_desconocida(self):
        self.assertEqual(
            fila_interaccion.pregunta(_pregunta(
                autor="Beto", plataforma="otra", texto="hola")),
            Fila("Beto", "Hola", "otra"))


class TestMeta(unittest.TestCase):

    def test_p1_p2_p3_con_objetivo_con_miles_y_pausa(self):
        self.assertEqual(
            fila_interaccion.meta(_meta(
                nombre="Mil seguidores", que_cuenta="seguidores",
                objetivo=1000, activa=False)),
            Fila("Mil seguidores", "Seguidores nuevos", "1.000",
                 "", "", "Pausado"))

    def test_p1_p3_sin_pausa_ni_miles(self):
        self.assertEqual(
            fila_interaccion.meta(_meta()),
            Fila("Viaje", "Me gusta", "100"))


class TestMedio(unittest.TestCase):

    def test_p1_p3_con_tipo_y_duracion(self):
        medio = {"nombre": "Risa", "tipo": "sonido", "duracion": 120,
                 "descripcion": "Una risa"}
        self.assertEqual(
            fila_interaccion.medio(medio),
            Fila("Risa", "Sonido", "2 minutos"))

    def test_p1_p3_sin_duracion(self):
        self.assertEqual(
            fila_interaccion.medio({"nombre": "Aplauso", "tipo": "imagen"}),
            Fila("Aplauso", "Imagen", ""))
        self.assertEqual(
            fila_interaccion.medio(
                {"nombre": "Risa", "tipo": "sonido", "duracion": 0}),
            Fila("Risa", "Sonido", ""))


class TestEstilo(unittest.TestCase):

    def test_p1_p3_un_estilo_propio_sin_predeterminados(self):
        estilo = _estilo("Mío", "mio")
        self.assertEqual(
            fila_interaccion.estilo(estilo, False, {}),
            Fila("Mío", "", "", "", "", ""))

    def test_p1_p2_p3_un_estilo_de_fabrica_con_predeterminados(self):
        estilo = next(e for e in estilos_aviso.FABRICA
                      if e["clave"] == "clasico")
        self.assertEqual(
            fila_interaccion.estilo(
                estilo, True, {"comando": estilo["clave"],
                               "encuesta": estilo["clave"]}),
            Fila("Clásico",
                 "Predeterminado de comandos y encuestas",
                 "", "", "", "De fábrica"))

    def test_p1_p3_un_estilo_propio_predeterminado(self):
        estilo = _estilo("Mío", "mio")
        self.assertEqual(
            fila_interaccion.estilo(estilo, False, {"comando": "mio"}),
            Fila("Mío", "Predeterminado de comandos", "", "", "", ""))

    def test_p9_todos_los_tipos_y_los_que_faltan(self):
        estilo = _estilo("Mío", "mio")
        todos = {tipo: "mio" for tipo, _nombre in estilos_aviso.TIPOS}
        self.assertEqual(
            fila_interaccion.tipos_predeterminados(estilo, todos),
            "todos los tipos")
        self.assertEqual(
            fila_interaccion.estilo(estilo, False, todos).detalle,
            "Predeterminado de todos los tipos")
        sin_meta = dict(todos)
        sin_meta["meta"] = ""
        self.assertEqual(
            fila_interaccion.tipos_predeterminados(estilo, sin_meta),
            "todos los tipos menos metas")
        sin_dos = dict(sin_meta)
        sin_dos["pregunta"] = ""
        self.assertEqual(
            fila_interaccion.tipos_predeterminados(estilo, sin_dos),
            "todos los tipos menos metas y preguntas")

    def test_p9_con_tres_o_mas_de_menos_sigue_la_lista_de_hoy(self):
        estilo = _estilo("Mío", "mio")
        resueltos = {
            "comando": "mio", "disparador": "mio", "mensaje": "mio",
            "encuesta": "", "meta": "", "pregunta": "",
        }
        self.assertEqual(
            fila_interaccion.tipos_predeterminados(estilo, resueltos),
            "comandos, alertas y mensajes automáticos")


class TestTextosEnIngles(unittest.TestCase):

    def test_p2_la_nota_de_pausado_se_traduce_en_las_cuatro_listas(self):
        with en_ingles():
            self.assertEqual(
                fila_interaccion.comando(
                    comandos.Comando("a", (), "x", activo=False)).nota,
                "Paused")
            self.assertEqual(
                fila_interaccion.disparador(
                    _disparador(activo=False)).nota, "Paused")
            self.assertEqual(
                fila_interaccion.mensaje(
                    {"nombre": "A", "texto": "x", "activo": False}).nota,
                "Paused")
            self.assertEqual(
                fila_interaccion.meta(_meta(activa=False)).nota,
                "Paused")

    def test_p2_la_nota_de_fabrica_se_traduce(self):
        with en_ingles():
            self.assertEqual(
                fila_interaccion.estilo(
                    estilos_aviso.FABRICA[0], True, {}).nota,
                "Factory")


if __name__ == "__main__":
    unittest.main()

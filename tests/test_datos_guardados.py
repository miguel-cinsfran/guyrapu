# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la lectura y escritura cuidadosa de los archivos guardados."""

import json
import tempfile
import unittest
from pathlib import Path

from guyrapu.capture import programados
from guyrapu.core import datos_guardados, idioma
from guyrapu.interaction import (
    comandos_guardados, disparadores_guardados, encuestas_guardadas,
    filtro_publico, medios_guardados, metas_guardadas)
from guyrapu.obs import estilos_aviso


GUARDADO_COMANDOS = """[
  {
    "nombre": "commands",
    "alias": [
      "comandos"
    ],
    "respuesta": "Comandos: {lista}.",
    "medio": "",
    "destino": "video",
    "permiso": "todos",
    "nombres": [],
    "espera_general": 5.0,
    "espera_persona": 30.0,
    "activo": true,
    "estilo": "",
    "segundos": 8,
    "especial": "lista",
    "en_lista": true,
    "ubicacion": "principio",
    "atajo": 0
  },
  {
    "nombre": "music",
    "alias": [
      "musica",
      "cancion"
    ],
    "respuesta": "{usuario} pidió {titulo}.",
    "medio": "",
    "destino": "video",
    "permiso": "todos",
    "nombres": [],
    "espera_general": 5.0,
    "espera_persona": 120.0,
    "activo": false,
    "estilo": "",
    "segundos": 8,
    "especial": "musica",
    "en_lista": true,
    "ubicacion": "principio",
    "atajo": 0
  },
  {
    "nombre": "saludo",
    "alias": [
      "hola",
      "hey"
    ],
    "respuesta": "123",
    "medio": "",
    "destino": "video",
    "permiso": "todos",
    "nombres": [
      "Ana",
      "Beto"
    ],
    "espera_general": 7.0,
    "espera_persona": 30.0,
    "activo": true,
    "estilo": "",
    "segundos": 12,
    "especial": "",
    "en_lista": false,
    "ubicacion": "principio",
    "atajo": 3
  }
]
"""

GUARDADO_DISPARADORES = """[
  {
    "nombre": "aplauso",
    "cuando": "evento",
    "evento": "superchat",
    "minimo": null,
    "regalo": "",
    "medio": "5",
    "destino": "video",
    "tarjeta": "7",
    "estilo": "",
    "segundos": 9,
    "permiso": "todos",
    "nombres": [
      "Ana",
      "Beto"
    ],
    "espera_general": 8.0,
    "espera_persona": 30.0,
    "activo": true,
    "avisar": false
  }
]
"""

GUARDADO_ENCUESTAS = """[
  {
    "pregunta": "123",
    "nombre": "123",
    "opciones": [
      "a",
      "None",
      "b",
      "5"
    ],
    "segundos": 120,
    "destino": "video",
    "estilo": "clasico",
    "avisar": true
  },
  {
    "pregunta": "Solo nombre",
    "nombre": "Solo nombre",
    "opciones": [
      "uno",
      "dos"
    ],
    "segundos": 60,
    "destino": "video",
    "estilo": "banda",
    "avisar": false
  }
]
"""

GUARDADO_METAS = """[
  {
    "nombre": "Meta",
    "que_cuenta": "me_gusta",
    "objetivo": 12,
    "estilo": "",
    "festejo": "7",
    "activa": true,
    "en_video": false,
    "avisar": false
  },
  {
    "nombre": "99",
    "que_cuenta": "me_gusta",
    "objetivo": 1,
    "estilo": "",
    "festejo": "",
    "activa": false,
    "en_video": true,
    "avisar": false
  }
]
"""

GUARDADO_MEDIOS = """[
  {
    "nombre": "risa",
    "descripcion": "123",
    "tipo": "sonido",
    "archivo": "risa.wav",
    "duracion": 0,
    "ganancia_db": null,
    "volumen": 200
  },
  {
    "nombre": "Logo",
    "descripcion": "",
    "tipo": "imagen",
    "archivo": "logo.png",
    "duracion": 0,
    "ganancia_db": -6.5,
    "volumen": 100
  }
]
"""

GUARDADO_FILTRO = """[
  "tonto",
  "None",
  "5",
  "mala palabra",
  "{'a': 1}"
]
"""

GUARDADO_PROGRAMADOS = """[
  {
    "nombre": "5",
    "texto": "5",
    "medio": "",
    "minutos_min": 5,
    "minutos_max": 10,
    "activo": true,
    "proximo": 12.5,
    "destino": "chat",
    "estilo": "",
    "segundos_pantalla": 3,
    "mensajes_entre": 100,
    "extra": "se conserva"
  },
  {
    "nombre": "Redes",
    "texto": "Hola",
    "medio": "",
    "minutos_min": 10,
    "minutos_max": 15,
    "activo": false,
    "proximo": 0.0,
    "destino": "ambos",
    "estilo": "",
    "segundos_pantalla": 60,
    "mensajes_entre": 0
  }
]
"""

GUARDADO_ESTILOS = """{
  "estilos": [
    {
      "clave": "mio",
      "nombre": "7",
      "fuente": "",
      "tamano": 6.5,
      "negrita": true,
      "color_texto": "#FFFFFF",
      "color_contorno": "#000000",
      "ancho_contorno": 3,
      "color_fondo": "#000000",
      "opacidad_fondo": 80,
      "alineacion": "izquierda",
      "zona": "automatica",
      "entrada": "suave",
      "salida": "fundido",
      "ms_entrada": 100,
      "ms_salida": 1000,
      "esquinas": "redondeadas",
      "sombra": false,
      "extra": "se conserva"
    }
  ],
  "por_tipo": {
    "comando": "mio",
    "disparador": "",
    "mensaje": "",
    "encuesta": "",
    "meta": "",
    "pregunta": ""
  }
}
"""


class TestCompatibilidad(unittest.TestCase):
    """Fija lo que cada archivo raro carga y vuelve a guardar."""

    def setUp(self):
        idioma.instalar("es")
        self.addCleanup(idioma._reiniciar)

    def _comprobar(self, base, nombre, datos, cargar, guardar,
                   esperado, guardado):
        ruta = base / f"{nombre}.json"
        ruta.write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
        self.assertEqual(cargar(ruta), esperado, nombre)
        guardar(ruta, esperado)
        self.assertEqual(ruta.read_text(encoding="utf-8"), guardado, nombre)

    def test_cada_modulo_carga_y_vuelve_a_guardar_igual(self):
        with tempfile.TemporaryDirectory() as temporal:
            base = Path(temporal)
            self._comprobar(
                base, "comandos", [
                    "no es un comando",
                    {
                        "nombre": "saludo", "alias": "hola, hey",
                        "respuesta": 123, "medio": None, "destino": "otro",
                        "permiso": "raro", "nombres": ["Ana", " Beto "],
                        "espera_general": "7", "espera_persona": "sí",
                        "activo": "sí", "estilo": None, "segundos": "12.9",
                        "especial": None, "en_lista": "no",
                        "ubicacion": "otra", "atajo": "3",
                        "campo_extra": "se descarta",
                    },
                ],
                comandos_guardados.cargar, comandos_guardados.guardar,
                [{
                    "nombre": "commands", "alias": ["comandos"],
                    "respuesta": "Comandos: {lista}.", "medio": "",
                    "destino": "video", "permiso": "todos", "nombres": [],
                    "espera_general": 5.0, "espera_persona": 30.0,
                    "activo": True, "estilo": "", "segundos": 8,
                    "especial": "lista", "en_lista": True,
                    "ubicacion": "principio", "atajo": 0,
                }, {
                    "nombre": "music", "alias": ["musica", "cancion"],
                    "respuesta": "{usuario} pidió {titulo}.", "medio": "",
                    "destino": "video", "permiso": "todos", "nombres": [],
                    "espera_general": 5.0, "espera_persona": 120.0,
                    "activo": False, "estilo": "", "segundos": 8,
                    "especial": "musica", "en_lista": True,
                    "ubicacion": "principio", "atajo": 0,
                }, {
                    "nombre": "saludo", "alias": ["hola", "hey"],
                    "respuesta": "123", "medio": "", "destino": "video",
                    "permiso": "todos", "nombres": ["Ana", "Beto"],
                    "espera_general": 7.0, "espera_persona": 30.0,
                    "activo": True, "estilo": "", "segundos": 12,
                    "especial": "", "en_lista": False,
                    "ubicacion": "principio", "atajo": 3,
                }],
                GUARDADO_COMANDOS)
            self._comprobar(
                base, "disparadores", [
                    "no es alerta",
                    {
                        "nombre": "aplauso", "cuando": "malo",
                        "evento": "superchat", "minimo": "sí",
                        "regalo": None, "medio": 5, "destino": "otro",
                        "tarjeta": 7, "estilo": None, "segundos": "9.8",
                        "permiso": "otro", "nombres": "Ana, Beto",
                        "espera_general": "8", "espera_persona": "no",
                        "activo": "sí", "avisar": "0", "extra": 1,
                    },
                ],
                disparadores_guardados.cargar,
                disparadores_guardados.guardar,
                [{
                    "nombre": "aplauso", "cuando": "evento",
                    "evento": "superchat", "minimo": None, "regalo": "",
                    "medio": "5", "destino": "video", "tarjeta": "7",
                    "estilo": "", "segundos": 9, "permiso": "todos",
                    "nombres": ["Ana", "Beto"], "espera_general": 8.0,
                    "espera_persona": 30.0, "activo": True,
                    "avisar": False,
                }],
                GUARDADO_DISPARADORES)
            self._comprobar(
                base, "encuestas", [
                    "no es encuesta",
                    {
                        "pregunta": 123, "nombre": "Otro",
                        "opciones": [" a ", None, "b", 5],
                        "segundos": "0", "destino": "otro",
                        "estilo": None, "avisar": "sí", "extra": 1,
                    },
                    {
                        "nombre": "  Solo nombre  ",
                        "opciones": "uno\ndos\n", "segundos": "60.5",
                        "estilo": "  banda ", "avisar": "no",
                    },
                ],
                encuestas_guardadas.cargar, encuestas_guardadas.guardar,
                [{
                    "pregunta": "123", "nombre": "123",
                    "opciones": ["a", "None", "b", "5"], "segundos": 120,
                    "destino": "video", "estilo": "clasico", "avisar": True,
                }, {
                    "pregunta": "Solo nombre", "nombre": "Solo nombre",
                    "opciones": ["uno", "dos"], "segundos": 60,
                    "destino": "video", "estilo": "banda", "avisar": False,
                }],
                GUARDADO_ENCUESTAS)
            self._comprobar(
                base, "metas", [
                    "no es meta",
                    {
                        "nombre": "Meta", "que_cuenta": "otro",
                        "objetivo": "12.9", "estilo": None, "festejo": 7,
                        "activa": "sí", "en_video": "0", "avisar": None,
                        "extra": 1,
                    },
                    {
                        "nombre": 99, "objetivo": "0", "activa": "no",
                        "en_video": "true", "avisar": "verdad",
                    },
                ],
                metas_guardadas.cargar, metas_guardadas.guardar,
                [{
                    "nombre": "Meta", "que_cuenta": "me_gusta",
                    "objetivo": 12, "estilo": "", "festejo": "7",
                    "activa": True, "en_video": False, "avisar": False,
                }, {
                    "nombre": "99", "que_cuenta": "me_gusta", "objetivo": 1,
                    "estilo": "", "festejo": "", "activa": False,
                    "en_video": True, "avisar": False,
                }],
                GUARDADO_METAS)
            self._comprobar(
                base, "medios", [
                    "no es medio",
                    {
                        "nombre": None, "descripcion": 123, "tipo": None,
                        "archivo": "sub/risa.wav", "duracion": "-5.9",
                        "ganancia_db": "sí", "volumen": "250", "extra": 1,
                    },
                    {
                        "nombre": "  Logo  ", "descripcion": None,
                        "tipo": "raro", "archivo": "ruta/logo.png",
                        "duracion": "abc", "ganancia_db": " -6.5 ",
                        "volumen": "sí",
                    },
                ],
                medios_guardados.cargar, medios_guardados.guardar,
                [{
                    "nombre": "risa", "descripcion": "123",
                    "tipo": "sonido", "archivo": "risa.wav", "duracion": 0,
                    "ganancia_db": None, "volumen": 200,
                }, {
                    "nombre": "Logo", "descripcion": "",
                    "tipo": "imagen", "archivo": "logo.png", "duracion": 0,
                    "ganancia_db": -6.5, "volumen": 100,
                }],
                GUARDADO_MEDIOS)
            self._comprobar(
                base, "filtro",
                ["  tonto  ", None, 5, "", "mala palabra", {"a": 1}],
                filtro_publico.cargar, filtro_publico.guardar,
                ["tonto", "None", "5", "mala palabra", "{'a': 1}"],
                GUARDADO_FILTRO)
            self._comprobar(
                base, "programados", [
                    "no es mensaje",
                    {
                        "texto": 5, "medio": None, "minutos_min": "5.9",
                        "minutos_max": "sí", "activo": "sí",
                        "proximo": "12.5", "destino": "otro",
                        "estilo": None, "segundos_pantalla": "1",
                        "mensajes_entre": "500", "extra": "se conserva",
                    },
                    {
                        "nombre": "  Redes  ", "texto": "Hola",
                        "minutos_min": "10", "minutos_max": "15.0",
                        "activo": "no", "proximo": "0",
                        "destino": "ambos", "estilo": "",
                        "segundos_pantalla": "99", "mensajes_entre": "-2",
                    },
                ],
                programados.cargar, programados.guardar,
                [{
                    "nombre": "5", "texto": "5", "medio": "",
                    "minutos_min": 5, "minutos_max": 10, "activo": True,
                    "proximo": 12.5, "destino": "chat", "estilo": "",
                    "segundos_pantalla": 3, "mensajes_entre": 100,
                    "extra": "se conserva",
                }, {
                    "nombre": "Redes", "texto": "Hola", "medio": "",
                    "minutos_min": 10, "minutos_max": 15, "activo": False,
                    "proximo": 0.0, "destino": "ambos", "estilo": "",
                    "segundos_pantalla": 60, "mensajes_entre": 0,
                }],
                GUARDADO_PROGRAMADOS)
            ruta = base / "estilos.json"
            ruta.write_text(json.dumps({
                "estilos": [
                    "no es estilo",
                    {
                        "clave": "mio", "nombre": 7, "fuente": None,
                        "tamano": "6.5", "negrita": "sí",
                        "ancho_contorno": "3", "opacidad_fondo": "80",
                        "zona": "inventada", "entrada": "inventada",
                        "salida": "otra", "ms_entrada": "50",
                        "ms_salida": "5000", "extra": "se conserva",
                    },
                ],
                "por_tipo": {
                    "comando": "mio", "disparador": 5, "meta": None,
                    "otro": "x",
                },
            }, ensure_ascii=False), encoding="utf-8")
            estilos = estilos_aviso.cargar_estilos(ruta)
            por_tipo = estilos_aviso.cargar_por_tipo(ruta)
            self.assertEqual(estilos, [{
                "clave": "mio", "nombre": "7", "fuente": "",
                "tamano": 6.5, "negrita": True, "color_texto": "#FFFFFF",
                "color_contorno": "#000000", "ancho_contorno": 3,
                "color_fondo": "#000000", "opacidad_fondo": 80,
                "alineacion": "izquierda", "zona": "automatica",
                "entrada": "suave", "salida": "fundido",
                "ms_entrada": 100, "ms_salida": 1000,
                "esquinas": "redondeadas", "sombra": False,
                "extra": "se conserva",
            }])
            self.assertEqual(por_tipo, {
                "comando": "mio", "disparador": "", "mensaje": "",
                "encuesta": "", "meta": "", "pregunta": "",
            })
            estilos_aviso.guardar_estilos(ruta, estilos)
            self.assertEqual(ruta.read_text(encoding="utf-8"),
                             GUARDADO_ESTILOS)


class TestLeerLista(unittest.TestCase):

    def setUp(self):
        self.pieza = datos_guardados
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ruta = Path(self.tmp.name) / "datos.json"

    def test_archivo_ausente_da_lista_vacia(self):
        self.assertEqual(self.pieza.leer_lista(self.ruta), [])

    def test_archivo_roto_da_lista_vacia_y_se_registra(self):
        self.ruta.write_text('{"marca": "NO_DEBE_APARECER"', encoding="utf-8")
        with self.assertLogs(self.pieza.logger, level="WARNING") as registros:
            self.assertEqual(self.pieza.leer_lista(self.ruta), [])
        self.assertTrue(registros.output)
        self.assertNotIn("NO_DEBE_APARECER", "\n".join(registros.output))

    def test_un_json_que_no_es_lista_da_lista_vacia_y_se_registra(self):
        self.ruta.write_text('{"marca": "NO_DEBE_APARECER"}', encoding="utf-8")
        with self.assertLogs(self.pieza.logger, level="WARNING") as registros:
            self.assertEqual(self.pieza.leer_lista(self.ruta), [])
        self.assertTrue(registros.output)
        self.assertNotIn("NO_DEBE_APARECER", "\n".join(registros.output))

    def test_solo_conserva_los_diccionarios(self):
        self.ruta.write_text(
            '[{"a": 1}, "texto", 5, null, {"b": 2}]', encoding="utf-8")
        self.assertEqual(self.pieza.leer_lista(self.ruta),
                         [{"a": 1}, {"b": 2}])


class TestResguardo(unittest.TestCase):

    def setUp(self):
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.ruta = Path(temporal.name) / "comandos.json"
        self.copia = Path(temporal.name) / "comandos.json.roto"

    def test_guardar_despues_de_un_archivo_roto_no_pierde_lo_que_tenia(self):
        roto = '[{"nombre": "hola", "respuesta": "Buenas"},'
        self.ruta.write_text(roto, encoding="utf-8")
        with self.assertLogs("guyrapu", level="WARNING"):
            cargados = comandos_guardados.cargar(self.ruta)
        comandos_guardados.guardar(self.ruta, cargados)
        self.assertEqual(self.copia.read_text(encoding="utf-8"), roto)

    def test_los_estilos_rotos_tambien_dejan_su_copia(self):
        self.ruta.write_text('"otra cosa"', encoding="utf-8")
        with self.assertLogs("guyrapu", level="WARNING"):
            self.assertEqual(estilos_aviso.cargar_estilos(self.ruta), [])
        self.assertEqual(self.copia.read_text(encoding="utf-8"), '"otra cosa"')

    def test_un_archivo_que_falta_sano_o_vacio_no_deja_copia(self):
        datos_guardados.leer_lista(self.ruta)
        self.ruta.write_text("[]", encoding="utf-8")
        datos_guardados.leer_lista(self.ruta)
        self.ruta.write_text("", encoding="utf-8")
        with self.assertLogs("guyrapu", level="WARNING"):
            datos_guardados.leer_lista(self.ruta)
        self.assertFalse(self.copia.exists())

    def test_si_la_copia_no_se_puede_escribir_se_carga_igual(self):
        self.ruta.write_text("{", encoding="utf-8")
        self.copia.mkdir()
        with self.assertLogs("guyrapu", level="WARNING"):
            self.assertEqual(datos_guardados.leer_lista(self.ruta), [])


class TestValores(unittest.TestCase):

    def setUp(self):
        self.pieza = datos_guardados

    def test_texto_conserva_espacios_y_convierte_none_en_vacio(self):
        self.assertEqual(self.pieza.texto(None), "")
        self.assertEqual(self.pieza.texto(5), "5")
        self.assertEqual(self.pieza.texto("  a  "), "  a  ")

    def test_texto_limpio_quita_espacios_y_convierte_none_en_vacio(self):
        self.assertEqual(self.pieza.texto_limpio(None), "")
        self.assertEqual(self.pieza.texto_limpio(7), "7")
        self.assertEqual(self.pieza.texto_limpio("  a  "), "a")

    def test_si_o_no_acepta_textos_y_otros_valores(self):
        for valor in ("true", "1", "yes", "si", "sí", "on", " SÍ ",
                      True, 1, 5):
            with self.subTest(valor=valor):
                self.assertTrue(self.pieza.si_o_no(valor))
        for valor in ("false", "0", "no", "", None, False, 0, []):
            with self.subTest(valor=valor):
                self.assertFalse(self.pieza.si_o_no(valor))

    def test_numero_convierte_y_usa_su_reserva(self):
        self.assertEqual(self.pieza.numero("7", 5, int), 7)
        self.assertEqual(self.pieza.numero("7.9", 5, int), 7)
        self.assertEqual(self.pieza.numero(" 2.5 ", 0.0, float), 2.5)
        self.assertEqual(self.pieza.numero("no", 5, int), 5)
        self.assertEqual(self.pieza.numero(None, 5, int), 5)
        self.assertEqual(self.pieza.numero(True, 5, int), 1)

    def test_numero_rechaza_desbordes_y_no_finitos(self):
        for valor, defecto, tipo in (
                ("inf", 5, int), ("-inf", 5, int), ("1e400", 5, int),
                ("inf", 5.0, float), ("-inf", 5.0, float),
                ("nan", 5.0, float), (10 ** 400, 5, float)):
            with self.subTest(valor=valor, tipo=tipo):
                self.assertEqual(self.pieza.numero(valor, defecto, tipo),
                                 defecto)

    def test_elegido_quita_espacios_y_cae_a_su_reserva(self):
        self.assertEqual(
            self.pieza.elegido(" b ", ("a", "b"), "a"), "b")
        self.assertEqual(
            self.pieza.elegido(None, ("a", "b"), "a"), "a")
        self.assertEqual(
            self.pieza.elegido(5, ("5", "b"), "a"), "5")
        self.assertEqual(
            self.pieza.elegido("otro", ("a", "b"), "a"), "a")


class TestForzarTipos(unittest.TestCase):

    DEFECTOS = {
        "texto": "",
        "entero": 1,
        "decimal": 2.5,
        "activo": False,
        "meta": "clasico",
    }

    def setUp(self):
        self.pieza = datos_guardados

    def test_completa_los_faltantes_y_convierte_los_conocidos(self):
        datos = {
            "texto": 123,
            "entero": "7.9",
            "decimal": " 2.5 ",
            "activo": "sí",
            "meta": None,
            "extra": 9,
        }
        self.assertEqual(
            self.pieza.forzar_tipos(datos, self.DEFECTOS),
            {"texto": "123", "entero": 7, "decimal": 2.5, "activo": True,
             "meta": "", "extra": 9})
        self.assertEqual(datos["texto"], 123)

    def test_un_valor_que_no_sirve_o_desborda_usa_su_defecto(self):
        resultado = self.pieza.forzar_tipos({
            "texto": None,
            "entero": "no",
            "decimal": "inf",
            "activo": "no",
            "meta": 7,
        }, self.DEFECTOS)
        self.assertEqual(resultado, {
            "texto": "", "entero": 1, "decimal": 2.5, "activo": False,
            "meta": "7"})


class TestModulosUsanLaPieza(unittest.TestCase):

    def test_los_ocho_modulos_usan_la_pieza_y_no_conservan_las_copias(self):
        modulos = (
            comandos_guardados, disparadores_guardados, encuestas_guardadas,
            metas_guardadas, medios_guardados, filtro_publico, programados,
            estilos_aviso,
        )
        for modulo in modulos:
            with self.subTest(modulo=modulo.__name__):
                self.assertIs(
                    getattr(modulo, "datos_guardados", None), datos_guardados)
                for nombre in ("_a_bool", "_texto", "_numero", "_elegido"):
                    self.assertFalse(hasattr(modulo, nombre), nombre)


class TestRegistro(unittest.TestCase):

    def test_un_archivo_roto_o_que_no_es_lista_queda_en_el_registro(self):
        casos = (
            ("comandos", comandos_guardados.cargar,
             '{"marca": "NO_DEBE_APARECER"}'),
            ("disparadores", disparadores_guardados.cargar,
             '{"marca": "NO_DEBE_APARECER"}'),
            ("encuestas", encuestas_guardadas.cargar,
             '{"marca": "NO_DEBE_APARECER"}'),
            ("metas", metas_guardadas.cargar,
             '{"marca": "NO_DEBE_APARECER"}'),
            ("medios", medios_guardados.cargar,
             '{"marca": "NO_DEBE_APARECER"}'),
            ("filtro", filtro_publico.cargar,
             '{"marca": "NO_DEBE_APARECER"}'),
            ("programados", programados.cargar,
             '{"marca": "NO_DEBE_APARECER"}'),
            ("estilos", estilos_aviso.cargar_estilos,
             '"NO_DEBE_APARECER"'),
        )
        with tempfile.TemporaryDirectory() as temporal:
            base = Path(temporal)
            for nombre, cargar, no_lista in casos:
                for etiqueta, contenido in (
                        ("roto", '{"marca": "NO_DEBE_APARECER"'),
                        ("no_lista", no_lista)):
                    with self.subTest(modulo=nombre, caso=etiqueta):
                        ruta = base / f"{nombre}-{etiqueta}.json"
                        ruta.write_text(contenido, encoding="utf-8")
                        with self.assertLogs("guyrapu.archivos",
                                             level="WARNING") as registros:
                            cargar(ruta)
                        self.assertTrue(registros.output)
                        self.assertNotIn(
                            "NO_DEBE_APARECER", "\n".join(registros.output))


class TestDesborde(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ruta = Path(self.tmp.name) / "archivo.json"

    def _escribir(self, datos):
        self.ruta.write_text(json.dumps(datos), encoding="utf-8")

    def test_el_inf_en_una_espera_vale_su_reserva(self):
        self._escribir([{
            "nombre": "saludo", "espera_general": "inf",
            "espera_persona": "1e400",
        }])
        comandos = comandos_guardados.cargar(self.ruta)
        saludo = next(c for c in comandos if c["nombre"] == "saludo")
        self.assertEqual(saludo["espera_general"], 5.0)
        self.assertEqual(saludo["espera_persona"], 30.0)
        self._escribir([{
            "nombre": "aplauso", "espera_general": "inf",
            "espera_persona": "1e400",
        }])
        alerta = disparadores_guardados.cargar(self.ruta)[0]
        self.assertEqual(alerta["espera_general"], 5.0)
        self.assertEqual(alerta["espera_persona"], 30.0)

    def test_un_inf_en_segundos_o_atajo_no_corta_la_carga(self):
        self._escribir([{
            "nombre": "saludo", "segundos": "inf", "atajo": "inf",
        }])
        comandos = comandos_guardados.cargar(self.ruta)
        saludo = next(c for c in comandos if c["nombre"] == "saludo")
        self.assertEqual(saludo["segundos"], 8)
        self.assertEqual(saludo["atajo"], 0)
        self._escribir([{"nombre": "aplauso", "segundos": "inf"}])
        self.assertEqual(
            disparadores_guardados.cargar(self.ruta)[0]["segundos"], 8)


if __name__ == "__main__":
    unittest.main()

# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del catálogo de ajustes de config.ini.

No abre ventanas ni crea controles. La prueba que abre Preferencias vive en
`test_preferencias_tabla.py`.
"""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from guyrapu.core import ajustes_categorias
from guyrapu.core import catalogo_ajustes as cat
from guyrapu.core import categorias_preferencias
from guyrapu.core import config
from guyrapu.mcp import ajustes_mcp
from guyrapu.ui import gui_preferencias
from tests.rutas_temporales import redirigir_rutas


class TestCatalogo(unittest.TestCase):

    def test_una_entrada_por_fila_sin_repetir(self):
        self.assertEqual(len(cat.AJUSTES), 115)
        claves = [(a.seccion, a.clave) for a in cat.AJUSTES]
        self.assertEqual(len(claves), len(set(claves)))
        for entrada in cat.AJUSTES:
            with self.subTest(seccion=entrada.seccion, clave=entrada.clave):
                self.assertIn(entrada.tipo, (bool, int, float, str))
                if entrada.tipo in (int, float):
                    self.assertIsNotNone(entrada.minimo)
                    self.assertIsNotNone(entrada.maximo)
                if entrada.opciones is not None:
                    self.assertTrue(
                        all(isinstance(v, str) for v in entrada.opciones))

    def test_ajuste_busca_y_falla_si_no_esta(self):
        entrada = cat.ajuste("cola", "tamanio_maximo")
        self.assertEqual(entrada.en_memoria, "tamanio_maximo")
        with self.assertRaises(KeyError):
            cat.ajuste("cola", "no_existe")

    def test_avisos_esta_en_aplicaciones_de_ia_y_la_ia_no_lo_cambia(self):
        entrada = cat.ajuste("mcp", "avisos")
        self.assertEqual(entrada.categoria,
                         categorias_preferencias.APLICACIONES_DE_IA)
        self.assertEqual(entrada.opciones,
                         ("sonido_y_texto", "sonido", "ninguno"))
        self.assertEqual(entrada.tipo, str)
        contexto = {
            "leer_ajuste": lambda _entrada: "sonido_y_texto",
            "aplicar_ajuste": lambda _entrada, _texto: self.fail(
                "no debía aplicarse"),
            "preferencias_abiertas": lambda: False,
            "avisar": None,
            "config": lambda: {},
        }
        with self.assertRaises(ValueError):
            ajustes_mcp.cambiar(
                {"key": "mcp.avisos", "value": "sonido"}, contexto)

    def test_ventanas_no_es_una_opcion_ni_tiene_fila_en_preferencias(self):
        self.assertNotIn("ventanas",
                         {entrada.seccion for entrada in cat.AJUSTES})
        self.assertNotIn("ventanas", {
            seccion for _at, seccion, _clave, _mem, _tipo, _pf
            in gui_preferencias._OPCIONES_SIMPLES})

    def test_fuentes_en_vivo_esta_en_aplicaciones_de_ia_y_la_ia_no_lo_cambia(self):
        entrada = cat.ajuste("mcp", "fuentes_en_vivo")
        self.assertEqual(entrada.categoria,
                         categorias_preferencias.APLICACIONES_DE_IA)
        self.assertIs(entrada.tipo, bool)
        contexto = {
            "leer_ajuste": lambda _entrada: True,
            "aplicar_ajuste": lambda _entrada, _texto: self.fail(
                "no debía aplicarse"),
            "preferencias_abiertas": lambda: False,
            "avisar": None,
            "config": lambda: {},
        }
        with self.assertRaises(ValueError):
            ajustes_mcp.cambiar(
                {"key": "mcp.fuentes_en_vivo", "value": "false"}, contexto)


class TestModulosPorCategoria(unittest.TestCase):
    """Cada módulo declara una categoría y el catálogo los junta todos."""

    def test_cada_modulo_declara_solo_su_categoria(self):
        vistos = set()
        for modulo in ajustes_categorias.MODULOS:
            with self.subTest(modulo=modulo.__name__):
                categorias = {entrada.categoria for entrada in modulo.AJUSTES}
                self.assertEqual(len(categorias), 1)
                categoria = categorias.pop()
                self.assertNotIn(categoria, vistos)
                vistos.add(categoria)

    def test_el_catalogo_es_la_concatenacion_de_los_modulos(self):
        esperadas = tuple(
            entrada
            for modulo in ajustes_categorias.MODULOS
            for entrada in modulo.AJUSTES)
        self.assertEqual(cat.AJUSTES, esperadas)


class TestFabrica(unittest.TestCase):

    def test_fabrica_lee_de_config_predeterminada_y_convierte(self):
        entrada = cat.ajuste("cola", "tamanio_maximo")
        with mock.patch.object(
                cat.config_predeterminada, "obtener", return_value=" 7 ") as leer:
            self.assertEqual(cat.fabrica(entrada), 7)
        leer.assert_called_once_with("cola", "tamanio_maximo")
        casilla = cat.ajuste("reconexion", "reconectar")
        with mock.patch.object(
                cat.config_predeterminada, "obtener", return_value="false"):
            self.assertIs(cat.fabrica(casilla), False)

    def test_fabrica_usa_las_conversiones_especiales(self):
        self.assertEqual(cat.fabrica(cat.ajuste("musica", "repetir")), "no")
        self.assertEqual(cat.fabrica(cat.ajuste("musica", "decir")), "titulo")


class TestFilasDelCatalogo(unittest.TestCase):
    """La fila de Preferencias se arma con el catálogo, no se copia."""

    TABLAS = ("OPCIONES_GENERAL", "OPCIONES_MUSICA", "OPCIONES_LECTURA",
              "OPCIONES_EVENTOS", "OPCIONES_INTERFAZ", "OPCIONES_COLA",
              "OPCIONES_CONEXION", "OPCIONES_REPRODUCTOR")

    def test_fila_devuelve_la_tupla_de_seis_del_catalogo(self):
        entrada = cat.ajuste("ui", "tamanio_fuente_chat")
        self.assertEqual(
            cat.fila("sp_fuente", "ui", "tamanio_fuente_chat"),
            ("sp_fuente", "ui", "tamanio_fuente_chat", entrada.en_memoria,
             entrada.tipo, cat.fabrica(entrada)))

    def test_cada_fila_nombra_solo_el_control_la_seccion_y_la_clave(self):
        for nombre in self.TABLAS:
            for fila in getattr(gui_preferencias, nombre):
                with self.subTest(tabla=nombre, fila=fila):
                    self.assertEqual(len(fila), 3)
        for fila in gui_preferencias._FILAS_SIMPLES:
            with self.subTest(fila=fila):
                self.assertEqual(len(fila), 3)


class TestCatalogoContraTabla(unittest.TestCase):
    """Toda fila tiene su entrada; las que no son de una fila son de [voz]."""

    def test_cada_fila_tiene_su_entrada_y_solo_faltan_las_de_voz(self):
        filas = {(sec, clave) for _at, sec, clave, _mem, _tipo, _pf
                 in gui_preferencias._OPCIONES_SIMPLES}
        entradas = {(a.seccion, a.clave) for a in cat.AJUSTES}
        self.assertTrue(filas <= entradas)
        self.assertEqual(entradas - filas, {
            *{("transmision", clave) for clave in (
                "clips_chat", "clips_chat_espera", "seguir_ventana_activa",
                "mantener_diseno", "avisar_encuadre", "camara_invertir",
                "guia_timbre", "camara_atajos_globales",
                "escena_atajos_globales")},
            *{("voz", clave) for clave in (
                "motor", "voz", "velocidad_voz", "volumen", "tono",
                "motor_secundaria", "voz_secundaria",
                "velocidad_secundaria", "volumen_secundaria",
                "elevenlabs_tope", "elevenlabs_solo_importantes")},
            *{("musica", clave) for clave in (
                "pedidos_donde", "pedidos_duracion", "pedidos_persona",
                "pedidos_total", "pedidos_responder", "pedidos_bloquear")},
            *{("eventos", clave) for clave in (
                "superchat", "miembro", "entrada", "me_gusta", "seguir",
                "compartir", "cofre", "encuesta", "meta", "batalla",
                "comando")},
            ("transmision", "youtube_privacidad"),
            ("transmision", "youtube_latencia"),
            ("transmision", "youtube_categoria"),
            ("transmision", "youtube_ninos"),
            ("transmision", "youtube_dvr"),
            ("descargas", "enumerar"),
            ("ia", "proveedor"),
            ("ia", "modelo"),
            ("ia", "largo"),
            ("ia", "tiempo_espera"),
            ("ia", "solo_gratis"),
            ("ia", "decir_analizando")})

    def test_fila_coincide_con_la_entrada(self):
        entradas = {(a.seccion, a.clave): a for a in cat.AJUSTES}
        for atributo, seccion, clave, en_memoria, tipo, por_defecto \
                in gui_preferencias._OPCIONES_SIMPLES:
            with self.subTest(atributo=atributo):
                entrada = entradas[(seccion, clave)]
                self.assertEqual(entrada.en_memoria, en_memoria)
                self.assertIs(entrada.tipo, tipo)
                self.assertEqual(cat.fabrica(entrada), por_defecto)


class TestEscalaDeVolumen(unittest.TestCase):
    """El volumen se muestra entero y se guarda con dos decimales."""

    def test_el_texto_del_ini_vuelve_igual_tras_la_ida_y_la_vuelta(self):
        escalados = [a for a in cat.AJUSTES if a.escala is not None]
        self.assertEqual({(a.seccion, a.clave) for a in escalados},
                         {("voz", "volumen"), ("voz", "volumen_secundaria")})
        for entrada in escalados:
            for mostrado in (0, 5, 80, 100):
                with self.subTest(clave=entrada.clave, mostrado=mostrado):
                    texto = cat.texto_ini(entrada, mostrado)
                    memoria = cat.memoria_desde_ini(entrada, texto)
                    self.assertEqual(cat.texto_ini(
                        entrada,
                        cat.mostrado_desde_memoria(entrada, memoria)), texto)


class TestAcotadoEnLaCarga(unittest.TestCase):
    """El lector acota el número y descarta la opción que no existe."""

    def _cargar(self, valores):
        """Escribe un config.ini real en una carpeta temporal y lo carga."""
        secciones = {}
        for (seccion, clave), valor in valores.items():
            secciones.setdefault(seccion, []).append(f"{clave} = {valor}")
        texto = "\n".join(
            f"[{seccion}]\n" + "\n".join(pares)
            for seccion, pares in secciones.items()) + "\n"
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "config.ini").write_text(texto, encoding="utf-8")
            with redirigir_rutas(tmp):
                return config.cargar_configuracion()

    def _numericos(self):
        # [ia] lo lee ajustes_ia en cada uso, no config.cargar_configuracion.
        return [a for a in cat.AJUSTES if a.tipo is int and a.seccion != "ia"]

    def test_por_debajo_del_minimo_se_acota(self):
        valores = {(a.seccion, a.clave): str(a.minimo - 1)
                   for a in self._numericos()}
        cargada = self._cargar(valores)
        for entrada in self._numericos():
            with self.subTest(seccion=entrada.seccion, clave=entrada.clave):
                self.assertEqual(cat.mostrado_desde_memoria(
                    entrada, cargada[entrada.en_memoria]), entrada.minimo)

    def test_por_encima_del_maximo_se_acota(self):
        valores = {(a.seccion, a.clave): str(a.maximo + 1)
                   for a in self._numericos()}
        cargada = self._cargar(valores)
        for entrada in self._numericos():
            with self.subTest(seccion=entrada.seccion, clave=entrada.clave):
                self.assertEqual(cat.mostrado_desde_memoria(
                    entrada, cargada[entrada.en_memoria]), entrada.maximo)

    def test_opcion_desconocida_da_la_fabrica(self):
        # [mcp] y [ia] los leen config_mcp y ajustes_ia en cada uso, no
        # config.cargar_configuracion.
        con_opciones = [a for a in cat.AJUSTES
                        if a.opciones is not None
                        and a.seccion not in ("mcp", "ia")]
        valores = {(a.seccion, a.clave): "no_permitido"
                   for a in con_opciones}
        cargada = self._cargar(valores)
        for entrada in con_opciones:
            with self.subTest(seccion=entrada.seccion, clave=entrada.clave):
                self.assertEqual(cargada[entrada.en_memoria], cat.fabrica(entrada))


class TestAjustesDeGuyPorMcp(unittest.TestCase):
    """Los ajustes de Guy se leen y se cambian como los de Interfaz."""

    CLAVES = (
        "guy.mostrar", "guy.movimientos", "guy.sonidos", "guy.anunciar",
        "guy.ambiente", "guy.volumen_ambiente",
    )

    def _contexto(self, config):
        def leer(entrada):
            return config.get(entrada.en_memoria, cat.fabrica(entrada))

        def aplicar(entrada, texto):
            config[entrada.en_memoria] = cat.memoria_desde_ini(
                entrada, texto)

        return {
            "idioma": "es",
            "leer_ajuste": leer,
            "aplicar_ajuste": aplicar,
            "preferencias_abiertas": lambda: False,
            "avisar": None,
            "config": lambda: config,
        }

    def test_p9_estan_en_la_categoria_guy_y_se_cambian(self):
        import json
        from guyrapu.mcp import ajustes_mcp
        config = {}
        contexto = self._contexto(config)
        respuesta = json.loads(
            ajustes_mcp.listar({"category": "Guy"}, contexto)[0]["text"])
        grupos = respuesta["categories"]
        self.assertEqual([g["category"] for g in grupos], ["Guy"])
        self.assertEqual(
            tuple(a["key"] for a in grupos[0]["settings"]), self.CLAVES)
        valores = {
            "guy.mostrar": "false",
            "guy.movimientos": "al_tocar",
            "guy.sonidos": "ninguno",
            "guy.anunciar": "true",
            "guy.ambiente": "true",
            "guy.volumen_ambiente": "70",
        }
        for clave in self.CLAVES:
            with self.subTest(clave=clave):
                ajustes_mcp.cambiar(
                    {"key": clave, "value": valores[clave]}, contexto)
        self.assertIs(config["guy_mostrar"], False)
        self.assertEqual(config["guy_movimientos"], "al_tocar")
        self.assertEqual(config["guy_sonidos"], "ninguno")
        self.assertIs(config["guy_anunciar"], True)
        self.assertIs(config["guy_ambiente"], True)
        self.assertEqual(config["guy_volumen_ambiente"], 70)


if __name__ == "__main__":
    unittest.main()

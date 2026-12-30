# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la tabla de opciones simples de Preferencias.

La lista de 56 va literal en este módulo, no se lee de la tabla nueva:
así protege la tabla en vez de repetirla.
"""

import unittest
from unittest import mock

from guyrapu.ui import gui
from guyrapu.ui import gui_preferencias
from guyrapu.ui import preferencias_transmision
from guyrapu.ui.controles_declarados import _RANGO_EN_EL_ROTULO
from guyrapu.ui.preferencias_comun import nombre_de_etiqueta
from guyrapu.voice import motores
from guyrapu.core import catalogo_ajustes
from guyrapu.core import config_predeterminada as pred
from guyrapu.core import idioma
from guyrapu.core import musica_decir
from guyrapu.core.idioma import _
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import (
    app_de_prueba, armar_preferencias, destruir, pagina_por_titulo)
from pathlib import Path


# (atributo del control, sección, clave ini, clave en memoria, tipo).
OPCIONES_ESPERADAS = [
    ("rb_formato", "lectura", "formato_prefijo", "formato_prefijo", str),
    ("sp_fuente", "ui", "tamanio_fuente_chat", "tamanio_fuente_chat", int),
    ("chk_total_sc", "ui", "mostrar_total_superchats", "mostrar_total_superchats", bool),
    ("chk_guy_mostrar", "guy", "mostrar", "guy_mostrar", bool),
    ("cho_guy_movimientos", "guy", "movimientos", "guy_movimientos", str),
    ("cho_guy_sonidos", "guy", "sonidos", "guy_sonidos", str),
    ("chk_guy_anunciar", "guy", "anunciar", "guy_anunciar", bool),
    ("chk_guy_ambiente", "guy", "ambiente", "guy_ambiente", bool),
    ("sp_guy_volumen_ambiente", "guy", "volumen_ambiente", "guy_volumen_ambiente", int),
    ("chk_autoplay", "ui", "autoplay_reproductor", "autoplay_reproductor", bool),
    ("chk_solo_audio", "ui", "reproductor_solo_audio", "reproductor_solo_audio", bool),
    ("chk_metadatos", "ui", "mostrar_metadatos", "mostrar_metadatos", bool),
    ("chk_barra_menus", "ui", "barra_de_menus_fija", "barra_de_menus_fija", bool),
    ("chk_botones_rep", "ui", "mostrar_botones_reproductor", "mostrar_botones_reproductor", bool),
    ("sp_cache_video", "ui", "cache_video_mb", "cache_video_mb", int),
    ("cho_idioma", "ui", "idioma", "idioma", str),
    ("chk_avisos_cuadro", "ui", "avisos_cuadro", "avisos_cuadro", bool),
    ("chk_avisos_pantalla", "ui", "avisos_pantalla", "avisos_pantalla", bool),
    ("chk_emojis", "texto", "limpiar_emojis", "limpiar_emojis", bool),
    ("chk_urls", "texto", "eliminar_urls", "eliminar_urls", bool),
    ("chk_agrupar_entradas", "tiktok", "agrupar_entradas", "tiktok_agrupar_entradas", bool),
    ("sp_segundos_entradas", "tiktok", "segundos_entradas", "tiktok_segundos_entradas", int),
    ("chk_primera_entrada_al_momento", "tiktok", "primera_entrada_al_momento", "tiktok_primera_entrada_al_momento", bool),
    ("chk_agrupar_me_gusta", "tiktok", "agrupar_me_gusta", "tiktok_agrupar_me_gusta", bool),
    ("sp_segundos_me_gusta", "tiktok", "segundos_me_gusta", "tiktok_segundos_me_gusta", int),
    ("sp_long", "texto", "max_longitud_mensaje", "max_longitud_mensaje", int),
    ("cho_lectura_recientes", "lectura", "recientes", "lectura_recientes", str),
    ("chk_lectura_atajos_globales", "lectura", "atajos_globales", "lectura_atajos_globales", bool),
    ("rb_estrategia", "cola", "estrategia", "estrategia", str),
    ("sp_cola_maxima", "cola", "tamanio_maximo", "tamanio_maximo", int),
    ("sp_umbral_nombre", "cola", "umbral_solo_nombre", "umbral_solo_nombre", int),
    ("chk_reconectar", "reconexion", "reconectar", "reconectar", bool),
    ("sp_espera_reconexion", "reconexion", "espera_entre_intentos", "espera_entre_intentos", int),
    ("sp_max_intentos", "reconexion", "max_intentos", "max_intentos", int),
    ("chk_buscar_actualizaciones", "actualizaciones", "buscar_al_iniciar", "buscar_actualizaciones_al_iniciar", bool),
    ("chk_confirmar_salida", "ui", "confirmar_salida", "confirmar_salida", bool),
    ("chk_sonido_inicio", "ui", "sonido_inicio", "sonido_inicio", bool),
    ("chk_registro_detallado", "diagnostico", "registro_detallado", "registro_detallado", bool),
    ("sp_puerto_overlay", "overlay", "puerto", "overlay_puerto", int),
    ("cho_diseno_chat", "overlay", "diseno_chat", "overlay_diseno_chat", str),
    ("chk_avisar_sobrecarga", "transmision", "avisar_sobrecarga", "avisar_sobrecarga", bool),
    ("chk_titulo_estado_obs", "transmision", "titulo_estado_obs", "titulo_estado_obs", bool),
    ("chk_musica_aleatorio", "musica", "aleatorio", "musica_aleatorio", bool),
    ("chk_musica_repetir", "musica", "repetir", "musica_repetir", str),
    ("chk_musica_retomar", "musica", "retomar", "musica_retomar", bool),
    ("cho_musica_decir", "musica", "decir", "musica_decir", str),
    ("chk_musica_decir_pausa", "musica", "decir_pausa", "musica_decir_pausa", bool),
    ("sp_musica_volumen", "musica", "volumen", "musica_volumen", int),
    ("chk_musica_normalizar", "musica", "normalizar", "musica_normalizar", bool),
    ("chk_musica_preguntar_igualar", "musica", "preguntar_igualar", "musica_preguntar_igualar", bool),
    ("chk_musica_atajos_globales", "musica", "atajos_globales", "musica_atajos_globales", bool),
    ("cho_sonido_plataformas", "lectura", "sonido_plataformas", "sonido_plataformas", str),
    ("chk_decir_plataforma", "lectura", "decir_plataforma", "decir_plataforma", bool),
    ("chk_traducir", "lectura", "traducir_chat", "traducir_chat", bool),
    ("cho_traducir_que", "lectura", "traducir_que", "traducir_que", str),
    ("cho_traducir_idioma", "lectura", "traducir_idioma_original", "traducir_idioma_original", str),
    ("cho_traducir_destino", "lectura", "traducir_destino", "traducir_destino", str),
]

VALORES_SPIN = {
    "sp_fuente": 18,
    "sp_cache_video": 1500,
    "sp_long": 250,
    "sp_segundos_entradas": 37,
    "sp_segundos_me_gusta": 37,
    "sp_cola_maxima": 42,
    "sp_umbral_nombre": 7,
    "sp_espera_reconexion": 12,
    "sp_max_intentos": 3,
    "sp_puerto_overlay": 9000,
    "sp_musica_volumen": 80,
    "sp_guy_volumen_ambiente": 70,
}


def _esta_en_la_pagina(control, panel) -> bool:
    actual = control
    while actual is not None:
        if actual is panel:
            return True
        actual = actual.GetParent()
    return False


def _rotulo_del_control(control):
    """El texto de la casilla o el del rótulo que precede al control."""
    if isinstance(control, gui.wx.CheckBox):
        return control.GetLabel()
    if isinstance(control, gui.wx.RadioBox):
        return control.GetLabel()
    marco = getattr(control, "_marco_sizer", None)
    sizer = (getattr(control, "_marco_exterior", None)
             if marco is not None else control.GetContainingSizer())
    if sizer is not None:
        hermanos = sizer.GetChildren()
        for indice, elemento in enumerate(hermanos):
            if indice and (
                    (marco is not None and elemento.GetSizer() is marco)
                    or (marco is None
                        and elemento.GetWindow() is control)):
                anterior = hermanos[indice - 1].GetWindow()
                if isinstance(anterior, gui.wx.StaticText):
                    return anterior.GetLabel()
    return ""


def _rotulo_limpio(texto, entrada) -> str:
    """Aplica al rótulo las mismas limpiezas que ya usa la interfaz."""
    texto = nombre_de_etiqueta(texto)
    if entrada.minimo is not None and entrada.maximo is not None:
        # El rótulo ya viene formateado; el patrón de las plantillas espera
        # los nombres de los huecos, así que se pasan y se restauran.
        texto = texto.replace(str(entrada.minimo), "{minimo}", 1)
        texto = texto.replace(str(entrada.maximo), "{maximo}", 1)
        texto = _RANGO_EN_EL_ROTULO.sub("", texto)
        texto = texto.replace("{minimo}", str(entrada.minimo))
        texto = texto.replace("{maximo}", str(entrada.maximo))
    return " ".join(texto.split())


class TestTablaOpcionesSimples(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.ruta = Path.cwd()
        self.parche_ruta = redirigir_rutas(self.ruta)
        self.parche_ruta.__enter__()
        self.addCleanup(self.parche_ruta.__exit__, None, None, None)

    def _dialogo(self, config=None):
        with mock.patch.object(motores, "listar_voces", return_value=["Voz de prueba"]):
            dialogo = gui_preferencias.PreferenciasDialog(None, config or {})
        self.addCleanup(destruir, dialogo)
        return dialogo

    def _config_distinto(self):
        """Un valor por fila que no es su por defecto: lo contrario en las
        casillas y uno más en los contadores (todos dentro de su rango). En
        las listas, un valor válido distinto del de fábrica."""
        config = {}
        for _at, _sec, _clave, en_memoria, tipo, por_defecto in gui_preferencias._OPCIONES_SIMPLES:
            if tipo is bool:
                config[en_memoria] = not por_defecto
            elif tipo is str:
                config[en_memoria] = {"musica_decir": "artista",
                                      "lectura_recientes": "voz",
                                      "formato_prefijo": "mensaje_nombre",
                                      "estrategia": "todas",
                                      "idioma": "es",
                                      "sonido_plataformas": "siempre",
                                      "mcp_avisos": "sonido",
                                      "guy_movimientos": "al_tocar",
                                      "guy_sonidos": "al_tocar",
                                      "traducir_que": "solo_voz",
                                      "traducir_idioma_original": "abreviado",
                                      "traducir_destino": "en",
                                      "overlay_diseno_chat": "burbujas"}.get(
                                          en_memoria, "tema")
            else:
                config[en_memoria] = por_defecto + 1
        return config

    def test_tabla_tiene_66_filas_sin_repetir_y_cada_atributo_existe(self):
        tabla = gui_preferencias._OPCIONES_SIMPLES
        self.assertEqual(len(tabla), 66)
        atributos = [fila[0] for fila in tabla]
        self.assertEqual(len(set(atributos)), 66)
        dialogo = self._dialogo()
        for atributo in atributos:
            with self.subTest(atributo=atributo):
                self.assertIsNotNone(getattr(dialogo, atributo))

    def test_cada_control_muestra_el_valor_del_config(self):
        config = self._config_distinto()
        dialogo = self._dialogo(config)
        for _at, _sec, _clave, en_memoria, tipo, _por_defecto in gui_preferencias._OPCIONES_SIMPLES:
            with self.subTest(en_memoria=en_memoria):
                self.assertIs(type(config[en_memoria]), tipo)
                self.assertEqual(getattr(dialogo, _at).GetValue(), config[en_memoria])

    def test_config_vacio_muestra_el_por_defecto(self):
        dialogo = self._dialogo()
        for atributo, _sec, _clave, _en_memoria, tipo, por_defecto in gui_preferencias._OPCIONES_SIMPLES:
            with self.subTest(atributo=atributo):
                valor = getattr(dialogo, atributo).GetValue()
                self.assertIs(type(valor), tipo)
                self.assertEqual(valor, por_defecto)

    def test_valor_ilegible_usa_el_por_defecto(self):
        config = {en_memoria: "abc"
                  for _at, _sec, _clave, en_memoria, tipo, _pf
                  in gui_preferencias._OPCIONES_SIMPLES if tipo is int}
        dialogo = self._dialogo(config)
        for atributo, _sec, _clave, _en_memoria, tipo, por_defecto in gui_preferencias._OPCIONES_SIMPLES:
            if tipo is not int:
                continue
            with self.subTest(atributo=atributo):
                self.assertEqual(getattr(dialogo, atributo).GetValue(), por_defecto)

    def test_guardar_escribe_texto_y_memoria_con_tipo_exacto(self):
        dialogo = self._dialogo()
        esperados = {}
        for atributo, seccion, clave, en_memoria, tipo in OPCIONES_ESPERADAS:
            control = getattr(dialogo, atributo)
            if tipo is bool:
                control.SetValue(not control.GetValue())
                valor = control.GetValue()
                esperados[(seccion, clave)] = ("true" if valor else "false", en_memoria, valor)
            elif tipo is str:
                control.SetValue({"musica_decir": "artista",
                                  "lectura_recientes": "voz",
                                  "formato_prefijo": "mensaje_nombre",
                                  "estrategia": "todas",
                                  "idioma": "es",
                                  "guy_movimientos": "al_tocar",
                                  "guy_sonidos": "al_tocar",
                                  "traducir_que": "solo_voz",
                                  "traducir_idioma_original": "abreviado",
                                  "traducir_destino": "en",
                                  "overlay_diseno_chat": "burbujas"}.get(
                                      en_memoria, "tema"))
                valor = control.GetValue()
                esperados[(seccion, clave)] = (valor, en_memoria, valor)
            else:
                control.SetValue(VALORES_SPIN[atributo])
                valor = VALORES_SPIN[atributo]
                esperados[(seccion, clave)] = (str(valor), en_memoria, valor)
        with mock.patch.object(gui_preferencias.cfg, "guardar_opciones",
                               return_value=True) as guardar, \
                mock.patch.object(gui_preferencias.cfg, "guardar_opciones_descarga"), \
                mock.patch.object(gui_preferencias._snd, "reproducir"), \
                mock.patch.object(preferencias_transmision, "anunciar") as anunciar, \
                mock.patch.object(dialogo, "EndModal"):
            dialogo._on_guardar(None)
        self.assertEqual(guardar.call_count, 1)
        llamada = guardar.call_args.args[1]
        secciones = {seccion for seccion, _clave, _valor in llamada}
        self.assertIn("ia", secciones)
        anunciar.assert_not_called()
        escritos = {(seccion, clave): valor
                    for seccion, clave, valor in llamada}
        for (seccion, clave), (texto, en_memoria, valor) in esperados.items():
            with self.subTest(seccion=seccion, clave=clave):
                self.assertEqual(escritos.get((seccion, clave)), texto)
                self.assertIs(type(dialogo._config[en_memoria]), type(valor))
                self.assertEqual(dialogo._config[en_memoria], valor)

    def test_repetir_es_lista_desplegable_con_tres_opciones(self):
        dialogo = self._dialogo({"musica_repetir": "tema"})
        control = dialogo.chk_musica_repetir
        self.assertIsInstance(control, gui.wx.Choice)
        self.assertEqual(
            [control.GetString(i) for i in range(control.GetCount())],
            ["No", "Toda la cola", "Esta canción"])
        self.assertEqual(control.GetValue(), "tema")
        control.SetValue("todo")
        self.assertEqual(control.GetStringSelection(), "Toda la cola")

    def test_cada_atributo_existe_y_cada_clave_esta_en_fabrica(self):
        dialogo = self._dialogo()
        marca = object()
        for atributo, seccion, clave, _en_memoria, _tipo in OPCIONES_ESPERADAS:
            with self.subTest(atributo=atributo, clave=clave):
                self.assertTrue(hasattr(dialogo, atributo))
                self.assertIsNotNone(getattr(dialogo, atributo))
                self.assertIsNot(pred.obtener(seccion, clave, marca), marca)

    def test_cada_ajuste_muestra_su_rotulo_en_la_pagina_de_su_categoria(self):
        dialogo = self._dialogo()
        atributos = {(seccion, clave): atributo
                     for atributo, seccion, clave, *_resto
                     in gui_preferencias._OPCIONES_SIMPLES}
        for entrada in (e for e in catalogo_ajustes.AJUSTES if (e.seccion, e.clave) in atributos):
            with self.subTest(seccion=entrada.seccion, clave=entrada.clave):
                control = getattr(
                    dialogo, atributos[(entrada.seccion, entrada.clave)])
                pagina = pagina_por_titulo(dialogo, _(entrada.categoria))
                self.assertTrue(_esta_en_la_pagina(control, pagina))
                self.assertEqual(
                    _(entrada.rotulo),
                    _rotulo_limpio(_rotulo_del_control(control), entrada))


class TestIdiomaEnPreferencias(unittest.TestCase):
    """El selector de idioma de la página General.

    Abre ventanas.
    Con `en` en la config el control muestra «English» si hay catálogo,
    y guardar con «Idioma de Windows» escribe `idioma = windows` en [ui].
    """

    def setUp(self):
        self.app = app_de_prueba()
        self.ruta = Path.cwd()
        self.parche_ruta = redirigir_rutas(self.ruta)
        self.parche_ruta.__enter__()
        self.addCleanup(self.parche_ruta.__exit__, None, None, None)

    def _dialogo(self, config=None):
        with mock.patch.object(motores, "listar_voces", return_value=["Voz de prueba"]):
            dialogo = armar_preferencias(config or {}, "General")
        self.addCleanup(destruir, dialogo)
        return dialogo

    def test_con_idioma_en_muestra_english(self):
        with mock.patch.object(idioma, "codigos_con_catalogo",
                               return_value={"en"}):
            dialogo = self._dialogo({"idioma": "en"})
        self.assertEqual(dialogo.cho_idioma.GetValue(), "en")
        self.assertEqual(dialogo.cho_idioma.GetStringSelection(), "English")

    def test_abrir_no_anuncia_el_cambio_de_idioma(self):
        with mock.patch.object(idioma, "codigos_con_catalogo",
                               return_value={"en"}), \
                mock.patch("guyrapu.ui.preferencias_general.anunciar") as anunciar:
            self._dialogo({"idioma": "en"})
        anunciar.assert_not_called()

    def test_cambiar_idioma_no_anuncia_nada(self):
        with mock.patch.object(idioma, "codigos_con_catalogo",
                               return_value={"en"}):
            dialogo = self._dialogo({"idioma": "es"})
        dialogo.cho_idioma.SetSelection(2)
        evento = gui.wx.CommandEvent(gui.wx.wxEVT_CHOICE,
                                     dialogo.cho_idioma.GetId())
        evento.SetEventObject(dialogo.cho_idioma)
        evento.SetInt(2)
        with mock.patch("guyrapu.ui.preferencias_general.anunciar") as anunciar:
            dialogo.cho_idioma.GetEventHandler().ProcessEvent(evento)
        anunciar.assert_not_called()

    def test_guardar_windows_escribe_idioma_windows(self):
        with mock.patch.object(idioma, "codigos_con_catalogo",
                               return_value={"en"}):
            dialogo = self._dialogo({"idioma": "en"})
        self.assertEqual(dialogo.cho_idioma.GetValue(), "en")
        dialogo.cho_idioma.SetValue("windows")
        with mock.patch.object(gui_preferencias.cfg, "guardar_opciones",
                               return_value=True) as guardar, \
                mock.patch.object(gui_preferencias._snd, "reproducir"), \
                mock.patch.object(preferencias_transmision, "anunciar"), \
                mock.patch.object(dialogo, "EndModal"):
            dialogo._on_guardar(None)
        escritos = {(seccion, clave): valor
                    for seccion, clave, valor in guardar.call_args.args[1]}
        self.assertEqual(escritos.get(("ui", "idioma")), "windows")
        self.assertEqual(dialogo._config["idioma"], "windows")


class TestPorDefectoContraFabrica(unittest.TestCase):
    """Sin ventanas: no crea wx.App ni diálogo. Compara el `por_defecto` de cada
    fila con el valor de fábrica de `config_predeterminada`, convertido al tipo
    de la fila, para que no se vuelvan a separar."""

    @staticmethod
    def _convertir(tipo, texto, clave=""):
        # «false» es False: no usar bool() sobre el texto, que daría True.
        if tipo is bool:
            return str(texto).strip().lower() in ("true", "yes", "1", "on")
        if tipo is str:
            if clave == "decir":
                return musica_decir.normalizar(texto)
            if clave == "recientes":
                return (texto if texto in ("lector", "voz") else "lector")
            if clave in ("movimientos", "sonidos"):
                return (texto if texto in ("todo", "al_tocar", "ninguno")
                        else "todo")
            if clave == "idioma":
                return texto
            if clave == "avisos":
                return texto
            if clave == "sonido_plataformas":
                return texto if texto in ("varios", "siempre", "nunca") else "varios"
            if clave in ("traducir_que", "traducir_idioma_original",
                         "traducir_destino", "diseno_chat",
                         "formato_prefijo", "estrategia"):
                return texto
            if clave in ("superchat", "miembro", "entrada", "me_gusta",
                         "seguir", "compartir", "cofre", "encuesta",
                         "meta", "batalla", "comando"):
                return texto
            return gui_preferencias.cfg.normalizar_repetir(texto)
        return tipo(texto)

    def test_por_defecto_coincide_con_el_de_fabrica(self):
        marca = object()
        bool_en_falso = False
        for atributo, seccion, clave, _en_memoria, tipo, por_defecto \
                in gui_preferencias._OPCIONES_SIMPLES:
            with self.subTest(atributo=atributo, seccion=seccion, clave=clave):
                texto = pred.obtener(seccion, clave, marca)
                self.assertIsNot(texto, marca,
                                 f"sin valor de fábrica para {seccion}/{clave}")
                self.assertEqual(por_defecto, self._convertir(tipo, texto, clave))
            if tipo is bool and por_defecto is False:
                bool_en_falso = True
        # Cubre al menos una casilla cuyo valor de fábrica es «false».
        self.assertTrue(bool_en_falso)


class TestRangoYCatalogo(unittest.TestCase):
    """Los controles numéricos usan el rango del catálogo y las listas, sus
    opciones. Abre ventanas, como el resto del módulo."""

    def setUp(self):
        self.app = app_de_prueba()
        self.ruta = Path.cwd()
        self.parche_ruta = redirigir_rutas(self.ruta)
        self.parche_ruta.__enter__()
        self.addCleanup(self.parche_ruta.__exit__, None, None, None)

    def _dialogo(self):
        with mock.patch.object(motores, "listar_voces", return_value=["Voz de prueba"]):
            dialogo = gui_preferencias.PreferenciasDialog(None, {})
        self.addCleanup(destruir, dialogo)
        return dialogo

    def test_controles_numericos_usan_el_rango_del_catalogo(self):
        dialogo = self._dialogo()
        for atributo, seccion, clave, _en_memoria, tipo, _por_defecto \
                in gui_preferencias._OPCIONES_SIMPLES:
            if tipo is not int:
                continue
            entrada = catalogo_ajustes.ajuste(seccion, clave)
            control = getattr(dialogo, atributo)
            with self.subTest(atributo=atributo):
                self.assertEqual(control.GetMin(), entrada.minimo)
                self.assertEqual(control.GetMax(), entrada.maximo)

    def test_listas_usan_las_opciones_del_catalogo(self):
        dialogo = self._dialogo()
        for atributo, seccion, clave, _en_memoria, _tipo, _por_defecto \
                in gui_preferencias._OPCIONES_SIMPLES:
            entrada = catalogo_ajustes.ajuste(seccion, clave)
            if entrada.opciones is None:
                continue
            control = getattr(dialogo, atributo)
            with self.subTest(atributo=atributo):
                self.assertEqual(tuple(control._valores), entrada.opciones)


if __name__ == "__main__":
    unittest.main()

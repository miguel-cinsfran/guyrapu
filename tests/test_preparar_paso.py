# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la base común de los pasos del Asistente de configuración inicial.

Abren ventanas.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.capture import tiktok_sesion
from guyrapu.core import config, primera_vez
from guyrapu.core.idioma import N_
from guyrapu.mcp import clientes_equipo
from guyrapu.ui import (formulario, gui_aplicar_preferencias,
                        pagina_declarada, preparar_aspecto,
                        preparar_chat_video, preparar_cuentas,
                        preferencias_ia_clave, preparar_final,
                        preparar_ia, preparar_lectura, preparar_pasos,
                        preparar_uso, preparar_ventana, preparar_voz)
from guyrapu.voice import motores
from guyrapu.youtube import credenciales
from tests.letras_acceso import ingles
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import app_de_prueba, destruir

VOCES = [
    "Voz inglesa, English (United States)",
    "Voz española, español (España)",
]

TAB_ESPERADO = {
    "uso": [
        ["RadioBox", "", "Para qué lo usas"],
        ["RadioBox", "", "Cómo prefieres configurarlo"],
    ],
    "cuentas": [
        ["Button", "Iniciar sesión en &YouTube",
         "Iniciar sesión en YouTube, sin sesión"],
        ["Button", "Iniciar sesión en Ti&kTok",
         "Iniciar sesión en TikTok, sin sesión"],
    ],
    "voz": [
        ["Choice", "", "Voz"],
        ["Slider", "", "Velocidad"],
        ["Button", "&Escuchar", "Escuchar"],
    ],
    "lectura": [
        ["CheckBox", "A&nunciar nombre de quien escribe",
         "Anunciar nombre de quien escribe"],
        ["CheckBox", "Omitir &emojis en la lista y al leer",
         "Omitir emojis en la lista y al leer"],
        ["CheckBox", "Omitir en&laces al leer",
         "Omitir enlaces al leer"],
        ["Button", "Escuchar un eje&mplo", "Escuchar un ejemplo"],
    ],
    "descripciones": [
        ["Choice", "", "Proveedor"],
        ["Choice", "", "Modelo"],
        ["TextCtrl", "", "ClaveIA"],
        ["Button", "G&uardar clave", "GuardarClaveIA"],
        ["Button", "Compro&bar clave", "Comprobar clave"],
        ["Button", "Obtene&r clave", "Obtener clave"],
    ],
    "aspecto": [
        ["Choice", "", "Tema de sonido"],
        ["CheckBox", "Reproducir sonido de &inicio",
         "Reproducir sonido de inicio"],
        ["CheckBox", "&Mostrar a Guy, el pájaro", "Mostrar a Guy, el pájaro"],
        ["CheckBox", "G&uy suena por su cuenta de vez en cuando",
         "Guy suena por su cuenta de vez en cuando"],
        ["ContadorAccesible", "", "Tamaño de letra del chat"],
    ],
    "chat_video": [
        ["EleccionTexto", "", "Diseño del chat en el vídeo"],
        ["TextCtrl", "", "Aspecto para el público"],
    ],
    "obs": [
        ["CheckBox", "Transmitir &en horizontal (YouTube)",
         "Transmitir en horizontal (YouTube)"],
        ["CheckBox", "Transmitir en &vertical (TikTok)",
         "Transmitir en vertical (TikTok)"],
        ["CheckBox", "&Grabar", "Grabar"],
        ["CheckBox", "Probar cada perfil con el e&quipo",
         "Probar cada perfil con el equipo"],
    ],
    "equipo": [
        ["CheckBox", "Usar el &micrófono", "Usar el micrófono"],
        ["CheckBox", "Agregar la &cámara", "Agregar la cámara"],
        ["Button", "Probar micróf&ono", "Probar micrófono"],
    ],
    "ia": [
        ["CheckBox",
         "&Permitir que una aplicación de IA use Guyrapu",
         "Permitir que una aplicación de IA use Guyrapu"],
        ["Choice", "", "Aplicación de IA, Guyrapu no está agregado"],
        ["Button", "Agregar G&uyrapu", "Agregar Guyrapu"],
        ["Button", "Copiar con&figuración", "Copiar configuración"],
    ],
    "final": [["TextCtrl", "", "Resumen"]],
}


def _rotulo(control):
    try:
        return control.GetLabel()
    except Exception:
        return ""


def hasta_paso(ventana, paso_id, click, hacia="siguiente"):
    """Recorre los pasos con tope hasta el pedido y falla si no llega."""
    for _ in range(len(ventana.pasos) + 2):
        if ventana.pasos[ventana._indice].id == paso_id:
            return ventana.pasos[ventana._indice]
        if hacia == "atras":
            click(ventana.btn_atras)
        else:
            click(ventana.btn_siguiente)
    raise AssertionError(f"no llegó al paso {paso_id}")


def _mostrados(ventana):
    for hijo in ventana.GetChildren():
        if hijo.IsShown():
            yield hijo
            yield from _mostrados(hijo)


class BasePreparar(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.carpeta = Path(self.tmp.name)
        parche = redirigir_rutas(self.carpeta)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)
        primera_vez.crear(self.carpeta / "config.ini",
                          config._CONFIG_FALLBACK)
        ruta = self.carpeta / "config.ini"
        ruta.write_text(ruta.read_text(encoding="utf-8").replace(
            "asistente_camino =", "asistente_camino = paso", 1),
            encoding="utf-8")
        self.frame = SimpleNamespace(_config=None, txt_url=mock.Mock())
        self._cargar()
        self._presentes = []
        self._parches = [
            mock.patch.object(preparar_ventana, "anunciar"),
            mock.patch.object(gui_aplicar_preferencias, "aplicar_cambios"),
            mock.patch.object(preparar_voz, "idioma_actual", return_value="es"),
            mock.patch.object(motores, "listar_voces",
                              return_value=list(VOCES)),
            mock.patch.object(preparar_uso.obs_lanzador, "ruta_obs",
                              return_value=""),
            mock.patch.object(credenciales, "hay_sesion",
                              return_value=False),
            mock.patch.object(tiktok_sesion, "hay_sesion",
                              return_value=False),
            mock.patch.object(tiktok_sesion, "usuario", return_value=""),
            mock.patch.object(clientes_equipo, "presentes",
                              side_effect=lambda: list(self._presentes)),
            mock.patch.object(
                clientes_equipo, "estado",
                return_value=clientes_equipo.Resultado(
                    True, "", clientes_equipo.SIN_AGREGAR)),
            mock.patch.object(preparar_voz, "PruebaVoz", return_value=mock.Mock()),
            mock.patch.object(preferencias_ia_clave.claves, "leer",
                              return_value=""),
        ]
        self.anunciar = self._parches[0].start()
        for parche_activo in self._parches[1:]:
            parche_activo.start()
        for parche_activo in self._parches:
            self.addCleanup(parche_activo.stop)

    def _cargar(self):
        self.frame._config = config.cargar_configuracion()

    def _ventana(self):
        ventana = preparar_ventana.VentanaPreparar(None, self.frame)
        self.addCleanup(destruir, ventana)
        ventana.Show()
        wx.Yield()
        return ventana

    @staticmethod
    def _click(boton):
        evento = wx.CommandEvent(wx.EVT_BUTTON.typeId, boton.GetId())
        evento.SetEventObject(boton)
        boton.GetEventHandler().ProcessEvent(evento)
        wx.Yield()


class TestPasoBase(BasePreparar):

    def test_lista_de_tab_de_cada_paso_conserva_clase_rotulo_y_nombre(self):
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        self._presentes = ["claude_code"]
        contexto = preparar_pasos.Contexto(self.frame)
        obtenido = {}
        for clase in preparar_pasos.PASOS:
            paso = clase(contexto)
            panel = paso.construir(marco)
            self.addCleanup(destruir, panel)
            obtenido[clase.id] = [
                [type(hijo).__name__, _rotulo(hijo), hijo.GetName()]
                for hijo in panel.GetChildren()
                if hijo.AcceptsFocusFromKeyboard() and hijo.IsShown()
            ]
        self.maxDiff = None
        self.assertEqual(obtenido, TAB_ESPERADO)

    def test_la_base_da_los_metodos_de_la_ventana_y_los_seis_pasos_heredan(self):
        from guyrapu.ui import preparar_paso

        base = preparar_paso.Paso
        for nombre in ("corresponde", "construir", "refrescar",
                       "primer_control", "guardar", "omitido_cuenta",
                       "cortar", "leer", "frame", "boton"):
            self.assertTrue(hasattr(base, nombre), nombre)
        for clase in preparar_pasos.PASOS:
            with self.subTest(paso=clase.__name__):
                self.assertTrue(issubclass(clase, base))
                self.assertIn("_armar", vars(clase))
                self.assertNotIn("construir", vars(clase))
                self.assertNotIn("primer_control", vars(clase))
                self.assertNotIn("leer", vars(clase))
                self.assertNotIn("frame", vars(clase))
                self.assertNotIn("boton", vars(clase))
        for clase in (preparar_uso.PasoUso, preparar_cuentas.PasoCuentas,
                      preparar_voz.PasoVoz, preparar_lectura.PasoLectura,
                      preparar_aspecto.PasoAspecto, preparar_final.PasoFinal):
            self.assertNotIn("corresponde", vars(clase))
        for clase in (preparar_uso.PasoUso, preparar_voz.PasoVoz,
                      preparar_lectura.PasoLectura, preparar_aspecto.PasoAspecto,
                      preparar_chat_video.PasoChatVideo, preparar_ia.PasoIA,
                      preparar_final.PasoFinal):
            self.assertNotIn("omitido_cuenta", vars(clase))
        for clase in (preparar_ia.PasoIA, preparar_chat_video.PasoChatVideo):
            self.assertIn("corresponde", vars(clase))
        self.assertIn("corresponde", vars(preparar_pasos.preparar_descripciones
                                          .PasoDescripciones))
        self.assertIn("omitido_cuenta", vars(preparar_cuentas.PasoCuentas))
        for clase in (preparar_uso.PasoUso, preparar_voz.PasoVoz,
                      preparar_lectura.PasoLectura, preparar_aspecto.PasoAspecto,
                      preparar_chat_video.PasoChatVideo, preparar_ia.PasoIA,
                      preparar_pasos.preparar_descripciones
                      .PasoDescripciones):
            self.assertIn("guardar", vars(clase))
        for clase in (preparar_uso.PasoUso, preparar_cuentas.PasoCuentas,
                      preparar_final.PasoFinal):
            self.assertIn("refrescar", vars(clase))

    def test_un_paso_minimo_con_datos_y_armar_se_muestra_omite_y_guarda(self):
        from guyrapu.ui import preparar_paso

        class PasoMinimo(preparar_paso.Paso):
            id = "minimo"
            nombre = N_("Mínimo")
            titulo = N_("Paso mínimo")
            frase = N_("Frase mínima.")
            nombre_panel = "PasoMinimo"

            def _armar(self, vs):
                self.btn = self.boton("&Continuar",
                                       lambda evento=None: None)
                formulario.agregar_fila(vs, None, self.btn, expandir=False)

        with mock.patch.object(preparar_pasos, "PASOS",
                               (PasoMinimo, preparar_final.PasoFinal)):
            ventana = self._ventana()
        self.assertEqual([paso.id for paso in ventana.pasos],
                         ["minimo", "final"])
        paso = ventana.pasos[0]
        self.assertTrue(paso.panel.IsShown())
        self.assertEqual(paso.panel.GetName(), "PasoMinimo")
        self.assertEqual(paso.nombre, "Mínimo")
        self.assertEqual(paso.titulo, "Paso mínimo")
        self.assertEqual(paso.frase, "Frase mínima.")
        self.assertIs(paso.frame, self.frame)
        self.assertIs(paso.primer_control(), paso.btn)
        self.assertTrue(paso.guardar())
        self.assertTrue(paso.omitido_cuenta())
        self.assertIs(paso.leer("texto", "limpiar_emojis"), True)

        self._click(ventana.btn_omitir)
        final = ventana.pasos[ventana._indice]
        self.assertEqual(final.id, "final")
        self.assertIn(
            "Sin configurar: Mínimo",
            [hijo.GetLabel() for hijo in final.panel.GetChildren()
             if isinstance(hijo, wx.StaticText) and hijo.IsShown()])
        self.assertNotIn("Sin configurar: Mínimo",
                         final.txt_resumen.GetValue().splitlines())
        self._click(ventana.btn_atras)
        self.assertEqual(ventana.pasos[ventana._indice].id, "minimo")
        self.assertTrue(ventana.pasos[ventana._indice].panel.IsShown())
        self._click(ventana.btn_siguiente)
        final = ventana.pasos[ventana._indice]
        self.assertEqual(final.id, "final")
        self.assertFalse([
            hijo for hijo in final.panel.GetChildren()
            if isinstance(hijo, wx.StaticText) and hijo.IsShown()
            and hijo.GetLabel().startswith("Sin configurar")])
        self.assertNotIn("Sin configurar", final.txt_resumen.GetValue())

    def test_los_pasos_a_medida_son_los_seis_del_camino_largo(self):
        a_medida = {clase.id for clase in preparar_pasos.PASOS
                    if clase.a_medida}
        self.assertEqual(a_medida,
                         {"lectura", "descripciones", "aspecto",
                          "chat_video", "obs", "equipo"})

    def test_las_casillas_de_ajuste_salen_de_la_tabla_de_controles(self):
        self.assertEqual(
            [fila.atributo for fila in preparar_lectura.CONTROLES_LECTURA],
            ["chk_emojis", "chk_enlaces", "chk_atajos"])
        self.assertEqual(
            [fila.atributo for fila in preparar_ia.CONTROLES_IA],
            ["chk_mcp_activo"])
        for fila in (preparar_lectura.CONTROLES_LECTURA
                     + preparar_ia.CONTROLES_IA):
            self.assertIsInstance(fila, pagina_declarada.ControlDeclarado)
            self.assertEqual(fila.tipo, "casilla")
        self.assertEqual(
            [(fila.seccion, fila.clave)
             for fila in preparar_lectura.CONTROLES_LECTURA],
            [("texto", "limpiar_emojis"), ("texto", "eliminar_urls"),
             ("lectura", "atajos_globales")])
        self.assertEqual(
            [fila.rotulo for fila in preparar_lectura.CONTROLES_LECTURA],
            [preparar_lectura.ETIQUETA_EMOJIS,
             preparar_lectura.ETIQUETA_ENLACES,
             preparar_lectura.ETIQUETA_ATAJOS])
        self.assertEqual(
            [(fila.seccion, fila.clave)
             for fila in preparar_ia.CONTROLES_IA],
            [("mcp", "activo")])
        self.assertEqual(
            [fila.atributo for fila in preparar_aspecto.CONTROLES_ASPECTO],
            ["chk_sonido_inicio", "chk_guy_mostrar", "chk_guy",
             "sp_fuente"])
        for fila in preparar_aspecto.CONTROLES_ASPECTO:
            self.assertIsInstance(fila, pagina_declarada.ControlDeclarado)
        self.assertEqual(
            [fila.tipo for fila in preparar_aspecto.CONTROLES_ASPECTO],
            ["casilla", "casilla", "casilla", "contador"])
        self.assertEqual(
            [(fila.seccion, fila.clave)
             for fila in preparar_aspecto.CONTROLES_ASPECTO],
            [("ui", "sonido_inicio"), ("guy", "mostrar"),
             ("guy", "sonidos"), ("ui", "tamanio_fuente_chat")])


if __name__ == "__main__":
    unittest.main()

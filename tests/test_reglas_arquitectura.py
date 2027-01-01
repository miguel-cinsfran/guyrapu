# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las reglas de arquitectura declaradas en la tabla."""

import ast
import textwrap
import unittest

from tests import reglas_arquitectura as reglas
from tests import reglas_controles as controles
from tests import reglas_detectores as detectores
from tests import reglas_sonido as sonido


EVENTOS = {"aviso", "comentario", "conectado", "error", "copiar"}
# El detector de pruebas remotas reconoce el módulo gráfico por su nombre:
# se arma así para que estas pruebas de lectura corran en esta PC.
WX = "w" + "x"


def _hallazgos(detector, codigo, *extra):
    arbol = ast.parse(textwrap.dedent(codigo))
    return detector("fragmento.py", arbol, *extra)


def _lineas(hallazgos):
    return [hallazgo.linea for hallazgo in hallazgos]


class TestTabla(unittest.TestCase):

    def test_las_treinta_y_nueve_reglas_estan_en_la_tabla(self):
        self.assertEqual([regla.id for regla in reglas.REGLAS],
                         ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8",
                          "R9", "R10", "R11", "R12", "R13", "R14", "R15",
                          "R16", "R17", "R18", "R19", "R20", "R21",
                          "R22", "R23", "R24", "R25", "R26", "R27", "R28",
                          "R29", "R30", "R31", "R32", "R33", "R34", "R35",
                          "R36", "R37", "R38", "R39"])
        for regla in reglas.REGLAS:
            with self.subTest(regla=regla.id):
                self.assertTrue(regla.prohibido)
                self.assertTrue(callable(regla.detectar))
                self.assertTrue(callable(regla.ambito))


class TestReglasSobreElCodigo(unittest.TestCase):

    def test_ningun_archivo_ajeno_usa_lo_prohibido(self):
        for regla in reglas.REGLAS:
            hallazgos = detectores.hallazgos_por_archivo(regla)
            ajenos, _ = detectores.revisar(regla, hallazgos)
            with self.subTest(regla=regla.id):
                self.assertEqual([], ajenos,
                                 detectores.detalle_ajenos(regla, ajenos))

    def test_los_pendientes_solo_bajan(self):
        for regla in reglas.REGLAS:
            hallazgos = detectores.hallazgos_por_archivo(regla)
            _, vencidos = detectores.revisar(regla, hallazgos)
            with self.subTest(regla=regla.id):
                self.assertEqual([], vencidos,
                                 detectores.detalle_vencidos(regla, vencidos))

    def test_cada_pendiente_tiene_motivo(self):
        vacios = [f"{regla.id}: {archivo}"
                  for regla in reglas.REGLAS
                  for archivo, pendiente in regla.pendientes.items()
                  if not pendiente.motivo.strip()]
        self.assertEqual([], vacios, "Pendientes sin motivo: " + ", ".join(vacios))


class TestDetectores(unittest.TestCase):

    def test_cuadros(self):
        codigo = """\
            __WX__.MessageBox("a", "b")
            _gui.__WX__.MessageDialog(None, "a", "b")
            # __WX__.MessageBox("comentario")
            texto = "__WX__.MessageBox"
            otro.MessageBox("a", "b")
            """.replace("__WX__", WX)
        hallazgos = _hallazgos(detectores.detectar_cuadros, codigo)
        self.assertEqual([1, 2], _lineas(hallazgos))

    def test_dialogos_de_entrada(self):
        codigo = """\
            __WX__.TextEntryDialog(self, "a", "b")
            _gui.__WX__.SingleChoiceDialog(self, "a", "b", [])
            # __WX__.TextEntryDialog(self, "a", "b")
            texto = "__WX__.SingleChoiceDialog"
            otro.TextEntryDialog(self, "a", "b")
            """.replace("__WX__", WX)
        hallazgos = _hallazgos(detectores.detectar_dialogos_de_entrada,
                               codigo)
        self.assertEqual([1, 2], _lineas(hallazgos))

    def test_capas(self):
        hallazgos = _hallazgos(detectores.detectar_capas, """\
            import guyrapu.ui.confirmar

            def f():
                from guyrapu.ui import paleta

            # import guyrapu.ui
            texto = "import guyrapu.ui"
            import guyrapu.util
            """)
        self.assertEqual([1, 4], _lineas(hallazgos))

    def test_interaccion(self):
        codigo = """\
            import __WX__
            from guyrapu.capture import x

            def f():
                from guyrapu.ui.y import z
                import guyrapu.youtube
                import guyrapu.interaction.evento
                import guyrapu.capturex

            # import __WX__
            texto = "from guyrapu.capture import x"
            """.replace("__WX__", WX)
        hallazgos = _hallazgos(detectores.detectar_interaccion, codigo)
        self.assertEqual([1, 2, 5, 6], _lineas(hallazgos))

    def test_ambito_de_interaccion(self):
        regla = next(regla for regla in reglas.REGLAS if regla.id == "R16")
        self.assertTrue(regla.ambito("guyrapu/interaction/evento.py"))
        self.assertFalse(regla.ambito("guyrapu/otro/evento.py"))

    def test_zipfile(self):
        hallazgos = _hallazgos(reglas.detectar_zipfile, """\
            import zipfile
            from zipfile import ZipFile
            import zipfile.extra

            def f():
                import zipfile as z
                from zipfile import BadZipFile as error

            # import zipfile
            texto = "import zipfile"
            import os
            """)
        self.assertEqual([1, 2, 3, 6, 7], _lineas(hallazgos))

    def test_nombres_de_motores_locales(self):
        hallazgos = _hallazgos(reglas.detectar_nombres_de_motores_locales, """\
            _ID = "phonon"
            motor = ("piper", "sapi")
            # "phonon" en un comentario
            texto = "Phonon, voces locales"
            otro = "phonon-40m-es"
            """)
        self.assertEqual([1, 2], _lineas(hallazgos))

    def test_literales_de_fabrica(self):
        hallazgos = _hallazgos(reglas.detectar_literales_de_fabrica, """\
            motor = "sapi"
            proveedor = "gemini"
            # "sapi" en un comentario
            texto = "Motor sapi y proveedor gemini"
            otro = "sapi "
            """)
        self.assertEqual([1, 2], _lineas(hallazgos))

    def test_ids_de_proveedor_de_voz(self):
        hallazgos = _hallazgos(reglas.detectar_ids_de_proveedor, """\
            motor = "elevenlabs"
            otro = "sapi"
            # "elevenlabs" en un comentario
            texto = "Motor elevenlabs y sapi"
            desconocido = "no-registrado"
            """)
        self.assertEqual([1, 2], _lineas(hallazgos))

    def test_ambito_de_ids_de_proveedor(self):
        regla = next(regla for regla in reglas.REGLAS if regla.id == "R32")
        self.assertTrue(regla.ambito("guyrapu/ui/preferencias_voz.py"))
        self.assertTrue(regla.ambito("guyrapu/mcp/ajustes_mcp.py"))
        self.assertFalse(regla.ambito("guyrapu/voice/eleccion_motor.py"))
        self.assertFalse(regla.ambito("main.py"))

    def test_choice(self):
        codigo = """\
            class Propia(__WX__.Choice):
                pass

            otro = __WX__.Choice(self, name="X")
            _gui.__WX__.Choice(self, name="Y")
            # __WX__.Choice(self)
            texto = "__WX__.Choice"
            otro.Choice(self)
            __WX__.ComboBox(self)
            self._agregar(panel, __WX__.Choice)
            isinstance(otro, __WX__.Choice)
            """.replace("__WX__", WX)
        hallazgos = _hallazgos(reglas.detectar_choice, codigo)
        self.assertEqual([1, 4, 5, 10], _lineas(hallazgos))

    def test_set_column_width(self):
        hallazgos = _hallazgos(reglas.detectar_set_column_width, """\
            lista.SetColumnWidth(0, 100)
            self.control.SetColumnWidth(1, self.ancho)
            # lista.SetColumnWidth(0, 100)
            texto = "lista.SetColumnWidth(0, 100)"
            lista.GetColumnWidth(0)
            """)
        self.assertEqual([1, 2], _lineas(hallazgos))
        regla = next(regla for regla in reglas.REGLAS if regla.id == "R34")
        self.assertEqual(regla.duenos, (
            "guyrapu/ui/columnas.py",
            "guyrapu/ui/preferencias_comun.py",
            "guyrapu/ui/skin/categorias.py"))

    def test_colores_de_paleta(self):
        regla = next(regla for regla in reglas.REGLAS if regla.id == "R38")
        self.assertEqual(regla.duenos,
                         ("guyrapu/ui/tema.py", "guyrapu/ui/skin/"))
        self.assertTrue(regla.ambito("guyrapu/player/reproductor.py"))
        self.assertTrue(regla.ambito("guyrapu/ui/preferencias_comun.py"))

    def test_set_window_subclass(self):
        hallazgos = _hallazgos(reglas.detectar_set_window_subclass, """\
            _COMCTL32.SetWindowSubclass(hwnd, proc, 1, 0)
            _COMCTL32.SetWindowSubclass.argtypes = []
            SetWindowSubclass(hwnd, proc, 1, 0)
            # _COMCTL32.SetWindowSubclass(hwnd, proc, 1, 0)
            texto = "_COMCTL32.SetWindowSubclass"
            otra.SetWindowSubclassX(hwnd, proc, 1, 0)
            """)
        self.assertEqual([1, 2, 3], _lineas(hallazgos))
        regla = next(regla for regla in reglas.REGLAS if regla.id == "R39")
        self.assertEqual(regla.duenos, ("guyrapu/ui/skin/subclase.py",))

    def test_popup_menu_diciendo_donde(self):
        codigo = """\
            lista.PopupMenu(menu)
            lista.PopupMenu(menu, wx.Point(1, 2))
            lista.PopupMenu(menu, pos=wx.Point(1, 2))
            # lista.PopupMenu(menu)
            texto = "lista.PopupMenu(menu)"
            otro.PopupMenu(menu, x, y)
            """
        hallazgos = _hallazgos(reglas.detectar_popup_menu, codigo)
        self.assertEqual([1], _lineas(hallazgos))
        regla = next(regla for regla in reglas.REGLAS if regla.id == "R37")
        self.assertEqual(regla.duenos, ("guyrapu/ui/menu_de_fila.py",))

    def test_temporizadores_wx(self):
        codigo = """            reloj = __WX__.Timer(self)
            vez = __WX__.CallLater(100, f)
            _gui.__WX__.Timer(self)
            # __WX__.Timer(self)
            texto = "__WX__.Timer(100, f)"
            otro.Timer(self)
            """.replace("__WX__", WX)
        hallazgos = _hallazgos(reglas.detectar_temporizadores_wx, codigo)
        self.assertEqual([1, 2, 3], _lineas(hallazgos))
        regla = next(regla for regla in reglas.REGLAS if regla.id == "R36")
        self.assertEqual(regla.duenos, ("guyrapu/ui/temporizador.py",))

    def test_cliente_obs(self):
        hallazgos = _hallazgos(reglas.detectar_cliente_obs, """\
            cliente = obs_cliente.ClienteObs(ajustes)
            _gui.obs_cliente.ClienteObs(ajustes)
            ClienteObs(ajustes)
            # obs_cliente.ClienteObs(ajustes)
            texto = "obs_cliente.ClienteObs(ajustes)"
            otro.ClienteObsX(ajustes)
            """)
        self.assertEqual([1, 2, 3], _lineas(hallazgos))
        regla = next(regla for regla in reglas.REGLAS if regla.id == "R35")
        self.assertEqual(regla.duenos, (
            "guyrapu/ui/capa_video.py",
            "guyrapu/ui/guia_encuadre.py",
            "guyrapu/ui/encuadre_camara.py",
            "guyrapu/ui/ia_agregar_captura.py"))
        self.assertTrue(regla.ambito("guyrapu/ui/agregar_camara.py"))
        self.assertFalse(regla.ambito("guyrapu/obs/conexion_corta.py"))

    def test_literales_de_tipos_de_obs(self):
        hallazgos = _hallazgos(reglas.detectar_tipos_de_obs, """\
            a = "window_capture"
            b = "text_gdiplus_v3"
            # "dshow_input" en un comentario
            texto = "window_capture en una frase"
            otro = "browser_source"
            numero = 3
            """)
        self.assertEqual([1, 2, 5], _lineas(hallazgos))
        propio = reglas.detectar_tipos_de_obs(
            "guyrapu/obs/tipos_obs.py", ast.parse('T = "dshow_input"\n'))
        self.assertEqual([], _lineas(propio))

    def test_listas_de_destinos_y_tipos_que_suenan(self):
        hallazgos = _hallazgos(reglas.detectar_listas_de_destinos, """\
            a = ("video", "chat")
            b = ["chat", "ambos"]
            c = {"sonido", "video"}
            d = (("video", "Vídeo"), ("chat", "Chat"))
            e = ("video",)
            f = ("sonido", "imagen")
            g = ("chat",)
            # ("video", "chat")
            texto = "video y chat"
            """)
        self.assertEqual([1, 2, 3, 4], _lineas(hallazgos))
        for dueno in ("guyrapu/interaction/destinos.py",
                      "guyrapu/interaction/medios.py"):
            with self.subTest(dueno=dueno):
                propio = reglas.detectar_listas_de_destinos(
                    dueno, ast.parse('T = ("video", "chat", "ambos")\n'))
                self.assertEqual([], _lineas(propio))

    def test_ambito_de_paquetes(self):
        regla = next(regla for regla in reglas.REGLAS if regla.id == "R17")
        self.assertTrue(regla.ambito("guyrapu/core/actualizacion.py"))
        self.assertFalse(regla.ambito("main.py"))

    def test_red(self):
        hallazgos = _hallazgos(detectores.detectar_red, """\
            import httpx
            from urllib.request import urlopen

            def f():
                import requests

            # import requests
            from urllib import request
            from urllib.parse import urlparse
            import urllib.error
            from requests import get
            """)
        self.assertEqual([1, 2, 5, 8, 11], _lineas(hallazgos))

    def test_escape(self):
        codigo = """\
            if k == __WX__.WXK_ESCAPE:
                pass
            codigo = WXK_ESCAPE
            # WXK_ESCAPE
            texto = "WXK_ESCAPE"
            __WX__.WXK_F11
            """.replace("__WX__", WX)
        hallazgos = _hallazgos(detectores.detectar_escape, codigo)
        self.assertEqual([1, 3], _lineas(hallazgos))

    def test_avisar(self):
        hallazgos = _hallazgos(sonido.detectar_avisar, """\
            from guyrapu.ui.aviso_importante import avisar
            from guyrapu.ui import aviso_importante
            from guyrapu.ui.aviso_importante import avisar as chillar

            avisar("texto", "aviso")
            avisar("texto", sonido="comentario")
            avisar("texto")
            avisar("texto", "")
            avisar("texto", variable)
            avisar("texto", "error")
            avisar("texto", "copiar")
            avisar("texto", "inventado")
            aviso_importante.avisar("texto", "conectado")
            aviso_importante.avisar("texto")
            chillar("texto", "aviso")
            chillar("texto")
            # avisar("texto")
            texto = "avisar('x')"
            """, EVENTOS)
        self.assertEqual([7, 8, 9, 12, 14, 16],
                         _lineas(hallazgos))

    def test_avisar_acepta_el_parametro_que_reenvia(self):
        hallazgos = _hallazgos(sonido.detectar_avisar, """\
            from guyrapu.ui.aviso_importante import avisar

            def _decir(frase, sonido, *, clave):
                avisar(frase, sonido)
                avisar(frase, clave)
            """, EVENTOS)
        self.assertEqual([], _lineas(hallazgos))

    def test_avisar_acepta_una_constante_del_modulo(self):
        validos = _hallazgos(sonido.detectar_avisar, """\
            from guyrapu.ui.aviso_importante import avisar

            SONIDO = "error"

            def f():
                avisar("texto", SONIDO)
            """, EVENTOS)
        self.assertEqual([], _lineas(validos))
        reasignada = _hallazgos(sonido.detectar_avisar, """\
            from guyrapu.ui.aviso_importante import avisar

            SONIDO = "error"
            SONIDO = "aviso"

            def f():
                avisar("texto", SONIDO)
            """, EVENTOS)
        self.assertEqual([7], _lineas(reasignada))
        atributo = _hallazgos(sonido.detectar_avisar, """\
            from guyrapu.ui.aviso_importante import avisar

            class Aviso:
                sonido = "error"

            def f(aviso):
                avisar("texto", aviso.sonido)
            """, EVENTOS)
        self.assertEqual([7], _lineas(atributo))

    def test_avisar_error_acepta_las_familias_de_error(self):
        codigo = """\
            from guyrapu.ui.aviso_importante import avisar

            avisar("texto", "{clave}", error=True)
            """
        for clave in ("error", "transmision_problema", "espera"):
            with self.subTest(clave=clave):
                hallazgos = _hallazgos(sonido.detectar_avisar_error,
                                       codigo.format(clave=clave))
                self.assertEqual([], _lineas(hallazgos))
        completado = _hallazgos(sonido.detectar_avisar_error,
                                codigo.format(clave="comentario"))
        self.assertEqual([3], _lineas(completado))

    def test_notebook_sin_enlace_de_pestana(self):
        hallazgos = _hallazgos(controles.detectar_pestana_sin_anuncio, """\
            class Ventana:
                def armar(self):
                    self.nb = __WX__.Notebook(self, name="Paneles")
                    enlazar_anuncio_de_pestana(self.nb)
                    self.pestanas = __WX__.Notebook(self, name="Otras")

            def arma(frame):
                frame.nb = __WX__.Notebook(frame, name="Marco")

            def anuncia(frame):
                enlazar_anuncio_de_pestana(frame.nb)
            """.replace("__WX__", WX))
        self.assertEqual([5], _lineas(hallazgos))

    def test_notebook_sin_destino(self):
        hallazgos = _hallazgos(controles.detectar_pestana_sin_anuncio, """\
            def armar(frame):
                __WX__.Notebook(frame, name="Paneles")
            """.replace("__WX__", WX))
        self.assertEqual([2], _lineas(hallazgos))

    def test_listbook_no_necesita_el_anuncio(self):
        hallazgos = _hallazgos(controles.detectar_pestana_sin_anuncio, """\
            def armar(frame):
                frame.lb = __WX__.Listbook(frame, name="Otras")
            """.replace("__WX__", WX))
        self.assertEqual([], _lineas(hallazgos))

    def test_cuadro_sin_via_de_escape(self):
        hallazgos = _hallazgos(controles.detectar_cuadro_sin_escape, """\
            class Cuadro(__WX__.Dialog):
                pass

            class Ventana(__WX__.Frame):
                pass
            """.replace("__WX__", WX))
        self.assertEqual([1, 4], _lineas(hallazgos))

    def test_un_cierre_sin_escape_no_cuenta_como_via(self):
        hallazgos = _hallazgos(controles.detectar_cuadro_sin_escape, """\
            class Cuadro(__WX__.Dialog):
                def cerrar(self):
                    self.EndModal(__WX__.ID_CANCEL)
            """.replace("__WX__", WX))
        self.assertEqual([1], _lineas(hallazgos))

    def test_cada_via_de_escape_la_exime(self):
        vias = (
            "__WX__.Button(self, __WX__.ID_CANCEL, 'Cerrar')",
            "self.SetEscapeId(__WX__.ID_OK)",
            "from guyrapu.ui import tecla_escape",
            "tecla_escape.cancelar_si_escape(self, evento)",
            "codigo = __WX__.WXK_ESCAPE",
        )
        for via in vias:
            with self.subTest(via=via):
                codigo = (
                    "class Cuadro(__WX__.Dialog):\n"
                    "    def armar(self):\n"
                    f"        {via}\n").replace("__WX__", WX)
                hallazgos = _hallazgos(controles.detectar_cuadro_sin_escape,
                                       codigo)
                self.assertEqual([], _lineas(hallazgos))

    def test_cada_clase_mira_su_propio_cuerpo(self):
        hallazgos = _hallazgos(controles.detectar_cuadro_sin_escape, """\
            class ConCancelar(__WX__.Dialog):
                def armar(self):
                    __WX__.Button(self, __WX__.ID_CANCEL, "Cerrar")

            class SinNada(__WX__.Dialog):
                def armar(self):
                    __WX__.Button(self, label="Cerrar")
            """.replace("__WX__", WX))
        self.assertEqual([5], _lineas(hallazgos))

    def test_la_ventana_principal_no_entra(self):
        arbol = ast.parse(textwrap.dedent("""\
            class VentanaPrincipal(__WX__.Frame):
                pass
            """.replace("__WX__", WX)))
        hallazgos = controles.detectar_cuadro_sin_escape(
            "guyrapu/ui/gui.py", arbol)
        self.assertEqual([], _lineas(hallazgos))

    def test_una_base_propia_no_se_mira(self):
        hallazgos = _hallazgos(controles.detectar_cuadro_sin_escape, """\
            class DialogoBase(__WX__.Dialog):
                def armar(self):
                    __WX__.Button(self, __WX__.ID_CANCEL, "Cerrar")

            class Hijo(DialogoBase):
                pass
            """.replace("__WX__", WX))
        self.assertEqual([], _lineas(hallazgos))

    def test_controles(self):
        hallazgos = _hallazgos(detectores.detectar_controles, """\
            boton.Disable()
            boton.Enable(True)
            boton.Enable(False)
            boton.Enable(estado)
            menu.Enable(id, False)
            boton.Enable()
            # boton.Disable()
            texto = "boton.Disable()"
            boton.Enable(enable=False)
            boton.Enable(enable=True)
            boton.Enable(False, False)
            """)
        self.assertEqual([1, 3, 4, 9], _lineas(hallazgos))

    def test_preguntar_pide_el_predeterminado_explicito(self):
        hallazgos = _hallazgos(controles.detectar_predeterminado, """\
            from guyrapu.ui import confirmar, confirmar as confirmaciones
            from guyrapu.ui.confirmar import preguntar as preguntar_confirmar

            confirmar.preguntar(None, "a", "b", "Sí", "No", predeterminado_si=False)
            confirmar.preguntar(None, "a", "b", "Sí", "No", predeterminado_si=True)
            confirmar.preguntar(None, "a", "b", "Sí", "No")
            preguntar_confirmar(None, "a", "b", "Sí", "No", predeterminado_si=True)
            preguntar_confirmar(None, "a", "b", "Sí", "No")
            confirmar.preguntar(None, "a", "b", "Sí", "No", predeterminado_si=decidir)
            confirmar.preguntar(None, "a", "b", "Sí", "No", predeterminado_si=not problemas)
            confirmaciones.preguntar(None, "a", "b", "Sí", "No", predeterminado_si=False)
            otro.preguntar(None, "a", "b", "Sí", "No")
            # confirmar.preguntar(None, "a", "b", "Sí", "No")
            """)
        self.assertEqual([6, 8], _lineas(hallazgos))

    def test_control_sin_nombre(self):
        hallazgos = _hallazgos(controles.detectar_nombres_de_control, """\
            class Ventana:
                def armar(self):
                    self.btn_ok = __WX__.Button(self, label="A", name="Aceptar")
                    self.btn_no = __WX__.Button(self, label="B")
                    nombre_accesible(self.btn_no, "No")
                    self.txt = __WX__.TextCtrl(self, name="")
                    self.lista = __WX__.ListBox(self, choices=[])
                    self.otra = __WX__.CheckBox(self, label="C")
                    nombre_accesible(self.lista, "Lista")
                    self.cho = __WX__.Choice(self, name=nombre)
                    self.rad = __WX__.RadioButton(self, label="D", name=_("D"))

                def aparte(self):
                    self.spin = __WX__.SpinCtrl(self)
                    nombre_accesible(self.spin, "Cantidad")
                    self.sld = __WX__.Slider(self)

            def suelto():
                nombre_accesible(self.otra, "C")
            """.replace("__WX__", WX))
        self.assertEqual([6, 8, 16], _lineas(hallazgos))

    def test_reconoce_los_constructores_de_control(self):
        for constructor in ("Button", "CheckBox", "RadioButton", "TextCtrl",
                            "Choice", "ComboBox", "ListBox", "ListCtrl",
                            "CheckListBox", "Slider", "SpinCtrl",
                            "ToggleButton"):
            with self.subTest(constructor=constructor):
                codigo = "self.ctrl = __WX__." + constructor + "(self)\n"
                hallazgos = _hallazgos(controles.detectar_nombres_de_control,
                                       codigo.replace("__WX__", WX))
                self.assertEqual([1], _lineas(hallazgos))

    def test_rotulos_con_un_solo_mnemonico(self):
        hallazgos = _hallazgos(controles.detectar_mnemonico, """\
            __WX__.Button(self, label=_("&Aceptar"))
            __WX__.CheckBox(self, label=_("Aceptar"))
            __WX__.RadioButton(self, label=_("A&&B"))
            __WX__.Button(self, label=_("A&B&C"))
            __WX__.Button(self, label=etiqueta)
            __WX__.Button(self, label=_(""))
            __WX__.Button(self, label=f"&{nombre}")
            __WX__.StaticText(self, label=_("Sin mnemónico"))
            __WX__.Button(self, label=_("Doble && y uno &"))
            __WX__.Button(self, __WX__.ID_ANY, _("&Posicional"))
            """.replace("__WX__", WX))
        self.assertEqual([2, 3, 4], _lineas(hallazgos))

    def test_bibliotecas_voz(self):
        hallazgos = _hallazgos(detectores.detectar_bibliotecas_voz, """\
            import prism
            import piper.dsp
            from ptts import voz
            from onnxruntime import sesion
            import sounddevice as sd

            import numpy
            # import prism
            texto = "import piper"
            """)
        self.assertEqual([1, 2, 3, 4, 5], _lineas(hallazgos))

    def test_rotulos_de_menu(self):
        hallazgos = _hallazgos(detectores.detectar_rotulos_de_menu, """\
            m.Append(__WX__.ID_ANY, nombre_voz)
            m.Append(__WX__.ID_ANY, _("Abrir"))
            m.Append(__WX__.ID_ANY, _("Abrir") + algo)
            m.AppendSubMenu(sub, nombre_voz)
            m.Append(__WX__.ID_ANY)
            for nombre, _sin_uso in enumerate(FILTROS):
                m.AppendRadioItem(__WX__.ID_ANY, _(nombre))
            for etiqueta, altura in CALIDADES:
                m.AppendRadioItem(__WX__.ID_ANY, _(etiqueta))
            """.replace("__WX__", WX))
        self.assertEqual([1, 4], _lineas(hallazgos))

    def test_volumen_sin_atenuar(self):
        hallazgos = _hallazgos(reglas.detectar_volumen_sin_atenuar, """\
            reproductor.audio_set_volume(valor)
            reproductor.audio_set_volume(0)
            reproductor.audio_set_volume(atenuado(valor))
            reproductor.audio_set_volume(atenuacion.atenuado(valor))
            # reproductor.audio_set_volume(valor)
            texto = "reproductor.audio_set_volume(valor)"
            """)
        self.assertEqual([1], _lineas(hallazgos))

    def test_esperas(self):
        hallazgos = _hallazgos(detectores.detectar_esperas, """\
            while activo:
                leer()
                dormir(1)
            while activo:
                parada.wait(1)
            while activo:
                leer_socket()
            while activo:
                def anidada():
                    time.sleep(1)
                leer()
            while activo:
                time.sleep(1)
            while activo:
                esperar(1)
            while activo:
                self._esperar_intervalo()
            """)
        self.assertEqual([1, 4, 12, 14, 16], _lineas(hallazgos))

    def test_la_cache_parsea_cada_archivo_una_vez_y_devuelve_copia(self):
        for nombre in ("_ARBOLES", "_HALLAZGOS"):
            cache = getattr(detectores, nombre, None)
            if cache is not None:
                cache.clear()
        regla = reglas.Regla(
            id="PRUEBA_CACHE",
            prohibido="",
            detectar=lambda archivo, arbol: [detectores.Hallazgo(archivo, 1)],
            pendientes={},
            duenos=("main.py",),
            ambito=lambda archivo: archivo == "main.py",
        )
        esperados = sum(1 for ruta in detectores._rutas()
                        if regla.ambito(ruta.relative_to(detectores.RAIZ).as_posix()))
        parseos = []
        original = detectores.ast.parse

        def contar(*args, **kwargs):
            parseos.append(1)
            return original(*args, **kwargs)

        detectores.ast.parse = contar
        self.addCleanup(setattr, detectores.ast, "parse", original)
        primera = detectores.hallazgos_por_archivo(regla)
        segunda = detectores.hallazgos_por_archivo(regla)
        self.assertEqual(esperados, len(parseos))
        referencia = {archivo: list(hallazgos)
                      for archivo, hallazgos in primera.items()}
        for hallazgos in primera.values():
            hallazgos.append(detectores.Hallazgo("falso.py", 999))
        self.assertEqual(referencia, segunda)
        tercera = detectores.hallazgos_por_archivo(regla)
        self.assertEqual(referencia, tercera)


class TestFuentesDeMotoresLocales(unittest.TestCase):

    def test_cada_motor_local_tiene_una_fuente_y_al_reves(self):
        from guyrapu.voice import proveedores
        from scripts import armar_catalogo

        locales = {proveedor.id for proveedor in proveedores.PROVEEDORES
                   if proveedor.capacidades.local}
        fuentes = {fuente.ID for fuente in armar_catalogo.FUENTES}
        self.assertTrue(locales)
        self.assertEqual(locales, fuentes)


if __name__ == "__main__":
    unittest.main()

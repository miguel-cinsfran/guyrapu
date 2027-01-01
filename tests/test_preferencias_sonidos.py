# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la página Sonidos (con wx).

Usan un sounds.ini temporal real, nunca el de datos.
"""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

import wx

from guyrapu.core import config
from guyrapu.core import paths
from guyrapu.core import sonidos_ini
from guyrapu.core.eventos_sonido import EVENTOS
from guyrapu.ui import (columnas, filas_ajuste, formulario,
                        preferencias_sonidos, tema_de_sonido)
from guyrapu.ui.preferencias_sonidos import PaginaSonidos
from guyrapu.ui.tema import _T
from guyrapu.voice import motores
from tests.pseudo_prueba import con_pseudo, textos_sin_marcar
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import (app_de_prueba, armar_preferencias, destruir,
                                   rect_visible)


class TestPaginaSonidos(unittest.TestCase):
    def setUp(self):
        self.app = app_de_prueba()
        self.temporal = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporal.cleanup)
        self.ruta = Path(self.temporal.name) / "sounds.ini"
        self.ruta.write_text("[sonidos]\nvolumen = 0.7\ntema = default\n",
                             encoding="utf-8")
        parche = mock.patch.object(preferencias_sonidos.paths, "sounds_ini",
                                    return_value=self.ruta)
        self.addCleanup(parche.stop)
        parche.start()
        self.libro = wx.Notebook(wx.Frame(None), name="LibroPrueba")
        self.addCleanup(self.libro.GetParent().Destroy)
        self.pagina = PaginaSonidos()
        self.panel = self.pagina.construir(self.libro)

    def test_p1_familia_filtra_la_lista_y_arranca_en_todas(self):
        from guyrapu.core import eventos_sonido
        from guyrapu.core.idioma import _
        pagina = self._pagina_con_sonidos(
            "[sonidos]\nvolumen = 0.7\ntema = default\n")
        opciones = [pagina.cho_familia.GetString(i)
                    for i in range(pagina.cho_familia.GetCount())]
        self.assertEqual(
            opciones,
            [_("Todas")] + [_(nombre)
                            for _clave, nombre in eventos_sonido.FAMILIAS])
        self.assertEqual(pagina.cho_familia.GetSelection(), 0)
        self.assertEqual(pagina.cho_familia.GetName(), "Mostrar familia")
        self.assertEqual(pagina._lista.GetItemCount(), len(EVENTOS))
        self._elegir_familia(pagina, "Error")
        esperados = [evento.clave for evento in eventos_sonido.CATALOGO
                     if evento.familia == "error"]
        self.assertEqual(pagina._eventos_visibles, esperados)
        self.assertEqual(pagina._lista.GetItemCount(), len(esperados))
        self.assertEqual(pagina._lista.GetFirstSelected(), 0)
        for indice, clave in enumerate(esperados):
            self.assertEqual(
                pagina._lista.GetItemText(indice, 0),
                _(eventos_sonido.NOMBRES[clave]))

    def test_p2_secuencia_de_familias_conserva_marcas_y_guarda(self):
        pagina = self._pagina_con_sonidos(
            "[sonidos]\nvolumen = 0.7\ntema = default\nerror =\n")
        self.assertEqual(pagina._callados, {"error"})
        self.assertEqual(pagina._inicial, {"error"})
        self._elegir_familia(pagina, "Completado")
        indice_listo = pagina._eventos_visibles.index("listo")
        pagina._lista.CheckItem(indice_listo, False)
        self._elegir_familia(pagina, "Error")
        indice_error = pagina._eventos_visibles.index("error")
        self.assertFalse(pagina._lista.IsItemChecked(indice_error))
        pagina._lista.CheckItem(indice_error, True)
        with mock.patch.object(tema_de_sonido._snd, "cargar"), \
                mock.patch.object(tema_de_sonido.cfg, "cargar_sonidos",
                                  return_value={"eventos": {}}):
            self.assertTrue(pagina.guardar())
        texto = self.ruta.read_text(encoding="utf-8")
        self.assertIn("listo =", texto)
        self.assertNotIn("error =", texto)
        self.assertEqual(pagina._inicial, {"listo"})

    def test_p3_cada_fila_muestra_su_familia_aunque_se_repita(self):
        from guyrapu.core import eventos_sonido
        from guyrapu.core.idioma import _
        from guyrapu.ui.skin import tablas
        pagina = self._pagina_con_sonidos(
            "[sonidos]\nvolumen = 0.7\ntema = default\n")
        por_evento = {evento.clave: evento.familia
                      for evento in eventos_sonido.CATALOGO}
        nombres = dict(eventos_sonido.FAMILIAS)

        def comprobar(visibles):
            lista = pagina._lista
            for indice, clave in enumerate(visibles):
                esperado = _(nombres[por_evento[clave]])
                self.assertEqual(
                    tablas._texto_de(lista, indice, 1), esperado)
                self.assertEqual(lista.GetItemText(indice, 1), esperado)

        comprobar(pagina._eventos_visibles)
        self._elegir_familia(pagina, "Chat")
        comprobar(pagina._eventos_visibles)

    def test_p2_el_filtro_y_la_lista_van_en_la_seccion_avisos_y_el_tema_aparte(
            self):
        pagina = self._pagina_con_sonidos(
            "[sonidos]\nvolumen = 0.7\ntema = default\n")
        panel = pagina._panel
        panel.SetSize((760, 900))
        panel.Layout()
        from guyrapu.core.idioma import _
        titulos = [h.GetLabel() for h in panel.GetChildren()
                   if isinstance(h, wx.StaticText)
                   and formulario.es_titulo_de_seccion(h)]
        self.assertEqual(titulos, [_("Avisos")])
        rotulos = [h.GetLabel() for h in panel.GetChildren()
                   if isinstance(h, wx.StaticText)]
        self.assertIn(_("Mostrar &familia:"), rotulos)
        grupos = panel._filas_ajuste.grupos

        def grupo_de(control):
            for indice, grupo in enumerate(grupos):
                if any(control in getattr(fila, "control_windows", ())
                       for fila in grupo.filas):
                    return indice
            return None

        en_avisos = grupo_de(pagina.cho_familia)
        self.assertIsNotNone(en_avisos)
        self.assertNotEqual(grupo_de(pagina.cho_tema), en_avisos)
        titulo = next(h for h in panel.GetChildren()
                      if isinstance(h, wx.StaticText)
                      and formulario.es_titulo_de_seccion(h))
        rotulo_familia = next(h for h in panel.GetChildren()
                              if isinstance(h, wx.StaticText)
                              and h.GetLabel() == _("Mostrar &familia:"))
        lista = pagina._lista
        self.assertLess(rect_visible(titulo).y, rect_visible(rotulo_familia).y)
        self.assertLess(rect_visible(pagina.cho_familia).y,
                        rect_visible(lista).y)
        self.assertLess(rect_visible(lista).y, rect_visible(pagina._btn_oir).y)
        self.assertLess(rect_visible(pagina.cho_tema).y, rect_visible(titulo).y)

    def _pagina_con_sonidos(self, contenido):
        self.ruta.write_text(contenido, encoding="utf-8")
        libro = wx.Notebook(wx.Frame(None), name="LibroPruebaSonidos")
        self.addCleanup(libro.GetParent().Destroy)
        pagina = PaginaSonidos()
        pagina.construir(libro)
        return pagina

    def _elegir_familia(self, pagina, nombre):
        opciones = [pagina.cho_familia.GetString(i)
                    for i in range(pagina.cho_familia.GetCount())]
        pagina.cho_familia.SetSelection(opciones.index(nombre))
        evento = wx.CommandEvent(wx.wxEVT_CHOICE,
                                 pagina.cho_familia.GetId())
        evento.SetEventObject(pagina.cho_familia)
        pagina.cho_familia.GetEventHandler().ProcessEvent(evento)

    def _pagina_con_temas(self, temas, actual):
        with mock.patch.object(tema_de_sonido.cfg,
                               "listar_temas_sonido", return_value=temas), \
                mock.patch.object(tema_de_sonido.cfg,
                                  "tema_sonido_actual", return_value=actual):
            libro = wx.Notebook(wx.Frame(None), name="LibroPruebaTema")
            self.addCleanup(libro.GetParent().Destroy)
            pagina = PaginaSonidos()
            pagina.construir(libro)
        return pagina

    def test_lista_con_todas_las_filas_marcadas(self):
        self.assertEqual(self.pagina._lista.GetItemCount(), len(EVENTOS))
        for indice in range(len(EVENTOS)):
            self.assertTrue(self.pagina._lista.IsItemChecked(indice))

    def test_destildar_y_guardar_escribe_la_linea_vacia_y_recarga(self):
        self.pagina._lista.CheckItem(0, False)
        with mock.patch.object(tema_de_sonido._snd, "cargar") as cargar, \
                mock.patch.object(tema_de_sonido.cfg, "cargar_sonidos",
                                   return_value={"eventos": {}}) as fabrica:
            self.assertTrue(self.pagina.guardar())
            fabrica.assert_called_once_with()
            cargar.assert_called_once_with({"eventos": {}})
        texto = self.ruta.read_text(encoding="utf-8")
        self.assertIn(f"{EVENTOS[0]} =", texto)

    def test_sin_cambios_no_escribe(self):
        with mock.patch.object(sonidos_ini.archivos,
                               "escribir_texto_atomico") as escribir:
            self.assertTrue(self.pagina.guardar())
            escribir.assert_not_called()

    def test_boton_llama_con_la_ruta_del_tema(self):
        from guyrapu.core import eventos_sonido
        indice = next(i for i, evento in enumerate(EVENTOS)
                      if evento not in eventos_sonido.SONIDOS)
        self.pagina._lista.Select(indice)
        with mock.patch.object(preferencias_sonidos._snd,
                               "reproducir_archivo") as oir:
            self.pagina._on_oir(None)
            oir.assert_called_once()
            ruta = str(oir.call_args.args[0])
            self.assertTrue(ruta.endswith(f"{EVENTOS[indice]}.wav"))

    def test_oir_usa_el_sonido_asignado_si_falta_el_del_evento(self):
        from guyrapu.core import eventos_sonido
        tema = Path(self.temporal.name) / "sounds" / "themes" / "default"
        tema.mkdir(parents=True)
        asignada = tema / "otro.wav"
        asignada.write_bytes(b"RIFF")
        evento = EVENTOS[0]
        with mock.patch.dict(eventos_sonido.SONIDOS, {evento: "otro"}), \
                mock.patch.object(preferencias_sonidos.paths,
                                  "carpeta_sonidos",
                                  return_value=Path(self.temporal.name) / "sounds"), \
                mock.patch.object(preferencias_sonidos._snd,
                                  "reproducir_archivo") as oir:
            self.pagina._on_oir(None)
        oir.assert_called_once_with(asignada)

    def test_sin_fila_elegida_no_hace_nada(self):
        self.pagina._lista.Select(0, False)
        with mock.patch.object(preferencias_sonidos._snd,
                               "reproducir_archivo") as oir:
            self.pagina._on_oir(None)
            oir.assert_not_called()

    def test_rotulo_con_mnemonico_antes_de_la_lista(self):
        rotulos = [c for c in self.panel.GetChildren()
                   if isinstance(c, wx.StaticText)]
        self.assertIn("&Sonidos:", [r.GetLabel() for r in rotulos])

    def test_el_panel_es_de_filas_y_el_tema_va_en_la_superficie(self):
        self.assertTrue(filas_ajuste.activa(self.panel))
        self.assertEqual(getattr(self.pagina.cho_tema, "_fondo_grupo", None),
                         _T.field)
        self.assertIsNone(getattr(self.pagina._lista, "_fondo_grupo", None))

    def test_el_tema_esta_a_cuatro_pixeles_de_su_rotulo(self):
        control = self.pagina.cho_tema
        self.panel.Layout()
        etiqueta = [h for h in self.panel.GetChildren()
                    if isinstance(h, wx.StaticText)
                    and h.GetLabel() == "&Tema de sonido:"][0]
        rect = rect_visible(control)
        self.assertGreater(rect.x, etiqueta.GetPosition().x)
        self.assertEqual(
            rect.x - (etiqueta.GetPosition().x
                      + etiqueta.GetSize().width),
            control.FromDIP(16))

    def test_la_lista_ocupa_el_alto_libre(self):
        def buscar(sizer):
            for it in sizer.GetChildren():
                if it.GetWindow() is self.pagina._lista:
                    return it
                if it.GetSizer() is not None:
                    hallado = buscar(it.GetSizer())
                    if hallado is not None:
                        return hallado
            return None

        item = buscar(self.panel.GetSizer())
        self.assertIsNotNone(item)
        self.assertEqual(item.GetProportion(), 1)

    def test_la_lista_esta_alineada_con_el_combinado_del_tema(self):
        self.panel.Layout()
        self.assertEqual(rect_visible(self.pagina._lista).x,
                         formulario.MARGEN)
        self.assertNotEqual(rect_visible(self.pagina._lista).x,
                            rect_visible(self.pagina.cho_tema).x)

    def test_el_boton_oir_va_a_su_ancho_natural(self):
        (self.ruta.parent / "config.ini").write_text(
            config._CONFIG_FALLBACK, encoding="utf-8")
        parche = redirigir_rutas(self.ruta.parent)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)
        with mock.patch.object(motores, "listar_voces",
                               return_value=["Voz de prueba"]):
            dialogo = armar_preferencias({}, "Sonidos")
        self.addCleanup(destruir, dialogo)
        boton = dialogo.pagina_sonidos._btn_oir
        self.assertEqual(boton.GetSize().width, boton.GetBestSize().width)

    def test_primera_fila_es_listo_con_su_familia(self):
        from guyrapu.core import eventos_sonido
        self.assertEqual(self.pagina._lista.GetItemText(0, 0),
                         eventos_sonido.NOMBRES["listo"])
        self.assertEqual(self.pagina._lista.GetItemText(0, 1), "Completado")

    def test_filas_agrupadas_por_familia_en_orden(self):
        from guyrapu.core import eventos_sonido
        orden = [clave for clave, _nombre in eventos_sonido.FAMILIAS]
        por_evento = {evento.clave: evento.familia
                      for evento in eventos_sonido.CATALOGO}
        vistos = [por_evento[evento]
                  for evento in self.pagina._eventos_visibles]
        self.assertEqual(list(dict.fromkeys(vistos)), orden)
        self.assertEqual(vistos, sorted(vistos, key=orden.index))

    def test_destildar_chat_cortado_calla_solo_ese_evento(self):
        indice = self.pagina._eventos_visibles.index("chat_cortado")
        self.pagina._lista.CheckItem(indice, False)
        with mock.patch.object(preferencias_sonidos._snd, "cargar"), \
                mock.patch.object(tema_de_sonido.cfg, "cargar_sonidos",
                                   return_value={"eventos": {}}):
            self.assertTrue(self.pagina.guardar())
        texto = self.ruta.read_text(encoding="utf-8")
        self.assertIn("chat_cortado =", texto)
        for evento in ("listo", "error", "mensaje_nuevo", "app_inicio"):
            self.assertNotIn(f"{evento} =", texto)

    def test_reproducir_sobre_chat_cortado_pide_su_archivo(self):
        indice = self.pagina._eventos_visibles.index("chat_cortado")
        self.pagina._lista.Select(indice)
        with mock.patch.object(preferencias_sonidos, "_ruta_evento",
                               return_value=Path("elegido.wav")) as ruta, \
                mock.patch.object(preferencias_sonidos._snd,
                                  "reproducir_archivo") as oir:
            self.pagina._on_oir(None)
        ruta.assert_called_once_with("chat_cortado",
                                     self.pagina._tema.elegido())
        oir.assert_called_once_with(Path("elegido.wav"))

    def test_nombres_y_familias_pasan_por_traduccion(self):
        with con_pseudo():
            libro = wx.Notebook(wx.Frame(None), name="LibroPrueba")
            self.addCleanup(libro.GetParent().Destroy)
            pagina = PaginaSonidos()
            pagina.construir(libro)
            for indice in range(pagina._lista.GetItemCount()):
                for columna in (0, 1):
                    self.assertTrue(
                        pagina._lista.GetItemText(indice, columna)
                        .startswith("[¡"), (indice, columna))

    def test_primera_fila_elegida_al_cargar(self):
        from guyrapu.core import eventos_sonido
        self.assertEqual(self.pagina._lista.GetFirstSelected(), 0)
        with mock.patch.object(preferencias_sonidos._snd,
                               "reproducir_archivo") as oir:
            self.pagina._on_oir(None)
            oir.assert_called_once()
            ruta = str(oir.call_args.args[0])
        archivo = eventos_sonido.SONIDOS.get(EVENTOS[0], EVENTOS[0])
        self.assertTrue(ruta.endswith(f"{archivo}.wav"))

    def test_elegir_tema_en_control_suena_muestra(self):
        from guyrapu.core import config as cfg
        pagina = self._pagina_con_temas(["default", "suave"], "default")
        pagina.cho_tema.SetStringSelection("Suave")
        evento = wx.CommandEvent(wx.wxEVT_CHOICE, pagina.cho_tema.GetId())
        evento.SetEventObject(pagina.cho_tema)
        evento.SetInt(pagina.cho_tema.GetSelection())
        esperada = cfg.ruta_muestra_tema("suave")
        with mock.patch.object(preferencias_sonidos._snd,
                               "reproducir_archivo") as sonar:
            pagina.cho_tema.GetEventHandler().ProcessEvent(evento)
        sonar.assert_called_once_with(esperada)

    def test_oir_usa_el_tema_elegido_sin_guardarlo(self):
        pagina = self._pagina_con_temas(["default", "suave"], "default")
        pagina.cho_tema.SetStringSelection("Suave")
        pagina._lista.Select(EVENTOS.index("mensaje_nuevo"))
        with mock.patch.object(preferencias_sonidos._snd,
                               "reproducir_archivo") as oir:
            pagina._on_oir(None)
        oir.assert_called_once()
        ruta = Path(oir.call_args.args[0])
        self.assertEqual(ruta.name, "mensaje_nuevo.wav")
        self.assertEqual(ruta.parent.name, "suave")
        self.assertIn("tema = default", self.ruta.read_text(encoding="utf-8"))

    def test_archivo_propio_de_sounds_ini_gana_al_tema_elegido(self):
        propia = Path(self.temporal.name) / "propio.wav"
        self.ruta.write_text(
            "[sonidos]\nvolumen = 0.7\ntema = default\n"
            f"{EVENTOS[0]} = {propia}\n", encoding="utf-8")
        pagina = self._pagina_con_temas(["default", "suave"], "default")
        pagina.cho_tema.SetStringSelection("Suave")
        pagina._lista.Select(0)
        with mock.patch.object(preferencias_sonidos._snd,
                               "reproducir_archivo") as oir:
            pagina._on_oir(None)
        oir.assert_called_once_with(propia)

    def test_guardar_tema_y_callados_en_el_mismo_archivo(self):
        pagina = self._pagina_con_temas(["default", "suave"], "default")
        pagina.cho_tema.SetStringSelection("Suave")
        pagina._lista.CheckItem(0, False)
        with mock.patch.object(preferencias_sonidos._snd, "cargar") as cargar, \
                mock.patch.object(tema_de_sonido.cfg, "cargar_sonidos",
                                   return_value={"eventos": {}}) as fabrica:
            self.assertTrue(pagina.guardar())
        fabrica.assert_called_once_with()
        cargar.assert_called_once_with({"eventos": {}})
        texto = self.ruta.read_text(encoding="utf-8")
        self.assertIn("tema = suave", texto)
        self.assertIn(f"{EVENTOS[0]} =", texto)

    def test_elegir_suave_guarda_la_carpeta_en_minuscula(self):
        pagina = self._pagina_con_temas(["default", "suave"], "default")
        pagina.cho_tema.SetStringSelection("Suave")
        with mock.patch.object(tema_de_sonido._snd, "cargar") as cargar, \
                mock.patch.object(tema_de_sonido.cfg, "cargar_sonidos",
                                   return_value={"eventos": {}}) as fabrica:
            self.assertTrue(pagina.guardar())
        fabrica.assert_called_once_with()
        cargar.assert_called_once_with({"eventos": {}})
        texto = self.ruta.read_text(encoding="utf-8")
        self.assertIn("tema = suave", texto)

    def test_default_se_muestra_como_predeterminado(self):
        pagina = self._pagina_con_temas(["default", "suave"], "default")
        self.assertEqual(pagina.cho_tema.GetString(0), "Predeterminado")
        self.assertEqual(pagina.cho_tema.GetString(1), "Suave")

    def test_columnas_se_reparten_el_ancho_de_la_lista(self):
        lista = self.pagina._lista
        lista.SetSize((500, 300))
        lista.SendSizeEvent()
        self.assertEqual(lista.GetColumnWidth(0) + lista.GetColumnWidth(1),
                         lista.GetClientSize().width)
        self.assertGreater(lista.GetColumnWidth(0), 0)
        self.assertGreater(lista.GetColumnWidth(1), 0)
        self.assertGreater(lista.GetColumnWidth(0), lista.GetColumnWidth(1))

    def test_p1_las_columnas_no_se_reescriben_si_el_ancho_no_cambia(self):
        lista = self.pagina._lista
        lista.SetSize((500, 300))
        lista.SendSizeEvent()
        original = wx.ListCtrl.SetColumnWidth
        pedidos = []

        def contar(control, indice, ancho):
            pedidos.append((indice, ancho))
            return original(control, indice, ancho)

        with mock.patch.object(wx.ListCtrl, "SetColumnWidth", contar):
            lista.SendSizeEvent()
        self.assertEqual(pedidos, [])

    def test_p1_cambiar_un_estado_no_vuelve_a_medir(self):
        lista = self.pagina._lista
        lista.SetSize((500, 300))
        lista.SendSizeEvent()
        original = wx.ListCtrl.SetColumnWidth
        pedidos = []

        def contar(control, indice, ancho):
            pedidos.append((indice, ancho))
            return original(control, indice, ancho)

        with mock.patch.object(columnas, "_minimo_columna",
                               side_effect=AssertionError("midió")) as medir, \
                mock.patch.object(wx.ListCtrl, "SetColumnWidth", contar):
            lista.CheckItem(0, False)
            lista.SendSizeEvent()
        self.assertEqual(pedidos, [])
        medir.assert_not_called()

    def test_mnemonicos_no_chocan_con_guardar(self):
        letras = []
        for control in self.panel.GetChildren():
            etiqueta = control.GetLabel() if hasattr(control, "GetLabel") else ""
            if "&" in etiqueta:
                letras.append(etiqueta.split("&", 1)[1][:1].lower())
        self.assertEqual(len(letras), len(set(letras)), letras)
        self.assertNotIn("g", letras)
        self.assertNotIn("c", letras)

    def test_no_queda_ningun_texto_visible_sin_envolver(self):
        with con_pseudo():
            libro = wx.Notebook(wx.Frame(None), name="LibroPrueba")
            self.addCleanup(libro.GetParent().Destroy)
            pagina = PaginaSonidos()
            panel = pagina.construir(libro)
            # Los nombres de los temas son datos de afuera, como los de las voces.
            temas = tema_de_sonido.cfg.listar_temas_sonido()
            visibles = [t[:1].upper() + t[1:] for t in temas if t != "default"]
            sin_marcar = textos_sin_marcar(panel, propios=temas + visibles)

        self.assertEqual([], sin_marcar)

    def test_accion_del_menu_pide_el_mismo_archivo_que_el_boton(self):
        indice = self.pagina._eventos_visibles.index("chat_cortado")
        self.pagina._lista.Select(indice)

        def hacer_clic(menu, _posicion=None):
            items = menu.GetMenuItems()
            self.assertEqual([item.GetItemLabel() for item in items],
                             ["&Reproducir sonido"])
            menu.ProcessEvent(wx.CommandEvent(
                wx.wxEVT_MENU, items[0].GetId()))

        with mock.patch.object(preferencias_sonidos._snd,
                               "reproducir_archivo") as oir:
            self.pagina._on_oir(None)
            del_boton = oir.call_args.args[0]
            oir.reset_mock()
            with mock.patch.object(self.pagina._lista, "PopupMenu",
                                   side_effect=hacer_clic):
                self.pagina._pieza._abrir_menu()
            oir.assert_called_once_with(del_boton)


if __name__ == "__main__":
    unittest.main()

# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las fichas de accesibilidad de las ventanas del carril de NVDA.

Las pruebas con ventanas abren un diálogo real y leen lo que Windows entrega
por MSAA. Las de las órdenes no abren ventanas: reemplazan el recorrido de la
aplicación y miran qué archivos quedan, qué se informa y qué código sale.
"""

import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import wx

from guyrapu.ui import accesibilidad
from qa import ventanas_escritorio
from qa.nvda import (
    ficha_lectura, fichas, fichas_galeria, reglas_ficha, ventanas_app,
    ventanas_principal)
from tests.ventanas_prueba import app_de_prueba, destruir


class _PanelDeFoco(wx.Panel):

    def __init__(self, parent):
        super().__init__(parent, name="Panel de prueba")
        self.acepta = True

    def AcceptsFocus(self):
        return self.acepta

    def AcceptsFocusFromKeyboard(self):
        return self.acepta

    def AcceptsFocusRecursively(self):
        return self.acepta


class TestRenglon(unittest.TestCase):

    def test_tiene_los_campos_y_los_estados_en_ingles_y_ordenados(self):
        parada = {
            "fase": "ida", "nombre": "Aceptar", "rol": 43,
            "estados": ["FOCUSABLE", "FOCUSED", "CHECKED"], "valor": "",
            "descripcion": "", "atajo": "Alt+a", "grupo": "Recuadro",
        }
        linea = ficha_lectura.renglon(parada)
        self.assertIn("fase=ida", linea)
        self.assertIn("nombre='Aceptar'", linea)
        self.assertIn("rol=43", linea)
        self.assertIn("estados=['CHECKED', 'FOCUSABLE']", linea)
        self.assertNotIn("FOCUSED", linea)
        self.assertIn("valor=''", linea)
        self.assertIn("descripcion=''", linea)
        self.assertIn("atajo='Alt+a'", linea)
        self.assertIn("grupo='Recuadro'", linea)

    def test_parada_sin_lista_ni_motivo_da_el_renglon_de_hoy(self):
        parada = {
            "fase": "ida", "nombre": "Aceptar", "rol": 43,
            "estados": ["FOCUSABLE"], "valor": "", "descripcion": "",
            "atajo": "", "grupo": "",
        }
        self.assertEqual(
            ficha_lectura.renglon(parada),
            "fase=ida nombre='Aceptar' rol=43 estados=['FOCUSABLE'] "
            "valor='' descripcion='' atajo='' grupo='' dentro_de=[]")

    def test_lo_variable_y_la_carpeta_temporal_se_reemplazan_igual(self):
        parada = {
            "fase": "ida", "nombre": "Estado", "rol": 42,
            "estados": [], "valor": "Revisa antes de transmitir",
            "descripcion": "", "atajo": "", "grupo": "",
        }
        con_variable = ficha_lectura.renglon(parada, ("Estado",))
        self.assertIn("valor=''", con_variable)
        self.assertIn("grupo=''", con_variable)
        otra = {
            **parada, "nombre": "Archivo",
            "valor": r"C:\Users\Alguien\AppData\Local\Temp\tmpabc\ficha.txt",
        }
        sin_temporal = ficha_lectura.renglon(otra)
        self.assertIn("<temporal>", sin_temporal)
        self.assertNotIn("tmpabc", sin_temporal)


class TestComparar(unittest.TestCase):

    def _carpetas(self, vieja, nueva):
        base = tempfile.TemporaryDirectory()
        self.addCleanup(base.cleanup)
        raiz = Path(base.name)
        for nombre, archivos in (("vieja", vieja), ("nueva", nueva)):
            carpeta = raiz / nombre
            carpeta.mkdir()
            for ventana, texto in archivos.items():
                (carpeta / f"{ventana}.txt").write_text(
                    texto, encoding="utf-8")
        return raiz / "vieja", raiz / "nueva"

    def test_dice_las_que_cambiaron_faltan_o_sobran_y_devuelve_siete(self):
        vieja, nueva = self._carpetas(
            {"igual": "a\n", "cambia": "uno\n", "falta": "x\n"},
            {"igual": "a\n", "cambia": "dos\n", "sobra": "y\n"})
        salida = io.StringIO()
        with mock.patch.object(
                fichas, "nombre_escritorio",
                side_effect=AssertionError("no abre el escritorio")), \
                contextlib.redirect_stdout(salida):
            codigo = fichas.main(
                ["comparar", str(vieja), str(nueva)])
        self.assertEqual(codigo, 7)
        self.assertEqual(salida.getvalue().splitlines(),
                         ["cambia", "falta", "sobra"])

    def test_si_todas_son_iguales_devuelve_cero_y_no_dice_nada(self):
        vieja, nueva = self._carpetas(
            {"a": "uno\n", "b": "dos\n"}, {"a": "uno\n", "b": "dos\n"})
        salida = io.StringIO()
        with contextlib.redirect_stdout(salida):
            codigo = fichas.main(["comparar", str(vieja), str(nueva)])
        self.assertEqual(codigo, 0)
        self.assertEqual(salida.getvalue(), "")


class TestSacar(unittest.TestCase):

    def _entradas(self, nombres):
        return [{"nombre": nombre} for nombre in nombres]

    def test_sin_ventanas_pedidas_estan_las_de_las_dos_tablas(self):
        nombres = [entrada["nombre"]
                   for entrada in fichas.elegir_entradas([])]
        esperados = ([entrada["nombre"] for entrada in ventanas_app.VENTANAS]
                     + [entrada["nombre"]
                        for entrada in ventanas_principal.VENTANAS])
        for nombre in esperados:
            self.assertIn(nombre, nombres)
        self.assertEqual(len(nombres), len(set(nombres)))

    def test_el_reparto_es_por_orden_salteado(self):
        entradas = self._entradas([str(i) for i in range(10)])
        partes = fichas.repartir(entradas, 4)
        self.assertEqual(
            [[e["nombre"] for e in parte] for parte in partes],
            [["0", "4", "8"], ["1", "5", "9"], ["2", "6"], ["3", "7"]])

    def test_sacar_reparte_entre_cuatro_y_acepta_otro_numero(self):
        entradas = self._entradas([str(i) for i in range(10)])
        vistos = []

        def falso(parte):
            vistos.append(tuple(e["nombre"] for e in parte))
            return [(e["nombre"], "x\n", None) for e in parte]

        with tempfile.TemporaryDirectory() as base, \
                mock.patch.dict(os.environ, {}), \
                mock.patch.object(fichas, "nombre_escritorio",
                                  return_value="ytchat-pruebas"), \
                mock.patch.object(fichas, "elegir_entradas",
                                  return_value=entradas), \
                mock.patch.object(fichas, "_recorrer_parte",
                                  side_effect=falso):
            self.assertEqual(fichas.main(
                ["sacar", "--salida", base]), 0)
            self.assertEqual(len(vistos), 4)
            self.assertEqual(
                sorted(vistos, key=lambda parte: int(parte[0])),
                [("0", "4", "8"), ("1", "5", "9"),
                 ("2", "6"), ("3", "7")])
            vistos.clear()
            self.assertEqual(fichas.main(
                ["sacar", "--salida", base, "--procesos", "2"]), 0)
            self.assertEqual(
                sorted(vistos, key=lambda parte: int(parte[0])),
                [("0", "2", "4", "6", "8"),
                 ("1", "3", "5", "7", "9")])

    def test_una_ventana_que_falla_no_deja_ficha_y_las_demas_salen(self):
        entradas = self._entradas(["uno", "dos"])
        resultados = {
            "uno": ("uno", "fase=ida\n", None),
            "dos": ("dos", None, "el primer control no tomó el foco"),
        }

        def falso(parte):
            return [resultados[e["nombre"]] for e in parte]

        with tempfile.TemporaryDirectory() as base:
            salida = Path(base) / "fichas"
            texto = io.StringIO()
            with mock.patch.dict(os.environ, {}), \
                    mock.patch.object(fichas, "nombre_escritorio",
                                      return_value="ytchat-pruebas"), \
                    mock.patch.object(fichas, "elegir_entradas",
                                      return_value=entradas), \
                    mock.patch.object(fichas, "_recorrer_parte",
                                      side_effect=falso), \
                    contextlib.redirect_stdout(texto):
                codigo = fichas.main(
                    ["sacar", "--salida", str(salida),
                     "--procesos", "1"])
            self.assertEqual(codigo, 1)
            self.assertEqual(
                (salida / "uno.txt").read_text(encoding="utf-8"),
                "fase=ida\n")
            self.assertFalse((salida / "dos.txt").exists())
            self.assertIn("dos", texto.getvalue())
            self.assertIn("el primer control no tomó el foco",
                          texto.getvalue())

    def test_una_ventana_que_falla_borra_la_ficha_vieja(self):
        entradas = self._entradas(["dos"])

        def falso(parte):
            return [("dos", None, "falló el recorrido")]

        with tempfile.TemporaryDirectory() as base:
            salida = Path(base) / "fichas"
            salida.mkdir()
            (salida / "dos.txt").write_text("vieja\n", encoding="utf-8")
            with mock.patch.dict(os.environ, {}), \
                    mock.patch.object(fichas, "nombre_escritorio",
                                      return_value="ytchat-pruebas"), \
                    mock.patch.object(fichas, "elegir_entradas",
                                      return_value=entradas), \
                    mock.patch.object(fichas, "_recorrer_parte",
                                      side_effect=falso), \
                    contextlib.redirect_stdout(io.StringIO()):
                codigo = fichas.main(
                    ["sacar", "--salida", str(salida),
                     "--procesos", "1"])
            self.assertEqual(codigo, 1)
            self.assertFalse((salida / "dos.txt").exists())

    def test_sacar_pone_la_variable_del_modo_mudo(self):
        entradas = self._entradas(["uno"])
        vistos = []

        def falso(parte):
            vistos.append(os.environ.get("GUYRAPU_QA_FICHAS"))
            return [("uno", "x\n", None)]

        with tempfile.TemporaryDirectory() as base, \
                mock.patch.dict(os.environ, {}), \
                mock.patch.object(fichas, "nombre_escritorio",
                                  return_value="ytchat-pruebas"), \
                mock.patch.object(fichas, "elegir_entradas",
                                  return_value=entradas), \
                mock.patch.object(fichas, "_recorrer_parte",
                                  side_effect=falso):
            self.assertEqual(fichas.main(
                ["sacar", "--salida", base, "--procesos", "1"]), 0)
        self.assertEqual(vistos, ["1"])

    def test_sacar_se_niega_en_el_escritorio_visible_con_codigo_dos(self):
        with tempfile.TemporaryDirectory() as base, \
                mock.patch.dict(os.environ, {}), \
                mock.patch.object(fichas, "nombre_escritorio",
                                  return_value="Default"), \
                mock.patch.object(fichas, "_recorrer_parte") as recorrer, \
                contextlib.redirect_stdout(io.StringIO()):
            salida = Path(base) / "fichas"
            codigo = fichas.main(["sacar", "--salida", str(salida)])
        self.assertEqual(codigo, 2)
        recorrer.assert_not_called()
        self.assertFalse(salida.exists())


class _BancoDePreguntas:
    """Muestra la segunda pregunta recién después de cerrar la primera."""

    def __init__(self, apariciones):
        self.apariciones = list(apariciones)
        self.cerradas = 0

    def ventanas(self):
        visible = self.apariciones.pop(0) if self.apariciones else False
        return [{"titulo": "Antes de transmitir", "visible": visible}]

    def pedir(self, orden, **_datos):
        self.cerradas += orden == "cerrar_ventana"


class TestCerrarVentana(unittest.TestCase):

    def test_cierra_la_pregunta_que_aparece_despues_con_el_mismo_titulo(self):
        banco = _BancoDePreguntas([True, False, True, True, False, False])
        with mock.patch.object(fichas.time, "sleep"):
            fichas._cerrar_ventana(banco, "Antes de transmitir")
        self.assertEqual(banco.cerradas, 2)


class TestFichaDeDialogo(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.titulo = f"Ficha de prueba {self._testMethodName}"
        self.dialogo, self.controles = self._crear(self.titulo)
        self.addCleanup(destruir, self.dialogo)

    def _crear(self, titulo):
        dialogo = wx.Dialog(None, title=titulo)
        boton = wx.Button(dialogo, label="&Aceptar", name="Aceptar")
        casilla = wx.CheckBox(dialogo, label="Casilla de prueba",
                              name="Casilla")
        casilla.SetValue(True)
        campo = wx.TextCtrl(dialogo, name="Campo con nombre")
        accesibilidad.nombre_accesible(campo, "Campo con nombre")
        lista = wx.ListBox(
            dialogo, choices=["uno", "dos", "tres"], name="Lista de prueba",
            style=wx.LB_SINGLE)
        accesibilidad.nombre_accesible(lista, "Lista de prueba")
        lista.SetSelection(0)
        combo = wx.Choice(dialogo, choices=["uno", "dos", "tres"],
                          name="Desplegable")
        accesibilidad.nombre_accesible(combo, "Desplegable")
        combo.SetSelection(1)
        etiqueta = wx.StaticText(dialogo, label="Etiqueta de prueba")
        oculta = wx.StaticText(dialogo, label="Etiqueta oculta")
        oculta.Hide()
        panel = _PanelDeFoco(dialogo)
        accesibilidad.nombre_accesible(panel, "Panel de prueba")
        panel.SetCanFocus(True)
        panel.boton_uno = wx.Button(panel, label="Uno", name="Boton uno")
        panel.boton_dos = wx.Button(panel, label="Dos", name="Boton dos")
        caja_panel = wx.BoxSizer(wx.HORIZONTAL)
        caja_panel.Add(panel.boton_uno, 0, wx.ALL, 4)
        caja_panel.Add(panel.boton_dos, 0, wx.ALL, 4)
        panel.SetSizer(caja_panel)
        caja = wx.BoxSizer(wx.VERTICAL)
        for control in (boton, casilla, campo, lista, combo, etiqueta,
                        panel):
            caja.Add(control, 0, wx.EXPAND | wx.ALL, 6)
        dialogo.SetSizer(caja)
        dialogo.Show()
        wx.SafeYield()
        visibles = [handle for handle, _titulo, _pid
                    in ventanas_escritorio.ventanas_visibles()]
        self.assertIn(int(dialogo.GetHandle()), visibles)
        boton.SetFocus()
        wx.SafeYield()
        controles = {
            "boton": boton, "casilla": casilla, "campo": campo,
            "lista": lista, "combo": combo, "etiqueta": etiqueta,
            "panel": panel,
        }
        return dialogo, controles

    def _ficha(self):
        resultado = ventanas_principal.carril_ficha(None, self.titulo)
        return ficha_lectura.texto(resultado["cuadro"],
                                   resultado["paradas"])

    def test_la_ficha_empieza_por_el_cuadro_con_titulo_y_etiquetas(self):
        primera = self._ficha().splitlines()[0]
        self.assertTrue(primera.startswith("cuadro titulo="))
        self.assertIn(self.titulo, primera)
        self.assertIn("Etiqueta de prueba", primera)
        self.assertNotIn("Etiqueta oculta", primera)

    def _fila(self, ficha, nombre):
        for linea in ficha.splitlines():
            if f"nombre={nombre!r} " in linea:
                return linea
        self.fail(f"la ficha no tiene a {nombre!r}: {ficha}")

    def test_cambia_el_nombre_de_un_boton(self):
        base = self._ficha()
        self.assertIn("nombre='Aceptar'", base)
        self.controles["boton"].SetLabel("&Guardar")
        wx.SafeYield()
        nueva = self._ficha()
        self.assertNotEqual(base, nueva)
        self.assertIn("nombre='Guardar'", nueva)

    def test_cambia_la_letra_de_acceso(self):
        base = self._ficha()
        self.assertIn("atajo='Alt+a'", base)
        self.controles["boton"].SetLabel("Aceptar")
        wx.SafeYield()
        nueva = self._ficha()
        self.assertNotEqual(base, nueva)
        self.assertNotIn("atajo='Alt+a'", nueva)

    def test_cambia_el_estado_de_la_casilla(self):
        base = self._ficha()
        self.assertIn("CHECKED", self._fila(base, "Casilla de prueba"))
        self.controles["casilla"].SetValue(False)
        wx.SafeYield()
        nueva = self._ficha()
        self.assertNotEqual(base, nueva)
        self.assertNotIn("CHECKED", self._fila(nueva, "Casilla de prueba"))

    def test_cambia_el_orden_de_tab(self):
        base = self._ficha()
        self.controles["campo"].MoveBeforeInTabOrder(
            self.controles["boton"])
        wx.SafeYield()
        nueva = self._ficha()
        self.assertNotEqual(base, nueva)

    def test_cambia_lo_elegido_en_la_lista(self):
        base = self._ficha()
        fila = self._fila(base, "Lista de prueba")
        self.assertIn("elegido_nombre='uno'", fila)
        self.assertIn("elegido_rol=", fila)
        self.assertIn("elegido_estados=", fila)
        self.controles["lista"].SetSelection(2)
        wx.SafeYield()
        nueva = self._ficha()
        self.assertNotEqual(base, nueva)
        fila_nueva = self._fila(nueva, "Lista de prueba")
        self.assertIn("elegido_nombre='tres'", fila_nueva)

    def test_en_un_desplegable_suma_lo_elegido(self):
        base = self._ficha()
        fila = self._fila(base, "Desplegable")
        self.assertIn("elegido_nombre='dos'", fila)
        self.assertIn("elegido_rol=34", fila)
        self.assertIn("SELECTED", fila)

    def test_cambia_un_panel_que_no_acepta_foco_por_teclado(self):
        base = self._ficha()
        self.controles["panel"].acepta = False
        wx.SafeYield()
        nueva = self._ficha()
        self.assertNotEqual(base, nueva)

    def test_recorrido_ida_y_vuelta_vuelve_al_primer_control(self):
        resultado = ventanas_principal.carril_ficha(None, self.titulo)
        paradas = resultado["paradas"]
        fases = [parada["fase"] for parada in paradas]
        self.assertIn("vuelta", fases)
        corte = fases.index("vuelta")
        self.assertTrue(fases[:corte])
        self.assertTrue(all(fase == "ida" for fase in fases[:corte]))
        self.assertTrue(all(fase == "vuelta" for fase in fases[corte:]))
        ida = [parada["nombre"] for parada in paradas[:corte]]
        vuelta = [parada["nombre"] for parada in paradas[corte:]]
        self.assertEqual(ida[-1], "Aceptar")
        self.assertEqual(vuelta[-1], "Aceptar")
        self.assertEqual(ida[:-1], list(reversed(vuelta[:-1])))

    def test_dos_recorridos_del_mismo_dialogo_dan_la_misma_ficha(self):
        primera = self._ficha().encode("utf-8")
        segunda = self._ficha().encode("utf-8")
        self.assertEqual(primera, segunda)


class TestFichaDeControles(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _dialogo_pestanas(self, propietario):
        dialogo = wx.Dialog(None, title=f"Pestañas {propietario}",
                            name="DialogoPestanas")
        self.addCleanup(destruir, dialogo)
        antes = wx.Button(dialogo, label="Antes", name="Antes")
        nb = wx.Notebook(dialogo, name="PestanasR")
        pag1 = wx.Panel(nb, name="PaginaUno")
        uno = wx.Button(pag1, label="Uno", name="Uno")
        uno_bis = wx.Button(pag1, label="Uno bis", name="Uno bis")
        pag2 = wx.Panel(nb, name="PaginaDos")
        dos = wx.Button(pag2, label="Dos", name="Dos")
        for pag, botones in ((pag1, (uno, uno_bis)), (pag2, (dos,))):
            caja_pag = wx.BoxSizer(wx.VERTICAL)
            for boton in botones:
                caja_pag.Add(boton, 0, wx.ALL, 4)
            pag.SetSizer(caja_pag)
        nb.AddPage(pag1, "Primera")
        nb.AddPage(pag2, "Segunda")
        despues = wx.Button(dialogo, label="Después", name="Despues")
        caja = wx.BoxSizer(wx.VERTICAL)
        for control in (antes, nb, despues):
            caja.Add(control, 0, wx.ALL, 4)
        dialogo.SetSizer(caja)
        dialogo.Show()
        dialogo.Layout()
        wx.SafeYield()
        return dialogo, nb, {"uno": uno, "dos": dos, "antes": antes,
                             "despues": despues}

    def test_r1_cuadro_numerico_se_lee_por_la_ventana_con_foco(self):
        dialogo = wx.Dialog(None, title="Cuadro numérico",
                            name="DialogoContador")
        self.addCleanup(destruir, dialogo)
        etiqueta = wx.StaticText(dialogo, label="&Segundos en pantalla:")
        spin = accesibilidad.ContadorAccesible(
            dialogo, min=3, max=60, initial=8, name="Segundos en pantalla")
        accesibilidad.nombre_accesible(spin, "Segundos en pantalla")
        caja = wx.BoxSizer(wx.VERTICAL)
        caja.Add(etiqueta, 0, wx.ALL, 6)
        caja.Add(spin, 0, wx.ALL, 6)
        dialogo.SetSizer(caja)
        dialogo.Show()
        dialogo.Layout()
        wx.SafeYield()
        spin.SetFocus()
        wx.SafeYield()
        parada = ficha_lectura.leer_control(spin)
        self.assertEqual(parada["nombre"], "Segundos en pantalla:")

    def test_r2_la_pestana_tiene_el_nombre_de_la_elegida(self):
        dialogo, nb, controles = self._dialogo_pestanas("R2")
        controles["uno"].SetFocus()
        wx.SafeYield()
        paradas = ficha_lectura.recorrer(dialogo, "")["paradas"]
        pestanas = [parada for parada in paradas
                    if parada.get("rol") == 60]
        self.assertTrue(pestanas)
        self.assertEqual({parada["nombre"] for parada in pestanas},
                         {"Primera"})
        self.assertEqual(reglas_ficha.sin_nombre({
            "muestra": "pestanas", "pagina": None, "paradas": pestanas,
        }), [])
        nb.SetSelection(1)
        controles["dos"].SetFocus()
        wx.SafeYield()
        paradas = ficha_lectura.recorrer(dialogo, "")["paradas"]
        pestanas = [parada for parada in paradas
                    if parada.get("rol") == 60]
        self.assertEqual({parada["nombre"] for parada in pestanas},
                         {"Segunda"})

    def test_r3_la_vuelta_con_pestanas_es_la_ida_al_reves(self):
        dialogo, nb, controles = self._dialogo_pestanas("R3")
        controles["uno"].SetFocus()
        wx.SafeYield()
        paradas = ficha_lectura.recorrer(dialogo, "")["paradas"]
        fases = [parada["fase"] for parada in paradas]
        corte = fases.index("vuelta")
        ida = [(parada["nombre"], parada["rol"])
               for parada in paradas[:corte]]
        vuelta = [(parada["nombre"], parada["rol"])
                  for parada in paradas[corte:]]
        self.assertIn(("Primera", 60), ida)
        self.assertIn(("Primera", 60), vuelta)
        self.assertEqual(ida[:-1], list(reversed(vuelta[:-1])))

    def test_r4_la_primera_pagina_no_queda_como_foco_trabado(self):
        dialogo, nb, controles = self._dialogo_pestanas("R4")
        nb.SetFocus()
        wx.SafeYield()
        paradas = ficha_lectura.recorrer(dialogo, "")["paradas"]
        self.assertIn("Uno", [parada.get("nombre") for parada in paradas])
        resultado = fichas_galeria.recorrer_ventana(dialogo, "primera")
        reglas = {hallazgo["regla"] for hallazgo in resultado["hallazgos"]}
        self.assertNotIn("foco_trabado", reglas)


if __name__ == "__main__":
    unittest.main()

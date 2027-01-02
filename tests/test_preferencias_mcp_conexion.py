# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la conexión de Guyrapu con las aplicaciones de IA.

Abre ventanas. Las aplicaciones del equipo son dobles: ninguna prueba lee ni
escribe su configuración real.
"""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

import wx

from guyrapu.core import diagnostico
from guyrapu.core.idioma import _
from guyrapu.mcp import clientes, clientes_equipo
from guyrapu.ui import accesibilidad, confirmar, formulario
from guyrapu.ui.preferencias_comun import crear_panel
from guyrapu.ui.preferencias_mcp_conexion import ConexionMCP
from guyrapu.voice import sound_player
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import app_de_prueba, armar_preferencias, destruir


class _HiloFalso:
    """Hilo que anota que arrancó y corre cuando la prueba lo pide."""

    def __init__(self, target, nombre, **kwargs):
        self.target = target
        self.nombre = nombre
        self.iniciado = False

    def start(self):
        self.iniciado = True


def _resultado(codigo, ok=True, texto=""):
    return clientes_equipo.Resultado(ok, texto, codigo)


class TestConexionMCP(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.datos = Path(self.tmp.name)
        (self.datos / "config.ini").write_text(
            "[mcp]\nactivo = true\n", encoding="utf-8")
        parche = redirigir_rutas(self.datos)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)

        self.presentes = self._parchear(clientes_equipo, "presentes",
                                       return_value=[])
        self.estado = self._parchear(
            clientes_equipo, "estado",
            return_value=_resultado(clientes_equipo.SIN_AGREGAR))
        self.agregar = self._parchear(
            clientes_equipo, "agregar",
            return_value=_resultado(clientes_equipo.AGREGADO, True,
                                    "Guyrapu se agregó a Claude Code."))
        self.quitar = self._parchear(
            clientes_equipo, "quitar",
            return_value=_resultado(clientes_equipo.QUITADO, True,
                                    "Guyrapu se eliminó de Claude Code."))

        self.sonidos = self._parchear(sound_player, "reproducir")
        self.hilos = []
        self.inmediato = True

        def crear_hilo(target, nombre, **kwargs):
            hilo = _HiloFalso(target, nombre, **kwargs)
            self.hilos.append(hilo)
            if self.inmediato:
                hilo.start()
                hilo.target()
            return hilo

        self._parchear(diagnostico, "crear_hilo", side_effect=crear_hilo)
        self._parchear(
            wx, "CallAfter", side_effect=lambda funcion, *args, **kwargs:
            funcion(*args, **kwargs))

        try:
            from guyrapu.ui import preferencias_mcp_conexion as modulo
        except ImportError:
            modulo = accesibilidad
        self.modulo = modulo
        self.anunciar = self._parchear(modulo, "anunciar_con_sonido")
        self.copiar = self._parchear(
            modulo, "copiar_al_portapapeles", create=True)

    def _parchear(self, objeto, nombre, **kwargs):
        parche = mock.patch.object(objeto, nombre, **kwargs)
        reemplazo = parche.start()
        self.addCleanup(parche.stop)
        return reemplazo

    def _dialogo(self, activo=True):
        config = {
            "mcp_activo": activo,
            "mcp_solo_mirar": False,
            "mcp_fuentes_en_vivo": True,
            "mcp_avisos": "sonido_y_texto",
        }
        dialogo = armar_preferencias(config, "Aplicaciones de IA")
        self.addCleanup(destruir, dialogo)
        return dialogo

    def _elegir(self, pagina, indice):
        pagina.cho_mcp_cliente.SetSelection(indice)
        evento = wx.CommandEvent(wx.wxEVT_CHOICE,
                                 pagina.cho_mcp_cliente.GetId())
        pagina.cho_mcp_cliente.GetEventHandler().ProcessEvent(evento)

    @staticmethod
    def _pulsar(boton):
        evento = wx.CommandEvent(wx.wxEVT_BUTTON, boton.GetId())
        boton.GetEventHandler().ProcessEvent(evento)

    def test_p1_abre_en_la_primera_aplicacion_del_equipo(self):
        self.presentes.return_value = ["cursor"]
        pagina = self._dialogo().pagina_mcp
        self.assertEqual(pagina.cho_mcp_cliente.GetStringSelection(), "Cursor")
        self.assertEqual(pagina.cliente_elegido().id, "cursor")

    def test_p2_textos_de_estado_y_nombre_de_la_lista(self):
        casos = (
            ("con_esta_orden", True, _resultado(
                clientes_equipo.CON_ESTA_ORDEN),
             "Guyrapu está agregado."),
            ("sin_agregar", True, _resultado(
                clientes_equipo.SIN_AGREGAR),
             "Guyrapu no está agregado."),
            ("con_otra_orden", True, _resultado(
                clientes_equipo.CON_OTRA_ORDEN),
             "Guyrapu está agregado con otra ubicación. Agrégalo de nuevo "
             "para actualizarla."),
            ("a_mano", True, _resultado(
                clientes_equipo.A_MANO, False,
                "No se pudo cambiar la configuración de Claude Code. Usa "
                "Copiar configuración y pégala a mano."),
             "No se pudo cambiar la configuración de Claude Code. Usa "
             "Copiar configuración y pégala a mano."),
            ("error", True, _resultado(
                clientes_equipo.ERROR, False,
                "No se pudo cambiar la configuración de Claude Code. Usa "
                "Copiar configuración y pégala a mano."),
             "No se pudo cambiar la configuración de Claude Code. Usa "
             "Copiar configuración y pégala a mano."),
            ("no_encontrada", False, None,
             "No se encontró en este equipo."),
        )
        for nombre, presente, resultado, esperado in casos:
            with self.subTest(caso=nombre):
                self.presentes.return_value = (
                    ["claude_code"] if presente else [])
                if resultado is not None:
                    self.estado.return_value = resultado
                pagina = self._dialogo().pagina_mcp
                self.assertEqual(
                    " ".join(pagina.lbl_mcp_estado.GetLabel().split()), esperado)
                sufijo = esperado.rstrip(".")
                if not sufijo.startswith("Guyrapu"):
                    sufijo = sufijo[:1].lower() + sufijo[1:]
                self.assertEqual(
                    pagina.cho_mcp_cliente.GetName(),
                    "Aplicación de IA, " + sufijo)

    def test_p2_otra_aplicacion_muestra_como_copiar(self):
        self.presentes.return_value = ["claude_code"]
        dialogo = self._dialogo()
        pagina = dialogo.pagina_mcp
        self._elegir(pagina, len(clientes.CLIENTES) - 1)
        esperado = "Copia la configuración y pégala en esa aplicación."
        self.assertEqual(" ".join(pagina.lbl_mcp_estado.GetLabel().split()), esperado)
        self.assertEqual(
            pagina.cho_mcp_cliente.GetName(),
            "Aplicación de IA, copia la configuración y pégala en esa "
            "aplicación")

    def test_p3_agregar_cambia_rotulo_y_anuncia_listo(self):
        self.presentes.return_value = ["claude_code"]
        agregado = [False]

        def leer_estado(_id):
            return _resultado(
                clientes_equipo.CON_ESTA_ORDEN if agregado[0]
                else clientes_equipo.SIN_AGREGAR)

        def agregar(_id):
            agregado[0] = True
            return _resultado(clientes_equipo.AGREGADO, True,
                              "Guyrapu se agregó a Claude Code.")

        self.estado.side_effect = leer_estado
        self.agregar.side_effect = agregar
        dialogo = self._dialogo()
        pagina = dialogo.pagina_mcp
        self.assertEqual(pagina.btn_mcp_accion.GetLabel(), "Agregar G&uyrapu")
        self.assertEqual(pagina.btn_mcp_accion.GetName(), "Agregar Guyrapu")
        with mock.patch.object(pagina.btn_mcp_accion, "SetFocus") as foco:
            self._pulsar(pagina.btn_mcp_accion)
        self.agregar.assert_called_once_with("claude_code")
        self.quitar.assert_not_called()
        self.anunciar.assert_called_once_with(
            "Guyrapu se agregó a Claude Code.", "listo")
        self.assertEqual(" ".join(pagina.lbl_mcp_estado.GetLabel().split()),
                         "Guyrapu está agregado.")
        self.assertEqual(pagina.btn_mcp_accion.GetLabel(),
                         "Eliminar G&uyrapu")
        self.assertEqual(pagina.btn_mcp_accion.GetName(),
                         "Eliminar Guyrapu")
        self.assertEqual(pagina.cho_mcp_cliente.GetName(),
                         "Aplicación de IA, Guyrapu está agregado")
        foco.assert_not_called()

    def test_p3_eliminar_cambia_rotulo_y_anuncia_listo(self):
        self.presentes.return_value = ["claude_code"]
        quitado = [False]

        def leer_estado(_id):
            return _resultado(
                clientes_equipo.SIN_AGREGAR if quitado[0]
                else clientes_equipo.CON_ESTA_ORDEN)

        def quitar(_id):
            quitado[0] = True
            return _resultado(clientes_equipo.QUITADO, True,
                              "Guyrapu se eliminó de Claude Code.")

        self.estado.side_effect = leer_estado
        self.quitar.side_effect = quitar
        dialogo = self._dialogo()
        pagina = dialogo.pagina_mcp
        self.assertEqual(pagina.btn_mcp_accion.GetLabel(), "Eliminar G&uyrapu")
        self.assertEqual(pagina.btn_mcp_accion.GetName(), "Eliminar Guyrapu")
        with mock.patch.object(confirmar, "preguntar", return_value=True), \
                mock.patch.object(pagina.btn_mcp_accion, "SetFocus") as foco:
            self._pulsar(pagina.btn_mcp_accion)
        self.quitar.assert_called_once_with("claude_code")
        self.agregar.assert_not_called()
        self.anunciar.assert_called_once_with(
            "Guyrapu se eliminó de Claude Code.", "listo")
        self.assertEqual(" ".join(pagina.lbl_mcp_estado.GetLabel().split()),
                         "Guyrapu no está agregado.")
        self.assertEqual(pagina.btn_mcp_accion.GetLabel(), "Agregar G&uyrapu")
        self.assertEqual(pagina.btn_mcp_accion.GetName(), "Agregar Guyrapu")
        foco.assert_not_called()

    def test_p3_un_fallo_anuncia_error(self):
        self.presentes.return_value = ["claude_code"]
        self.agregar.return_value = _resultado(
            clientes_equipo.ERROR, False,
            "No se pudo cambiar la configuración de Claude Code. Usa "
            "Copiar configuración y pégala a mano.")
        pagina = self._dialogo().pagina_mcp
        self._pulsar(pagina.btn_mcp_accion)
        self.anunciar.assert_called_once_with(
            "No se pudo cambiar la configuración de Claude Code. Usa "
            "Copiar configuración y pégala a mano.", "error")

    def test_p4_eliminar_pide_confirmacion_y_cancelar_no_elimina(self):
        self.presentes.return_value = ["claude_code"]
        self.estado.return_value = _resultado(
            clientes_equipo.CON_ESTA_ORDEN)
        pagina = self._dialogo().pagina_mcp
        with mock.patch.object(confirmar, "preguntar",
                               return_value=False) as preguntar, \
                mock.patch.object(pagina.btn_mcp_accion, "SetFocus") as foco:
            self._pulsar(pagina.btn_mcp_accion)
        self.assertEqual(
            preguntar.call_args.args[1],
            "¿Eliminar Guyrapu de Claude Code? Claude Code deja de poder "
            "usarlo.")
        self.assertEqual(preguntar.call_args.args[3], _("&Eliminar"))
        self.assertEqual(preguntar.call_args.args[4], _("&Cancelar"))
        self.assertIs(preguntar.call_args.kwargs.get("predeterminado_si"),
                      False)
        self.assertIs(preguntar.call_args.kwargs.get("peligro"), True)
        foco.assert_called_once_with()
        self.quitar.assert_not_called()
        self.agregar.assert_not_called()
        self.assertEqual(pagina.btn_mcp_accion.GetLabel(), "Eliminar G&uyrapu")
        self.assertEqual(self.hilos, [])

    def test_p5_marca_el_permiso_y_dice_que_falta_guardar(self):
        self.presentes.return_value = ["claude_code"]
        agregado = [False]

        def leer_estado(_id):
            return _resultado(
                clientes_equipo.CON_ESTA_ORDEN if agregado[0]
                else clientes_equipo.SIN_AGREGAR)

        def agregar(_id):
            agregado[0] = True
            return _resultado(clientes_equipo.AGREGADO, True,
                              "Guyrapu se agregó a Claude Code.")

        self.estado.side_effect = leer_estado
        self.agregar.side_effect = agregar
        pagina = self._dialogo(activo=False).pagina_mcp
        self.assertFalse(pagina.chk_mcp_activo.GetValue())
        self.assertFalse(pagina.chk_mcp_solo_mirar.IsShown())
        self._pulsar(pagina.btn_mcp_accion)
        self.assertTrue(pagina.chk_mcp_activo.GetValue())
        self.assertTrue(pagina.chk_mcp_solo_mirar.IsShown())
        self.assertTrue(pagina.chk_mcp_fuentes_en_vivo.IsShown())
        self.anunciar.assert_called_once_with(
            "Guyrapu se agregó a Claude Code. Se marcó el permiso para usar "
            "Guyrapu. Elige Guardar para aplicarlo.", "listo")
        self.assertEqual(" ".join(pagina.lbl_mcp_estado.GetLabel().split()),
                         "Guyrapu está agregado.")

    def test_p5_si_ya_estaba_marcada_no_suma_el_aviso(self):
        self.presentes.return_value = ["claude_code"]
        agregado = [False]

        def leer_estado(_id):
            return _resultado(
                clientes_equipo.CON_ESTA_ORDEN if agregado[0]
                else clientes_equipo.SIN_AGREGAR)

        def agregar(_id):
            agregado[0] = True
            return _resultado(clientes_equipo.AGREGADO, True,
                              "Guyrapu se agregó a Claude Code.")

        self.estado.side_effect = leer_estado
        self.agregar.side_effect = agregar
        pagina = self._dialogo(activo=True).pagina_mcp
        self._pulsar(pagina.btn_mcp_accion)
        self.assertTrue(pagina.chk_mcp_activo.GetValue())
        self.anunciar.assert_called_once_with(
            "Guyrapu se agregó a Claude Code.", "listo")
        self.assertEqual(" ".join(pagina.lbl_mcp_estado.GetLabel().split()),
                         "Guyrapu está agregado.")

    def test_boton_corre_en_hilo_con_espera_y_ignora_la_segunda_pulsacion(self):
        self.presentes.return_value = ["claude_code"]
        self.inmediato = False
        pagina = self._dialogo().pagina_mcp
        self._pulsar(pagina.btn_mcp_accion)
        self.assertEqual(self.sonidos.call_args_list,
                         [mock.call("espera")])
        self.assertEqual(len(self.hilos), 1)
        self.assertTrue(self.hilos[0].iniciado)
        self._pulsar(pagina.btn_mcp_accion)
        self.assertEqual(self.sonidos.call_count, 1)
        self.assertEqual(len(self.hilos), 1)
        self.agregar.assert_not_called()
        self.hilos[0].target()
        self.agregar.assert_called_once_with("claude_code")
        self.anunciar.assert_called_once_with(
            "Guyrapu se agregó a Claude Code.", "listo")

    def test_si_la_pagina_se_cerro_solo_anuncia(self):
        self.presentes.return_value = ["claude_code"]
        self.inmediato = False
        dialogo = self._dialogo()
        pagina = dialogo.pagina_mcp
        self._pulsar(pagina.btn_mcp_accion)
        destruir(dialogo)
        self.hilos[0].target()
        self.anunciar.assert_called_once_with(
            "Guyrapu se agregó a Claude Code.", "listo")

    def test_no_se_deshabilita_y_avisa_si_no_se_puede_conectar(self):
        self.presentes.return_value = []
        pagina = self._dialogo().pagina_mcp
        self.assertTrue(pagina.btn_mcp_accion.IsEnabled())
        self.assertTrue(pagina.btn_mcp_accion.IsShown())
        self._pulsar(pagina.btn_mcp_accion)
        self.anunciar.assert_called_once_with(
            "No se encontró en este equipo.", "aviso")
        self.agregar.assert_not_called()
        self.quitar.assert_not_called()

        self.presentes.return_value = ["claude_code"]
        otra = self._dialogo().pagina_mcp
        self._elegir(otra, len(clientes.CLIENTES) - 1)
        self.anunciar.reset_mock()
        self._pulsar(otra.btn_mcp_accion)
        self.anunciar.assert_called_once_with(
            "Copia la configuración y pégala en esa aplicación.", "aviso")
        self.agregar.assert_not_called()

    def test_al_cambiar_con_flechas_anuncia_el_estado_una_vez(self):
        self.presentes.return_value = ["claude_code", "codex"]

        def leer_estado(identificador):
            return _resultado(
                clientes_equipo.SIN_AGREGAR
                if identificador == "claude_code"
                else clientes_equipo.CON_ESTA_ORDEN)

        self.estado.side_effect = leer_estado
        pagina = self._dialogo().pagina_mcp
        self.anunciar.assert_not_called()
        self._elegir(pagina, 1)
        self.anunciar.assert_called_once_with("Guyrapu está agregado.")
        self.assertEqual(" ".join(pagina.lbl_mcp_estado.GetLabel().split()),
                         "Guyrapu está agregado.")
        self.assertEqual(pagina.btn_mcp_accion.GetLabel(), "Eliminar G&uyrapu")
        self.assertEqual(pagina.cho_mcp_cliente.GetName(),
                         "Aplicación de IA, Guyrapu está agregado")

    def test_los_dobles_de_la_galeria_usan_aplicaciones_fingidas(self):
        import sys
        from contextlib import ExitStack
        from types import SimpleNamespace

        qa = Path(__file__).resolve().parent.parent / "qa"
        sys.path.insert(0, str(qa))
        try:
            from galeria_muestras_mcp import dobles_mcp
            with ExitStack() as pila:
                dobles_mcp(SimpleNamespace(pila=pila))
                self.assertEqual(clientes_equipo.presentes(),
                                 ["claude_code"])
                for nombre in ("estado", "agregar", "quitar"):
                    resultado = getattr(clientes_equipo,
                                        nombre)("claude_code")
                    self.assertTrue(resultado.ok)
                    self.assertEqual(resultado.codigo,
                                     clientes_equipo.SIN_AGREGAR)
        finally:
            sys.path.remove(str(qa))

    def test_orden_de_tab_y_nombres_accesibles(self):
        self.presentes.return_value = ["claude_code"]
        self.estado.return_value = _resultado(clientes_equipo.SIN_AGREGAR)
        dialogo = self._dialogo()
        panel = dialogo._libro_perezoso._paneles[
            next(i for i in range(dialogo.nb.GetPageCount())
                 if dialogo.nb.GetPageText(i) == "Aplicaciones de IA")]
        enfocables = [hijo.GetName() for hijo in panel.GetChildren()
                      if hijo.AcceptsFocus()]
        self.assertEqual(enfocables, [
            "Permitir que una aplicación de IA de este equipo use Guyrapu",
            "Solo mirar: la aplicación de IA no puede cambiar nada",
            "Avisar los cambios de la aplicación de IA",
            "Agregar fuentes y cambiar lo que capturan mientras transmites",
            "Aplicación de IA, Guyrapu no está agregado",
            "Agregar Guyrapu",
            "Copiar configuración",
            "Abrir registro de pedidos",
        ])


def _caja(ventana):
    posicion, tamano = ventana.GetPosition(), ventana.GetSize()
    return posicion.y, posicion.y + tamano.height


class TestExplicacionesDeLaConexion(unittest.TestCase):
    """Estado, Copiar y Registro llevan su explicación debajo del control."""

    def setUp(self):
        self.app = app_de_prueba()
        for objeto, nombre, kwargs in (
                (clientes_equipo, "presentes", {"return_value": ["claude_code"]}),
                (clientes_equipo, "estado", {"return_value": _resultado(
                    clientes_equipo.SIN_AGREGAR)})):
            parche = mock.patch.object(objeto, nombre, **kwargs)
            parche.start()
            self.addCleanup(parche.stop)
        self.marco = wx.Frame(None, size=(760, 720))
        self.addCleanup(destruir, self.marco)
        self.panel = crear_panel(self.marco, "PagConexionExplicada")
        self.registro = None
        self.conexion = ConexionMCP(lambda: False, "")
        vs = wx.BoxSizer(wx.VERTICAL)
        self.conexion.crear(self.panel, vs, crear_registro=self._crear_registro)
        formulario.armar_pagina(self.panel, vs)
        self.marco.Show()
        self.marco.SetClientSize((760, 720))
        self.panel.Layout()
        wx.Yield()

    def _crear_registro(self, p):
        self.registro = wx.Button(p, label="Abrir registro de pedidos",
                                  name="Abrir registro de pedidos")
        return self.registro

    def _hijo_con_texto(self, texto):
        return next((h for h in self.panel.GetChildren()
                     if isinstance(h, wx.StaticText)
                     and h.GetLabel() == texto), None)

    def test_el_estado_va_debajo_del_desplegable_y_agregar_a_su_derecha(self):
        conexion = self.conexion
        self.assertEqual(" ".join(conexion.lbl_estado.GetLabel().split()),
                         "Guyrapu no está agregado.")
        _, fin_cho = _caja(conexion.cho_mcp_cliente)
        inicio_estado, _fin_estado = _caja(conexion.lbl_estado)
        self.assertGreaterEqual(inicio_estado, fin_cho)
        self.assertLess(conexion.lbl_estado.GetPosition().x
                        + conexion.lbl_estado.GetSize().width,
                        conexion.btn_accion.GetPosition().x)
        self.assertLessEqual(abs(_centro(conexion.lbl_estado)
                                 - _centro(conexion.btn_accion)), 2)
        filas = self.panel._filas_ajuste.filas
        fila_cho = next(f for f in filas if conexion.cho_mcp_cliente in f.windows)
        fila_boton = next(f for f in filas if conexion.btn_accion in f.windows)
        self.assertIs(fila_boton.grupo, fila_cho.grupo)
        self.assertTrue(fila_boton.dentro)

    def test_copiar_tiene_el_rotulo_otra_aplicacion_y_la_explicacion_debajo(self):
        rotulo = self._hijo_con_texto("Otra aplicación:")
        explicacion = self._hijo_con_texto(
            "Pega la configuración en los ajustes de esa aplicación.")
        self.assertIsNotNone(rotulo)
        self.assertIsNotNone(explicacion)
        boton = self.conexion.btn_mcp_copiar
        self.assertLessEqual(abs(_centro(rotulo) - _centro(boton)), 1)
        self.assertGreaterEqual(_caja(explicacion)[0], _caja(boton)[1])

    def test_registro_tiene_el_rotulo_pedidos_recibidos_y_la_explicacion(self):
        rotulo = self._hijo_con_texto("Pedidos recibidos:")
        explicacion = self._hijo_con_texto(
            "Lo que las aplicaciones de IA le pidieron a Guyrapu.")
        self.assertIsNotNone(rotulo)
        self.assertIsNotNone(explicacion)
        self.assertLessEqual(abs(_centro(rotulo) - _centro(self.registro)), 1)
        self.assertGreaterEqual(_caja(explicacion)[0], _caja(self.registro)[1])


def _centro(ventana):
    inicio, fin = _caja(ventana)
    return (inicio + fin) / 2


if __name__ == "__main__":
    unittest.main()

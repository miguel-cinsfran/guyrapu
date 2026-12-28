# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Ventana Administrar voces: controles, listas, acciones y vista previa."""

import json
import unittest
from unittest import mock

import wx

from guyrapu.core import idioma, paquetes_instalacion
from guyrapu.ui import voces_filas, voces_ventana
from tests.letras_acceso import ingles, letras_repetidas
from tests.ventanas_prueba import app_de_prueba, destruir, rect_visible

MEGA = 1024 * 1024
SHA = "a" * 64


def _voz(nombre, idioma, genero=None, muestra=None):
    return {"nombre": nombre, "idioma": idioma, "genero": genero,
            "muestra": muestra}


def _paquete(identificador, proveedor, nombre, idioma, voces, version=1):
    return {
        "id": identificador, "tipo": "voz", "proveedor": proveedor,
        "nombre": nombre, "idioma": idioma, "version": version,
        "guyrapu_minima": "0.0.1", "licencia": "CC BY 4.0",
        "licencia_url": "https://ejemplo.test/licencia",
        "origen": "prueba", "voces": voces,
        "archivos": [{"url": "https://ejemplo.test/voz.bin", "bytes": 10 * MEGA,
                      "sha256": SHA, "ruta": "voz.bin"}],
    }


def _catalogo(*paquetes):
    return json.dumps({"formato": 1, "paquetes": list(paquetes)})


def _elegir_voces(dialogo, *indices):
    for indice in indices:
        dialogo.lista_voces.Select(indice)


def _enfocables(ventana):
    orden = []
    for hijo in ventana.GetChildren():
        if isinstance(hijo, (wx.Panel, wx.ScrolledWindow)):
            orden.extend(_enfocables(hijo))
        elif hijo.AcceptsFocusFromKeyboard():
            orden.append(hijo)
    return orden


def _controles_visibles(ventana):
    for hijo in ventana.GetChildren():
        if isinstance(hijo, (wx.Panel, wx.ScrolledWindow)):
            yield from _controles_visibles(hijo)
        elif hijo.IsShown():
            yield hijo


class _Instalados:
    def __init__(self, fichas=()):
        self.fichas = list(fichas)

    def __call__(self, _tipo):
        return list(self.fichas)


class HiloInmediato:
    def __init__(self, target, nombre, **kwargs):
        self._target = target

    def start(self):
        self._target()


class HiloQuieto:
    def __init__(self, target, nombre, **kwargs):
        pass

    def start(self):
        pass


class EsperaFalsa:
    instancias = []

    def __init__(self, padre, titulo, texto, parada=None):
        self.titulo = titulo
        self.texto = texto
        self.parada = parada
        self.estados = []
        self.final = None
        self.error = None
        self.destruida = False
        EsperaFalsa.instancias.append(self)

    def ShowModal(self):
        return wx.ID_CANCEL

    def Destroy(self):
        self.destruida = True

    def estado(self, texto):
        self.estados.append(texto)

    def terminar(self, texto, error=False):
        self.final = texto
        self.error = error


class _Tecla:
    def __init__(self, codigo):
        self.codigo = codigo
        self.saltada = False

    def GetKeyCode(self):
        return self.codigo

    def Skip(self):
        self.saltada = True


class BaseVentana(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        idioma.instalar("es")
        self.addCleanup(idioma._reiniciar)
        EsperaFalsa.instancias = []

    def _parchear(self, objeto, atributo, valor):
        parche = mock.patch.object(objeto, atributo, valor)
        parche.start()
        self.addCleanup(parche.stop)
        return valor

    def _dialogo(self, paquetes=(), instalados=(), fallo=None, hilo=HiloInmediato,
                 idioma="es"):
        self.instalados = _Instalados(instalados)
        self._parchear(voces_ventana.paquetes_instalacion, "instalados",
                       self.instalados)
        if fallo is None:
            pedir = mock.Mock(return_value=_catalogo(*paquetes))
        else:
            pedir = mock.Mock(side_effect=fallo)
        self._parchear(voces_ventana.red, "pedir_texto", pedir)
        self._parchear(voces_ventana.diagnostico, "crear_hilo", hilo)
        self._parchear(voces_ventana.wx, "CallAfter",
                       lambda funcion, *args: funcion(*args))
        self._parchear(voces_ventana.voces_disponibles, "idioma_actual",
                       lambda: idioma)
        self.avisar = self._parchear(voces_ventana.confirmar, "avisar",
                                     mock.Mock())
        self.sonido = self._parchear(voces_ventana._snd, "reproducir",
                                     mock.Mock())
        self.anuncios = self._parchear(voces_ventana, "anunciar", mock.Mock())
        dialogo = voces_ventana.VentanaVoces(None)
        self.addCleanup(destruir, dialogo)
        return dialogo

    def _dos_piper(self, ids_instalados=()):
        paquetes = [
            _paquete("piper-a", "piper", "Piper A", "es-ES",
                     [_voz("Ana", "es-ES", "female")]),
            _paquete("piper-b", "piper", "Piper B", "es-ES",
                     [_voz("Bruno", "es-ES", "male")])]
        fichas = [dict(p, instalado="2026-11-14T12:00:00-03:00")
                  for p in paquetes if p["id"] in ids_instalados]
        return self._dialogo(paquetes=paquetes, instalados=fichas)

    def _borrar_falso(self):
        def borrar(identificador, _tipo):
            self.instalados.fichas = [
                ficha for ficha in self.instalados.fichas
                if ficha["id"] != identificador]
            return paquetes_instalacion.ResultadoInstalacion(
                True, "paquete borrado")
        return self._parchear(voces_ventana.paquetes_instalacion, "borrar",
                              mock.Mock(side_effect=borrar))


class TestControles(BaseVentana):

    def test_nombres_accesibles(self):
        paquete = _paquete("piper-davefx", "piper", "Piper Davefx", "es-ES",
                           [_voz("Davefx", "es-ES")])
        dialogo = self._dialogo(paquetes=(paquete,))
        for nombre, control in (
                ("Idioma", dialogo.cho_idioma),
                ("Motor de voz", dialogo.lista_motores),
                ("Buscar voz", dialogo.txt_buscar),
                ("Voces", dialogo.lista_voces),
                ("Detalles", dialogo.txt_detalles),
                ("Instalar", dialogo.btn_instalar),
                ("Actualizar", dialogo.btn_actualizar),
                ("Eliminar", dialogo.btn_eliminar),
                ("Vista previa de voz", dialogo.btn_previa),
                ("Cerrar", dialogo.btn_cerrar)):
            self.assertEqual(control.GetName(), nombre)

    def test_letras_de_acceso_sin_repetir(self):
        paquete = _paquete("piper-davefx", "piper", "Piper Davefx", "es-ES",
                           [_voz("Davefx", "es-ES")])
        self.assertEqual(letras_repetidas(self._dialogo(paquetes=(paquete,))), {})

    def test_cargando_mientras_no_hay_instalado(self):
        dialogo = self._dialogo(hilo=HiloQuieto)
        self.assertEqual(dialogo.lista_motores.GetCount(), 1)
        self.assertEqual(dialogo.lista_motores.GetString(0),
                         "Cargando paquetes de voces. Aquí aparecen los motores "
                         "y las voces disponibles. Espera a que termine la "
                         "carga.")


class TestFilas(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.marco = wx.Frame(None)
        self.addCleanup(destruir, self.marco)

    def test_fila_campo_crea_el_rotulo_antes_y_centrado_a_la_izquierda(self):
        panel = wx.Panel(self.marco)
        fila, control = voces_filas.fila_campo(
            panel, "&Texto:", lambda: wx.TextCtrl(panel, name="Campo"))
        hijos = panel.GetChildren()
        self.assertIsInstance(hijos[0], wx.StaticText)
        self.assertEqual(hijos[0].GetLabel(), "&Texto:")
        self.assertIs(hijos[1], control)
        self.assertIs(fila.GetItem(0).GetWindow(), hijos[0])
        self.assertIs(fila.GetItem(1).GetWindow(), control)
        self.assertTrue(
            fila.GetItem(0).GetFlag() & wx.ALIGN_CENTER_VERTICAL)
        self.assertEqual(fila.GetItem(1).GetProportion(), 1)


class TestGeometria(BaseVentana):

    def _armar(self, ancho=1920, alto=1032):
        display = mock.Mock()
        display.GetClientArea.return_value = wx.Rect(0, 0, ancho, alto)
        with mock.patch.object(wx, "Display", return_value=display):
            dialogo = self._dialogo()
        dialogo.Show()
        wx.Yield()
        dialogo.Layout()
        return dialogo

    def test_p5_voces_abre_con_700_o_menos_y_botones_enteros(self):
        dialogo = self._armar()
        self.assertLessEqual(dialogo.GetSize().height, 700)
        for boton in (dialogo.btn_instalar, dialogo.btn_actualizar,
                      dialogo.btn_eliminar, dialogo.btn_previa,
                      dialogo.btn_cerrar):
            self.assertGreaterEqual(boton.GetSize().height,
                                    boton.GetBestSize().height)
        self.assertLessEqual(
            dialogo.GetSizer().GetMinSize().height,
            dialogo.GetClientSize().height)
        self.assertEqual(
            [control.GetName() for control in _enfocables(dialogo)], [
                "Idioma", "Motor de voz", "Buscar voz", "Voces", "Detalles",
                "Instalar", "Actualizar", "Eliminar", "Vista previa de voz",
                "Cerrar"])

    def test_p7_voces_no_aprieta_sus_controles(self):
        for ancho, alto in ((1920, 1032), (1360, 720)):
            dialogo = self._armar(ancho, alto)
            with self.subTest(area=(ancho, alto)):
                self.assertLessEqual(
                    dialogo.GetSizer().GetMinSize().height,
                    dialogo.GetClientSize().height)
                for control in _controles_visibles(dialogo):
                    minimo = control.GetMinSize().height
                    if not isinstance(control, wx.ListBox):
                        minimo = max(minimo, control.GetBestSize().height)
                    alto = rect_visible(control).height
                    self.assertGreaterEqual(
                        alto, minimo,
                        f"{control.GetName()} mide {alto}")


class TestListasYFiltros(BaseVentana):

    def _dos(self):
        piper = _paquete("piper-davefx", "piper", "Piper Davefx", "es-ES",
                         [_voz("Davefx", "es-ES")])
        phonon = _paquete("phonon-en", "phonon", "Phonon inglés", "en",
                          [_voz("Ana", "en-US")])
        return piper, phonon

    def test_las_filas_de_motores_dicen_las_cuentas(self):
        fon = _paquete("phonon-es", "phonon", "Phonon español", "es",
                       [_voz("Noa", "es-ES"), _voz("Marc", "es-ES"),
                        _voz("Lia", "es-ES")])
        a = _paquete("piper-a", "piper", "Piper A", "es-ES",
                     [_voz("Ana", "es-ES")])
        b = _paquete("piper-b", "piper", "Piper B", "es-ES",
                     [_voz("Bruno", "es-ES")])
        instalados = [dict(fon, instalado="2026-11-14T12:00:00-03:00"),
                      dict(b, instalado="2026-11-14T12:00:00-03:00")]
        dialogo = self._dialogo(paquetes=(fon, a, b), instalados=instalados)
        self.assertEqual(dialogo.lista_motores.GetString(0),
                         "Phonon, 3 voces, 3 instaladas")
        self.assertEqual(dialogo.lista_motores.GetString(1),
                         "Piper, 2 voces, 1 instalada")

    def test_la_lista_de_voces_muestra_el_estado_de_cada_una(self):
        dialogo = self._dos_piper(("piper-b",))
        self.assertEqual(
            [dialogo.lista_voces.GetString(i)
             for i in range(dialogo.lista_voces.GetCount())],
            ["Ana, femenina, español (España), disponible",
             "Bruno, masculina, español (España), instalado"])

    def test_detalles_de_una_voz_de_phonon_dicen_que_instala_todas(self):
        paquete = _paquete(
            "phonon-es", "phonon", "Phonon español", "es",
            [_voz("Noa", "es-ES", "female"), _voz("Marc", "es-MX", "male")])
        dialogo = self._dialogo(paquetes=(paquete,))
        detalles = dialogo.txt_detalles.GetValue()
        self.assertIn("Nombre: Phonon español", detalles)
        self.assertIn("Phonon instala todas las voces del idioma juntas.",
                      detalles)

    def test_la_busqueda_filtra_y_flecha_abajo_enfoca_la_lista(self):
        paquete = _paquete("piper-a", "piper", "Piper A", "es-ES",
                           [_voz("Ángela", "es-ES"), _voz("Bruno", "es-ES")])
        dialogo = self._dialogo(paquetes=(paquete,))
        dialogo.txt_buscar.SetValue("ANGELA")
        dialogo._al_buscar(None)
        self.assertEqual(
            [dialogo.lista_voces.GetString(i)
             for i in range(dialogo.lista_voces.GetCount())],
            ["Ángela, español (España), disponible"])
        tecla = _Tecla(wx.WXK_DOWN)
        dialogo._tecla_buscar(tecla)
        self.assertFalse(tecla.saltada)
        dialogo.Show()
        try:
            self.assertIs(wx.Window.FindFocus(), dialogo.lista_voces)
        finally:
            dialogo.Hide()

    def test_cambiar_el_idioma_y_el_motor_rehace_las_listas(self):
        piper, phonon = self._dos()
        piper_en = _paquete("piper-en", "piper", "Piper Inglés", "en-US",
                            [_voz("Elena", "en-US")])
        dialogo = self._dialogo(paquetes=(piper, phonon, piper_en))
        dialogo.cho_idioma.SetSelection(dialogo._valores_idioma.index("en"))
        dialogo._al_cambiar_idioma()
        self.assertEqual(dialogo.lista_motores.GetString(0),
                         "Phonon, 1 voz, 0 instaladas")
        dialogo.lista_motores.SetSelection(1)
        dialogo._al_elegir_motor(mock.Mock())
        self.assertEqual(dialogo.lista_voces.GetString(0),
                         "Elena, inglés (Estados Unidos), disponible")


class TestInstalarYActualizar(BaseVentana):

    def _paquete_base(self, version=1):
        return _paquete("piper-davefx", "piper", "Piper Davefx", "es-ES",
                        [_voz("Davefx", "es-ES")], version=version)

    def _preparar_instalacion(self, dialogo, resultado, actualizar=True):
        def instalar(paquete, aviso=None, cancelar=None):
            self.instalados.fichas = [dict(paquete, instalado=(
                "2026-11-14T12:00:00-03:00"))]
            if aviso is not None:
                aviso(10)
            return resultado
        self.instalar = self._parchear(
            voces_ventana.paquetes_instalacion, "instalar",
            mock.Mock(side_effect=instalar))
        self._parchear(voces_ventana, "VentanaEspera", EsperaFalsa)
        return dialogo

    def test_instalar_llama_y_al_terminar_la_fila_queda_instalada(self):
        paquete = self._paquete_base()
        dialogo = self._dialogo(paquetes=(paquete,))
        self._preparar_instalacion(
            dialogo, paquetes_instalacion.ResultadoInstalacion(
                True, "paquete instalado"))
        dialogo._voces.ejecutar("instalar")
        self.instalar.assert_called_once()
        self.assertEqual(self.instalar.call_args.args[0], paquete)
        self.assertIn("instalado", dialogo.lista_voces.GetString(0))
        self.assertEqual(EsperaFalsa.instancias[-1].final,
                         "Instalación completada: Piper Davefx.")
        self.assertEqual(self.sonido.call_args_list, [mock.call("listo")])

    def test_instalar_varias_voces_agrupa_por_paquete(self):
        fon = _paquete("phonon-es", "phonon", "Phonon", "es",
                       [_voz("Noa", "es-ES"), _voz("Marc", "es-ES")])
        a = _paquete("piper-a", "piper", "Piper A", "es-ES", [_voz("Ana", "es-ES")])
        b = _paquete("piper-b", "piper", "Piper B", "es-ES", [_voz("Bruno", "es-ES")])
        for paquetes, esperados in (
                ((fon,), ["phonon-es"]), ((a, b), ["piper-a", "piper-b"])):
            with self.subTest(esperados=esperados):
                instalados = []
                def instalar(paquete, aviso=None, cancelar=None):
                    instalados.append(paquete["id"])
                    return paquetes_instalacion.ResultadoInstalacion(True, "ok")
                self._parchear(voces_ventana.paquetes_instalacion, "instalar",
                               mock.Mock(side_effect=instalar))
                self._parchear(voces_ventana, "VentanaEspera", EsperaFalsa)
                dialogo = self._dialogo(paquetes=paquetes)
                _elegir_voces(dialogo, 0, 1)
                dialogo._voces.ejecutar("instalar")
                self.assertEqual(instalados, esperados)

    def test_instalar_con_ya_instalado_no_llama(self):
        paquete = self._paquete_base()
        instalado = dict(paquete, instalado="2026-11-14T12:00:00-03:00")
        dialogo = self._dialogo(paquetes=(paquete,), instalados=(instalado,))
        instalar = self._parchear(
            voces_ventana.paquetes_instalacion, "instalar", mock.Mock())
        dialogo._voces.ejecutar("instalar")
        instalar.assert_not_called()
        self.anuncios.assert_called_with("Piper Davefx ya está instalado.")

    def test_actualizar_sin_actualizacion_no_llama(self):
        paquete = self._paquete_base()
        instalado = dict(paquete, instalado="2026-11-14T12:00:00-03:00")
        dialogo = self._dialogo(paquetes=(paquete,), instalados=(instalado,))
        instalar = self._parchear(
            voces_ventana.paquetes_instalacion, "instalar", mock.Mock())
        dialogo._voces.ejecutar("actualizar")
        instalar.assert_not_called()
        self.anuncios.assert_called_with(
            "No hay actualización disponible para Piper Davefx.")

    def test_actualizar_con_version_nueva_llama(self):
        instalado = self._paquete_base()
        nuevo = self._paquete_base(version=2)
        ficha = dict(instalado, instalado="2026-11-14T12:00:00-03:00")
        dialogo = self._dialogo(paquetes=(nuevo,), instalados=(ficha,))
        self._preparar_instalacion(
            dialogo, paquetes_instalacion.ResultadoInstalacion(
                True, "paquete instalado"))
        dialogo._voces.ejecutar("actualizar")
        self.instalar.assert_called_once()
        self.assertEqual(EsperaFalsa.instancias[-1].final,
                         "Actualización completada: Piper Davefx.")

    def test_el_texto_cambia_al_cruzar_una_decena(self):
        dialogo = self._dialogo()
        espera = EsperaFalsa(None, "t", "t")
        dialogo._espera = espera
        dialogo._ultimo_porcentaje = None
        dialogo._aviso_porcentaje(0, "Piper Davefx")
        espera.estados.clear()
        dialogo._aviso_porcentaje(9, "Piper Davefx")
        self.assertEqual(espera.estados, [])
        dialogo._aviso_porcentaje(10, "Piper Davefx")
        dialogo._aviso_porcentaje(15, "Piper Davefx")
        dialogo._aviso_porcentaje(20, "Piper Davefx")
        self.assertEqual(
            espera.estados,
            ["Descargando Piper Davefx: 10 por ciento",
             "Descargando Piper Davefx: 20 por ciento"])


class TestEliminar(BaseVentana):

    def _con_instalado(self, en_catalogo=True):
        paquete = _paquete("piper-davefx", "piper", "Piper Davefx", "es-ES",
                           [_voz("Davefx", "es-ES")])
        ficha = dict(paquete, instalado="2026-11-14T12:00:00-03:00")
        paquetes = (paquete,) if en_catalogo else ()
        return self._dialogo(paquetes=paquetes, instalados=(ficha,))

    def test_cancelar_no_llama_a_borrar(self):
        dialogo = self._con_instalado()
        preguntar = self._parchear(
            voces_ventana.confirmar, "preguntar", mock.Mock(return_value=False))
        borrar = self._borrar_falso()
        dialogo._eliminar_voces()
        self.assertFalse(borrar.called)
        self.assertEqual(preguntar.call_args.kwargs["predeterminado_si"], False)

    def test_eliminar_llama_a_borrar_y_anuncia(self):
        dialogo = self._con_instalado(en_catalogo=False)
        self._parchear(voces_ventana.confirmar, "preguntar",
                       mock.Mock(return_value=True))

        borrar = self._borrar_falso()
        dialogo._eliminar_voces()
        borrar.assert_called_once_with("piper-davefx", "voz")
        self.anuncios.assert_called_with("Paquete eliminado: Piper Davefx.")
        self.assertEqual(dialogo.lista_voces.GetString(0),
                         "No hay paquetes de voces. Aquí aparecen los motores "
                         "y las voces disponibles. Instala un paquete de voces "
                         "para verlos.")

    def test_eliminar_varias_pide_una_sola_confirmacion(self):
        dialogo = self._dos_piper(("piper-a", "piper-b"))
        preguntar = self._parchear(voces_ventana.confirmar, "preguntar",
                                   mock.Mock(return_value=True))
        borrar = self._borrar_falso()
        _elegir_voces(dialogo, 0, 1)
        dialogo._eliminar_voces()
        self.assertEqual([llamada.args[0] for llamada in borrar.call_args_list],
                         ["piper-a", "piper-b"])
        self.assertIn("2 paquetes de voces", preguntar.call_args.args[1])
        self.anuncios.assert_any_call("2 paquetes eliminados.")

    def test_si_sigue_en_el_catalogo_la_fila_queda_disponible(self):
        dialogo = self._con_instalado(en_catalogo=True)
        self._parchear(voces_ventana.confirmar, "preguntar",
                       mock.Mock(return_value=True))

        def borrar(_identificador, _tipo):
            self.instalados.fichas = []
            return paquetes_instalacion.ResultadoInstalacion(
                True, "paquete borrado")
        self._parchear(voces_ventana.paquetes_instalacion, "borrar",
                       mock.Mock(side_effect=borrar))
        dialogo._eliminar_voces()
        self.assertIn("disponible", dialogo.lista_voces.GetString(0))


class TestFalloYVistaPrevia(BaseVentana):

    def test_catalogo_que_falla_muestra_lo_instalado(self):
        paquete = _paquete("piper-davefx", "piper", "Piper Davefx", "es-ES",
                           [_voz("Davefx", "es-ES")])
        ficha = dict(paquete, instalado="2026-11-14T12:00:00-03:00")
        dialogo = self._dialogo(instalados=(ficha,),
                                fallo=OSError("sin conexión"))
        self.assertEqual(dialogo.lista_voces.GetCount(), 1)
        self.assertIn("instalado", dialogo.lista_voces.GetString(0))
        self.avisar.assert_called_once()
        self.assertIn("sin conexión", self.avisar.call_args.args[1])
        self.sonido.assert_called_with("error")

    def test_vista_previa_reproduce_la_muestra(self):
        paquete = _paquete(
            "piper-davefx", "piper", "Piper Davefx", "es-ES",
            [_voz("Davefx", "es-ES", muestra="https://ejemplo.test/davefx.mp3")])
        dialogo = self._dialogo(paquetes=(paquete,))
        reproducir = self._parchear(
            voces_ventana.muestra_voz, "reproducir", mock.Mock())
        dialogo._voces.ejecutar("previa")
        reproducir.assert_called_once_with("https://ejemplo.test/davefx.mp3")

    def test_sin_muestra_lo_anuncia(self):
        paquete = _paquete("piper-davefx", "piper", "Piper Davefx", "es-ES",
                           [_voz("Davefx", "es-ES")])
        dialogo = self._dialogo(paquetes=(paquete,))
        dialogo._voces.ejecutar("previa")
        self.anuncios.assert_called_with("Esta voz no tiene vista previa.")

    def test_si_libvlc_falla_muestra_el_motivo(self):
        paquete = _paquete(
            "piper-davefx", "piper", "Piper Davefx", "es-ES",
            [_voz("Davefx", "es-ES", muestra="https://ejemplo.test/davefx.mp3")])
        dialogo = self._dialogo(paquetes=(paquete,))
        self._parchear(voces_ventana.muestra_voz, "reproducir",
                       mock.Mock(side_effect=RuntimeError("sin libVLC")))
        dialogo._vista_previa()
        self.avisar.assert_called_once()
        self.assertIn("sin libVLC", self.avisar.call_args.args[1])


class TestLetrasEnIngles(BaseVentana):

    def test_la_ventana_no_repite_letras_en_ingles(self):
        with ingles():
            paquete = _paquete("piper-davefx", "piper", "Piper Davefx",
                               "es-ES", [_voz("Davefx", "es-ES")])
            dialogo = self._dialogo(paquetes=(paquete,), idioma="en")
            self.assertEqual(letras_repetidas(dialogo), {})


if __name__ == "__main__":
    unittest.main()

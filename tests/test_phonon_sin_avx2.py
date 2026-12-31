# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Administrar voces y Preparar Guyrapu en un equipo sin AVX2."""

import json
import unittest
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.core import (idioma, naturales_windows, paquetes_instalacion,
                          voces_disponibles)
from guyrapu.ui import preparar_voz, voces_ventana
from guyrapu.ui.skin import filas as skin_filas
from guyrapu.ui.skin.filas import Fila
from guyrapu.voice import motores
from guyrapu.voice.proveedores import phonon
from tests.ventanas_prueba import app_de_prueba, destruir

MEGA = 1024 * 1024
SHA = "a" * 64
MENSAJE = "El procesador de este equipo no admite las voces de Phonon."
SUGERENCIA = "Te conviene una voz natural de Windows. También hay voces de Piper."


def _voz(nombre, idioma_voz="es-ES", genero=None):
    return {"nombre": nombre, "idioma": idioma_voz, "genero": genero,
            "muestra": None}


def _paquete(identificador, proveedor, nombre, idioma_paquete, voces,
             version=1):
    return {
        "id": identificador, "tipo": "voz", "proveedor": proveedor,
        "nombre": nombre, "idioma": idioma_paquete, "version": version,
        "guyrapu_minima": "0.0.1", "licencia": "CC BY 4.0",
        "licencia_url": "https://ejemplo.test/licencia",
        "origen": "prueba", "voces": voces,
        "archivos": [{"url": "https://ejemplo.test/voz.bin", "bytes": MEGA,
                      "sha256": SHA, "ruta": "voz.bin"}],
    }


def _catalogo(*paquetes):
    return json.dumps({"formato": 1, "paquetes": list(paquetes)})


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


class _EsperaFalsa:
    def __init__(self, padre, titulo, texto, parada=None, al_usar=None):
        self.titulo = titulo
        self.texto = texto
        self.parada = parada
        self.al_usar = al_usar

    def correr(self, trabajo, nombre):
        try:
            voces_ventana.diagnostico.crear_hilo(trabajo, nombre).start()
            self.ShowModal()
        finally:
            self.Destroy()

    def ShowModal(self):
        return wx.ID_CANCEL

    def Destroy(self):
        pass

    def estado(self, texto):
        pass

    def terminar(self, texto, error=False, listo=None):
        pass


def _enfocables(ventana):
    orden = []
    for hijo in ventana.GetChildren():
        if isinstance(hijo, (wx.Panel, wx.ScrolledWindow)):
            orden.extend(_enfocables(hijo))
        elif hijo.AcceptsFocusFromKeyboard():
            orden.append(hijo)
    return orden


class TestMotivoDelProveedor(unittest.TestCase):

    def test_phonon_declara_el_motivo_solo_sin_avx2(self):
        with mock.patch.object(phonon, "_admite_avx2", return_value=False):
            self.assertEqual(
                motores.motivo_no_disponible("phonon"), MENSAJE)
        with mock.patch.object(phonon, "_admite_avx2", return_value=True):
            self.assertEqual(motores.motivo_no_disponible("phonon"), "")

    def test_los_demas_motores_y_el_desconocido_no_tienen_motivo(self):
        for motor in ("sapi", "onecore", "elevenlabs", "piper", "inventado"):
            with self.subTest(motor=motor):
                self.assertEqual(motores.motivo_no_disponible(motor), "")

    def test_si_la_consulta_a_windows_falla_se_da_por_disponible(self):
        falso = SimpleNamespace(
            kernel32=SimpleNamespace(
                IsProcessorFeaturePresent=mock.Mock(
                    side_effect=OSError("sin kernel32"))))
        with mock.patch.object(phonon, "_avx2", None), \
                mock.patch.object(phonon.ctypes, "windll", falso):
            self.assertEqual(motores.motivo_no_disponible("phonon"), "")


class BaseVentana(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        idioma.instalar("es")
        self.addCleanup(idioma._reiniciar)

    def _parchear(self, objeto, atributo, valor):
        parche = mock.patch.object(objeto, atributo, valor)
        parche.start()
        self.addCleanup(parche.stop)
        return valor

    def _dialogo(self, paquetes=(), instalados=(), avx2=False):
        self.instalados = _Instalados(instalados)
        self._parchear(
            voces_ventana.paquetes_instalacion, "instalados", self.instalados)
        self._parchear(naturales_windows, "listar", lambda: [])
        self._parchear(
            voces_ventana.red, "pedir_texto",
            mock.Mock(return_value=_catalogo(*paquetes)))
        self._parchear(
            voces_ventana.diagnostico, "crear_hilo", HiloInmediato)
        self._parchear(
            voces_ventana.wx, "CallAfter",
            lambda funcion, *args: funcion(*args))
        self._parchear(
            voces_ventana.voces_disponibles, "idioma_actual",
            lambda: "es")
        self.avisar = self._parchear(
            voces_ventana.confirmar, "avisar", mock.Mock())
        self._parchear(voces_ventana._snd, "reproducir", mock.Mock())
        self._parchear(voces_ventana, "anunciar", mock.Mock())
        self.instalar = self._parchear(
            voces_ventana.paquetes_instalacion, "instalar", mock.Mock())
        self._parchear(voces_ventana, "VentanaEspera", _EsperaFalsa)
        self._parchear(phonon, "_admite_avx2", lambda: avx2)
        dialogo = voces_ventana.VentanaVoces(
            None, al_usar=lambda _motor, _voz: "")
        self.addCleanup(destruir, dialogo)
        return dialogo

    @staticmethod
    def _elegir_solo(dialogo, indice):
        for suelto in range(dialogo.lista_voces.GetCount()):
            dialogo.lista_voces.Deselect(suelto)
        dialogo.lista_voces.Select(indice)
        dialogo.lista_voces.SetSelection(indice)

    @staticmethod
    def _elegir_phonon(dialogo):
        dialogo.lista_motores.SetSelection(0)
        dialogo._al_elegir_motor(mock.Mock())

    def _paso(self, avx2, voces):
        self._parchear(phonon, "_admite_avx2", lambda: avx2)
        self._parchear(preparar_voz, "idioma_actual", lambda: "es")
        self._parchear(preparar_voz, "PruebaVoz", mock.Mock())
        listar = self._parchear(
            motores, "listar_voces", mock.Mock(return_value=list(voces)))
        frame = SimpleNamespace(_config={
            "motor": "phonon", "voz": "", "velocidad_voz": 50})
        paso = preparar_voz.PasoVoz(SimpleNamespace(frame=frame))
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        panel = paso.construir(marco)
        self.addCleanup(destruir, panel)
        return paso, listar


class TestFilaSinAvx2(BaseVentana):

    def test_p1_la_fila_de_phonon_dice_que_no_esta_disponible(self):
        fon = _paquete("phonon-es", "phonon", "Phonon español", "es-ES",
                       [_voz("Noa"), _voz("Marc")])
        piper = _paquete("piper-a", "piper", "Piper A", "es-ES",
                         [_voz("Ana")])
        dialogo = self._dialogo(paquetes=(fon, piper))
        self.assertEqual(
            dialogo.lista_motores.GetString(0),
            "Phonon (no disponible en este equipo), 2 voces, 0 instaladas")
        self.assertEqual(dialogo.lista_motores.GetString(1),
                         "Naturales de Windows, 4 voces, 0 instaladas")
        self.assertEqual(dialogo.lista_motores.GetString(2),
                         "Piper, 1 voz, 0 instaladas")
        funcion = skin_filas.funcion(dialogo.lista_motores)
        self.assertEqual(
            funcion(0),
            Fila("Phonon (no disponible en este equipo)",
                 "2 voces, 0 instaladas"))
        self.assertEqual(funcion(1),
                         Fila("Naturales de Windows", "4 voces, 0 instaladas"))
        self.assertEqual(funcion(2), Fila("Piper", "1 voz, 0 instaladas"))
        self.assertEqual(
            [control.GetName() for control in _enfocables(dialogo)], [
                "Idioma", "Motor de voz", "Buscar voz", "Voces", "Detalles",
                "Usar esta voz", "Instalar", "Actualizar",
                "Vista previa de voz", "Eliminar", "Cerrar"])


class TestInstalarSinAvx2(BaseVentana):

    def _phonon(self, version=1):
        return _paquete("phonon-es", "phonon", "Phonon español", "es-ES",
                        [_voz("Noa"), _voz("Marc")], version=version)

    def _probar_accion(self, accion, paquetes, instalados=()):
        dialogo = self._dialogo(paquetes=paquetes, instalados=instalados)
        dialogo.Show()
        try:
            self._elegir_phonon(dialogo)
            self._elegir_solo(dialogo, 1)
            dialogo.lista_voces.SetFocus()
            wx.Yield()
            self.assertTrue(dialogo.btn_instalar.IsEnabled())
            dialogo._voces.ejecutar(accion)
            wx.Yield()
            self.instalar.assert_not_called()
            self.avisar.assert_called_once()
            padre, mensaje, titulo, etiqueta = self.avisar.call_args.args
            self.assertIs(padre, dialogo)
            self.assertIn(MENSAJE, mensaje)
            self.assertIn(SUGERENCIA, mensaje)
            self.assertEqual(titulo, "Administrar voces")
            self.assertEqual(etiqueta, "Aceptar")
            self.assertEqual(
                list(dialogo.lista_voces.GetSelections()), [1])
            self.assertIs(wx.Window.FindFocus(), dialogo.lista_voces)
        finally:
            dialogo.Hide()

    def test_p2_instalar_y_actualizar_muestran_el_motivo_sin_descargar(self):
        viejo = self._phonon(version=1)
        nuevo = self._phonon(version=2)
        ficha = dict(viejo, instalado="2026-11-14T12:00:00-03:00")
        for accion, paquetes, instalados in (
                ("instalar", (viejo,), ()),
                ("actualizar", (nuevo,), (ficha,))):
            with self.subTest(accion=accion):
                self._probar_accion(accion, paquetes, instalados)

    def test_p3_mezcla_con_phonon_no_descarga_ninguno_y_avisa(self):
        piper = _paquete("piper-a", "piper", "Piper A", "es-ES",
                         [_voz("Ana")])
        fon = self._phonon()
        dialogo = self._dialogo(paquetes=(piper, fon))
        entradas = voces_disponibles.ordenar(
            voces_disponibles.reunir([piper, fon], []))
        por_motor = {voces_disponibles.motor_de(entrada): entrada
                     for entrada in entradas}
        self._parchear(
            dialogo, "_paquetes_elegidos",
            lambda: [por_motor["piper"], por_motor["phonon"]])
        dialogo.Show()
        try:
            dialogo._voces.ejecutar("instalar")
            self.instalar.assert_not_called()
            self.avisar.assert_called_once()
            self.assertIn(MENSAJE, self.avisar.call_args.args[1])
            self.assertIn(SUGERENCIA, self.avisar.call_args.args[1])
            self.assertIs(wx.Window.FindFocus(), dialogo.lista_voces)
        finally:
            dialogo.Hide()


class TestPrepararSinAvx2(BaseVentana):

    def test_p4_sin_avx2_preparar_no_ofrece_phonon(self):
        paso, listar = self._paso(False, ["Noa, español (España)"])
        self.assertIsNone(paso.cho_voz)
        self.assertIsNotNone(paso.btn_admin)
        listar.assert_not_called()
        etiquetas = [hijo.GetLabel() for hijo in paso.panel.GetChildren()
                     if isinstance(hijo, wx.StaticText)]
        self.assertIn(f"{MENSAJE} {SUGERENCIA}",
                      [" ".join(texto.split()) for texto in etiquetas])
        self.assertNotIn(preparar_voz.SIN_VOCES, etiquetas)


class TestConAvx2(BaseVentana):

    def test_p5_fila_e_instalacion_siguen_igual(self):
        fon = _paquete("phonon-es", "phonon", "Phonon español", "es-ES",
                       [_voz("Noa")])
        dialogo = self._dialogo(paquetes=(fon,), avx2=True)
        self.assertEqual(dialogo.lista_motores.GetString(0),
                         "Phonon, 1 voz, 0 instaladas")
        self.instalar.return_value = paquetes_instalacion.ResultadoInstalacion(
            True, "instalado")
        self._elegir_phonon(dialogo)
        dialogo._voces.ejecutar("instalar")
        self.instalar.assert_called_once()
        self.avisar.assert_not_called()

    def test_p5_preparar_sigue_ofreciendo_las_voces(self):
        paso, listar = self._paso(True, [
            "Noa, español (España)", "Marc, español (España)"])
        self.assertIsNotNone(paso.cho_voz)
        self.assertEqual(paso.cho_voz.GetCount(), 2)
        listar.assert_called_once_with("phonon")


if __name__ == "__main__":
    unittest.main()

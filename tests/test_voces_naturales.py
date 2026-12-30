# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Voces naturales de Windows en Administrar voces, con ventanas reales."""

import threading
import unittest
from unittest import mock

import wx

from guyrapu.core import idioma, naturales_catalogo, naturales_registro
from guyrapu.core import naturales_windows, ventana_al_frente
from guyrapu.core import voces_disponibles, voces_naturales_fichas
from guyrapu.ui import confirmar, espera_sonora, gui, ventana_espera
from guyrapu.ui import voces_naturales, voces_ventana
from guyrapu.ui.ventana_espera import VentanaEspera
from guyrapu.voice import motores
from tests.test_ventana_espera import TEXTO_FALLO, VigilanteEspera
from tests.test_voces_ventana import (
    EsperaFalsa, HiloInmediato, HiloPendiente, _Instalados, _catalogo,
    _paquete, _voz)
from tests.ventanas_prueba import app_de_prueba, destruir

MEGA = 1024 * 1024
DALIA = naturales_catalogo.VOCES[0]
ELVIRA = naturales_catalogo.VOCES[2]
ALVARO = naturales_catalogo.VOCES[3]
AVISO = (
    "Las voces naturales son de Microsoft, pero se descargan del servidor "
    "de un tercero. Funcionan con un adaptador de otro autor. Pueden "
    "dejar de funcionar si Microsoft o ese autor cambian algo.")
TEXTO_PERMISO = (
    "Windows va a pedir permiso para instalar las voces. Acéptalo para "
    "seguir.")
TEXTO_ESPERA_PERMISO = (
    "Las voces están listas para instalarse. Vuelve a Guyrapu para dar el "
    "permiso.")
TEXTO_USO = (
    "Para usarlas, elige el motor de voz Windows SAPI 5 en Preferencias, "
    "Voces.")


def _resultado(correcta, frase, motivo):
    return naturales_windows.Resultado(correcta, frase, motivo)


def _entrada_natural(instalada):
    fichas = voces_naturales_fichas.fichas()
    dalia = next(ficha for ficha in fichas
                 if ficha["nombre"] == DALIA.nombre)
    return voces_disponibles.reunir(
        [dalia], [dalia] if instalada else [])[0]


class _PadreEliminar:

    def __init__(self, prueba):
        self._prueba = prueba
        self.esperas = []
        self.puestas = []

    def _crear_espera(self, titulo, texto, parada):
        espera = VentanaEspera(None, titulo, texto, parada=parada)
        self._prueba.addCleanup(destruir, espera)
        vigilante = VigilanteEspera(espera)
        self._prueba.addCleanup(vigilante.detener)
        self.esperas.append((espera, vigilante))
        return espera

    def _poner_espera(self, espera):
        self.puestas.append(espera)

    def _terminar_instalacion(self, texto, sonido):
        pass


class MarcoFalso(wx.Frame):
    """Ventana principal mínima para el recargado del motor de voz."""

    poblar_voces = gui.VentanaPrincipal.poblar_voces
    _aplicar_voz = gui.VentanaPrincipal._aplicar_voz
    _nombre_voz = gui.VentanaPrincipal._nombre_voz

    def __init__(self, config, worker, voces=()):
        super().__init__(None)
        self._config = dict(config)
        self._worker = worker
        self._voces_menu = list(voces)
        self._voz_idx = 0
        self._voz_nombre = voces[0] if voces else "—"


class EsperaQueCancela(EsperaFalsa):
    """Cancela al aparecer la espera del permiso sin Guyrapu al frente."""

    def estado(self, texto):
        super().estado(texto)
        if self.parada is not None and texto == TEXTO_ESPERA_PERMISO:
            self.parada.set()


class BaseNaturales(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        idioma.instalar("es")
        self.addCleanup(idioma._reiniciar)
        EsperaFalsa.instancias = []
        self.sonidos = []
        self._parchear(
            voces_ventana._snd, "reproducir",
            mock.Mock(side_effect=lambda sonido: self.sonidos.append(sonido)))
        self._parchear(voces_ventana, "anunciar", mock.Mock())
        self._parchear(voces_ventana.confirmar, "avisar", mock.Mock())
        self.confirmar = self._parchear(
            voces_ventana.confirmar, "preguntar",
            mock.Mock(return_value=True))
        self.registrado = self._parchear(
            naturales_registro, "adaptador_registrado",
            mock.Mock(return_value=None))
        self._parchear(voces_ventana, "VentanaEspera", EsperaFalsa)

    def _parchear(self, objeto, atributo, valor):
        parche = mock.patch.object(objeto, atributo, valor)
        parche.start()
        self.addCleanup(parche.stop)
        return valor

    def _dialogo(self, paquetes=(), instalados=(), fallo=None,
                 hilo=HiloInmediato, idioma="es", padre=None,
                 naturales_instaladas=()):
        self.instalados = _Instalados(instalados)
        self._parchear(voces_ventana.paquetes_instalacion, "instalados",
                       self.instalados)
        self.naturales_instaladas = list(naturales_instaladas)
        self._parchear(naturales_windows, "listar",
                       lambda: list(self.naturales_instaladas))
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
        dialogo = voces_ventana.VentanaVoces(padre)
        self.addCleanup(destruir, dialogo)
        return dialogo

    @staticmethod
    def _elegir_motor(dialogo, nombre):
        filas = [dialogo.lista_motores.GetString(i)
                 for i in range(dialogo.lista_motores.GetCount())]
        indice = next(i for i, texto in enumerate(filas)
                      if texto.startswith(nombre))
        dialogo.lista_motores.SetSelection(indice)
        dialogo._al_elegir_motor(mock.Mock())

    @staticmethod
    def _indice_voz(dialogo, nombre):
        return next(
            i for i in range(dialogo.lista_voces.GetCount())
            if dialogo.lista_voces.GetString(i).startswith(nombre + ","))

    @staticmethod
    def _filas_voces(dialogo):
        return [dialogo.lista_voces.GetString(i)
                for i in range(dialogo.lista_voces.GetCount())]

    @staticmethod
    def _elegir_voces(dialogo, *nombres):
        indices = [BaseNaturales._indice_voz(dialogo, nombre)
                   for nombre in nombres]
        for indice in range(dialogo.lista_voces.GetCount()):
            dialogo.lista_voces.Deselect(indice)
        for indice in indices:
            dialogo.lista_voces.Select(indice)
        dialogo._mostrar_seleccion()
        return indices


class TestCatalogoNatural(BaseNaturales):

    def test_p1_motor_cuatro_voces_estado_genero_idioma_y_tamano(self):
        dialogo = self._dialogo(naturales_instaladas=[DALIA])
        self.assertEqual(dialogo.lista_motores.GetCount(), 1)
        self.assertEqual(dialogo.lista_motores.GetString(0),
                         "Naturales de Windows, 4 voces, 1 instalada")
        self._elegir_motor(dialogo, "Naturales de Windows")
        self.assertEqual(
            self._filas_voces(dialogo),
            ["Dalia, femenina, español (México), instalado",
             "Elvira, femenina, español (España), disponible",
             "Jorge, masculina, español (México), disponible",
             "Álvaro, masculina, español (España), disponible"])
        self._elegir_voces(dialogo, "Dalia")
        detalles = dialogo.txt_detalles.GetValue()
        self.assertIn("Tamaño: {} MB".format(round(DALIA.bytes / MEGA)),
                      detalles)
        self.assertIn(
            "Origen: voz de Microsoft, publicada por un tercero. Puede "
            "dejar de funcionar.", detalles)
        self.assertIn("Para usarla: motor de voz Windows SAPI 5.", detalles)
        self.assertNotIn("Licencia:", detalles)
        self.assertNotIn("Uso:", detalles)
        self.assertNotIn("Enlace de la licencia:", detalles)

    def test_p1_sin_instalar_dice_cero_instaladas(self):
        dialogo = self._dialogo()
        self.assertEqual(dialogo.lista_motores.GetString(0),
                         "Naturales de Windows, 4 voces, 0 instaladas")

    def test_p8_si_la_lista_de_internet_falla_las_naturales_aparecen(self):
        dialogo = self._dialogo(fallo=OSError("sin red"))
        filas = [dialogo.lista_motores.GetString(i)
                 for i in range(dialogo.lista_motores.GetCount())]
        self.assertIn("Naturales de Windows, 4 voces, 0 instaladas", filas)
        self._elegir_motor(dialogo, "Naturales de Windows")
        self.assertEqual(len(self._filas_voces(dialogo)), 4)


class TestAvisoInstalar(BaseNaturales):

    def _abrir_con_dalia(self):
        dialogo = self._dialogo()
        self._elegir_motor(dialogo, "Naturales de Windows")
        self._elegir_voces(dialogo, "Dalia")
        self.confirmar.return_value = False
        instalar = self._parchear(naturales_windows, "instalar", mock.Mock())
        dialogo._voces.ejecutar("instalar")
        return dialogo, instalar

    def test_p2_avisa_de_tercero_peso_y_permiso_y_cancelar_no_instala(self):
        dialogo, instalar = self._abrir_con_dalia()
        instalar.assert_not_called()
        self.confirmar.assert_called_once()
        args = self.confirmar.call_args.args
        datos = self.confirmar.call_args.kwargs
        megas = round(
            (DALIA.bytes + naturales_catalogo.ADAPTADOR.bytes) / MEGA)
        self.assertIs(args[0], dialogo)
        self.assertEqual(
            args[1],
            "{} Son {} MB y Windows va a pedir permiso una vez.".format(
                AVISO, megas))
        self.assertEqual(args[2], "Instalar voces naturales")
        self.assertEqual(args[3:5], ("&Instalar", "&Cancelar"))
        self.assertIs(datos["predeterminado_si"], False)

    def test_p2_con_adaptador_no_menciona_el_permiso(self):
        self.registrado.return_value = "C:/Guyrapu/adaptador.dll"
        dialogo, instalar = self._abrir_con_dalia()
        instalar.assert_not_called()
        mensaje = self.confirmar.call_args.args[1]
        megas = round(DALIA.bytes / MEGA)
        self.assertTrue(mensaje.endswith(f"Son {megas} MB."), mensaje)
        self.assertNotIn("permiso", mensaje)


class TestInstalar(BaseNaturales):

    def _preparar_instalar(self, resultado, frente=True, llama_permiso=True,
                           aviso=42):
        self.llamadas = []
        self.cancelar = None

        def instalar(voces, aviso=None, cancelar=None,
                     al_pedir_permiso=None):
            self.llamadas.append(list(voces))
            self.cancelar = cancelar
            if aviso is not None:
                aviso(42)
            if llama_permiso and al_pedir_permiso is not None:
                al_pedir_permiso()
            return resultado

        self.instalar = self._parchear(
            naturales_windows, "instalar", mock.Mock(side_effect=instalar))
        self.frente = self._parchear(
            ventana_al_frente, "guyrapu_al_frente",
            mock.Mock(return_value=frente))

    def _instalar(self, resultado, frente=True, llama_permiso=True, aviso=42):
        dialogo = self._dialogo()
        self._elegir_motor(dialogo, "Naturales de Windows")
        self._elegir_voces(dialogo, "Dalia", "Álvaro")
        self.confirmar.return_value = True
        self._preparar_instalar(resultado, frente, llama_permiso, aviso)
        dialogo.Show()
        try:
            dialogo._voces.ejecutar("instalar")
            return dialogo, EsperaFalsa.instancias[-1]
        finally:
            dialogo.Hide()

    def test_p3_p4_espera_avance_permiso_resultado_y_foco(self):
        frase = "Las voces naturales se instalaron y su configuración quedó lista."
        dialogo, espera = self._instalar(
            _resultado(True, frase, naturales_windows.INSTALADO))
        self.assertEqual(len(self.instalar.call_args_list), 1)
        self.assertEqual(self.llamadas, [[DALIA, ALVARO]])
        self.assertIsNotNone(espera.parada)
        self.assertIsNotNone(self.cancelar)
        self.assertEqual(espera.titulo, "Instalar voces naturales")
        self.assertIn("Descargando las voces naturales: 42 por ciento",
                      espera.estados)
        self.assertIn(TEXTO_PERMISO, espera.estados)
        self.assertEqual(espera.final, f"{frase} {TEXTO_USO}")
        self.assertFalse(espera.error)
        self.assertEqual(self.sonidos, ["listo"])
        self.assertIs(wx.Window.FindFocus(), dialogo.lista_voces)
        self.assertIs(dialogo._voz_elegida().paquete.instalado, None)
        self.assertTrue(
            dialogo.lista_voces.GetString(dialogo._voces.indice())
            .startswith("Dalia,"))

    def test_p3_sin_frente_avisa_espera_y_sigue_cuando_vuelve(self):
        frase = "Las voces naturales se instalaron y su configuración quedó lista."
        self._preparar_instalar(
            _resultado(True, frase, naturales_windows.INSTALADO))
        self.frente.side_effect = [False, True]
        dialogo = self._dialogo()
        self._elegir_motor(dialogo, "Naturales de Windows")
        self._elegir_voces(dialogo, "Dalia")
        self.confirmar.return_value = True
        self.instalar = self._parchear(
            naturales_windows, "instalar",
            mock.Mock(side_effect=lambda voces, aviso=None, cancelar=None,
                      al_pedir_permiso=None: (
                          al_pedir_permiso(),
                          _resultado(
                              True, frase,
                              naturales_windows.INSTALADO))[1]))
        dialogo._voces.ejecutar("instalar")
        espera = EsperaFalsa.instancias[-1]
        self.assertIn(TEXTO_ESPERA_PERMISO, espera.estados)
        self.assertNotIn(TEXTO_PERMISO, espera.estados)
        self.assertEqual(self.sonidos, ["aviso", "listo"])
        self.assertEqual(espera.final, f"{frase} {TEXTO_USO}")

    def test_p3_sin_frente_cancelar_termina_cancelado_sin_pedir_permiso(self):
        self._parchear(voces_ventana, "VentanaEspera", EsperaQueCancela)
        evento = {"elevado": False}

        def instalar(voces, aviso=None, cancelar=None,
                     al_pedir_permiso=None):
            al_pedir_permiso()
            evento["elevado"] = True
            return _resultado(
                True, "Las voces naturales se instalaron.",
                naturales_windows.INSTALADO)

        self._parchear(naturales_windows, "instalar",
                       mock.Mock(side_effect=instalar))
        self._parchear(ventana_al_frente, "guyrapu_al_frente",
                       mock.Mock(return_value=False))
        dialogo = self._dialogo()
        self._elegir_motor(dialogo, "Naturales de Windows")
        self._elegir_voces(dialogo, "Dalia")
        self.confirmar.return_value = True
        dialogo._voces.ejecutar("instalar")
        espera = EsperaFalsa.instancias[-1]
        self.assertFalse(evento["elevado"])
        self.assertIn(TEXTO_ESPERA_PERMISO, espera.estados)
        self.assertNotIn(TEXTO_PERMISO, espera.estados)
        self.assertEqual(espera.final, "Instalación cancelada.")
        self.assertEqual(self.sonidos, ["aviso"])

    def test_p3_cancelado_no_suena_y_fallo_suena_a_error(self):
        casos = (
            (_resultado(False, "Instalación cancelada.",
                        naturales_windows.CANCELADO),
             "Instalación cancelada.", []),
            (_resultado(False, "Sin conexión. Comprueba la conexión y "
                        "vuelve a intentarlo.", naturales_windows.SIN_CONEXION),
             "Sin conexión. Comprueba la conexión y vuelve a intentarlo.",
             ["error"]),
        )
        for resultado, final, sonidos in casos:
            with self.subTest(final=final):
                self.sonidos.clear()
                EsperaFalsa.instancias = []
                _dialogo, espera = self._instalar(resultado)
                self.assertEqual(espera.final, final)
                self.assertEqual(self.sonidos, sonidos)


class TestEliminar(BaseNaturales):

    def _preparar_quitar(self, resultado):
        def quitar(voces):
            pedidas = list(voces)
            self.naturales_instaladas = [
                voz for voz in self.naturales_instaladas
                if voz not in pedidas]
            return resultado

        self.quitar = self._parchear(
            naturales_windows, "quitar", mock.Mock(side_effect=quitar))

    def test_p5_eliminar_usa_misma_pregunta_espera_sin_cancelar_y_foco(self):
        dialogo = self._dialogo(naturales_instaladas=[DALIA, ELVIRA])
        self._elegir_motor(dialogo, "Naturales de Windows")
        indices = self._elegir_voces(dialogo, "Elvira")
        self._preparar_quitar(
            _resultado(True, "Las voces naturales se eliminaron.",
                       naturales_windows.ELIMINADO))
        dialogo.Show()
        try:
            dialogo._voces.ejecutar("eliminar")
            self.confirmar.assert_called_once()
            args = self.confirmar.call_args.args
            datos = self.confirmar.call_args.kwargs
            self.assertEqual(args[2], "Eliminar paquete de voces")
            self.assertIn("¿Eliminar Elvira?", args[1])
            self.assertIn("Para volver a usarlo", args[1])
            self.assertEqual(args[3:5], ("&Eliminar", "&Cancelar"))
            self.assertIs(datos["predeterminado_si"], False)
            self.assertIs(datos["peligro"], True)
            self.quitar.assert_called_once_with([ELVIRA])
            espera = EsperaFalsa.instancias[-1]
            self.assertIsNone(espera.parada)
            self.assertEqual(espera.final, "Las voces naturales se eliminaron.")
            self.assertEqual(self.sonidos, ["listo"])
            self.assertEqual(dialogo.lista_voces.GetString(indices[0]),
                             "Elvira, femenina, español (España), disponible")
            self.assertIs(wx.Window.FindFocus(), dialogo.lista_voces)
            self.assertTrue(
                dialogo.lista_voces.GetString(dialogo._voces.indice())
                .startswith("Elvira,"))
        finally:
            dialogo.Hide()

    def test_p5_varias_voces_una_confirmacion_y_una_llamada(self):
        dialogo = self._dialogo(naturales_instaladas=[DALIA, ELVIRA])
        self._elegir_motor(dialogo, "Naturales de Windows")
        self._elegir_voces(dialogo, "Dalia", "Elvira")
        self._preparar_quitar(
            _resultado(True, "Las voces naturales se eliminaron.",
                       naturales_windows.ELIMINADO))
        dialogo._voces.ejecutar("eliminar")
        self.confirmar.assert_called_once()
        self.quitar.assert_called_once_with([DALIA, ELVIRA])
        self.assertEqual(EsperaFalsa.instancias[-1].final,
                         "Las voces naturales se eliminaron.")


class TestFalloInesperado(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        idioma.instalar("es")
        self.addCleanup(idioma._reiniciar)

    def _parchear(self, objeto, atributo, valor):
        parche = mock.patch.object(objeto, atributo, valor)
        parche.start()
        self.addCleanup(parche.stop)
        return valor

    def _espiar_correr(self, nombres):
        original = VentanaEspera.correr

        def correr(ventana, trabajo, nombre):
            nombres.append(nombre)
            return original(ventana, trabajo, nombre)

        self._parchear(VentanaEspera, "correr", correr)

    def _preparar_espera(self):
        self._parchear(
            ventana_espera, "anunciar", mock.Mock())
        self.sonar = self._parchear(
            espera_sonora.sound_player, "reproducir", mock.Mock())
        self._parchear(threading, "excepthook", mock.Mock())

    def test_p4_instalar_con_fallo_inesperado_avisa_y_cierra(self):
        self._preparar_espera()
        self._parchear(confirmar, "preguntar", mock.Mock(return_value=True))
        self._parchear(
            naturales_registro, "adaptador_registrado",
            mock.Mock(return_value=None))
        self._parchear(
            naturales_windows, "instalar",
            mock.Mock(side_effect=RuntimeError("falla inesperada")))
        nombres = []
        self._espiar_correr(nombres)
        esperas = []
        puestas = []
        finales = []

        def crear_espera(titulo, texto, parada):
            espera = VentanaEspera(None, titulo, texto, parada=parada)
            self.addCleanup(destruir, espera)
            vigilante = VigilanteEspera(espera)
            self.addCleanup(vigilante.detener)
            esperas.append((espera, vigilante))
            return espera

        resultado = voces_naturales.instalar(
            None, [_entrada_natural(instalada=False)], crear_espera,
            puestas.append, lambda *_args: None, lambda: None,
            lambda texto, sonido: finales.append((texto, sonido)))
        espera, vigilante = esperas[0]
        self.assertIsNone(resultado)
        self.assertEqual(nombres, ["Instalar voces naturales"])
        self.assertEqual(finales, [])
        self.assertIsNone(puestas[-1])
        self.assertTrue(espera._destruida)
        self.assertEqual(vigilante.datos["texto"], TEXTO_FALLO)
        self.assertEqual(vigilante.datos["etiqueta"], "&Cerrar")
        self.assertTrue(vigilante.datos["foco_en_cerrar"])
        ventana_espera.anunciar.assert_called_once_with(TEXTO_FALLO)
        self.assertIn(mock.call("error"), self.sonar.call_args_list)

    def test_p4_eliminar_sin_cancelar_con_fallo_inesperado_avisa_y_cierra(
            self):
        self._preparar_espera()
        self._parchear(confirmar, "preguntar", mock.Mock(return_value=True))
        self._parchear(
            naturales_windows, "quitar",
            mock.Mock(side_effect=RuntimeError("falla inesperada")))
        nombres = []
        self._espiar_correr(nombres)
        padre = _PadreEliminar(self)
        cambios = mock.Mock()
        resultado = voces_naturales.eliminar(
            padre, [_entrada_natural(instalada=True)], 0, mock.Mock(),
            mock.Mock(), cambios)
        espera, vigilante = padre.esperas[0]
        self.assertFalse(resultado)
        self.assertEqual(nombres, ["Eliminar voces naturales"])
        self.assertIsNone(espera._parada)
        cambios.assert_not_called()
        self.assertIsNone(padre.puestas[-1])
        self.assertTrue(espera._destruida)
        self.assertEqual(vigilante.datos["texto"], TEXTO_FALLO)
        self.assertEqual(vigilante.datos["etiqueta"], "&Cerrar")
        self.assertTrue(vigilante.datos["foco_en_cerrar"])
        ventana_espera.anunciar.assert_called_once_with(TEXTO_FALLO)
        self.assertIn(mock.call("error"), self.sonar.call_args_list)


class TestCambioDeVocesEnLaVentana(BaseNaturales):

    def _marco(self, voz, voces_menu):
        worker = mock.Mock()
        worker.motor_activo.return_value = "sapi"
        marco = MarcoFalso({"motor": "sapi", "voz": voz}, worker, voces_menu)
        self.addCleanup(destruir, marco)
        self.anuncios_gui = self._parchear(gui, "anunciar", mock.Mock())
        self._parchear(gui, "guardar_opcion", mock.Mock())
        return marco, worker

    def test_p6_instalar_deja_la_voz_nueva_en_la_lista_y_recarga_el_motor(self):
        marco, worker = self._marco("Nueva", ["Vieja"])
        self._parchear(motores, "listar_voces",
                       mock.Mock(return_value=["Vieja", "Nueva"]))
        dialogo = self._dialogo(padre=marco)
        self._elegir_motor(dialogo, "Naturales de Windows")
        self._elegir_voces(dialogo, "Dalia")
        self.confirmar.return_value = True
        self._parchear(
            ventana_al_frente, "guyrapu_al_frente",
            mock.Mock(return_value=True))
        self._parchear(
            naturales_windows, "instalar",
            mock.Mock(return_value=_resultado(
                True, "Las voces naturales se instalaron y su configuración "
                "quedó lista.", naturales_windows.INSTALADO)))
        dialogo._voces.ejecutar("instalar")
        self.assertEqual(marco._voces_menu, ["Vieja", "Nueva"])
        self.assertEqual(marco._voz_idx, 1)
        worker.cambiar_motor.assert_called_once_with("sapi", "Nueva")
        self.assertFalse(any(
            llamada.args == ("Motor de voz: Windows SAPI 5",)
            for llamada in self.anuncios_gui.call_args_list))

    def test_p7_eliminar_la_voz_activa_sigue_con_otra_y_dice_cual(self):
        marco, worker = self._marco("Dalia", ["Dalia", "Otra voz"])
        self._parchear(motores, "listar_voces",
                       mock.Mock(return_value=["Otra voz"]))
        dialogo = self._dialogo(padre=marco, naturales_instaladas=[DALIA])
        self._elegir_motor(dialogo, "Naturales de Windows")
        self._elegir_voces(dialogo, "Dalia")
        self.confirmar.return_value = True

        def quitar(voces):
            self.naturales_instaladas = []
            return _resultado(True, "Las voces naturales se eliminaron.",
                              naturales_windows.ELIMINADO)

        self._parchear(naturales_windows, "quitar",
                       mock.Mock(side_effect=quitar))
        dialogo._voces.ejecutar("eliminar")
        self.assertEqual(marco._config["voz"], "Otra voz")
        self.assertEqual(marco._voz_nombre, "Otra voz")
        self.assertEqual(marco._voces_menu, ["Otra voz"])
        worker.cambiar_motor.assert_called_once_with("sapi", "Dalia")
        worker.cambiar_voz.assert_called_once_with(0)
        self.anuncios_gui.assert_any_call("Voz: Otra voz")


class TestCatalogoTardio(BaseNaturales):

    def test_p8_sin_tocar_queda_phonon_y_si_eligio_naturales_queda_naturales(
            self):
        fon = _paquete("phonon-es", "phonon", "Phonon español", "es-ES",
                       [_voz("Noa", "es-ES")])
        for toca in (False, True):
            with self.subTest(toca=toca):
                fabrica = HiloPendiente()
                dialogo = self._dialogo(paquetes=(fon,), hilo=fabrica)
                self.assertEqual(dialogo._motor, "naturales")
                if toca:
                    dialogo._al_elegir_motor(mock.Mock())
                dialogo.Show()
                try:
                    dialogo.lista_voces.SetFocus()
                    wx.Yield()
                    self.assertIs(wx.Window.FindFocus(), dialogo.lista_voces)
                    fabrica.llamadas[0]()
                    wx.Yield()
                    esperado = "naturales" if toca else "phonon"
                    self.assertEqual(dialogo._motor, esperado)
                    indice = dialogo.lista_motores.GetSelection()
                    nombre = dialogo.lista_motores.GetString(indice)
                    self.assertTrue(nombre.startswith(
                        "Naturales de Windows" if toca else "Phonon"), nombre)
                    self.assertIs(wx.Window.FindFocus(), dialogo.lista_voces)
                finally:
                    dialogo.Hide()

    def test_p8_instalar_antes_de_que_llegue_el_catalogo_conserva_naturales(
            self):
        fon = _paquete("phonon-es", "phonon", "Phonon español", "es-ES",
                       [_voz("Noa", "es-ES")])
        fabrica = HiloPendiente()
        dialogo = self._dialogo(paquetes=(fon,), hilo=fabrica)
        self._parchear(
            naturales_windows, "instalar",
            mock.Mock(return_value=_resultado(
                True, "Las voces naturales se instalaron y su configuración "
                "quedó lista.", naturales_windows.INSTALADO)))
        dialogo._voces.ejecutar("instalar")
        self.assertEqual(dialogo._motor, "naturales")
        fabrica.llamadas[0]()
        self.assertEqual(dialogo._motor, "naturales")


if __name__ == "__main__":
    unittest.main()

# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del cuadro «Micrófono de OBS».

Las de `abrir_microfono_obs` no tocan OBS de verdad: el cliente y los
hilos van con dobles. Las de `MicrofonoObsDialog` crean el cuadro de
verdad: NO correr en esta máquina (abren ventanas); las corre el dueño.
"""

import contextlib
import unittest
from unittest import mock

try:
    import wx
    _HAY_WX = True
except Exception:
    _HAY_WX = False

from guyrapu.obs import obs_cliente
from guyrapu.ui import formulario, gui_microfono, tema
from tests.pseudo_prueba import con_pseudo, textos_sin_marcar
from tests.ventanas_prueba import app_de_prueba, destruir, rect_visible

FUENTES = ("Mic/Aux", "Audio USB")
PARES = (("Predeterminado", "default"), ("Micrófono (USB)", "{usb}"))

SIN_OBS = "OBS no pudo completar la operación. Vuelve a intentarlo."
AVISO_SIN_MICROFONO = ("OBS no tiene ningún micrófono. Elige uno en el "
                       "Panel de OBS, pestaña Audio, Elegir micrófono.")
PREGUNTA_AGREGAR = ("OBS no tiene ningún micrófono. ¿Quieres agregar el "
                    "predeterminado de Windows? Se va a oír en todas tus "
                    "escenas.")
FRASE_MICROFONO = (
    "Windows tiene bloqueado el micrófono para las aplicaciones. Permite el "
    "acceso en Configuración de Windows, Privacidad, Micrófono, y vuelve a "
    "intentarlo.")


def _conexion(cliente=None, fallo=None, clientes=None):
    pendientes = iter(clientes or ())

    @contextlib.contextmanager
    def abierta(crear=None):
        if fallo is not None:
            raise fallo
        actual = next(pendientes) if clientes is not None else (
            cliente if cliente is not None else mock.Mock())
        try:
            yield actual
        finally:
            actual.cerrar()
    return mock.patch.object(gui_microfono.conexion_corta, "abierta",
                             side_effect=abierta)


def _conexiones(clientes):
    return _conexion(clientes=clientes)


def _bloqueado(raiz, clave, nombre):
    return "Deny" if clave.endswith("NonPackaged") else "Allow"


def _hilo_sincrono():
    """Los hilos de trabajo corren al llamar a `start`, sin hebras."""
    def crear(target, nombre, *args, **kwargs):
        hilo = mock.Mock()
        hilo.start.side_effect = lambda: target(*args)
        return hilo
    return mock.patch.object(gui_microfono.diagnostico, "crear_hilo",
                             side_effect=crear)


def _llamada_directa():
    """`wx.CallAfter` corre en el momento, sin bucle de eventos."""
    return mock.patch.object(gui_microfono.wx, "CallAfter",
                             side_effect=lambda fn, *a, **k: fn(*a, **k))


def _frame():
    frame = mock.Mock()
    frame._config = {"obs_microfono": "Audio USB"}
    return frame


def _aplicar_en(dialogo, senal=None, fallo=None, silenciada=False):
    """Pulsa Aplicar con OBS falseado y devuelve los dobles para afirmar."""
    cliente = mock.Mock()
    with _conexion(cliente), \
            mock.patch.object(gui_microfono.obs_entradas_audio,
                              "cambiar_dispositivo") as cambiar, \
            mock.patch.object(gui_microfono.obs_entradas_audio,
                              "silenciada",
                              return_value=silenciada), \
            mock.patch.object(gui_microfono.obs_entradas_audio,
                              "senal_microfono",
                              return_value=senal), \
            mock.patch.object(gui_microfono, "guardar_opcion") \
            as guardar, \
            mock.patch("guyrapu.ui.gui.RUTA_CONFIG", "RUTA"), \
            mock.patch.object(gui_microfono, "anunciar") as anunciar, \
            mock.patch.object(gui_microfono._snd, "reproducir") \
            as reproducir, \
            _hilo_sincrono(), _llamada_directa():
        if fallo is not None:
            cambiar.side_effect = fallo
        evento = wx.CommandEvent(wx.EVT_BUTTON.typeId,
                                 dialogo.btn_aplicar.GetId())
        dialogo.btn_aplicar.GetEventHandler().ProcessEvent(evento)
    return cliente, cambiar, guardar, anunciar, reproducir


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestAbrirMicrofonoObs(unittest.TestCase):

    def _abrir(self, frame, conectar=None, microfonos=None,
               especial="", dispositivos=None, al_cerrar=None,
               pregunta=False):
        cliente = mock.Mock()
        with _conexion(cliente, fallo=conectar), \
                mock.patch.object(gui_microfono.obs_entradas_audio,
                                  "microfonos",
                                  return_value=tuple(microfonos or ())), \
                mock.patch.object(gui_microfono.obs_entradas_audio,
                                  "microfono_especial",
                                  return_value=especial), \
                mock.patch.object(gui_microfono.obs_entradas_audio,
                                  "dispositivos",
                                  return_value=dispositivos or ((), "")), \
                mock.patch.object(gui_microfono.confirmar, "preguntar",
                                  return_value=pregunta) as preguntar, \
                mock.patch.object(gui_microfono, "MicrofonoObsDialog") \
                as dialogo_clase, \
                mock.patch.object(gui_microfono, "anunciar") as anunciar, \
                _hilo_sincrono(), _llamada_directa():
            gui_microfono.abrir_microfono_obs(frame, al_cerrar=al_cerrar)
        return cliente, dialogo_clase, anunciar, preguntar

    def test_con_datos_abre_el_cuadro_con_la_fuente_elegida(self):
        frame = _frame()
        cliente, dialogo_clase, anunciar, preguntar = self._abrir(
            frame, microfonos=FUENTES, especial="Mic/Aux",
            dispositivos=(PARES, "{usb}"))
        dialogo_clase.assert_called_once_with(
            frame, FUENTES, "Audio USB", PARES, "{usb}")
        dialogo = dialogo_clase.return_value
        dialogo.ShowModal.assert_called_once_with()
        dialogo.Destroy.assert_called_once_with()
        frame.SetFocus.assert_called_once_with()
        anunciar.assert_not_called()
        preguntar.assert_not_called()
        cliente.cerrar.assert_called_once_with()

    def test_al_cerrar_reemplaza_el_foco_del_marco(self):
        frame = _frame()
        al_cerrar = mock.Mock()
        _cliente, _dialogo, _anunciar, _preguntar = self._abrir(
            frame, microfonos=FUENTES, especial="Mic/Aux",
            dispositivos=(PARES, "{usb}"), al_cerrar=al_cerrar)
        al_cerrar.assert_called_once_with()
        frame.SetFocus.assert_not_called()

    def test_sin_obs_no_abre_y_anuncia_el_fallo(self):
        frame = _frame()
        _cliente, dialogo_clase, anunciar, preguntar = self._abrir(
            frame, conectar=RuntimeError("caído"))
        dialogo_clase.assert_not_called()
        anunciar.assert_called_once_with(SIN_OBS)
        preguntar.assert_not_called()
        frame.SetFocus.assert_not_called()

    def test_sin_microfonos_pregunta_si_se_agrega_uno(self):
        frame = _frame()
        cliente, dialogo_clase, anunciar, preguntar = self._abrir(
            frame, microfonos=())
        dialogo_clase.assert_not_called()
        anunciar.assert_not_called()
        preguntar.assert_called_once_with(
            frame, PREGUNTA_AGREGAR, "Agregar micrófono", "&Agregar", "&No",
            predeterminado_si=True)
        frame.SetFocus.assert_called_once_with()
        cliente.cerrar.assert_called_once_with()

    def test_rechazar_no_crea_nada_y_devuelve_el_foco(self):
        frame = _frame()
        al_cerrar = mock.Mock()
        cliente = mock.Mock()
        with _conexion(cliente), \
                mock.patch.object(gui_microfono.obs_entradas_audio,
                                  "microfonos", return_value=()), \
                mock.patch.object(gui_microfono.confirmar, "preguntar",
                                  return_value=False) as preguntar, \
                mock.patch.object(gui_microfono.obs_microfono_nuevo,
                                  "agregar") as agregar, \
                mock.patch.object(gui_microfono, "EsperaSonora") as espera, \
                mock.patch.object(gui_microfono, "MicrofonoObsDialog") \
                as dialogo, \
                mock.patch.object(gui_microfono, "anunciar") as anunciar, \
                _hilo_sincrono(), _llamada_directa():
            gui_microfono.abrir_microfono_obs(frame, al_cerrar=al_cerrar)
        preguntar.assert_called_once_with(
            frame, PREGUNTA_AGREGAR, "Agregar micrófono", "&Agregar", "&No",
            predeterminado_si=True)
        agregar.assert_not_called()
        espera.assert_not_called()
        dialogo.assert_not_called()
        anunciar.assert_not_called()
        al_cerrar.assert_called_once_with()
        frame.SetFocus.assert_not_called()
        cliente.cerrar.assert_called_once_with()

    def test_aceptar_agrega_guarda_anuncia_y_abre_el_cuadro(self):
        frame = _frame()
        cliente = mock.Mock()
        with _conexion(cliente), \
                mock.patch.object(gui_microfono.obs_entradas_audio,
                                  "microfonos",
                                  side_effect=[(), ("Micrófono",)]), \
                mock.patch.object(gui_microfono.obs_entradas_audio,
                                  "microfono_especial", return_value=""), \
                mock.patch.object(gui_microfono.obs_entradas_audio,
                                  "dispositivos",
                                  return_value=(PARES, "default")), \
                mock.patch.object(gui_microfono.confirmar, "preguntar",
                                  return_value=True) as preguntar, \
                mock.patch.object(gui_microfono.obs_microfono_nuevo,
                                  "agregar",
                                  return_value="Micrófono") as agregar, \
                mock.patch.object(gui_microfono, "EsperaSonora") \
                as espera_clase, \
                mock.patch.object(gui_microfono, "MicrofonoObsDialog") \
                as dialogo_clase, \
                mock.patch.object(gui_microfono, "guardar_opcion") \
                as guardar, \
                mock.patch("guyrapu.ui.gui.RUTA_CONFIG", "RUTA"), \
                mock.patch.object(gui_microfono, "anunciar") as anunciar, \
                _hilo_sincrono(), _llamada_directa():
            gui_microfono.abrir_microfono_obs(frame)
        preguntar.assert_called_once_with(
            frame, PREGUNTA_AGREGAR, "Agregar micrófono", "&Agregar", "&No",
            predeterminado_si=True)
        agregar.assert_called_once_with(cliente)
        espera_clase.assert_called_once_with(frame)
        espera = espera_clase.return_value
        espera.empezar.assert_called_once_with()
        espera.terminar.assert_called_once_with("listo")
        guardar.assert_called_once_with("RUTA", "obs", "microfono",
                                        "Micrófono")
        self.assertEqual(frame._config["obs_microfono"], "Micrófono")
        anunciar.assert_called_once_with("Micrófono agregado a OBS.")
        dialogo_clase.assert_called_once_with(
            frame, ("Micrófono",), "Micrófono", PARES, "default")
        dialogo = dialogo_clase.return_value
        dialogo.ShowModal.assert_called_once_with()
        dialogo.Destroy.assert_called_once_with()
        frame.SetFocus.assert_called_once_with()
        cliente.cerrar.assert_called()

    def test_fallo_de_obs_dice_el_motivo_y_termina_con_error(self):
        frame = _frame()
        clientes = [mock.Mock(), mock.Mock()]
        error = obs_cliente.ObsError("OBS no pudo crear el micrófono.")
        with _conexiones(clientes), \
                mock.patch.object(gui_microfono.obs_entradas_audio,
                                  "microfonos", return_value=()), \
                mock.patch.object(gui_microfono.confirmar, "preguntar",
                                  return_value=True), \
                mock.patch.object(gui_microfono.obs_microfono_nuevo,
                                  "agregar", side_effect=error), \
                mock.patch.object(gui_microfono, "EsperaSonora") \
                as espera_clase, \
                mock.patch.object(gui_microfono, "MicrofonoObsDialog") \
                as dialogo_clase, \
                mock.patch.object(gui_microfono, "guardar_opcion") \
                as guardar, \
                mock.patch.object(gui_microfono, "anunciar") as anunciar, \
                _hilo_sincrono(), _llamada_directa():
            gui_microfono.abrir_microfono_obs(frame)
        espera_clase.assert_called_once_with(frame)
        espera_clase.return_value.terminar.assert_called_once_with("error")
        anunciar.assert_called_once_with("OBS no pudo crear el micrófono.")
        guardar.assert_not_called()
        dialogo_clase.assert_not_called()
        self.assertEqual(frame._config["obs_microfono"], "Audio USB")
        for cliente in clientes:
            cliente.cerrar.assert_called_once_with()


class TestMicrofonoPreferido(unittest.TestCase):

    def test_lee_la_configuracion_del_marco(self):
        self.assertEqual(gui_microfono.microfono_preferido(_frame()),
                         "Audio USB")

    def test_sin_configuracion_devuelve_vacio(self):
        self.assertEqual(gui_microfono.microfono_preferido(object()), "")


class TestTextoDeMedicion(unittest.TestCase):

    def test_dice_el_estado_o_el_bloqueo_de_windows(self):
        with mock.patch.object(gui_microfono.permiso_windows, "_leer_valor",
                               return_value="Allow"):
            self.assertEqual(
                gui_microfono.texto_de_medicion(False),
                "El micrófono no recibe sonido. Comprueba cuál está elegido en "
                "Windows o en OBS.")
        with mock.patch.object(gui_microfono.permiso_windows, "_leer_valor",
                               side_effect=_bloqueado):
            self.assertEqual(gui_microfono.texto_de_medicion(False),
                             FRASE_MICROFONO)
        self.assertEqual(
            gui_microfono.texto_de_medicion("silenciada"),
            "El micrófono está silenciado en OBS.")
        self.assertEqual(gui_microfono.texto_de_medicion(True),
                         "El micrófono recibe sonido.")
        self.assertEqual(gui_microfono.texto_de_medicion(None), "")


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestMicrofonoObsDialogVentana(unittest.TestCase):
    # Con ventana: las corre el dueño. No correr aquí.

    def setUp(self):
        self.app = app_de_prueba()
        self.parche_permiso = mock.patch.object(
            gui_microfono.permiso_windows, "_leer_valor",
            return_value="Allow")
        self.parche_permiso.start()
        self.addCleanup(self.parche_permiso.stop)

    def _padre(self):
        padre = wx.Frame(None)
        self.addCleanup(destruir, padre)
        padre._config = {"obs_microfono": "Mic/Aux"}
        return padre

    def _dialogo(self, padre=None, fuentes=FUENTES, fuente="Mic/Aux",
                 pares=PARES, actual="{usb}"):
        dialogo = gui_microfono.MicrofonoObsDialog(
            padre or self._padre(), fuentes, fuente, pares, actual)
        self.addCleanup(destruir, dialogo)
        return dialogo

    def test_etiquetas_y_nombres_accesibles(self):
        dialogo = self._dialogo()
        self.assertEqual(dialogo.rotulo_fuente.GetLabel(), "&Fuente de OBS:")
        self.assertEqual(dialogo.cho_fuente.GetName(), "Fuente de OBS")
        self.assertEqual(dialogo.rotulo_dispositivo.GetLabel(),
                         "&Dispositivo:")
        self.assertEqual(dialogo.cho_dispositivo.GetName(), "Dispositivo")

    def test_fuentes_y_dispositivos_con_el_actual_elegido(self):
        dialogo = self._dialogo()
        self.assertEqual(dialogo.cho_fuente.GetStrings(), list(FUENTES))
        self.assertEqual(dialogo.cho_fuente.GetStringSelection(), "Mic/Aux")
        self.assertEqual(dialogo.cho_dispositivo.GetStrings(),
                         ["Predeterminado", "Micrófono (USB)"])
        self.assertEqual(dialogo.cho_dispositivo.GetStringSelection(),
                         "Micrófono (USB)")

    def test_actual_vacio_selecciona_el_predeterminado(self):
        dialogo = self._dialogo(actual="")
        self.assertEqual(dialogo.cho_dispositivo.GetStringSelection(),
                         "Predeterminado")

    def test_combinados_con_ancho_minimo(self):
        dialogo = self._dialogo()
        for combinado in (dialogo.cho_fuente, dialogo.cho_dispositivo):
            with self.subTest(combinado=combinado.GetName()):
                self.assertGreaterEqual(
                    combinado.GetMinSize().GetWidth(), 320)

    def test_geometria_del_cuadro(self):
        dialogo = self._dialogo()
        dialogo.Layout()
        ancho, alto = dialogo.GetSize()
        mensaje = f"Tamaño {ancho} x {alto}"
        self.assertGreaterEqual(ancho, formulario.ANCHO_MINIMO, mensaje)
        self.assertLessEqual(alto, formulario.ALTO_MAXIMO, mensaje)
        for rotulo, control in ((dialogo.rotulo_fuente, dialogo.cho_fuente),
                                (dialogo.rotulo_dispositivo,
                                 dialogo.cho_dispositivo)):
            self.assertLessEqual(
                rotulo.GetPosition().y + rotulo.GetSize().height,
                rect_visible(control).y)
        botones = [dialogo.btn_aplicar, dialogo.btn_cerrar]
        self.assertEqual(botones[0].GetSize().width,
                         botones[1].GetSize().width)
        panel = botones[-1].GetParent()
        self.assertEqual(
            panel.GetClientSize().width - botones[-1].GetPosition().x
            - botones[-1].GetSize().width, formulario.MARGEN)
        self.assertEqual(
            panel.GetClientSize().height - botones[-1].GetPosition().y
            - botones[-1].GetSize().height, formulario.MARGEN)
        rect_dispositivo = rect_visible(dialogo.cho_dispositivo)
        self.assertGreaterEqual(
            botones[-1].GetPosition().y,
            rect_dispositivo.y + rect_dispositivo.height)
        if not tema.ALTO_CONTRASTE:
            self.assertEqual(dialogo.btn_aplicar.GetBackgroundColour(),
                             tema._T.primary)

    def _interactivos(self, ventana):
        encontrados = []
        for hijo in ventana.GetChildren():
            if (hijo.AcceptsFocus() and hijo.IsShown()
                    and not isinstance(hijo, wx.Panel)):
                encontrados.append(hijo)
            encontrados.extend(self._interactivos(hijo))
        return encontrados

    def test_orden_de_tab_foco_y_botones(self):
        dialogo = self._dialogo()
        focos = self._interactivos(dialogo)
        self.assertEqual(
            focos, [dialogo.cho_fuente, dialogo.cho_dispositivo,
                    dialogo.btn_aplicar, dialogo.btn_cerrar])
        self.assertIs(dialogo.FindFocus(), dialogo.cho_dispositivo)
        self.assertEqual(dialogo.btn_aplicar.GetLabel(), "&Aplicar")
        self.assertIs(dialogo.GetDefaultItem(), dialogo.btn_aplicar)
        self.assertEqual(dialogo.btn_cerrar.GetId(), wx.ID_CANCEL)

    def test_letras_de_atajo_distintas(self):
        dialogo = self._dialogo()
        teclas = set()
        for etiqueta in (dialogo.rotulo_fuente.GetLabel(),
                         dialogo.rotulo_dispositivo.GetLabel(),
                         dialogo.btn_aplicar.GetLabel()):
            posicion = etiqueta.find("&")
            self.assertNotEqual(posicion, -1,
                                f"Sin tecla rápida en {etiqueta!r}.")
            self.assertLess(posicion + 1, len(etiqueta))
            teclas.add(etiqueta[posicion + 1].lower())
        self.assertEqual(teclas, {"f", "d", "a"})

    def test_escape_cierra_y_otras_teclas_siguen(self):
        dialogo = self._dialogo()
        with mock.patch.object(dialogo, "EndModal") as fin:
            evento = wx.KeyEvent(wx.EVT_CHAR_HOOK.typeId)
            evento.KeyCode = wx.WXK_ESCAPE
            dialogo.GetEventHandler().ProcessEvent(evento)
        fin.assert_called_once_with(wx.ID_CANCEL)

    def test_boton_cerrar_cierra(self):
        dialogo = self._dialogo()
        with mock.patch.object(dialogo, "EndModal") as fin:
            evento = wx.CommandEvent(wx.EVT_BUTTON.typeId,
                                     dialogo.btn_cerrar.GetId())
            dialogo.btn_cerrar.GetEventHandler().ProcessEvent(evento)
        fin.assert_called_once_with(wx.ID_CANCEL)

    def test_cerrar_pone_la_parada_del_cuadro(self):
        dialogo = self._dialogo()
        with mock.patch.object(dialogo, "EndModal") as fin:
            evento = wx.CommandEvent(wx.EVT_BUTTON.typeId,
                                     dialogo.btn_cerrar.GetId())
            dialogo.btn_cerrar.GetEventHandler().ProcessEvent(evento)
        fin.assert_called_once_with(wx.ID_CANCEL)
        self.assertTrue(dialogo._parada.is_set())

    def test_cerrar_durante_la_escucha_no_escribe_en_el_cuadro(self):
        dialogo = self._dialogo()
        funciones = []
        with _conexion(), \
                mock.patch.object(gui_microfono.obs_entradas_audio,
                                  "cambiar_dispositivo"), \
                mock.patch.object(gui_microfono.obs_entradas_audio,
                                  "silenciada", return_value=False), \
                mock.patch.object(gui_microfono.obs_entradas_audio,
                                  "senal_microfono") as medicion, \
                mock.patch.object(gui_microfono, "guardar_opcion"), \
                mock.patch.object(gui_microfono, "anunciar"), \
                mock.patch.object(gui_microfono._snd, "reproducir"), \
                mock.patch.object(gui_microfono.wx, "CallAfter") \
                as call_after, \
                mock.patch.object(gui_microfono.diagnostico, "crear_hilo",
                                  side_effect=lambda f, n: funciones.append(f)
                                  or mock.Mock()):
            evento = wx.CommandEvent(wx.EVT_BUTTON.typeId,
                                     dialogo.btn_aplicar.GetId())
            dialogo.btn_aplicar.GetEventHandler().ProcessEvent(evento)
            with mock.patch.object(dialogo, "EndModal"):
                evento = wx.CommandEvent(wx.EVT_BUTTON.typeId,
                                         dialogo.btn_cerrar.GetId())
                dialogo.btn_cerrar.GetEventHandler().ProcessEvent(evento)
            funciones[0]()
            medicion.assert_called_once()
            self.assertIs(medicion.call_args.kwargs["parada"], dialogo._parada)
        call_after.assert_not_called()

    def test_cambiar_fuente_recarga_con_cliente_nuevo(self):
        dialogo = self._dialogo()
        cliente = mock.Mock()
        with _conexion(cliente), \
                mock.patch.object(gui_microfono.obs_entradas_audio,
                                  "dispositivos",
                                  return_value=(PARES, "default")) \
                as dispositivos, \
                _hilo_sincrono(), _llamada_directa():
            dialogo.cho_fuente.SetStringSelection("Audio USB")
            evento = wx.CommandEvent(wx.EVT_CHOICE.typeId,
                                     dialogo.cho_fuente.GetId())
            dialogo.cho_fuente.GetEventHandler().ProcessEvent(evento)
        dispositivos.assert_called_once_with(cliente, "Audio USB")
        cliente.cerrar.assert_called_once_with()
        self.assertEqual(dialogo.cho_dispositivo.GetStringSelection(),
                         "Predeterminado")
        self.assertTrue(dialogo.cho_dispositivo.IsEnabled())

    def test_cambiar_fuente_no_deshabilita_y_muestra_el_motivo(self):
        dialogo = self._dialogo()
        funciones = []
        with _conexion(), \
                mock.patch.object(gui_microfono.obs_entradas_audio,
                                  "dispositivos",
                                  return_value=(PARES, "default")), \
                mock.patch.object(gui_microfono.diagnostico, "crear_hilo",
                                  side_effect=lambda f, n: funciones.append(f)
                                  or mock.Mock()), \
                _llamada_directa():
            dialogo.cho_fuente.SetStringSelection("Audio USB")
            evento = wx.CommandEvent(wx.EVT_CHOICE.typeId,
                                     dialogo.cho_fuente.GetId())
            dialogo.cho_fuente.GetEventHandler().ProcessEvent(evento)
            self.assertTrue(dialogo.cho_dispositivo.IsEnabled())
            self.assertTrue(dialogo.btn_aplicar.IsEnabled())
            self.assertEqual(dialogo.btn_aplicar.GetLabel(),
                             "&Aplicar (cargando los dispositivos)")
            funciones[0]()
        self.assertTrue(dialogo.cho_dispositivo.IsEnabled())
        self.assertEqual(dialogo.btn_aplicar.GetLabel(), "&Aplicar")

    def test_fallo_de_recarga_vuelve_a_la_base(self):
        dialogo = self._dialogo()
        funciones = []
        with _conexion(fallo=RuntimeError("caído")), \
                mock.patch.object(gui_microfono.diagnostico, "crear_hilo",
                                  side_effect=lambda f, n: funciones.append(f)
                                  or mock.Mock()), \
                mock.patch.object(gui_microfono, "anunciar") as anunciar, \
                _llamada_directa():
            dialogo.cho_fuente.SetStringSelection("Audio USB")
            evento = wx.CommandEvent(wx.EVT_CHOICE.typeId,
                                     dialogo.cho_fuente.GetId())
            dialogo.cho_fuente.GetEventHandler().ProcessEvent(evento)
            self.assertEqual(dialogo.btn_aplicar.GetLabel(),
                             "&Aplicar (cargando los dispositivos)")
            funciones[0]()
        self.assertEqual(dialogo.btn_aplicar.GetLabel(), "&Aplicar")
        anunciar.assert_called_once_with(SIN_OBS)

    def test_aplicar_con_recarga_en_curso_anuncia_y_no_hace_nada(self):
        dialogo = self._dialogo()
        funciones = []
        with _conexion() as conectar, \
                mock.patch.object(gui_microfono.diagnostico, "crear_hilo",
                                  side_effect=lambda f, n: funciones.append(f)
                                  or mock.Mock()), \
                mock.patch.object(gui_microfono, "anunciar") as anunciar, \
                _llamada_directa():
            dialogo.cho_fuente.SetStringSelection("Audio USB")
            evento = wx.CommandEvent(wx.EVT_CHOICE.typeId,
                                     dialogo.cho_fuente.GetId())
            dialogo.cho_fuente.GetEventHandler().ProcessEvent(evento)
            self.assertEqual(len(funciones), 1)
            evento = wx.CommandEvent(wx.EVT_BUTTON.typeId,
                                     dialogo.btn_aplicar.GetId())
            dialogo.btn_aplicar.GetEventHandler().ProcessEvent(evento)
        anunciar.assert_called_once_with("Cargando los dispositivos.")
        conectar.assert_not_called()
        self.assertEqual(len(funciones), 1)
        self.assertEqual(dialogo.btn_aplicar.GetLabel(),
                         "&Aplicar (cargando los dispositivos)")

    def test_aplicar_con_aplicacion_en_curso_anuncia_y_no_hace_nada(self):
        dialogo = self._dialogo()
        funciones = []
        with _conexion() as conectar, \
                mock.patch.object(gui_microfono.diagnostico, "crear_hilo",
                                  side_effect=lambda f, n: funciones.append(f)
                                  or mock.Mock()), \
                mock.patch.object(gui_microfono, "anunciar") as anunciar, \
                _llamada_directa():
            evento = wx.CommandEvent(wx.EVT_BUTTON.typeId,
                                     dialogo.btn_aplicar.GetId())
            dialogo.btn_aplicar.GetEventHandler().ProcessEvent(evento)
            self.assertEqual(len(funciones), 1)
            self.assertEqual(dialogo.btn_aplicar.GetLabel(),
                             "&Aplicar (aplicando el cambio)")
            evento = wx.CommandEvent(wx.EVT_BUTTON.typeId,
                                     dialogo.btn_aplicar.GetId())
            dialogo.btn_aplicar.GetEventHandler().ProcessEvent(evento)
        anunciar.assert_called_once_with("Aplicando el cambio.")
        conectar.assert_not_called()
        self.assertEqual(len(funciones), 1)

    def test_recarga_vieja_no_termina_la_carga_nueva(self):
        dialogo = self._dialogo()
        funciones = []
        with _conexion(), \
                mock.patch.object(gui_microfono.obs_entradas_audio,
                                  "dispositivos",
                                  return_value=(PARES, "default")), \
                mock.patch.object(gui_microfono.diagnostico, "crear_hilo",
                                  side_effect=lambda f, n: funciones.append(f)
                                  or mock.Mock()), \
                _llamada_directa():
            dialogo.cho_fuente.SetStringSelection("Audio USB")
            evento = wx.CommandEvent(wx.EVT_CHOICE.typeId,
                                     dialogo.cho_fuente.GetId())
            dialogo.cho_fuente.GetEventHandler().ProcessEvent(evento)
            dialogo.cho_fuente.SetStringSelection("Mic/Aux")
            evento = wx.CommandEvent(wx.EVT_CHOICE.typeId,
                                     dialogo.cho_fuente.GetId())
            dialogo.cho_fuente.GetEventHandler().ProcessEvent(evento)
            funciones[0]()
            self.assertEqual(dialogo.btn_aplicar.GetLabel(),
                             "&Aplicar (cargando los dispositivos)")
            funciones[1]()
        self.assertEqual(dialogo.btn_aplicar.GetLabel(), "&Aplicar")

    def test_recarga_vieja_con_error_no_anuncia_ni_termina_la_nueva(self):
        dialogo = self._dialogo()
        funciones = []
        with _conexion(fallo=RuntimeError("caído")), \
                mock.patch.object(gui_microfono.diagnostico, "crear_hilo",
                                  side_effect=lambda f, n: funciones.append(f)
                                  or mock.Mock()), \
                mock.patch.object(gui_microfono, "anunciar") as anunciar, \
                _llamada_directa():
            dialogo.cho_fuente.SetStringSelection("Audio USB")
            evento = wx.CommandEvent(wx.EVT_CHOICE.typeId,
                                     dialogo.cho_fuente.GetId())
            dialogo.cho_fuente.GetEventHandler().ProcessEvent(evento)
            dialogo.cho_fuente.SetStringSelection("Mic/Aux")
            evento = wx.CommandEvent(wx.EVT_CHOICE.typeId,
                                     dialogo.cho_fuente.GetId())
            dialogo.cho_fuente.GetEventHandler().ProcessEvent(evento)
            funciones[0]()
            anunciar.assert_not_called()
            self.assertEqual(dialogo.btn_aplicar.GetLabel(),
                             "&Aplicar (cargando los dispositivos)")
            funciones[1]()
        anunciar.assert_called_once_with(SIN_OBS)
        self.assertEqual(dialogo.btn_aplicar.GetLabel(), "&Aplicar")

    def _aplicar(self, dialogo, senal=None, fallo=None):
        return _aplicar_en(dialogo, senal=senal, fallo=fallo)

    def test_aplicar_cambia_guarda_y_anuncia(self):
        padre = self._padre()
        dialogo = self._dialogo(padre=padre)
        cliente, cambiar, guardar, anunciar, _reproducir = self._aplicar(
            dialogo)
        cambiar.assert_called_once_with(cliente, "Mic/Aux", "{usb}")
        cliente.cerrar.assert_called_once_with()
        guardar.assert_called_once_with("RUTA", "obs", "microfono", "Mic/Aux")
        self.assertEqual(padre._config["obs_microfono"], "Mic/Aux")
        anunciar.assert_called_once_with(
            "Micrófono cambiado: Micrófono (USB).")
        self.assertTrue(dialogo.btn_aplicar.IsEnabled())
        self.assertTrue(bool(dialogo))

    def test_aplicar_no_deshabilita_y_muestra_el_motivo(self):
        dialogo = self._dialogo()
        funciones = []
        with _conexion(), \
                mock.patch.object(gui_microfono.obs_entradas_audio,
                                  "cambiar_dispositivo"), \
                mock.patch.object(gui_microfono.obs_entradas_audio,
                                  "senal_microfono", return_value=None), \
                mock.patch.object(gui_microfono, "guardar_opcion"), \
                mock.patch.object(gui_microfono, "anunciar"), \
                mock.patch.object(gui_microfono._snd, "reproducir"), \
                mock.patch.object(gui_microfono.diagnostico, "crear_hilo",
                                  side_effect=lambda f, n: funciones.append(f)
                                  or mock.Mock()), \
                _llamada_directa():
            evento = wx.CommandEvent(wx.EVT_BUTTON.typeId,
                                     dialogo.btn_aplicar.GetId())
            dialogo.btn_aplicar.GetEventHandler().ProcessEvent(evento)
            self.assertTrue(dialogo.btn_aplicar.IsEnabled())
            self.assertEqual(dialogo.btn_aplicar.GetLabel(),
                             "&Aplicar (aplicando el cambio)")
            funciones[0]()
        self.assertTrue(dialogo.btn_aplicar.IsEnabled())
        self.assertEqual(dialogo.btn_aplicar.GetLabel(), "&Aplicar")

    def test_fallo_al_aplicar_vuelve_a_la_base(self):
        dialogo = self._dialogo()
        funciones = []
        with _conexion(), \
                mock.patch.object(gui_microfono.obs_entradas_audio,
                                  "cambiar_dispositivo",
                                  side_effect=RuntimeError("caído")), \
                mock.patch.object(gui_microfono.diagnostico, "crear_hilo",
                                  side_effect=lambda f, n: funciones.append(f)
                                  or mock.Mock()), \
                mock.patch.object(gui_microfono, "anunciar") as anunciar, \
                _llamada_directa():
            evento = wx.CommandEvent(wx.EVT_BUTTON.typeId,
                                     dialogo.btn_aplicar.GetId())
            dialogo.btn_aplicar.GetEventHandler().ProcessEvent(evento)
            self.assertEqual(dialogo.btn_aplicar.GetLabel(),
                             "&Aplicar (aplicando el cambio)")
            funciones[0]()
        self.assertEqual(dialogo.btn_aplicar.GetLabel(), "&Aplicar")
        anunciar.assert_called_once_with(SIN_OBS)

    def test_sin_senal_suena_antes_de_la_frase(self):
        dialogo = self._dialogo()
        orden = []
        with _conexion(), \
                mock.patch.object(gui_microfono.obs_entradas_audio,
                                  "cambiar_dispositivo"), \
                mock.patch.object(gui_microfono.obs_entradas_audio,
                                  "silenciada", return_value=False), \
                mock.patch.object(gui_microfono.obs_entradas_audio,
                                  "senal_microfono", return_value=False), \
                mock.patch.object(gui_microfono, "guardar_opcion"), \
                mock.patch.object(gui_microfono, "anunciar",
                                  side_effect=lambda t: orden.append(
                                      ("anuncio", t))), \
                mock.patch.object(gui_microfono._snd, "reproducir",
                                  side_effect=lambda s: orden.append(
                                      ("sonido", s))), \
                _hilo_sincrono(), _llamada_directa():
            evento = wx.CommandEvent(wx.EVT_BUTTON.typeId,
                                     dialogo.btn_aplicar.GetId())
            dialogo.btn_aplicar.GetEventHandler().ProcessEvent(evento)
        self.assertEqual(
            orden,
            [("anuncio", "Micrófono cambiado: Micrófono (USB)."),
             ("sonido", "microfono_sin_senal"),
             ("anuncio", "El micrófono no recibe sonido. Comprueba cuál está "
              "elegido en Windows o en OBS.")])

    def test_sin_senal_con_windows_bloqueado_dice_el_motivo_y_suena_igual(
            self):
        dialogo = self._dialogo()
        with mock.patch.object(gui_microfono.permiso_windows, "_leer_valor",
                               side_effect=_bloqueado):
            _cliente, _cambiar, _guardar, anunciar, reproducir = \
                self._aplicar(dialogo, senal=False)
        self.assertEqual(
            [llamada.args[0] for llamada in anunciar.call_args_list],
            ["Micrófono cambiado: Micrófono (USB).", FRASE_MICROFONO])
        reproducir.assert_called_once_with("microfono_sin_senal")

    def test_cargar_dispositivos_suena_espera_y_listo(self):
        dialogo = self._dialogo()
        funciones = []
        with _conexion(), \
                mock.patch.object(gui_microfono.obs_entradas_audio,
                                  "dispositivos",
                                  return_value=(PARES, "default")), \
                mock.patch.object(gui_microfono.diagnostico, "crear_hilo",
                                  side_effect=lambda f, n: funciones.append(f)
                                  or mock.Mock()), \
                mock.patch.object(gui_microfono._snd, "reproducir") as sonar, \
                _llamada_directa():
            dialogo.cho_fuente.SetStringSelection("Audio USB")
            evento = wx.CommandEvent(wx.EVT_CHOICE.typeId,
                                     dialogo.cho_fuente.GetId())
            dialogo.cho_fuente.GetEventHandler().ProcessEvent(evento)
            self.assertTrue(dialogo._espera._timer.IsRunning())
            dialogo._espera._al_tiempo(None)
            funciones[0]()
        self.assertFalse(dialogo._espera._timer.IsRunning())
        self.assertEqual([llamada.args[0] for llamada in sonar.call_args_list],
                         ["espera", "listo"])

    def test_fallo_de_recarga_suena_error(self):
        dialogo = self._dialogo()
        funciones = []
        with _conexion(fallo=RuntimeError("caído")), \
                mock.patch.object(gui_microfono.diagnostico, "crear_hilo",
                                  side_effect=lambda f, n: funciones.append(f)
                                  or mock.Mock()), \
                mock.patch.object(gui_microfono._snd, "reproducir") as sonar, \
                mock.patch.object(gui_microfono, "anunciar"), \
                _llamada_directa():
            dialogo.cho_fuente.SetStringSelection("Audio USB")
            evento = wx.CommandEvent(wx.EVT_CHOICE.typeId,
                                     dialogo.cho_fuente.GetId())
            dialogo.cho_fuente.GetEventHandler().ProcessEvent(evento)
            dialogo._espera._al_tiempo(None)
            funciones[0]()
        self.assertEqual([llamada.args[0] for llamada in sonar.call_args_list],
                         ["espera", "error"])

    def test_aplicar_suena_espera_y_listo(self):
        dialogo = self._dialogo()
        funciones = []
        with _conexion(), \
                mock.patch.object(gui_microfono.obs_entradas_audio,
                                  "cambiar_dispositivo"), \
                mock.patch.object(gui_microfono.obs_entradas_audio,
                                  "silenciada", return_value=False), \
                mock.patch.object(gui_microfono.obs_entradas_audio,
                                  "senal_microfono", return_value=True), \
                mock.patch.object(gui_microfono, "guardar_opcion"), \
                mock.patch.object(gui_microfono, "anunciar"), \
                mock.patch("guyrapu.ui.gui.RUTA_CONFIG", "RUTA"), \
                mock.patch.object(gui_microfono.diagnostico, "crear_hilo",
                                  side_effect=lambda f, n: funciones.append(f)
                                  or mock.Mock()), \
                mock.patch.object(gui_microfono._snd, "reproducir") as sonar, \
                _llamada_directa():
            evento = wx.CommandEvent(wx.EVT_BUTTON.typeId,
                                     dialogo.btn_aplicar.GetId())
            dialogo.btn_aplicar.GetEventHandler().ProcessEvent(evento)
            self.assertTrue(dialogo._espera._timer.IsRunning())
            dialogo._espera._al_tiempo(None)
            funciones[0]()
        self.assertFalse(dialogo._espera._timer.IsRunning())
        self.assertEqual([llamada.args[0] for llamada in sonar.call_args_list],
                         ["espera", "listo"])

    def test_aplicar_sin_senal_termina_sin_listo(self):
        dialogo = self._dialogo()
        funciones = []
        with _conexion(), \
                mock.patch.object(gui_microfono.obs_entradas_audio,
                                  "cambiar_dispositivo"), \
                mock.patch.object(gui_microfono.obs_entradas_audio,
                                  "silenciada", return_value=False), \
                mock.patch.object(gui_microfono.obs_entradas_audio,
                                  "senal_microfono", return_value=False), \
                mock.patch.object(gui_microfono, "guardar_opcion"), \
                mock.patch.object(gui_microfono, "anunciar"), \
                mock.patch("guyrapu.ui.gui.RUTA_CONFIG", "RUTA"), \
                mock.patch.object(gui_microfono.diagnostico, "crear_hilo",
                                  side_effect=lambda f, n: funciones.append(f)
                                  or mock.Mock()), \
                mock.patch.object(gui_microfono._snd, "reproducir") as sonar, \
                _llamada_directa():
            evento = wx.CommandEvent(wx.EVT_BUTTON.typeId,
                                     dialogo.btn_aplicar.GetId())
            dialogo.btn_aplicar.GetEventHandler().ProcessEvent(evento)
            dialogo._espera._al_tiempo(None)
            funciones[0]()
        self.assertEqual([llamada.args[0] for llamada in sonar.call_args_list],
                         ["espera", "microfono_sin_senal"])

    def test_fallo_al_aplicar_suena_error(self):
        dialogo = self._dialogo()
        funciones = []
        with _conexion(), \
                mock.patch.object(gui_microfono.obs_entradas_audio,
                                  "cambiar_dispositivo",
                                  side_effect=RuntimeError("caído")), \
                mock.patch.object(gui_microfono.diagnostico, "crear_hilo",
                                  side_effect=lambda f, n: funciones.append(f)
                                  or mock.Mock()), \
                mock.patch.object(gui_microfono, "anunciar"), \
                mock.patch.object(gui_microfono._snd, "reproducir") as sonar, \
                _llamada_directa():
            evento = wx.CommandEvent(wx.EVT_BUTTON.typeId,
                                     dialogo.btn_aplicar.GetId())
            dialogo.btn_aplicar.GetEventHandler().ProcessEvent(evento)
            dialogo._espera._al_tiempo(None)
            funciones[0]()
        self.assertEqual([llamada.args[0] for llamada in sonar.call_args_list],
                         ["espera", "error"])

    def test_con_senal_avisa_que_recibe_sonido(self):
        dialogo = self._dialogo()
        _cliente, _cambiar, _guardar, anunciar, reproducir = self._aplicar(
            dialogo, senal=True)
        self.assertEqual(
            [llamada.args[0] for llamada in anunciar.call_args_list],
            ["Micrófono cambiado: Micrófono (USB).",
             "El micrófono recibe sonido."])
        reproducir.assert_not_called()

    def test_sin_medicion_solo_anuncia_el_cambio(self):
        dialogo = self._dialogo()
        _cliente, _cambiar, _guardar, anunciar, reproducir = self._aplicar(
            dialogo, senal=None)
        anunciar.assert_called_once_with(
            "Micrófono cambiado: Micrófono (USB).")
        reproducir.assert_not_called()

    def test_fallo_al_aplicar_anuncia_y_no_guarda(self):
        dialogo = self._dialogo()
        _cliente, _cambiar, guardar, anunciar, _reproducir = self._aplicar(
            dialogo, fallo=RuntimeError("caído"))
        anunciar.assert_called_once_with(SIN_OBS)
        guardar.assert_not_called()
        self.assertTrue(dialogo.btn_aplicar.IsEnabled())

    def test_sin_dispositivo_avisa_y_no_llama_a_obs(self):
        dialogo = self._dialogo(pares=PARES, actual="{inexistente}")
        self.assertEqual(dialogo.cho_dispositivo.GetSelection(), wx.NOT_FOUND)
        with mock.patch.object(gui_microfono.diagnostico, "crear_hilo") \
                as hilos, \
                _conexion() as conectar, \
                mock.patch.object(gui_microfono, "anunciar") as anunciar:
            evento = wx.CommandEvent(wx.EVT_BUTTON.typeId,
                                     dialogo.btn_aplicar.GetId())
            dialogo.btn_aplicar.GetEventHandler().ProcessEvent(evento)
        hilos.assert_not_called()
        conectar.assert_not_called()
        anunciar.assert_called_once_with("Elige un dispositivo.")
        self.assertTrue(dialogo.btn_aplicar.IsEnabled())

    def test_silenciado_no_mide_y_avisa_que_esta_silenciado(self):
        dialogo = self._dialogo()
        cliente = mock.Mock()
        with _conexion(cliente), \
                mock.patch.object(gui_microfono.obs_entradas_audio,
                                  "cambiar_dispositivo") as cambiar, \
                mock.patch.object(gui_microfono.obs_entradas_audio,
                                  "silenciada",
                                  return_value=True), \
                mock.patch.object(gui_microfono.obs_entradas_audio,
                                  "senal_microfono") as medicion, \
                mock.patch.object(gui_microfono, "guardar_opcion"), \
                mock.patch("guyrapu.ui.gui.RUTA_CONFIG", "RUTA"), \
                mock.patch.object(gui_microfono, "anunciar") as anunciar, \
                mock.patch.object(gui_microfono._snd, "reproducir") \
                as reproducir, \
                _hilo_sincrono(), _llamada_directa():
            evento = wx.CommandEvent(wx.EVT_BUTTON.typeId,
                                     dialogo.btn_aplicar.GetId())
            dialogo.btn_aplicar.GetEventHandler().ProcessEvent(evento)
        cambiar.assert_called_once_with(cliente, "Mic/Aux", "{usb}")
        medicion.assert_not_called()
        self.assertEqual(
            [llamada.args[0] for llamada in anunciar.call_args_list],
            ["Micrófono cambiado: Micrófono (USB).",
             "El micrófono está silenciado en OBS."])
        reproducir.assert_not_called()
        self.assertTrue(dialogo.btn_aplicar.IsEnabled())


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestPseudoMicrofonoObs(unittest.TestCase):
    # Pseudotraducción de la ventana: abre ventanas.

    def setUp(self):
        self.app = app_de_prueba()

    def _dialogo(self, **kwargs):
        padre = wx.Frame(None)
        self.addCleanup(destruir, padre)
        padre._config = {"obs_microfono": "Mic/Aux"}
        dialogo = gui_microfono.MicrofonoObsDialog(
            padre, kwargs.get("fuentes", FUENTES),
            kwargs.get("fuente", "Mic/Aux"),
            kwargs.get("pares", PARES), kwargs.get("actual", "{usb}"))
        self.addCleanup(destruir, dialogo)
        return dialogo

    def test_no_queda_ningun_texto_visible_sin_envolver(self):
        with con_pseudo():
            dialogo = self._dialogo()
            sin_marcar = textos_sin_marcar(
                dialogo, propios=[n for n, _v in PARES] + list(FUENTES))
        self.assertEqual([], sin_marcar)

    def test_anuncios_propios_salen_marcados(self):
        # El clic por evento ya lo prueban las pruebas con ventana: acá
        # solo importa que los anuncios pasen por `_`, así se llama al
        # manejador directamente, como en `test_gui_elegir_destino`.
        dialogo = self._dialogo()
        with con_pseudo(), \
                _conexion(), \
                mock.patch.object(gui_microfono.obs_entradas_audio,
                                  "cambiar_dispositivo"), \
                mock.patch.object(gui_microfono.obs_entradas_audio,
                                  "silenciada", return_value=False), \
                mock.patch.object(gui_microfono.obs_entradas_audio,
                                  "senal_microfono", return_value=True), \
                mock.patch.object(gui_microfono, "guardar_opcion"), \
                mock.patch.object(gui_microfono, "anunciar") as anunciar, \
                mock.patch.object(gui_microfono._snd, "reproducir"), \
                _hilo_sincrono(), _llamada_directa():
            dialogo._al_aplicar(mock.Mock())
        self.assertEqual(anunciar.call_count, 2)
        for llamada in anunciar.call_args_list:
            self.assertTrue(llamada.args[0].startswith("[¡"),
                            llamada.args[0])

    def test_sin_dispositivo_avisa_marcado(self):
        dialogo = self._dialogo(pares=PARES, actual="{inexistente}")
        with con_pseudo(), \
                mock.patch.object(gui_microfono, "anunciar") as anunciar:
            dialogo._al_aplicar(mock.Mock())
        anunciar.assert_called_once()
        self.assertTrue(anunciar.call_args.args[0].startswith("[¡"),
                        anunciar.call_args.args[0])

    def test_silenciado_avisa_marcado(self):
        with con_pseudo():
            dialogo = self._dialogo()
            _cliente, _cambiar, _guardar, anunciar, _reproducir = \
                _aplicar_en(dialogo, silenciada=True)
        self.assertEqual(anunciar.call_count, 2)
        for llamada in anunciar.call_args_list:
            self.assertTrue(llamada.args[0].startswith("[¡"),
                            llamada.args[0])


if __name__ == "__main__":
    unittest.main()

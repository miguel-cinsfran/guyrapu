# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del menú Agregar fuente y de su recorrido, sin abrir ventanas."""

import unittest
from types import SimpleNamespace
from unittest import mock

from guyrapu.obs import fuente_nueva, tipos_fuente
from guyrapu.obs.fuente_chat import NOMBRE_FUENTE
from guyrapu.ui import escena_agregar_fuente, escena_acciones_fuente

_WXK_RETURN = 13


class EventoTecla:
    def __init__(self, codigo, ctrl=False, alt=False):
        self._codigo = codigo
        self._ctrl = ctrl
        self._alt = alt

    def GetKeyCode(self):
        return self._codigo

    def ControlDown(self):
        return self._ctrl

    def AltDown(self):
        return self._alt

    def Skip(self):
        pass


class Operaciones:
    def __init__(self):
        self.en_vuelo = False
        self.cerrando = False

    def puede_correr(self, necesita_conexion=True):
        return True

    def sin_conexion(self):
        return False

    def en_hilo(self, tarea, al_terminar):
        al_terminar(tarea())


class Gestor:
    def __init__(self, filas=(), fuentes_escena=("Cámara",), lecturas=None):
        self.llamadas = []
        self.filas = list(filas)
        self.lecturas = list(lecturas or ())
        self.veces_filas = 0
        self.fuentes_escena = tuple(fuentes_escena)
        self.ventana = None

    def _pedir(self, tipo, datos=None, parada=None):
        self.llamadas.append((tipo, dict(datos or {})))
        if tipo == "GetInputList":
            if NOMBRE_FUENTE in self.fuentes_escena:
                return {"inputs": [{"inputName": NOMBRE_FUENTE,
                                    "inputKind": "browser_source"}]}
            return {"inputs": []}
        if tipo == "GetSceneList":
            return {"scenes": []}
        return {}

    def filas_escena(self, escena, parada=None):
        self.veces_filas += 1
        if self.lecturas:
            return tuple(self.lecturas.pop(0))
        return tuple(self.filas)

    def fuentes(self, escena):
        return self.fuentes_escena

    def usar_ventana(self, escena, valor, parada=None, nombre=""):
        self.ventana = (escena, valor, nombre)
        return "Ahora se captura Champions, de juego.exe."


class Lista:
    def __init__(self):
        self.veces = 0

    def SetFocus(self):
        self.veces += 1


def fila(nombre, posicion="", tamano="", texto=""):
    return SimpleNamespace(nombre=nombre, posicion=posicion, tamano=tamano,
                           texto=texto)


class Ventana:
    def __init__(self, config=None):
        self._principal = SimpleNamespace(_config=dict(config or {}))
        self.refrescos = 0

    def _refrescar_general(self):
        self.refrescos += 1


class Pagina:
    def __init__(self, gestor=None):
        self._gestor = gestor or Gestor()
        self._operaciones = Operaciones()
        self._ventana = None
        self.lst_fuentes = Lista()
        self._filas = ()
        self.cargado = None
        self.releido = None

    def _escena(self):
        return "Principal"

    def _destino(self):
        return "Principal", "Color"

    def _cargar_filas(self, filas, fuente):
        self.cargado = (filas, fuente)

    def _releer_filas(self, escena, fuente):
        self.releido = (escena, fuente)


class PedirTextoDoble:
    valores = []
    ultimo = None

    def __init__(self, padre, titulo, rotulo, inicial="", *, accion,
                 validar=None, nota=""):
        self.padre = padre
        self.titulo = titulo
        self.rotulo = rotulo
        self.inicial = inicial
        self.accion = accion
        self.validar = validar
        self.nota = nota
        self.intentos = []
        PedirTextoDoble.ultimo = self

    def resolver(self):
        for valor in PedirTextoDoble.valores:
            error = self.validar(valor) if self.validar else ""
            self.intentos.append((valor, error))
            if not error:
                return valor
        return None


def _fabrica_pedir_texto(*args, **kwargs):
    return PedirTextoDoble(*args, **kwargs).resolver()


class MenuTest(unittest.TestCase):
    def test_tiene_los_diez_tipos_en_orden(self):
        self.assertEqual(
            escena_agregar_fuente.etiquetas_menu(),
            ("&Cámara…", "Captura de &pantalla…", "Captura de &ventana…",
             "Captura de &juego…", "&Imagen…", "&Archivo multimedia…",
             "Página &web…", "&Texto…", "C&hat en el vídeo…",
             "&Fuente de otra escena…"))


class NombreTest(unittest.TestCase):
    def test_un_nombre_repetido_no_cierra_ni_usa_el_repetido(self):
        pagina = Pagina()
        PedirTextoDoble.valores = ["Imagen", "Imagen 2"]
        with mock.patch.object(
                escena_agregar_fuente, "pedir_texto",
                _fabrica_pedir_texto):
            nombre = escena_agregar_fuente._pedir_nombre(
                pagina, tipos_fuente.por_clave("imagen"), {"Imagen"})
        dialogo = PedirTextoDoble.ultimo
        self.assertEqual(nombre, "Imagen 2")
        self.assertEqual(dialogo.titulo, "Agregar fuente")
        self.assertEqual(dialogo.rotulo, "&Nombre de la fuente:")
        self.assertEqual(dialogo.inicial, "Imagen 2")
        self.assertEqual(dialogo.accion, "&Agregar")
        self.assertEqual(
            dialogo.intentos,
            [("Imagen", "Ya hay una fuente con ese nombre."),
             ("Imagen 2", "")])

    def test_un_nombre_vacio_dice_que_falta(self):
        pagina = Pagina()
        PedirTextoDoble.valores = [""]
        with mock.patch.object(
                escena_agregar_fuente, "pedir_texto",
                _fabrica_pedir_texto):
            nombre = escena_agregar_fuente._pedir_nombre(
                pagina, tipos_fuente.por_clave("imagen"), {"Imagen"})
        self.assertIsNone(nombre)
        self.assertEqual(PedirTextoDoble.ultimo.intentos,
                         [("", "Escribe un nombre.")])


class CancelarTest(unittest.TestCase):
    def test_cancelar_el_nombre_no_crea_nada(self):
        pagina = Pagina()
        with mock.patch.object(
                escena_agregar_fuente, "_pedir_nombre", return_value=None), \
                mock.patch.object(fuente_nueva, "crear") as crear:
            escena_agregar_fuente.agregar(pagina, "imagen")
        crear.assert_not_called()
        self.assertNotIn("CreateInput", [tipo for tipo, _datos
                                         in pagina._gestor.llamadas])

    def test_cancelar_las_propiedades_no_crea_nada(self):
        pagina = Pagina()
        with mock.patch.object(
                escena_agregar_fuente, "_pedir_nombre",
                return_value="Imagen"), \
                mock.patch.object(escena_agregar_fuente.escena_propiedades,
                                  "pedir", return_value=None), \
                mock.patch.object(fuente_nueva, "crear") as crear:
            escena_agregar_fuente.agregar(pagina, "imagen")
        crear.assert_not_called()
        self.assertNotIn("CreateInput", [tipo for tipo, _datos
                                         in pagina._gestor.llamadas])


class AgregarTest(unittest.TestCase):
    def test_al_agregar_relee_con_la_nueva_y_anuncia_la_frase(self):
        pagina = Pagina()
        filas = (SimpleNamespace(nombre="Imagen"),)
        anuncios = []
        with mock.patch.object(
                escena_agregar_fuente, "_pedir_nombre",
                return_value="Imagen"), \
                mock.patch.object(
                    escena_agregar_fuente.escena_propiedades, "pedir",
                    return_value={"archivo": "C:/foto.png"}), \
                mock.patch.object(fuente_nueva, "crear") as crear, \
                mock.patch.object(
                    escena_agregar_fuente.consultas_transmision,
                    "leer_filas", return_value=filas), \
                mock.patch.object(escena_agregar_fuente, "anunciar",
                                  anuncios.append):
            escena_agregar_fuente.agregar(pagina, "imagen")
        crear.assert_called_once_with(
            pagina._gestor._pedir, "Principal", "imagen", "Imagen",
            {"archivo": "C:/foto.png"})
        self.assertEqual(pagina.cargado, (filas, "Imagen"))
        self.assertIn("Imagen agregada a la escena Principal.", anuncios)
        self.assertGreater(pagina.lst_fuentes.veces, 0)

    def test_agregar_pagina_usa_el_cuadro_de_pagina(self):
        pagina = Pagina()
        filas = (SimpleNamespace(nombre="Página web"),)
        with mock.patch.object(
                escena_agregar_fuente, "_pedir_nombre",
                return_value="Página web"), \
                mock.patch.object(
                    escena_agregar_fuente.escena_propiedades, "pedir",
                    return_value={"direccion": "https://ejemplo.com/"}
                    ) as pedir, \
                mock.patch.object(fuente_nueva, "crear") as crear, \
                mock.patch.object(
                    escena_agregar_fuente.consultas_transmision,
                    "leer_filas", return_value=filas):
            escena_agregar_fuente.agregar(pagina, "pagina")
        pedir.assert_called_once_with(pagina, "pagina", None, {})
        crear.assert_called_once_with(
            pagina._gestor._pedir, "Principal", "pagina", "Página web",
            {"direccion": "https://ejemplo.com/"})

    def test_la_fuente_nueva_se_relee_hasta_que_tiene_imagen(self):
        sin_imagen = (fila("Imagen", texto="Imagen, imagen, no muestra imagen"),)
        con_imagen = (fila(
            "Imagen", "abajo a la izquierda", "29 por ciento del ancho",
            "Imagen, imagen, abajo a la izquierda, 29 por ciento del ancho, "
            "se ve"),)
        pagina = Pagina(Gestor(filas=sin_imagen,
                               lecturas=[sin_imagen, con_imagen]))
        anuncios = []
        with mock.patch.object(
                escena_agregar_fuente, "_pedir_nombre",
                return_value="Imagen"), \
                mock.patch.object(
                    escena_agregar_fuente.escena_propiedades, "pedir",
                    return_value={}), \
                mock.patch.object(fuente_nueva, "crear"), \
                mock.patch.object(
                    escena_agregar_fuente.time, "sleep") as dormir, \
                mock.patch.object(
                    escena_agregar_fuente.time, "monotonic",
                    return_value=0.0), \
                mock.patch.object(escena_agregar_fuente, "anunciar",
                                  anuncios.append):
            escena_agregar_fuente.agregar(pagina, "imagen")
        self.assertEqual(pagina.cargado, (con_imagen, "Imagen"))
        self.assertEqual(pagina._gestor.veces_filas, 2)
        dormir.assert_called_once_with(0.25)
        self.assertEqual(anuncios, ["Imagen agregada a la escena Principal."])

    def test_una_fuente_que_nunca_toma_imagen_no_pasa_del_tiempo_maximo(self):
        sin_imagen = (fila("Imagen", texto="Imagen, imagen, no muestra imagen"),)
        pagina = Pagina(Gestor(filas=sin_imagen))
        reloj = [0.0]

        def dormir(segundos):
            reloj[0] += segundos

        with mock.patch.object(
                escena_agregar_fuente, "_pedir_nombre",
                return_value="Imagen"), \
                mock.patch.object(
                    escena_agregar_fuente.escena_propiedades, "pedir",
                    return_value={}), \
                mock.patch.object(fuente_nueva, "crear"), \
                mock.patch.object(escena_agregar_fuente.time, "sleep", dormir), \
                mock.patch.object(
                    escena_agregar_fuente.time, "monotonic",
                    side_effect=lambda: reloj[0]), \
                mock.patch.object(escena_agregar_fuente, "anunciar"):
            escena_agregar_fuente.agregar(pagina, "imagen")
        self.assertEqual(pagina.cargado, (sin_imagen, "Imagen"))
        self.assertEqual(pagina.cargado[0][0].texto,
                         "Imagen, imagen, no muestra imagen")
        self.assertLessEqual(reloj[0], 1.5)
        self.assertEqual(pagina._gestor.veces_filas, 7)

    def test_agregar_de_otra_escena_relee_hasta_que_tiene_imagen(self):
        sin_imagen = (fila("Imagen", texto="Imagen, imagen, no muestra imagen"),)
        con_imagen = (fila(
            "Imagen", "abajo a la izquierda", "29 por ciento del ancho",
            "Imagen, imagen, abajo a la izquierda, 29 por ciento del ancho, "
            "se ve"),)
        pagina = Pagina(Gestor(filas=sin_imagen,
                               lecturas=[sin_imagen, con_imagen]))
        anuncios = []
        with mock.patch.object(
                fuente_nueva, "fuentes_de_otras",
                return_value=("Imagen",)), \
                mock.patch.object(
                    escena_agregar_fuente.escena_propiedades, "pedir_fuente",
                    return_value="Imagen"), \
                mock.patch.object(fuente_nueva, "agregar_de_otra") as agregar, \
                mock.patch.object(
                    escena_agregar_fuente.time, "sleep") as dormir, \
                mock.patch.object(
                    escena_agregar_fuente.time, "monotonic",
                    return_value=0.0), \
                mock.patch.object(escena_agregar_fuente, "anunciar",
                                  anuncios.append):
            escena_agregar_fuente.agregar(pagina, "otra_escena")
        agregar.assert_called_once_with(
            pagina._gestor._pedir, "Principal", "Imagen")
        self.assertEqual(pagina.cargado, (con_imagen, "Imagen"))
        self.assertEqual(pagina._gestor.veces_filas, 2)
        dormir.assert_called_once_with(0.25)
        self.assertEqual(anuncios, ["Imagen agregada a la escena Principal."])

    def test_sin_fuentes_de_otras_escenas_lo_dice(self):
        pagina = Pagina()
        anuncios = []
        with mock.patch.object(
                fuente_nueva, "fuentes_de_otras", return_value=()), \
                mock.patch.object(escena_agregar_fuente, "anunciar",
                                  anuncios.append):
            escena_agregar_fuente.agregar(pagina, "otra_escena")
        self.assertIn("No hay fuentes de otras escenas para agregar.",
                      anuncios)


class ChatTest(unittest.TestCase):

    def test_si_ya_esta_avisa_y_no_abre_nada(self):
        pagina = Pagina()
        pagina._gestor.fuentes_escena = ("Cámara", NOMBRE_FUENTE)
        anuncios = []
        with mock.patch.object(escena_agregar_fuente, "anunciar",
                               anuncios.append), \
                mock.patch.object(
                    escena_agregar_fuente.confirmar, "preguntar") as preguntar, \
                mock.patch.object(
                    escena_agregar_fuente.chat_en_video,
                    "agregar_fuente") as agregar:
            escena_agregar_fuente.agregar(pagina, "chat")
        preguntar.assert_not_called()
        agregar.assert_not_called()
        self.assertIn("Chat en el vídeo ya está en la escena Principal.",
                      anuncios)

    def test_cancelar_el_chat_no_agrega_y_enfoca_la_lista(self):
        pagina = Pagina()
        anuncios = []
        with mock.patch.object(
                escena_agregar_fuente.confirmar, "preguntar",
                return_value=False) as preguntar, \
                mock.patch.object(
                    escena_agregar_fuente.chat_en_video,
                    "agregar_fuente") as agregar, \
                mock.patch.object(escena_agregar_fuente, "anunciar",
                                  anuncios.append):
            escena_agregar_fuente.agregar(pagina, "chat")
        agregar.assert_not_called()
        self.assertEqual(anuncios, [])
        self.assertGreater(pagina.lst_fuentes.veces, 0)
        args, kwargs = preguntar.call_args
        self.assertIs(args[0], pagina)
        self.assertIn("Muestra encima del vídeo", args[1])
        self.assertEqual(args[2], "Chat en el vídeo")
        self.assertEqual(args[3], "&Agregar")
        self.assertEqual(args[4], "&Cancelar")
        self.assertTrue(kwargs.get("predeterminado_si"))

    def test_agregar_chat_usa_el_puerto_guardado_y_anuncia(self):
        pagina = Pagina()
        ventana = Ventana({"overlay_puerto": 9000})
        pagina._ventana = ventana
        filas = (SimpleNamespace(nombre=NOMBRE_FUENTE),)
        anuncios = []
        with mock.patch.object(
                escena_agregar_fuente.confirmar, "preguntar",
                return_value=True), \
                mock.patch.object(
                    escena_agregar_fuente.chat_en_video.overlay_servidor,
                    "puerto_actual", return_value=None), \
                mock.patch.object(
                    escena_agregar_fuente.chat_en_video,
                    "agregar_fuente") as agregar, \
                mock.patch.object(
                    escena_agregar_fuente.consultas_transmision,
                    "leer_filas", return_value=filas), \
                mock.patch.object(escena_agregar_fuente, "anunciar",
                                  anuncios.append):
            escena_agregar_fuente.agregar(pagina, "chat")
        agregar.assert_called_once_with(pagina._gestor, "Principal", 9000)
        self.assertEqual(pagina.cargado, (filas, NOMBRE_FUENTE))
        self.assertIn("Chat en el vídeo agregado a la escena Principal.",
                      anuncios)
        self.assertGreater(pagina.lst_fuentes.veces, 0)
        self.assertEqual(ventana.refrescos, 1)


class VentanaTest(unittest.TestCase):
    def test_el_nombre_elegido_llega_a_usar_ventana(self):
        pagina = Pagina()
        escena_agregar_fuente._usar_ventana_y_leer(
            pagina, "Principal", "Champions:Ventana:juego.exe", "Mi captura")
        self.assertEqual(
            pagina._gestor.ventana,
            ("Principal", "Champions:Ventana:juego.exe", "Mi captura"))


class PropiedadesTest(unittest.TestCase):
    def test_alt_intro_en_la_lista_abre_propiedades(self):
        acciones = object.__new__(escena_acciones_fuente.AccionesFuente)
        acciones._mover = SimpleNamespace(en_curso=False)
        acciones.propiedades = mock.Mock()
        self.assertTrue(acciones.tecla(EventoTecla(_WXK_RETURN, alt=True)))
        acciones.propiedades.assert_called_once_with()

    def test_las_propiedades_de_una_pagina_abren_su_cuadro(self):
        pagina = Pagina()
        with mock.patch.object(
                fuente_nueva, "propiedades",
                return_value=("pagina",
                              {"direccion": "https://ejemplo.com/"})), \
                mock.patch.object(
                    escena_agregar_fuente.escena_propiedades, "pedir",
                    return_value=None) as pedir:
            escena_agregar_fuente.abrir_propiedades(pagina)
        pedir.assert_called_once_with(
            pagina, "pagina", (), {"direccion": "https://ejemplo.com/"})

    def test_una_fuente_de_color_avisa_y_no_abre_nada(self):
        pagina = Pagina()
        anuncios = []
        with mock.patch.object(
                fuente_nueva, "propiedades", return_value=("", {})), \
                mock.patch.object(
                    escena_agregar_fuente.escena_propiedades, "pedir") as pedir, \
                mock.patch.object(escena_agregar_fuente, "anunciar",
                                  anuncios.append):
            escena_agregar_fuente.abrir_propiedades(pagina)
        pedir.assert_not_called()
        self.assertIn(
            "Esta fuente no tiene propiedades en Guyrapu. Cámbialas en OBS.",
            anuncios)
        self.assertNotIn("SetInputSettings", [tipo for tipo, _datos
                                              in pagina._gestor.llamadas])


if __name__ == "__main__":
    unittest.main()

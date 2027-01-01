# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Muestras de los cuadros de OBS, armadas como en sus pruebas.

Cada `armar(datos)` devuelve el cuadro ya construido, con datos de ejemplo
y sin red. Los dobles y el aislamiento de archivos los pone quien llama.
"""

from __future__ import annotations

from unittest import mock

MUESTRAS = []


def sembrar_grabaciones(datos):
    """Tres grabaciones y un clip con fechas y tamaños distintos."""
    from datetime import datetime

    from guyrapu.obs import grabaciones

    ruta = datos.carpeta / "grabaciones.json"
    carpeta = datos.carpeta / "grabaciones"
    carpeta.mkdir()
    for nombre, megas, tipo, dia in (
            ("Grabación del viernes.mp4", 48, None, 18),
            ("Grabación del sábado.mp4", 35, None, 19),
            ("Clip de la escena.mp4", 2, "clip", 20),
            ("Grabación del domingo.mp4", 27, None, 20)):
        archivo = carpeta / nombre
        with archivo.open("wb") as salida:
            salida.truncate(megas * 1024 * 1024)
        grabaciones.anotar(archivo, ruta=ruta, tipo=tipo,
                           ahora=datetime(2026, 12, dia, 21, 5).timestamp())
    datos.pila.enter_context(mock.patch.object(
        grabaciones.paths, "grabaciones", return_value=ruta))


def _registrar(nombre, clase, variante, armar):
    MUESTRAS.append((nombre, clase, variante, armar))


NOMBRE_LARGO = "Panel de chat con un nombre bastante largo para la lista"
TIPOS_MUESTRA = {
    "Cámara": "cámara", "Juego": "captura de juego", "Mic/Aux": "audio",
    NOMBRE_LARGO: "navegador", "Captura": "captura de juego",
    "Aviso": "texto", "Chat en el vídeo": "navegador"}


def _elementos_de_muestra():
    """Cuatro escenas con fuentes de muestra, una oculta y una de nombre largo."""
    def fuente(ident, nombre, indice, x, y, ancho, alto, alineacion,
               visible=True):
        return {"sceneItemId": ident, "sourceName": nombre,
                "sceneItemIndex": indice, "sceneItemEnabled": visible,
                "sceneItemTransform": {
                    "positionX": x, "positionY": y, "width": ancho,
                    "height": alto, "alignment": alineacion}}
    return {
        "Principal": (
            fuente(1, "Cámara", 0, 800, 450, 1600, 900, 0),
            fuente(2, "Juego", 1, 800, 450, 1600, 900, 0, False),
            fuente(3, "Mic/Aux", 2, 1200, 450, 400, 100, 9),
            fuente(4, NOMBRE_LARGO, 3, 1568, 882, 460, 620, 10)),
        "Juego": (
            fuente(5, "Captura", 0, 800, 450, 1600, 900, 0),
            fuente(6, "Aviso", 1, 262, 262, 200, 100, 5)),
        "Charla": (),
        "Vertical": (fuente(7, "Chat en el vídeo", 0, 1568, 882, 460, 620, 10),),
    }


def _gestor_muestra(en_vivo=False):
    """Gestor falso de las cuatro escenas, los tres audios y el perfil."""
    from guyrapu.obs import obs_escena
    from tests.test_gui_transmision import GestorFalso

    elementos = _elementos_de_muestra()
    gestor = GestorFalso()
    gestor._cliente, gestor.transmitiendo, gestor.grabando = object(), en_vivo, en_vivo
    gestor.perfil = "Casa"
    gestor.escenas = lambda parada=None: tuple(elementos)
    gestor.escena_al_aire = lambda parada=None: "Principal"
    gestor.elementos = lambda escena, parada=None: list(elementos.get(escena, ()))
    gestor.fuentes = lambda escena, parada=None: obs_escena.nombres_de_escena(
        elementos.get(escena, ()))
    gestor.filas_escena = lambda escena=None, parada=None: (
        obs_escena.filas_de_escena(elementos.get(escena or "Principal", ()),
                                   1600, 900, TIPOS_MUESTRA,
                                   al_aire=escena == "Principal"))
    gestor.fuentes_audio = lambda parada=None: (
        "Mic/Aux", "Audio del escritorio", "Música")
    gestor.silenciada = lambda fuente, parada=None: fuente == ("Mic/Aux" if en_vivo else "Música")
    return gestor


def _obs_conectada(datos, gestor=None, destino=""):
    from guyrapu.obs import filtros_microfono, perfiles_obs
    from guyrapu.ui import escena_pagina_fuentes, obs_ventana
    from tests.test_gui_transmision import PrincipalFalsa

    sembrar_grabaciones(datos)
    filtros = {
        "Mic/Aux": (
            {"filterKind": filtros_microfono.TIPO_RUIDO,
             "filterEnabled": True},
            {"filterKind": filtros_microfono.TIPO_GANANCIA,
             "filterEnabled": True, "filterSettings": {"db": 6}}),
        "Audio del escritorio": (), "Música": ()}

    def en_hilo(self, funcion, al_terminar=None):
        self._terminar(funcion(), al_terminar)

    pendientes = (
        (obs_ventana.OperacionesObs, "en_hilo", en_hilo),
        (obs_ventana.obs_lanzador, "asegurar_obs", lambda *a, **k: False),
        (obs_ventana.wx, "CallAfter", lambda *a, **k: None),
        (obs_ventana, "anunciar", mock.Mock()),
        (filtros_microfono, "leer_filtros_de",
         lambda nombres: {n: filtros.get(n, ()) for n in nombres}),
        (filtros_microfono, "leer_filtros", lambda n: filtros.get(n, ())),
        (perfiles_obs, "listar_perfiles", mock.Mock(
            return_value=(["Casa", "Grabación", "Vertical"], "Casa"))),
        (escena_pagina_fuentes.chat_en_video.overlay_servidor,
         "esta_encendido", lambda: False),
    )
    for objeto, nombre, valor in pendientes:
        datos.pila.enter_context(mock.patch.object(objeto, nombre, valor))
    config = {"tiktok_usuario": "", "obs_microfono": "Mic/Aux", "transmision_destino": destino,
              "perfil_horizontal": "Casa", "perfil_grabar": "Grabación"}
    ventana = obs_ventana.VentanaObs(None, PrincipalFalsa(config), gestor or _gestor_muestra())
    ventana._franja._medidor_nivel.poner(-12.0)
    return ventana


def _ajustes():
    from guyrapu.obs import ajustes_perfil

    return ajustes_perfil.AjustesPerfil(
        ancho_lienzo=1920, alto_lienzo=1080,
        ancho_salida=1280, alto_salida=720,
        fps=60, codificador="x264", preset="veryfast")


def _ajustes_perfil(datos):
    from guyrapu.obs import ajustes_perfil
    from guyrapu.ui import dialogo_ajustes_perfil

    return dialogo_ajustes_perfil.DialogoAjustesPerfil(
        None, ajustes_perfil.valores_iniciales(False, "x264"), "Casa",
        salidas=(("default", "Por defecto"), ("{usb}", "Micrófono USB")))


def _usos_perfil(datos):
    from guyrapu.ui import dialogo_usos_perfil

    config = {"perfil_horizontal": "Casa", "perfil_vertical": "Vertical",
              "perfil_grabar": "Grabación"}
    return dialogo_usos_perfil.DialogoUsosPerfil(None, "Casa", config)


def _asistente(datos):
    from guyrapu.ui import dialogo_asistente_perfiles

    return dialogo_asistente_perfiles.DialogoAsistentePerfiles(None)


def _resumen(datos):
    from guyrapu.obs import ajustes_perfil, asistente_perfiles
    from guyrapu.ui.dialogo_asistente_perfiles import DialogoResumenAsistente

    def perfil(nombre, uso):
        return asistente_perfiles.PerfilPreparado(
            nombre, uso, ajustes_perfil.valores_iniciales(
                uso == "perfil_vertical", "x264"))

    resultado = asistente_perfiles.ResultadoAsistente((
        perfil("Casa horizontal", "perfil_horizontal"),
        perfil("Casa grabación", "perfil_grabar")))
    resumen = asistente_perfiles.lineas_resumen(resultado)
    return DialogoResumenAsistente(None, "\n".join(resumen.lineas), resumen.negritas)


def _prueba_equipo(datos):
    from guyrapu.ui import dialogo_prueba_equipo

    return dialogo_prueba_equipo.DialogoPruebaEquipo(
        None, "Casa", _ajustes(), 48, vertical=True)


def _resultado_prueba(datos):
    from dataclasses import replace

    from guyrapu.obs import prueba_equipo
    from guyrapu.ui import dialogo_prueba_equipo

    original = _ajustes()
    pasos = (prueba_equipo.PasoEquipo(original, 1, 100, 1, 100),)
    ganador = replace(original, fps=30, ancho_salida=1280, alto_salida=720)
    resultado = prueba_equipo.ResultadoEquipo("Casa", original, ganador, pasos)
    return dialogo_prueba_equipo.DialogoResultadoPrueba(None, resultado)


def _prueba_conexion(datos):
    from guyrapu.ui import dialogo_prueba_conexion

    return dialogo_prueba_conexion.DialogoPruebaConexion(
        None, "Casa", 2500, 60)


def _resultado_conexion(datos):
    from guyrapu.obs import ajustes_perfil, prueba_conexion
    from guyrapu.ui import dialogo_prueba_conexion

    original = ajustes_perfil.AjustesPerfil(bitrate_video=2500)
    pasos = (prueba_conexion.PasoRed(2500, 5, 100),
             prueba_conexion.PasoRed(1300, 0, 100))
    resultado = prueba_conexion.ResultadoConexion(
        "Casa", original, 2500, 1300, None, pasos, False, ())
    return dialogo_prueba_conexion.DialogoResultadoPruebaConexion(
        None, resultado)


def _espera(datos):
    import threading

    from guyrapu.ui import ventana_espera

    cuadro = ventana_espera.VentanaEspera(
        None, "Probando la conexión", "Conectando con OBS…",
        threading.Event())
    cuadro.estado("Probando a 2500 kbps. Conectando con OBS…")
    return cuadro


def _capturar_ventana(datos):
    from guyrapu.ui import escena_captura_ventana

    opciones = (("Champions", "champions"), ("Calculadora", "calculadora"))
    return escena_captura_ventana.DialogoCapturarVentana(
        None, opciones, "champions")


def _eleccion(datos):
    from guyrapu.ui import escena_propiedades

    opciones = (("Monitor 1", "monitor1"), ("Monitor 2", "monitor2"))
    return escena_propiedades.DialogoEleccion(
        None, "Captura de pantalla", "DialogoPantalla", "&Pantalla:",
        opciones, "monitor1", "No hay pantallas para capturar.")


def _juego(datos):
    from guyrapu.ui import escena_propiedades

    ventanas = (("Champions", "champions"), ("Navegador", "navegador"))
    return escena_propiedades.DialogoJuego(
        None, ventanas, {"modo": "window", "ventana": "champions"})


def _archivo_escena(datos):
    from guyrapu.ui import escena_propiedades

    return escena_propiedades.DialogoArchivo(
        None, "imagen", {"archivo": "C:/Vídeos/cabecera.png"})


def _texto_escena(datos):
    from guyrapu.ui import escena_propiedades

    return escena_propiedades.DialogoTexto(
        None, {"texto": "Bienvenido al directo", "tamano": 72})


def _diseno(datos):
    from guyrapu.obs import disenos_escena
    from guyrapu.obs.fuente_chat import NOMBRE_FUENTE
    from guyrapu.ui import escena_disenos

    fuentes = [
        disenos_escena.Fuente("Juego", "otra", 1600, 900),
        disenos_escena.Fuente("Cámara", "camara", 1280, 720),
        disenos_escena.Fuente(NOMBRE_FUENTE, "chat", 460, 620),
    ]
    return escena_disenos.DisenoEscenaDialog(None, fuentes, [], False)


def _diseno_disposicion(datos):
    from guyrapu.obs import disenos_escena
    from guyrapu.obs.fuente_chat import NOMBRE_FUENTE
    from guyrapu.ui import escena_disenos

    fuentes = [
        disenos_escena.Fuente("Juego", "otra", 1600, 900),
        disenos_escena.Fuente("Cámara", "camara", 1280, 720),
        disenos_escena.Fuente(NOMBRE_FUENTE, "chat", 460, 620),
    ]
    disposicion = {"escena": "Principal", "ancho": 1600, "alto": 900,
                   "fuentes": []}
    dialogo = escena_disenos.DisenoEscenaDialog(
        None, fuentes, [], False, disposiciones=[("Foto", disposicion)])
    indice = dialogo.cho_diseno.GetCount() - 1
    dialogo.cho_diseno.SetSelection(indice)
    dialogo._cargar_diseno(indice)
    return dialogo


def _filtros(datos):
    from guyrapu.obs.filtros_microfono import Estado
    from guyrapu.ui import escena_filtros

    return escena_filtros.FiltrosMicrofonoDialog(
        None, "Mic/Aux", Estado(True, False, 6))


def _fondo_camara_imagen(datos):
    from guyrapu.obs import fondo_opciones
    from guyrapu.obs.fondo_camara import Estado
    from guyrapu.ui import escena_fondo_dialogo

    tipos = ("background_removal", "chroma_key_filter",
             "nv_greenscreen_filter", "nv_background_blur_filter")
    fila = fondo_opciones.filas_galeria("imagen")[1]
    ruta = str(fondo_opciones.ruta_de_fila("imagen", fila[0]))
    dialogo = escena_fondo_dialogo.FondoCamaraDialog(
        None, "Cámara", Estado(modo="imagen", forma="ia", archivo=ruta),
        "Se te ve en la mitad del cuadro.", tipos, True)
    return dialogo


def _fondo_camara_eliminar_sin_complemento(datos):
    from guyrapu.obs.fondo_camara import Estado
    from guyrapu.ui import escena_fondo_dialogo

    tipos = ("chroma_key_filter",)
    dialogo = escena_fondo_dialogo.FondoCamaraDialog(
        None, "Cámara", Estado(modo="quitar"), "El fondo no se está "
        "eliminando.", tipos, False)
    dialogo.cho_fondo.SetSelection(1)
    dialogo._actualizar_visibilidad()
    return dialogo


def _microfono(datos):
    from guyrapu.ui import gui_microfono

    fuentes = ("Mic/Aux", "Audio USB")
    pares = (("Predeterminado", "default"), ("Micrófono (USB)", "{usb}"))
    return gui_microfono.MicrofonoObsDialog(
        None, fuentes, "Mic/Aux", pares, "{usb}")


def _tamano_fuente(datos):
    from guyrapu.ui import escena_tamano

    return escena_tamano.TamanoFuenteDialog(None, 29, 69)


def _nombre_perfil(datos):
    from guyrapu.ui import obs_pagina_perfiles

    return obs_pagina_perfiles.DialogoNombrePerfil(
        None, con_orientacion=True, accion="C&rear")


_registrar("obs_conectado", "VentanaObs", "conectada", _obs_conectada)
_registrar("ajustes_perfil", "DialogoAjustesPerfil", "con_datos",
           _ajustes_perfil)
_registrar("usos_perfil", "DialogoUsosPerfil", "con_datos", _usos_perfil)
_registrar("asistente_perfiles", "DialogoAsistentePerfiles", "con_datos",
           _asistente)
_registrar("resumen_asistente", "DialogoResumenAsistente", "con_datos",
           _resumen)
_registrar("prueba_equipo", "DialogoPruebaEquipo", "con_datos",
           _prueba_equipo)
_registrar("resultado_prueba", "DialogoResultadoPrueba", "con_cambios",
           _resultado_prueba)
_registrar("prueba_conexion", "DialogoPruebaConexion", "con_datos",
           _prueba_conexion)
_registrar("resultado_conexion", "DialogoResultadoPruebaConexion",
           "con_cambios", _resultado_conexion)
_registrar("espera", "VentanaEspera", "con_datos", _espera)
_registrar("capturar_ventana", "DialogoCapturarVentana", "con_datos",
           _capturar_ventana)
_registrar("eleccion", "DialogoEleccion", "con_datos", _eleccion)
_registrar("juego", "DialogoJuego", "con_datos", _juego)
_registrar("archivo_escena", "DialogoArchivo", "con_datos", _archivo_escena)
_registrar("texto_escena", "DialogoTexto", "con_datos", _texto_escena)
_registrar("diseno_escena", "DisenoEscenaDialog", "con_datos", _diseno)
_registrar("diseno_escena_disposicion", "DisenoEscenaDialog",
           "con_disposicion", _diseno_disposicion)
_registrar("filtros_microfono", "FiltrosMicrofonoDialog", "con_datos",
           _filtros)
_registrar("fondo_camara_imagen", "FondoCamaraDialog", "con_galeria",
           _fondo_camara_imagen)
_registrar("fondo_camara_eliminar", "FondoCamaraDialog", "sin_complemento",
           _fondo_camara_eliminar_sin_complemento)
_registrar("microfono_obs", "MicrofonoObsDialog", "con_datos", _microfono)
_registrar("tamano_fuente", "TamanoFuenteDialog", "con_datos",
           _tamano_fuente)
_registrar("nombre_perfil", "DialogoNombrePerfil", "con_orientacion",
           _nombre_perfil)

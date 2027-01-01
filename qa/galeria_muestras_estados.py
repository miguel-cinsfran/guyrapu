# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Muestras de los estados de todos los días para la galería.

Cada `armar(datos)` reutiliza la función que arma su ventana y la deja en el
estado pedido, con datos creíbles y sin red. Los dobles y el aislamiento de
archivos los deja `galeria.py` en `datos` antes de llamar.
"""

from __future__ import annotations

from unittest import mock

MUESTRAS = []

TEXTO_BUSQUEDA = "música tranquila para trabajar"

_DATOS_BUSQUEDA = (
    ("t1", "Piano suave para empezar la mañana con calma", "Casa Sonora",
     252, 125000, 1798200000,
     "Piezas de piano para comenzar el día con tranquilidad.", False),
    ("t2", "Recopilación de música tranquila para trabajar, estudiar y dormir "
     "sin interrupciones con piano y lluvia suave",
     "Ambientes para Concentrarse", 3600, 84200, 1798300000,
     "Una hora de piano y lluvia para acompañar la jornada.", False),
    ("t3", "Radio de música tranquila en directo las veinticuatro horas",
     "Sonidos en Vivo", None, None, None,
     "Transmisión en directo de música ambiental.", True),
    ("t4", "Lluvia suave y música relajante para dormir profundamente toda "
     "la noche", "Noches Tranquilas", 28800, 3450000, 1798000000,
     "Sonidos de lluvia y melodías lentas para descansar.", False),
    ("t5", "Música ambiental para leer una tarde de lluvia",
     "Rincón de Lectura", 5400, 10, 1798650000,
     "Una selección breve para acompañar la lectura.", False),
    ("t6", "Guitarra acústica tranquila para estudiar sin distracciones",
     "Estudio Serena", 2700, 560000, 1798400000,
     "Guitarra suave para mantener la concentración.", False),
    ("t7", "Sonidos del bosque y arroyo para trabajar en calma",
     "Naturaleza Cercana", 7200, 91500, 1798100000,
     "Agua, pájaros y viento lejos de la ciudad.", False),
    ("t8", "Música lo-fi tranquila para programar y concentrarse",
     "Código en Calma", 9600, 2100000, 1798500000,
     "Ritmos suaves para largas sesiones frente al equipo.", False),
)

_DATOS_LISTA = (
    ("l1", "Piano y lluvia para concentrarse durante la jornada laboral",
     "Casa Sonora", 3600, 220000, 1798200000,
     "Piano constante con lluvia suave de fondo.", False),
    ("l2", "Melodías suaves para leer sin interrupciones",
     "Rincón de Lectura", 2700, 184000, 1798100000,
     "Una lista pensada para acompañar la lectura.", False),
    ("l3", "Sonidos de chimenea y guitarra acústica",
     "Naturaleza Cercana", 4200, 96000, 1798000000,
     "Guitarra lenta y crepitar de chimenea.", False),
    ("l4", "Música ambiente para estudiar con calma",
     "Estudio Serena", 1800, 512000, 1798650000,
     "Piezas breves de música ambiental.", False),
    ("l5", "Noche de piano lento y lluvia sobre el tejado",
     "Noches Tranquilas", 5400, 76000, 1797900000,
     "Piano nocturno con lluvia suave.", False),
    ("l6", "Café, lluvia y piano para trabajar desde casa",
     "Ambientes para Concentrarse", 3000, 310000, 1798500000,
     "Música tranquila para la jornada en casa.", False),
)


def _registrar(nombre, clase, variante, armar):
    MUESTRAS.append((nombre, clase, variante, armar))


def _resultados(datos):
    from guyrapu.downloads import busqueda_youtube

    return [
        busqueda_youtube.Resultado(
            id=ident, url=f"https://www.youtube.com/watch?v={ident}",
            titulo=titulo, canal=canal, duracion=duracion, vistas=vistas,
            marca_tiempo=marca, descripcion=descripcion, tipo="video",
            en_directo=en_directo, programado=False)
        for (ident, titulo, canal, duracion, vistas, marca, descripcion,
             en_directo) in datos]


def _resultados_busqueda():
    return _resultados(_DATOS_BUSQUEDA)


def _resultados_contenido():
    return _resultados(_DATOS_LISTA)


def _mostrar_busqueda(datos, pagina, resultados):
    from guyrapu.downloads import busqueda_youtube
    from guyrapu.ui import buscador_tandas

    datos.pila.enter_context(mock.patch.object(buscador_tandas, "sonar"))
    datos.pila.enter_context(mock.patch.object(
        buscador_tandas, "anunciar_tanda"))
    pagina.campo.SetValue(TEXTO_BUSQUEDA)
    pagina._texto = TEXTO_BUSQUEDA
    respuesta = busqueda_youtube.RespuestaBusqueda(
        list(resultados), "", False)
    pagina._tandas.llegada(pagina._tandas.generacion, respuesta, 1,
                           pagina._cantidad, False, pagina._al_tanda)
    pagina._on_elegir(None)


def _hilo_inmediato(destino, _nombre, args=(), **_opciones):
    hilo = mock.Mock()
    hilo.start.side_effect = lambda: destino(*args)
    return hilo


def _descargas_con_resultados(datos):
    from galeria_muestras import _descargas

    dialogo = _descargas(datos)
    _mostrar_busqueda(datos, dialogo.pagina_buscador, _resultados_busqueda())
    return dialogo


def _descargas_contenido(datos):
    from galeria_muestras import _descargas
    from guyrapu.downloads import busqueda_youtube
    from guyrapu.ui import buscador_contenido, buscador_tandas

    dialogo = _descargas(datos)
    pagina = dialogo.pagina_buscador
    _mostrar_busqueda(datos, pagina, _resultados_busqueda())
    datos.pila.enter_context(mock.patch.object(buscador_tandas, "anunciar"))
    datos.pila.enter_context(mock.patch.object(
        buscador_contenido, "anunciar"))
    datos.pila.enter_context(mock.patch.object(
        buscador_contenido, "contenido",
        return_value=busqueda_youtube.RespuestaBusqueda(
            _resultados_contenido(), "", False,
            "Música tranquila para trabajar", 6)))
    datos.pila.enter_context(mock.patch.object(
        buscador_tandas.wx, "CallAfter",
        side_effect=lambda funcion, *args, **k: funcion(*args, **k)))
    datos.pila.enter_context(mock.patch.object(
        buscador_tandas.diagnostico, "crear_hilo",
        side_effect=_hilo_inmediato))
    pagina._entrar_en_contenido(
        "https://www.youtube.com/playlist?list=PLtranquila01")
    pagina._on_elegir(None)
    return dialogo


def _descargas_vacia(datos):
    from galeria_muestras import _descargas

    return _descargas(datos, vacia=True)


def _obs_en_vivo(datos):
    from galeria_muestras_obs import _gestor_muestra, _obs_conectada
    from guyrapu.ui import obs_ventana

    datos.pila.enter_context(mock.patch.object(
        obs_ventana, "anunciar_con_sonido"))
    gestor = _gestor_muestra(True)
    gestor.estado_transmision = lambda: {
        "outputActive": gestor.transmitiendo,
        "outputDuration": 4360 if gestor.transmitiendo else 0,
        "outputSkippedFrames": 0, "outputTotalFrames": 130800}
    gestor.estado_grabacion = lambda: {
        "outputActive": gestor.grabando, "outputPaused": False,
        "outputTimecode": ("01:12:40.000" if gestor.grabando
                           else "00:00:00.000")}
    gestor.estadisticas = lambda: {
        "cpuUsage": 12.6, "outputSkippedFrames": 0,
        "outputTotalFrames": 130800, "renderSkippedFrames": 0,
        "renderTotalFrames": 130800, "availableDiskSpace": 80 * 1024}
    return _obs_conectada(datos, gestor, destino="YouTube")


class _VideoEnMarcha:
    def has_vout(self):
        return 1


def _principal_nueva(datos, con_chat=False):
    from galeria_muestras import _principal
    from guyrapu.player import reproductor

    datos.pila.enter_context(mock.patch.object(
        reproductor, "disponible", return_value=True))
    return _principal(datos, con_chat=con_chat)


def _principal_con_video(datos):
    from guyrapu.core.idioma import _

    frame = _principal_nueva(datos, con_chat=True)
    panel = frame._rep_panel
    panel.set_solo_audio(False)
    panel.set_video("abcdefghijk", autoplay=False)
    panel._player = _VideoEnMarcha()
    panel._actualizar_imagen()
    panel._intencion_reproducir = True
    panel._mostrar_pausa(True)
    panel._fijar_estado(_("Reproduciendo."))
    panel._fijar_tiempo(125000, 240000, True, False)
    return frame


def _principal_conectando(datos):
    from guyrapu.ui import gui_sesion

    frame = _principal_nueva(datos)
    frame.txt_url.SetValue("https://www.youtube.com/watch?v=abcdefghijk")
    datos.pila.enter_context(mock.patch.object(gui_sesion, "anunciar"))
    datos.pila.enter_context(mock.patch.object(
        gui_sesion._snd, "reproducir"))
    frame._on_conectar(None)
    return frame


def _principal_sin_mensajes(datos):
    from guyrapu.capture import deteccion
    from guyrapu.ui import gui_sesion

    frame = _principal_nueva(datos)
    frame.txt_url.SetValue("https://www.youtube.com/watch?v=abcdefghijk")
    datos.pila.enter_context(mock.patch.object(gui_sesion, "anunciar"))
    datos.pila.enter_context(mock.patch.object(
        gui_sesion._snd, "reproducir"))
    frame._config["autoplay_reproductor"] = False
    frame.set_tipo_video(deteccion.LIVE, "abcdefghijk")
    with mock.patch.object(gui_sesion.wx, "CallAfter"):
        frame.set_conectado(True)
    frame._actualizar_sb()
    return frame


def _interaccion_vacia(datos):
    from galeria_muestras import _interaccion

    return _interaccion(datos, vacia=True)


def _musica_vacia(datos):
    from galeria_muestras_musica import _musica

    return _musica(datos, vacia=True)


def _historial_vacio(datos):
    from galeria_muestras import _historial

    return _historial(datos, vacio=True)


_registrar("descargas_con_resultados", "GestorDescargasDialog",
           "con_resultados", _descargas_con_resultados)
_registrar("descargas_contenido", "GestorDescargasDialog", "con_contenido",
           _descargas_contenido)
_registrar("descargas_vacia", "GestorDescargasDialog", "vacia",
           _descargas_vacia)
_registrar("obs_en_vivo", "VentanaObs", "en_vivo", _obs_en_vivo)
_registrar("principal_con_video", "VentanaPrincipal", "con_video",
           _principal_con_video)
_registrar("principal_conectando", "VentanaPrincipal", "conectando",
           _principal_conectando)
_registrar("principal_sin_mensajes", "VentanaPrincipal", "sin_mensajes",
           _principal_sin_mensajes)
_registrar("interaccion_vacia", "VentanaInteraccion", "vacia",
           _interaccion_vacia)
_registrar("musica_vacia", "VentanaMusica", "vacia", _musica_vacia)
_registrar("historial_vacio", "HistorialDialog", "vacio", _historial_vacio)

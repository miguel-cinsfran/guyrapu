# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Muestras de las ventanas de la aplicación, armadas como en sus pruebas.

Cada `armar(datos)` devuelve una ventana de nivel superior ya construida,
con datos de ejemplo y sin red. Los dobles y el aislamiento de archivos
los deja `galeria.py` en `datos` antes de llamar.
"""

from __future__ import annotations

import queue
import threading
from types import SimpleNamespace
from unittest import mock

from galeria_muestras_chat import MUESTRAS as MUESTRAS_CHAT, destruir
from galeria_muestras_cuadros import MUESTRAS as MUESTRAS_MENSAJES
from galeria_muestras_interaccion import MUESTRAS as MUESTRAS_CUADROS
from galeria_muestras_obs import MUESTRAS as MUESTRAS_OBS, sembrar_grabaciones
from galeria_muestras_pedidos import MUESTRAS as MUESTRAS_PEDIDOS
from galeria_muestras_restream import MUESTRAS as MUESTRAS_RESTREAM
import galeria_muestras_buscar, galeria_muestras_mcp, galeria_muestras_varios

MUESTRAS = []
SIN_MUESTRA = {}


def _parche(datos, modulo, nombre, *args, **kwargs):
    datos.pila.enter_context(mock.patch.object(modulo, nombre, *args, **kwargs))


def _registrar(nombre, clase, variante, armar):
    MUESTRAS.append((nombre, clase, variante, armar))


def _sin_muestra(clase, motivo):
    SIN_MUESTRA[clase] = motivo


def _sembrar_interaccion():
    """Tres elementos en cada lista de Interacción, con pausa y nombre largo."""
    from guyrapu.capture import programados
    from guyrapu.core import paths
    from guyrapu.interaction import (
        comandos_guardados, disparadores_guardados, encuestas_guardadas,
        filtro_publico, medios_guardados, metas_guardadas)
    from guyrapu.obs import estilos_aviso

    programados.guardar(paths.mensajes_programados(), [
        {"texto": "Bienvenido al directo"}, {"texto": "Sígueme en redes"},
        {"nombre": "Mensaje con un nombre bastante largo para la lista",
         "texto": "Recuerda seguir el canal", "activo": False}])
    comandos_guardados.guardar(paths.comandos(), [
        {"nombre": "discord", "atajo": 2}, {"nombre": "saludo", "medio": "aplauso.gif"},
        {"nombre": "comando_con_nombre_largo_para_la_lista", "activo": False}])
    encuestas_guardadas.guardar(paths.encuestas(), [
        {"pregunta": "¿Qué les gustó?", "opciones": ["Música", "Chat"], "segundos": 60},
        {"pregunta": "¿Seguimos?", "opciones": ["Sí", "No"], "segundos": 120},
        {"pregunta": "¿Qué prefieren para el aniversario?",
         "opciones": ["Música", "Juegos"], "segundos": 180}])
    disparadores_guardados.guardar(paths.disparadores(), [
        {"nombre": "Aplausos", "evento": "superchat"},
        {"nombre": "Suscripción", "evento": "miembro"},
        {"nombre": "Alerta con un nombre largo", "evento": "cofre", "activo": False}])
    metas_guardadas.guardar(paths.metas(), [
        {"nombre": "Mil seguidores", "que_cuenta": "seguidores", "objetivo": 1000},
        {"nombre": "Diez mil seguidores", "que_cuenta": "seguidores", "objetivo": 10000},
        {"nombre": "Meta con un nombre bastante largo", "objetivo": 2500, "activa": False}])
    medios_guardados.guardar(paths.medios(), [
        {"nombre": "aplauso.gif", "tipo": "imagen", "archivo": "aplauso.gif"},
        {"nombre": "risa.wav", "tipo": "sonido", "archivo": "risa.wav"},
        {"nombre": "Medio con nombre bastante largo.wav", "archivo": "largo.wav", "duracion": 125}])
    paths.carpeta_medios().mkdir(parents=True, exist_ok=True)
    for archivo in ("aplauso.gif", "risa.wav", "largo.wav"):
        (paths.carpeta_medios() / archivo).write_bytes(b"AAA")
    estilos_aviso.guardar_estilos(paths.estilos_avisos(), [
        {"clave": "uno", "nombre": "Estilo uno"},
        {"clave": "dos", "nombre": "Estilo dos"},
        {"clave": "tres", "nombre": "Estilo con un nombre bastante largo para la lista"}])
    filtro_publico.guardar(paths.palabras_bloqueadas(), ["spam", "publicidad"])


def _padre_interaccion():
    import wx

    padre = wx.Frame(None)
    padre._config = {}
    preguntas = [SimpleNamespace(autor="Ana", plataforma="youtube",
                                 texto="¿Cómo va el directo?"),
                 SimpleNamespace(autor="Beto", plataforma="tiktok",
                                 texto="¿Qué música suena?"),
                 SimpleNamespace(
                     autor="Un espectador con un nombre bastante largo",
                     plataforma="youtube",
                     texto="¿Qué actividad prefieren para el próximo directo?")]
    cola = SimpleNamespace(pendientes=lambda: preguntas,
                           suscribir=lambda aviso: None,
                           desuscribir=lambda aviso: None,
                           vaciar=lambda: None)
    padre._preguntas_en_vivo = SimpleNamespace(cola=cola)
    return padre


def _principal(datos, con_chat=False):
    from guyrapu.core.idioma import _
    from guyrapu.ui import chat_vivo, gui, gui_construccion

    config = {
        "atajos_raw": {}, "filtro_activo": "todos",
        "mostrar_botones_reproductor": True, "mostrar_metadatos": True,
        "barra_de_menus_fija": False,
        "mostrar_total_superchats": True, "overlay_activo": False,
        "programados_activo": False,
    }
    stats = SimpleNamespace(leidos=0, superchats=0, descartados=0)
    worker = SimpleNamespace(get_rate=lambda: 0, get_volume=lambda: 100)
    datos.pila.enter_context(mock.patch.object(gui.diagnostico, "crear_hilo"))
    # Las teclas globales son de toda la sesión de Windows: no se le toman a
    # quien esté usando la PC.
    _parche(datos, gui.VentanaPrincipal, "RegisterHotKey", return_value=True)
    frame = gui.VentanaPrincipal(None, config, queue.Queue(), stats, worker,
                                 threading.Event())
    if con_chat:
        frame.txt_url.SetValue("https://www.youtube.com/watch?v=abcdefghijk")
        frame._conectado = True
        frame._mostrar_zona(True)
        frame._set_conectado_ui(True)
        frame.set_titulo_stream(
            "Directo de prueba con un título largo que se corta con puntos "
            "suspensivos al final")
        gui_construccion.fijar_tipo(frame, _("Directo de YouTube"))
        _parche(datos, chat_vivo.wx, "CallLater", return_value=mock.Mock())
        for autor, texto, tipo, monto in (("Ana", "¡Hola a todos!", "text", ""),
            ("Beto", "Buen directo", "text", ""), ("Cris", "Gracias por venir", "text", ""),
            ("Dani", "Mensaje muy largo que sigue y sigue " * 4, "text", ""),
            ("Eva", "¡Genial!", "superchat", "$5")):
            frame.agregar_mensaje_chat(autor, texto, "20:15:00", tipo, monto, plataforma="youtube")
        _parche(datos, chat_vivo.wx.Window, "FindFocus", return_value=None)
        frame.chat_vivo.volcar()
        _parche(datos, gui.wx, "GetMousePosition", side_effect=lambda: frame._boton_chat.centro(1))
    return frame


def _preferencias(datos):
    from guyrapu.ai import catalogo
    from guyrapu.core import config
    from guyrapu.ui import gui_preferencias, preferencias_ia, preferencias_ia_clave
    from guyrapu.voice import motores

    (datos.carpeta / "config.ini").write_text(config._CONFIG_FALLBACK,
                                              encoding="utf-8")
    _parche(datos, motores, "listar_voces", return_value=["Valentina", "Mateo", "Lucía"])
    _parche(datos, preferencias_ia_clave.claves, "leer", return_value="")
    _parche(datos, preferencias_ia.catalogo, "cargar", return_value={
        "version": catalogo.VERSION, "fecha": None, "proveedores": {}})
    galeria_muestras_mcp.dobles_mcp(datos)
    return gui_preferencias.PreferenciasDialog(None, {})


def _interaccion(datos):
    from guyrapu.ui import interaccion_ventana

    _sembrar_interaccion()
    return interaccion_ventana.VentanaInteraccion(_padre_interaccion())


def _temas_musica():
    from guyrapu.music.modelo import Tema

    return (
        Tema("C:/Musica/uno.mp3", "Primera canción", artista="Ana",
             duracion_ms=215000),
        Tema("C:/Musica/dos.mp3", "Segunda canción", duracion_ms=187000),
        Tema("C:/Musica/tres.mp3", "Tercera canción", artista="Beto",
             duracion_ms=252000),
        Tema("C:/Musica/cuatro.mp3", "Cuarta canción", artista="Carla",
             duracion_ms=198000),
        Tema("C:/Musica/cinco.mp3", "Quinta canción", artista="Darío",
             duracion_ms=241000),
        Tema("C:/Musica/largo.mp3",
             "Un título largo que conviene cortar en la lista de canciones",
             artista="Elena", duracion_ms=305000),
    )


def _musica(datos, tiempo=0, aleatorio=False, repetir="no"):
    from guyrapu.music.biblioteca import Biblioteca
    from guyrapu.music.modelo import EstadoMusica
    from guyrapu.ui import musica_ventana
    from tests.test_musica_ventana import ControlFalso

    biblioteca = Biblioteca("C:/Musica")
    biblioteca._temas = _temas_musica()
    estado = EstadoMusica(biblioteca._temas[:4], 1, False, False, 50, aleatorio, repetir)
    control = ControlFalso(biblioteca=biblioteca, estado=estado,
                           cola_visible=True, tiempo=tiempo)
    control.cola = estado.cola
    _parche(datos, musica_ventana.wx, "CallAfter", lambda *a, **k: None)
    _parche(datos, musica_ventana, "anunciar", mock.Mock())
    return musica_ventana.VentanaMusica(None, control)


def _obs(datos, sin_conexion=True):
    from guyrapu.ui import obs_ventana, operaciones_obs
    from tests.test_gui_transmision import GestorFalso, PrincipalFalsa

    sembrar_grabaciones(datos)
    _parche(datos, operaciones_obs, "avisar", mock.Mock())
    _parche(datos, obs_ventana.OperacionesObs, "en_hilo",
            lambda self, *a, **k: sin_conexion and self.fallo("OBS no está disponible."))
    _parche(datos, obs_ventana.wx, "CallAfter", lambda *a, **k: None)
    return obs_ventana.VentanaObs(None, PrincipalFalsa(), gestor=GestorFalso(fallo=sin_conexion))


def _ia(datos, con_datos=True):
    from guyrapu.ui import ia_ventana

    _parche(datos, ia_ventana.diagnostico, "crear_hilo", mock.Mock())
    _parche(datos, ia_ventana.wx, "CallAfter", lambda *a, **k: None)
    ventana = ia_ventana.VentanaIA(None)
    if not con_datos:
        return ventana
    charla = ventana._charla
    charla.agregar_captura(b"jpg-falso", "OBS", "20:15")
    charla.confirmar("¿Qué se ve en la escena?",
                     "Se ve una cámara en el centro y un cartel.")
    charla.confirmar(
        "¿Qué dice el cartel?",
        "El cartel dice «Guyrapu» en letras grandes.\n\n"
        "Alrededor hay un borde claro.\n\n"
        "Abajo a la derecha se ve la hora.")
    ventana._rehacer_lista()
    return ventana


def _descargas(datos):
    from guyrapu.downloads import descargas
    from guyrapu.ui import (descargas_acciones, descargas_buscador, descargas_listas, gui_descargas)

    historial = [
        {"id": "completa", "nombre": "Cierre.mp4",
         "fecha": "2026-12-20T18:00:00", "estado": "completado"},
        {"id": "mala", "nombre": "Error.mp4", "fecha": "2026-12-19T16:30:00",
         "estado": "error", "mensaje": "sin espacio en el disco"}]
    for modulo, nombre, valor in (
            (descargas_listas.historial_descargas, "cargar", historial),
            (descargas_buscador.busquedas_recientes, "cargar", [])):
        _parche(datos, modulo, nombre, return_value=list(valor))
    for modulo in (descargas_listas.historial_descargas,
                   descargas_acciones.historial_descargas,
                   descargas_buscador.busquedas_recientes):
        datos.pila.enter_context(mock.patch.object(modulo, "guardar"))
    _parche(datos, gui_descargas.wx, "CallAfter", lambda *a, **k: None)
    descargas.reiniciar_gestor()
    datos.pila.callback(descargas.reiniciar_gestor)
    datos.pila.callback(setattr, gui_descargas, "_dialogo_activo", None)
    for item in (
            descargas.ItemDescarga(
                "en-curso", "https://x/1", "video", estado="descargando",
                progreso=42.0, velocidad=870400, eta=125, nombre="Documental.mp4"),
            descargas.ItemDescarga("en-espera", "https://x/2", "video", nombre="Charla.mp4"),
            descargas.ItemDescarga("en-espera-2", "https://x/3", "video", nombre="Música.mp4")):
        descargas.gestor()._items[item.id] = item
        descargas.gestor()._orden.append(item.id)
    return gui_descargas.GestorDescargasDialog(None)


def _entradas_historial():
    entradas = []
    for plataforma, prefijo in (("youtube", "yt"), ("tiktok", "tk")):
        for numero in range(1, 5):
            entradas.append({
                "plataforma": plataforma,
                "clave": f"{prefijo}-{numero}",
                "url": f"https://ejemplo.invalid/{prefijo}/{numero}",
                "titulo": ("Directo de prueba" if numero == 1
                           else f"Vídeo {numero}"),
                "canal": f"Canal {prefijo.upper()} {numero}",
                "fecha": f"2026-08-{20 + numero:02d}T12:00:00",
                "directo": numero == 1,
            })
    return entradas


def _historial(datos):
    from guyrapu.core import historial
    from guyrapu.ui import gui_historial

    ruta = datos.carpeta / "historial.json"
    historial.guardar(ruta, _entradas_historial())
    _parche(datos, gui_historial.wx, "CallAfter", lambda *a, **k: None)
    return gui_historial.HistorialDialog(None, ruta, mock.Mock())


def _voces(datos, paquetes=(), instalados=(), fallo=None):
    from guyrapu.ui import voces_ventana
    from tests.test_voces_ventana import _Instalados, _catalogo, HiloInmediato

    if fallo is None:
        pedir = mock.Mock(return_value=_catalogo(*paquetes))
    else:
        def pedir(_url):
            raise fallo
    parches = (
        (voces_ventana.paquetes_instalacion, "instalados",
         _Instalados(instalados)),
        (voces_ventana.red, "pedir_texto", pedir),
        (voces_ventana.diagnostico, "crear_hilo", HiloInmediato),
    )
    for objeto, nombre, nuevo in parches:
        datos.pila.enter_context(mock.patch.object(objeto, nombre, nuevo))
    _parche(datos, voces_ventana.voces_disponibles, "idioma_actual", return_value="es")
    _parche(datos, voces_ventana.wx, "CallAfter", lambda funcion, *a, **k: funcion(*a, **k))
    for objeto, nombre in ((voces_ventana.confirmar, "avisar"),
                           (voces_ventana._snd, "reproducir"),
                           (voces_ventana, "anunciar")):
        datos.pila.enter_context(mock.patch.object(objeto, nombre, mock.Mock()))
    return voces_ventana.VentanaVoces(None, al_usar=lambda _m, _v: "")


def _voces_con_paquetes(datos):
    from tests.test_voces_ventana import _paquete, _voz

    fon = _paquete("phonon-es", "phonon", "Phonon español", "es",
                   [_voz("Noa", "es-ES", "female"),
                    _voz("Marc", "es-ES", "male"),
                    _voz("Lia", "es-ES", "female")])
    instalada = _paquete("piper-ana", "piper", "Piper Ana", "es-ES",
                         [_voz("Ana", "es-ES", "female")])
    ficha_ana = dict(instalada, instalado="2026-11-14T12:00:00-03:00")
    viejo = _paquete("piper-bruno", "piper", "Piper Bruno", "es-ES",
                     [_voz("Bruno", "es-ES", "male")], version=1)
    nuevo = dict(viejo, version=2)
    ficha_bruno = dict(viejo, instalado="2026-11-14T12:00:00-03:00")
    no_comercial = dict(
        _paquete("piper-carla", "piper", "Piper Carla", "es-ES",
                 [_voz("Carla", "es-ES", "female")]),
        uso="no_comercial")
    return _voces(datos, paquetes=(fon, instalada, nuevo, no_comercial),
                  instalados=(ficha_ana, ficha_bruno))


def _voces_sin_conexion(datos):
    return _voces(datos, fallo=OSError("sin conexión"))


def _ensayo(datos):
    import wx
    from guyrapu.ui import ensayo_ventana

    frame = wx.Frame(None)
    datos.pila.callback(destruir, frame)
    frame._ensayo = True
    frame._conectado = False
    frame.chat_vivo = mock.Mock()
    frame._capa_video = mock.Mock()
    frame._reiniciar_datos_sesion = mock.Mock()
    frame._encuesta_en_vivo = mock.Mock()
    frame._preguntas_en_vivo = mock.Mock()
    return ensayo_ventana.VentanaEnsayo(frame)


_registrar("principal_desconectada", "VentanaPrincipal", "desconectada",
           lambda datos: _principal(datos))
_registrar("principal_con_chat", "VentanaPrincipal", "con_chat",
           lambda datos: _principal(datos, con_chat=True))
_registrar("preferencias", "PreferenciasDialog", "con_datos", _preferencias)
_registrar("interaccion", "VentanaInteraccion", "con_datos", _interaccion)
_registrar("musica", "VentanaMusica", "con_datos", _musica)
_registrar("musica_sonando", "VentanaMusica", "con_cancion",
           lambda datos: _musica(datos, 72000, True, "tema"))
_registrar("obs", "VentanaObs", "sin_obs", _obs)
_registrar("obs_conectando", "VentanaObs", "conectando", lambda datos: _obs(datos, False))
_registrar("ia", "VentanaIA", "con_datos", _ia)
_registrar("ia_vacia", "VentanaIA", "vacia",
           lambda datos: _ia(datos, con_datos=False))
_registrar("descargas", "GestorDescargasDialog", "con_datos", _descargas)
_registrar("historial", "HistorialDialog", "con_datos", _historial)
_registrar("voces", "VentanaVoces", "con_datos", _voces)
_registrar("voces_con_paquetes", "VentanaVoces", "con_paquetes",
           _voces_con_paquetes)
_registrar("voces_sin_conexion", "VentanaVoces", "sin_conexion",
           _voces_sin_conexion)
_registrar("ensayo", "VentanaEnsayo", "con_datos", _ensayo)

MUESTRAS.extend(MUESTRAS_CHAT)
MUESTRAS.extend(MUESTRAS_MENSAJES)
MUESTRAS.extend(MUESTRAS_CUADROS)
MUESTRAS.extend(MUESTRAS_OBS)
MUESTRAS.extend(MUESTRAS_PEDIDOS)
MUESTRAS.extend(MUESTRAS_RESTREAM)
MUESTRAS.extend(galeria_muestras_buscar.MUESTRAS + galeria_muestras_varios.MUESTRAS)

# Las bases de las que cuelgan otros cuadros y la ventana que no se puede
# armar fuera de la app sin tocar guyrapu/. El motivo nunca puede quedar vacío.
_SIN_MUESTRA_TEXTO = {
    "CuadroEdicion": "base abstracta",
    "PantallaCompleta": "ocupa la pantalla entera: llama a ShowFullScreen al "
                        "construirse y sin un reproductor real solo muestra "
                        "un control de vídeo vacío",
}
for _clase, _motivo in _SIN_MUESTRA_TEXTO.items():
    _sin_muestra(_clase, _motivo)

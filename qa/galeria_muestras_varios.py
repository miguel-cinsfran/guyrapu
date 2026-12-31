# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Muestras de los cuadros sueltos, armadas como en sus pruebas.

Cada `armar(datos)` devuelve el cuadro ya construido, con datos de ejemplo
y sin red. Los dobles y el aislamiento de archivos los pone quien llama.
"""

from __future__ import annotations

from unittest import mock

import galeria_muestras_mcp

MUESTRAS = []


def _registrar(nombre, clase, variante, armar):
    MUESTRAS.append((nombre, clase, variante, armar))


PUNTOS_DE_NOVEDADES = "\n".join((
    "- Corrige la lectura del chat de YouTube.",
    "- Mejora la voz y sus pausas.",
    "- Suma atajos para la cola.",
    "- Arregla la descarga de yt-dlp.",
    "- Recuerda el tamaño de la letra del chat.",
    "- Evita un cierre inesperado al salir.",
))


def _actualizacion(datos, estado=None, progreso=100, ofrecer=True):
    from guyrapu.ui import gui_actualizacion

    cuadro = gui_actualizacion.DialogoActualizacion(
        None, "Hay una versión nueva")
    cuadro.estado(estado or "Hay una versión nueva, la 1.2.3. La instalada "
                  "es la 1.1.0. La descarga pesa 12 MB.")
    cuadro.notas(PUNTOS_DE_NOVEDADES)
    cuadro.progreso(progreso)
    if ofrecer:
        cuadro.ofrecer_accion("&Descargar e instalar", lambda: None)
    return cuadro


def _actualizacion_bajando(datos):
    return _actualizacion(
        datos, "Descargando la versión 1.2.3: 42 por ciento.", 42, False)


def _agregar_captura(datos):
    from guyrapu.ui import ia_agregar_captura as agregar
    from tests.test_ia_agregar_captura import ClienteDoble

    def hilo_directo(target, _nombre, **_opciones):
        target()
        return mock.Mock()

    datos.pila.enter_context(mock.patch.object(
        agregar.diagnostico, "crear_hilo", side_effect=hilo_directo))
    datos.pila.enter_context(mock.patch.object(
        agregar.wx, "CallAfter",
        side_effect=lambda funcion, *a, **k: funcion(*a, **k)))
    return agregar.DialogoAgregarCaptura(None, ClienteDoble())


def _elegir_destino(datos):
    from guyrapu.restream.perfiles import Perfil
    from guyrapu.ui import gui_elegir_destino as elegir

    datos.pila.enter_context(mock.patch.object(
        elegir.ganchos, "cargar_perfiles", return_value=[]))
    perfiles = [Perfil(nombre="Canal", canales=(1,), orientacion="vertical")]
    return elegir.DialogoElegirDestino(
        None, destino="YouTube", usuario="amigo", perfiles=perfiles)


def _editor_lista(datos):
    from guyrapu.music.modelo import Tema
    from guyrapu.ui import musica_editor_lista

    temas = (Tema("C:/Musica/rock.mp3", "Rock", artista="Ana"),
             Tema("C:/Musica/jazz.mp3", "Jazz", artista="Beto"))
    return musica_editor_lista.DialogoEditorLista(
        None, "Mía", temas, (temas[0],))


def _enlace(datos):
    from guyrapu.ui import musica_dialogo_enlace

    return musica_dialogo_enlace.DialogoEnlace(None)


def _estado(datos):
    from guyrapu.ui import dialogo_estado

    lineas = ["YouTube: 12 mensajes leídos", "TikTok: 4 mensajes leídos",
              "Superchats: 3"]
    return dialogo_estado.DialogoEstado(None, lineas)


def _informe_problema(datos):
    from guyrapu.ui import dialogo_informe_problema

    datos.pila.enter_context(mock.patch.object(
        dialogo_informe_problema.informe_problema, "leer",
        return_value="Guyrapu report\nVersion: 3.0.0-beta.10\n"
                     "Log (3 lines, 0 left out):\n"
                     "2026-12-04 09:00:00,000 INFO guyrapu.ui.gui: inicio"))
    cuadro = dialogo_informe_problema.DialogoInformeProblema(None)
    cuadro.campo_descripcion.SetValue(
        "Al abrir el chat del directo la lectura se detiene.")
    cuadro.campo_esperado.SetValue(
        "Que la lectura siga con los mensajes nuevos.")
    return cuadro


def _formato(datos):
    from guyrapu.downloads import formatos_reales
    from guyrapu.ui import elegir_formato

    opciones = [
        formatos_reales.OpcionFormato(
            etiqueta="1080p, MP4, 100 MB", selector="299+140",
            contenedor="mp4", tamano=100000000),
        formatos_reales.OpcionFormato(
            etiqueta="720p, MP4, 50 MB", selector="22+140",
            contenedor="mp4", tamano=50000000),
        formatos_reales.OpcionFormato(
            etiqueta="Solo audio, M4A, 128 kbps, 5 MB", selector="140",
            contenedor="m4a", tamano=5000000),
    ]
    return elegir_formato.DialogoFormato(None, opciones)


def _redactar(datos):
    from guyrapu.ui import gui_redactar

    cuadro = gui_redactar.DialogoRedactar(
        None, "Co&mentario:", 200, lambda texto: None)
    cuadro.panel.texto.SetValue("¡Bienvenido al directo!")
    return cuadro


def _buscar_opcion(_datos, texto=None):
    from guyrapu.ui import preferencias_buscar

    cuadro = preferencias_buscar.CuadroBuscarOpciones(None)
    if texto:
        cuadro.txt_buscar.ChangeValue(texto)
        cuadro._filtrar()
    return cuadro


_registrar("actualizacion", "DialogoActualizacion", "con_datos",
           _actualizacion)
_registrar("actualizacion_bajando", "DialogoActualizacion", "bajando",
           _actualizacion_bajando)
_registrar("agregar_captura", "DialogoAgregarCaptura", "con_datos",
           _agregar_captura)
_registrar("elegir_destino", "DialogoElegirDestino", "con_datos",
           _elegir_destino)
_registrar("editor_lista", "DialogoEditorLista", "con_datos", _editor_lista)
_registrar("enlace", "DialogoEnlace", "con_datos", _enlace)
_registrar("estado", "DialogoEstado", "con_datos", _estado)
_registrar("informe_problema", "DialogoInformeProblema", "con_datos",
           _informe_problema)
_registrar("formato", "DialogoFormato", "con_datos", _formato)
_registrar("redactar", "DialogoRedactar", "con_datos", _redactar)


def _instalar_obs(datos):
    import wx

    from galeria_muestras_chat import destruir
    from guyrapu.obs import obs_lanzador
    from guyrapu.ui import instalar_obs

    datos.pila.enter_context(mock.patch.object(
        obs_lanzador, "ruta_obs", return_value=""))
    marco = wx.Frame(None)
    datos.pila.callback(destruir, marco)
    instalar_obs.abrir(marco, empezar=False)
    return marco._ventana_instalar_obs


def _dobles_equipo(datos, paso_id=None):
    datos.pila.enter_context(mock.patch(
        "guyrapu.obs.dispositivo_windows.microfono_predeterminado",
        return_value="Micrófono (Realtek High Definition Audio)"))
    datos.pila.enter_context(mock.patch(
        "guyrapu.obs.permiso_windows.frase", return_value=""))
    if paso_id == "voz":
        _dobles_voz(datos)


def _config_de_paso(paso_id, transmitir=None):
    from guyrapu.core import config

    texto = config._CONFIG_FALLBACK
    if transmitir is None:
        transmitir = paso_id in ("lectura", "chat_video", "obs", "equipo")
    if transmitir:
        texto = texto.replace(
            "asistente_uso =", "asistente_uso = transmitir", 1)
    if paso_id in ("lectura", "aspecto", "chat_video", "obs", "equipo"):
        texto = texto.replace(
            "asistente_camino =", "asistente_camino = paso", 1)
    return texto


def _configuracion_de_muestra(voz):
    from guyrapu.voice import proveedores

    configuracion = {
        "motor": proveedores.PREDETERMINADO, "voz": "Voz de prueba",
        "velocidad_voz": 50, "volumen": 1.0, "tono": 50,
        "formato_prefijo": "nombre_mensaje", "limpiar_emojis": True,
        "eliminar_urls": True, "guy_sonidos": "todo",
        "sonido_inicio": True, "guy_mostrar": True,
        "tamanio_fuente_chat": 12, "preparacion": "hecha",
        "lectura_atajos_globales": False,
    }
    if voz is not None:
        configuracion["voz"] = voz
    return configuracion


def _marco_de_muestra(configuracion):
    from types import SimpleNamespace

    from guyrapu.core import atajos

    por_defecto = atajos.parsear_atajos({})

    def _accel(accion):
        atajo = por_defecto.get(accion)
        return ("\t" + atajo.texto.upper()) if atajo else ""

    return SimpleNamespace(_config=configuracion, txt_url=mock.Mock(),
                           _accel=_accel)


def _preparar_paso(datos, paso_id, transmitir=None, voz=None, idioma=None):
    from guyrapu.capture import tiktok_sesion
    from guyrapu.ui import preparar_ventana
    from guyrapu.voice import motores
    from guyrapu.youtube import credenciales

    if idioma == "en":
        from tests.dobles import en_ingles

        datos.pila.enter_context(en_ingles())
    texto_config = _config_de_paso(paso_id, transmitir)
    (datos.carpeta / "config.ini").write_text(texto_config,
                                              encoding="utf-8")
    configuracion = _configuracion_de_muestra(voz)
    marco = _marco_de_muestra(configuracion)
    datos.pila.enter_context(mock.patch.object(
        motores, "listar_voces", return_value=["Voz de prueba", "Otra voz"]))
    datos.pila.enter_context(mock.patch.object(
        preparar_ventana, "anunciar", mock.Mock()))
    datos.pila.enter_context(mock.patch.object(
        credenciales, "hay_sesion", return_value=False))
    datos.pila.enter_context(mock.patch.object(
        tiktok_sesion, "hay_sesion", return_value=False))
    datos.pila.enter_context(mock.patch.object(
        tiktok_sesion, "usuario", return_value=""))
    datos.pila.enter_context(mock.patch(
        "guyrapu.obs.obs_lanzador.ruta_obs", return_value=""))
    _dobles_equipo(datos, paso_id)
    if paso_id == "ia":
        galeria_muestras_mcp.dobles_mcp(datos)
    else:
        galeria_muestras_mcp.sin_aplicaciones(datos)
    datos.pila.enter_context(mock.patch(
        "guyrapu.ui.gui_aplicar_preferencias.leer_ajuste",
        side_effect=lambda _frame, entrada: configuracion.get(
            entrada.en_memoria, "")))
    ventana = preparar_ventana.VentanaPreparar(None, marco)
    indice = next(i for i, paso in enumerate(ventana.pasos)
                  if paso.id == paso_id)
    if indice:
        ventana._mostrar_paso(indice)
    return ventana


def _dobles_voz(datos):
    from guyrapu.core import naturales_windows, paquetes_instalacion
    from guyrapu.voice.proveedores import phonon

    datos.pila.enter_context(mock.patch.object(
        paquetes_instalacion, "instalados", return_value=[]))
    datos.pila.enter_context(mock.patch.object(
        naturales_windows, "listar", return_value=[]))
    datos.pila.enter_context(mock.patch.object(
        phonon, "_admite_avx2", lambda: True))


_registrar("instalar_obs", "DialogoActualizacion", "pregunta_inicial",
           _instalar_obs)
_registrar("preparar_voz", "VentanaPreparar", "paso_voz",
           lambda datos: _preparar_paso(datos, "voz"))
_registrar("preparar_lectura", "VentanaPreparar", "paso_lectura",
           lambda datos: _preparar_paso(datos, "lectura"))
_registrar("preparar_aspecto", "VentanaPreparar", "paso_aspecto",
           lambda datos: _preparar_paso(datos, "aspecto"))
_registrar("preparar_chat_video", "VentanaPreparar", "paso_chat_video",
           lambda datos: _preparar_paso(datos, "chat_video"))
_registrar("preparar_obs", "VentanaPreparar", "paso_obs",
           lambda datos: _preparar_paso(datos, "obs"))
_registrar("preparar_equipo", "VentanaPreparar", "paso_equipo",
           lambda datos: _preparar_paso(datos, "equipo"))
_registrar("preparar_ia", "VentanaPreparar", "paso_ia",
           lambda datos: _preparar_paso(datos, "ia"))
_registrar("preparar_uso", "VentanaPreparar", "paso_uso",
           lambda datos: _preparar_paso(datos, "uso"))
_registrar("preparar_cuentas", "VentanaPreparar", "paso_cuentas",
           lambda datos: _preparar_paso(datos, "cuentas"))
_registrar("preparar_final", "VentanaPreparar", "paso_final",
           lambda datos: _preparar_paso(datos, "final"))


def _con_aviso(datos, nombre, texto, error=False):
    import wx

    import galeria_muestras
    from guyrapu.ui import aviso_visible
    from guyrapu.ui.skin import movimiento

    ventana = getattr(galeria_muestras, nombre)(datos)
    ventana.ShowWithoutActivating()
    wx.Yield()
    with mock.patch.object(movimiento, "activo", return_value=False):
        aviso_visible.mostrar(texto, error)
    wx.Yield()
    return ventana


def _avisos_recientes(datos, registros):
    from datetime import datetime

    from guyrapu.core import avisos_recientes
    from guyrapu.ui import avisos_ventana

    avisos_recientes.limpiar()
    for texto, hora, error in registros:
        avisos_recientes.registrar(
            texto, error, ahora=datetime(2026, 12, 31, *hora))
    return avisos_ventana.VentanaAvisos(None)


_registrar("avisos_recientes", "VentanaAvisos", "con_avisos",
           lambda datos: _avisos_recientes(datos, (
               ("Transmisión iniciada", (20, 15, 3), False),
               ("Perfil guardado", (20, 16, 7), False),
               ("No se pudo activar el chat en el vídeo", (20, 17, 12),
                False))))
_registrar("avisos_recientes_error", "VentanaAvisos", "con_error",
           lambda datos: _avisos_recientes(datos, (
               ("No se pudo activar el chat en el vídeo", (20, 17, 12), True),
               ("Transmisión iniciada", (20, 15, 3), False))))
_registrar("avisos_recientes_vacio", "VentanaAvisos", "vacia",
           lambda datos: _avisos_recientes(datos, ()))
_registrar("principal_aviso", "VentanaPrincipal", "con_aviso",
           lambda datos: _con_aviso(datos, "_principal", "Perfil guardado"))
_registrar("principal_aviso_error", "VentanaPrincipal", "con_aviso_error",
           lambda datos: _con_aviso(
               datos, "_principal", "No se pudo activar el chat en el vídeo",
               True))
_registrar("obs_aviso", "VentanaObs", "con_aviso",
           lambda datos: _con_aviso(
               datos, "_obs", "OBS volvió a responder."))
_registrar("obs_aviso_error", "VentanaObs", "con_aviso_error",
           lambda datos: _con_aviso(datos, "_obs", "OBS no responde.", True))
_registrar("preparar_final_con_faltas", "VentanaPreparar",
           "paso_final_con_faltas",
           lambda datos: _preparar_paso(
               datos, "final", transmitir=True, voz=""))
_registrar("preparar_lectura_en", "VentanaPreparar", "paso_lectura_en",
           lambda datos: _preparar_paso(datos, "lectura", idioma="en"))
_registrar("preparar_obs_en", "VentanaPreparar", "paso_obs_en",
           lambda datos: _preparar_paso(datos, "obs", idioma="en"))
_registrar("preparar_ia_en", "VentanaPreparar", "paso_ia_en",
           lambda datos: _preparar_paso(datos, "ia", idioma="en"))
_registrar("preparar_final_en", "VentanaPreparar", "paso_final_en",
           lambda datos: _preparar_paso(datos, "final", idioma="en"))
_registrar("preparar_final_con_faltas_en", "VentanaPreparar",
           "paso_final_con_faltas_en",
           lambda datos: _preparar_paso(
               datos, "final", transmitir=True, voz="", idioma="en"))
_registrar("buscar_opcion_vacio", "CuadroBuscarOpciones", "vacio",
           _buscar_opcion)
_registrar("buscar_opcion_resultados", "CuadroBuscarOpciones",
           "con_resultados",
           lambda datos: _buscar_opcion(datos, "volumen de la voz"))
from galeria_muestras_asistente import MUESTRAS as MUESTRAS_ASISTENTE  # noqa: E402
MUESTRAS.extend(MUESTRAS_ASISTENTE)

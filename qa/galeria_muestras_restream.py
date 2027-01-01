# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Muestras de Restream y del directo de YouTube, armadas como en sus pruebas.

Cada `armar(datos)` devuelve el cuadro ya construido, con datos de ejemplo
y sin red. Los dobles y el aislamiento de archivos los pone quien llama.
"""

from __future__ import annotations

MUESTRAS = []


def _registrar(nombre, clase, variante, armar):
    MUESTRAS.append((nombre, clase, variante, armar))


def _meta_destino(datos):
    from guyrapu.restream.api import MetaCanal
    from guyrapu.ui import restream_dialogos_destino

    return restream_dialogos_destino.DialogoMetaDestino(
        None, MetaCanal("Charlas", "Charlas del sábado"))


def _destino_manual(datos):
    from guyrapu.ui import restream_dialogos_destino

    plataformas = {67: "TikTok", 5: "YouTube", 10: "Facebook"}
    return restream_dialogos_destino.DialogoDestinoManual(None, plataformas)


def _perfil_restream(datos):
    from guyrapu.restream.perfiles import Perfil
    from guyrapu.ui import restream_perfil

    perfil = Perfil(nombre="Canal", canales=(1, 2),
                    orientacion="horizontal", youtube=True,
                    chat="youtube", directo={})
    canales = [(1, "TikTok: uno"), (2, "YouTube: dos")]
    return restream_perfil.DialogoPerfilRestream(None, perfil, canales, [])


def _directo_youtube(datos):
    from guyrapu.ui import gui_directo_youtube

    return gui_directo_youtube.DialogoDirectoYoutube(
        None, titulo="El directo del sábado",
        descripcion="Charlas con la comunidad",
        categoria="999", etiquetas="música, charlas")


def _restream_sin_cuenta(datos):
    from unittest import mock

    from guyrapu.ui import restream_ventana

    class CuentaFalsa:
        def conectada(self):
            return False

    datos.pila.enter_context(mock.patch.object(
        restream_ventana.wx, "CallAfter", lambda *a, **k: None))
    return restream_ventana.VentanaRestream(
        None, CuentaFalsa(), lambda: [("1", "Canal")],
        datos.carpeta / "perfiles.json", id_canal=lambda: "")


def _datos_restream():
    from datetime import datetime, timezone

    from guyrapu.restream import eventos
    from guyrapu.restream.api import Canal
    from guyrapu.restream.perfiles import Perfil

    def segundos(mes, dia, hora, minuto):
        return datetime(2026, mes, dia, hora, minuto,
                        tzinfo=timezone.utc).timestamp()

    destinos = [
        Canal(1, 67, "TikTok", "uno", "", True),
        Canal(2, 5, "YouTube", "dos", "", False),
        Canal(3, 10, "Facebook", "Canal de nombre bastante largo", "", True),
    ]
    eventos = [
        eventos.Evento(
            "evento-1", "upcoming", "Charla del sábado", "",
            segundos(11, 5, 20, 30), None, None, ()),
        eventos.Evento(
            "evento-2", "upcoming", "Repaso de la semana", "",
            segundos(11, 8, 18, 0), None, None, ()),
        eventos.Evento(
            "evento-3", "upcoming", "Directo sin programar todavía", "",
            None, None, None, ()),
    ]
    perfiles = [
        Perfil(nombre="Canal", canales=(1, 2, 3), orientacion="horizontal",
               youtube=True, chat="youtube", directo={}),
        Perfil(nombre="Sin destinos", canales=(), orientacion="vertical",
               youtube=False, chat="", directo={}),
        Perfil(nombre="Falta uno", canales=(1, 99), orientacion="ambas",
               youtube=False, chat="", directo={}),
    ]
    return destinos, eventos, perfiles


def _restream_con_cuenta(datos):
    from unittest import mock

    from guyrapu.restream import eventos as eventos_restream, perfiles
    from guyrapu.ui import restream_ventana

    destinos, lista_eventos, lista_perfiles = _datos_restream()
    ruta = datos.carpeta / "perfiles_restream.json"
    perfiles.guardar(ruta, lista_perfiles)

    class CuentaFalsa:
        def conectada(self):
            return True

    datos.pila.enter_context(mock.patch.object(
        restream_ventana.wx, "CallAfter", lambda *a, **k: None))
    ventana = restream_ventana.VentanaRestream(
        None, CuentaFalsa(), lambda: list(destinos), ruta,
        destinos=lambda: list(destinos),
        eventos=lambda tipo: list(lista_eventos),
        id_canal=lambda: "")
    ventana._destinos_listos(destinos, False, "")
    ventana._pagina_eventos._eventos_listos(
        lista_eventos, eventos_restream.TIPO_PROXIMOS)
    ventana._pagina_eventos.lista.SetSelection(0)
    ventana._pagina_eventos._mostrar_detalle(lista_eventos[0])
    return ventana


def _restream_conectando(datos):
    from unittest import mock

    from guyrapu.ui import restream_ventana

    class CuentaFalsa:
        def conectada(self):
            return False

    datos.pila.enter_context(mock.patch.object(
        restream_ventana.wx, "CallAfter", lambda *a, **k: None))
    ventana = restream_ventana.VentanaRestream(
        None, CuentaFalsa(), lambda: [],
        datos.carpeta / "perfiles.json", id_canal=lambda: "")
    ventana._trabajo_en_curso = True
    ventana._accion_en_curso = "conectar"
    ventana._actualizar_cuenta()
    return ventana


_registrar("meta_destino", "DialogoMetaDestino", "con_datos", _meta_destino)
_registrar("destino_manual", "DialogoDestinoManual", "con_datos",
           _destino_manual)
_registrar("perfil_restream", "DialogoPerfilRestream", "con_datos",
           _perfil_restream)
_registrar("directo_youtube", "DialogoDirectoYoutube", "con_datos",
           _directo_youtube)
_registrar("restream", "VentanaRestream", "sin_cuenta",
           _restream_sin_cuenta)
_registrar("restream_con_cuenta", "VentanaRestream", "con_cuenta",
           _restream_con_cuenta)
_registrar("restream_conectando", "VentanaRestream", "conectando",
           _restream_conectando)

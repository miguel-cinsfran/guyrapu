# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Conexión y desconexión de sesiones de captura."""

import logging
import time

from guyrapu.core import diagnostico
from guyrapu.core import plataformas
from guyrapu.voice import sound_player as _snd
from guyrapu.capture import mensajes_propios, tiktok_captura, tiktok_sesion
from guyrapu.capture.sonido_reconexion import SonidoReconexion
from guyrapu.obs import overlay_servidor
from guyrapu.obs.overlay_datos import (
    evento_de_mensaje, va_al_chat_en_el_video,
)

from guyrapu.capture.sesiones import RegistroSesiones
from guyrapu.core.config import TIPO_TEXTO
from guyrapu.core.idioma import _


logger = diagnostico.obtener_logger(__name__)


class _VistaNula:
    """Vista que no hace nada: sin vista la conexión no toca la interfaz."""

    activa = False
    conexion_propia = False
    sono_al_conectar = False

    def __getattr__(self, nombre):
        if nombre.startswith("_"):
            raise AttributeError(nombre)
        return lambda *args, **kwargs: False


class Conexiones:
    def __init__(self, cola, config, stats, parada_app, crear_hilo=None,
                 registro=None, vista=None):
        self._cola = cola
        self._config = config
        self._stats = stats
        self._parada_app = parada_app
        self._crear_hilo = crear_hilo or diagnostico.crear_hilo
        self._registro = registro or RegistroSesiones()
        self._vista = vista if vista is not None else _VistaNula()
        self._activo = False

    @property
    def registro(self):
        return self._registro

    @property
    def activo(self):
        return self._activo

    def conectar(self, url_raw):
        import main
        # ¿Es una URL de TikTok? Va por su propia rama de captura (fase 1:
        # chat + reproductor, sin comentarios ni moderación).
        usuario_tt = tiktok_captura.usuario_de_url(url_raw)
        if usuario_tt:
            self._conectar_tiktok(usuario_tt)
            return
        vid = main.extraer_video_id(url_raw)
        # Validar el formato ANTES de tocar la red: si no es un ID de 11
        # caracteres, es basura. Se rechaza al instante (sin esperas ni freeze).
        if not main._ID_RE.match(vid):
            self._vista.url_invalida()
            return
        sesion = self._registro.abrir()
        self._activo = True
        ps, gen = sesion.parada, sesion.gen

        def _on_msg(autor, mensaje, hora, tipo=TIPO_TEXTO, monto="", canal_id="", rol="", nivel=0):
            if not self._registro.vigente(gen):
                return  # mensaje de una sesión anterior: descartar
            self._difundir(autor, mensaje, plataformas.YOUTUBE, tipo, monto)
            self._vista.agregar_mensaje(
                autor, mensaje, hora, tipo, monto, canal_id,
                plataforma=plataformas.YOUTUBE, rol=rol, nivel=nivel)

        def _refrescar_directo():
            try:
                from guyrapu.youtube import credenciales
                from guyrapu.youtube import youtube_api
                if not (youtube_api.google_disponible() and
                        credenciales.hay_lectura()):
                    return
                if not self._registro.vigente(gen):
                    return
                cliente = youtube_api.ClienteYouTube(credenciales.efectivas())
                # La primera consulta va nada más conectar, para tener enseguida los
                # espectadores y la hora de inicio; las siguientes, cada minuto.
                while not ps.is_set():
                    if not self._registro.vigente(gen):
                        return
                    detalles = None
                    try:
                        detalles = cliente.detalles_directo(vid)
                    except Exception as exc:
                        logger.debug("actualizar detalles del directo: %s", exc)
                    if not self._registro.vigente(gen):
                        return
                    if detalles is not None:
                        self._vista.set_espectadores(detalles["espectadores"])
                        self._vista.set_inicio_directo(detalles["comienzo"])
                    ps.wait(60)
            except Exception as exc:
                logger.debug("actualizar detalles del directo: %s", exc)

        def _run():
            # Una sola descarga del watch para sacar título, tipo y metadatos.
            # sesion_activa: si se desconecta a mitad, no encadena más pasos
            # y el hilo Chat termina rápido (el cierre de la app lo espera).
            titulo, tipo, metadatos = main.obtener_info_video(
                vid, sesion_activa=lambda: self._registro.vigente(gen))
            # Si mientras buscábamos info se desconectó o se conectó a otro vídeo,
            # esta sesión ya no vale: no tocar la GUI (si no, pisaríamos la nueva).
            if not self._registro.vigente(gen):
                return
            self._vista.fallo_video(metadatos)
            if titulo:
                self._vista.set_titulo_si_existe(titulo)
            self._vista.set_tipo_video_si_existe(tipo, vid)
            self._vista.set_metadatos_si_existe(metadatos)
            # Registrar en el historial (canal desde los metadatos de yt-dlp).
            # directo=True si es un live: su id cambia cada vez y, terminado,
            # no reconecta (se marca en la lista del historial).
            self._vista.registrar_historial_si_existe(
                plataformas.YOUTUBE, vid, f"https://www.youtube.com/watch?v={vid}",
                titulo, (metadatos or {}).get("canal", ""),
                tipo == main.deteccion.LIVE)

            if main.deteccion.tiene_chat_en_vivo(tipo):
                # Directo (o tipo no determinado): capturamos el chat con pytchat.
                # Resolver el id del chat en vivo en paralelo (red opcional).
                self._crear_hilo(main._resolver_live_chat_id, "LiveChatId",
                                 args=(vid,)).start()
                if tipo == main.deteccion.LIVE:
                    self._crear_hilo(_refrescar_directo, "DetallesDirecto",
                                     daemon=True).start()
                main.captura_con_reconexion(
                    vid, self._cola, self._config, ps, self._stats,
                    on_message=_on_msg, on_estado=lambda t, x: self._estado_youtube(gen, t, x),
                    sesion_activa=lambda: self._registro.vigente(gen))
                # Solo refrescar la UI a «desconectado» si seguimos siendo la
                # sesión activa: un hilo viejo que termina tarde no debe apagar
                # el directo nuevo.
                if (self._registro.vigente(gen)
                        and not self._parada_app.is_set()):
                    self._vista.set_conectado_si_existe(False)
                    self._vista.set_titulo_si_existe("")
            else:
                # Vídeo subido o directo programado: no hay chat en vivo. No se
                # arranca pytchat; quedan disponibles comentarios y reproductor.
                # El sonido también va tras el guard: una sesión ya descartada
                # no debe sonar como si conectara.
                if (self._registro.vigente(gen)
                        and self._vista.set_conectado_si_existe(True)):
                    _snd.reproducir("conectado")

        self._crear_hilo(_run, "Chat").start()

    def _estado_youtube(self, gen, tipo_estado, texto):
        if not self._registro.vigente(gen):
            return  # estado de una sesión anterior: descartar
        if not self._vista.activa:
            return
        if tipo_estado == "conectado":
            # set_conectado ya anuncia un mensaje claro según el tipo; no
            # repetimos el texto genérico aquí.
            self._vista.set_conectado(True)
            return
        if tipo_estado in ("error_permanente", "error", "desconectado"):
            self._terminar()
            self._vista.set_conectado(False)
            self._vista.set_titulo("")
        # El resto de estados (conectando, reintentando, errores) se anuncian.
        self._vista.anunciar(texto)

    def _difundir(self, autor, mensaje, plataforma, tipo, monto):
        if va_al_chat_en_el_video(tipo):
            overlay_servidor.difundir(
                evento_de_mensaje(autor, mensaje, plataforma, monto or None))

    def _conectar_tiktok(self, usuario):
        """Rama TikTok: mismo esquema de sesión (ps + gen) que YouTube, con la
        captura de tiktok_captura y el pipeline común procesar_entrante."""
        import main
        offline_pasajero = self._vista.conexion_propia is True
        sesion = self._registro.abrir()
        self._activo = True
        ps, gen = sesion.parada, sesion.gen
        sonido = SonidoReconexion(self._vista.sono_al_conectar is True)

        def _on_msg(autor, mensaje, hora, tipo=main.TIPO_TEXTO, monto="",
                    canal_id="", rol="", nivel=0):
            if not self._registro.vigente(gen):
                return
            self._difundir(autor, mensaje, plataformas.TIKTOK, tipo, monto)
            self._vista.agregar_mensaje(
                autor, mensaje, hora, tipo, monto, canal_id,
                plataforma=plataformas.TIKTOK, rol=rol, nivel=nivel)

        def _on_evento(autor, mensaje, tipo, monto, canal_id):
            if not self._registro.vigente(gen):
                return
            logger.debug("TIKTOK_EVENTO tipo=%s monto=%s", tipo, monto)
            if tipo == TIPO_TEXTO and mensajes_propios.es_propio(
                    canal_id, mensaje, tiktok_sesion.identificador,
                    time.monotonic()):
                return
            main.procesar_entrante(
                autor, mensaje, tipo, monto, canal_id,
                self._cola, self._config, self._stats, on_message=_on_msg,
                sesion_activa=lambda: self._registro.vigente(gen),
                etiqueta_monto="Regalo", plataforma=plataformas.TIKTOK)

        def _on_estado(tipo_estado, texto):
            if not self._registro.vigente(gen):
                return
            if not self._vista.activa:
                return
            # Los sonidos van aquí (no en tiktok_captura, que queda sin wx ni
            # audio): mismo mapa de eventos que la captura de YouTube.
            if tipo_estado in ("conectando", "reintentando", "conectado",
                               "reconectado"):
                if tipo_estado == "reintentando":
                    self._stats.inc("reconexiones")
                if (evento := sonido.recibir(tipo_estado)):
                    _snd.reproducir(evento)
                if tipo_estado in ("conectado", "reconectado"):
                    self._vista.set_conectado(True)
                    return  # set_conectado ya anuncia el mensaje adecuado
            elif tipo_estado in ("error_permanente", "error"):
                _snd.reproducir("error")
                self._terminar()
                self._vista.set_conectado(False)
                self._vista.set_titulo("")
            elif tipo_estado in ("desconectado", "fin_directo"):
                # «fin_directo» cierra igual que «desconectado»: solo cambia
                # el sonido que reproduce set_conectado al desconectar.
                sonido_fin = ("fin_directo" if tipo_estado == "fin_directo"
                              else "desconectado")
                self._terminar()
                self._vista.set_conectado(False, sonido_fin)
                self._vista.set_titulo("")
            elif tipo_estado in ("directo_pausado", "directo_reanudado"):
                _snd.reproducir(tipo_estado)
            self._vista.anunciar(texto)

        def _on_info(meta):
            # Llega al conectar, con título, espectadores y la URL HLS del
            # directo (clave interna que consume el reproductor, no el panel).
            if not self._registro.vigente(gen):
                return
            if not self._vista.activa:
                return
            url_flujo = meta.pop("_url_flujo", "")
            # Traductores: título cuando el directo de TikTok no trae título. {usuario} es el usuario.
            titulo = (meta.get("titulo") or "").strip() or _("TikTok de @{usuario}").format(usuario=usuario)
            self._vista.set_titulo(titulo)
            self._vista.configurar_tiktok(usuario, url_flujo)
            self._vista.set_metadatos(meta)
            # Registrar en el historial (TikTok reconecta por @usuario/live).
            self._vista.registrar_historial(
                plataformas.TIKTOK, usuario, f"https://www.tiktok.com/@{usuario}/live",
                titulo, (meta.get("canal") or ""), True)

        def _on_espectadores(n, total=None):
            if not self._registro.vigente(gen):
                return
            self._vista.set_espectadores(n, total)

        def _run():
            tiktok_captura.capturar_con_reconexion(
                usuario, self._config, ps,
                on_evento=_on_evento, on_estado=_on_estado, on_info=_on_info,
                on_espectadores=_on_espectadores,
                offline_pasajero=offline_pasajero)
            # Igual que en YouTube: solo apagar la UI si seguimos siendo la
            # sesión activa (un hilo viejo no debe pisar el directo nuevo).
            if (self._registro.vigente(gen)
                    and not self._parada_app.is_set()):
                self._vista.set_conectado_si_existe(False)
                self._vista.set_titulo_si_existe("")

        self._crear_hilo(_run, "TikTok").start()

    def desconectar(self):
        self._terminar()
        self._registro.cerrar()

    def _terminar(self):
        self._activo = False
        from guyrapu.capture import chat_adicional
        chat_adicional.detener()

    def conectar_adicional(self, url):
        from guyrapu.capture import chat_adicional
        return chat_adicional.conectar(
            url, principal_activo=lambda: self._activo, cola=self._cola,
            config=self._config, stats=self._stats, parada=self._parada_app,
            crear_hilo=self._crear_hilo)

    def detener_adicional(self):
        from guyrapu.capture import chat_adicional
        chat_adicional.detener()

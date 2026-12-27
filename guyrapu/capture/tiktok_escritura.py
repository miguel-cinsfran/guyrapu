# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Publicar mensajes en el directo de TikTok y entender qué contesta."""

from __future__ import annotations

import collections
import json
import threading
import time
from concurrent.futures import Future
from enum import Enum

from guyrapu.core import diagnostico

logger = diagnostico.obtener_logger(__name__)

INTERVALO_ENTRE_ENVIOS = 0.9
_compartido = None
_bloqueo_compartido = threading.Lock()

_JS_SALA = (
    "async (usuario) => {"
    " const r = await fetch('/api-live/user/room/?"
    "aid=1988&app_name=tiktok_web&device_platform=web_pc&uniqueId='"
    " + encodeURIComponent(usuario) + '&sourceType=54',"
    " {credentials:'include'});"
    " return {status: r.status, body: await r.text()};"
    "}"
)
_BASE_JS = (
    "const tpl=performance.getEntriesByType('resource')"
    ".find(e=>e.name.includes('/webcast/feed/')).name;"
    "const base=p=>{const u=new URL(tpl);"
    "['X-Bogus','X-Gnarly','X-Dynosaur','msToken','channel_id','req_from',"
    "'search_keywords','max_time','related_live_tag','content_type',"
    "'need_room_count'].forEach(k=>u.searchParams.delete(k));"
    "u.pathname=p;return u};"
)
_JS_ENTRAR = (
    "async (sala) => {"
    + _BASE_JS +
    " const en=await fetch(base('/webcast/room/enter/'),{method:'POST',"
    "credentials:'include',headers:{'Content-Type':"
    "'application/x-www-form-urlencoded'},body:new URLSearchParams("
    "{room_id:sala,enter_source:'others-others'}).toString()});"
    " return {status: en.status, body: await en.text()};"
    "}"
)
_JS_MENSAJE = (
    "async (sala, texto) => {"
    + _BASE_JS +
    " const m={room_id:sala,content:texto,emotes_with_index:'',"
    "input_type:0,client_start_timestamp_millisecond:Date.now()};"
    " const u=base('/webcast/room/chat/');"
    " for(const k in m)u.searchParams.set(k,m[k]);"
    " const q=await fetch(u,{method:'POST',credentials:'include',headers:"
    "{'Content-Type':'application/json; charset=UTF-8'},"
    "body:JSON.stringify(m)});"
    " return {status: q.status, body: await q.text()};"
    "}"
)


class Motivo(str, Enum):
    """Cada forma en que puede fallar la escritura de un mensaje."""

    SIN_EDGE = "sin_edge"
    PERFIL_EN_USO = "perfil_en_uso"
    SIN_SESION = "sin_sesion"
    PAGINA_NO_CARGO = "pagina_no_cargo"
    NO_EN_DIRECTO = "no_en_directo"
    RECHAZADO = "rechazado"
    NO_CONFIRMO = "no_confirmo"


class ErrorEscritura(RuntimeError):
    """Fallo de escritura con su motivo y, si TikTok lo dio, su explicación."""

    def __init__(self, motivo, detalle=""):
        super().__init__(detalle or motivo.value)
        self.motivo = motivo
        self.detalle = detalle


_DESCARTAN = (Motivo.NO_CONFIRMO, Motivo.PAGINA_NO_CARGO)


def _detalle(datos):
    cuerpo = datos.get("data")
    if not isinstance(cuerpo, dict):
        return ""
    valor = cuerpo.get("prompts") or cuerpo.get("message") or ""
    return str(valor) if valor else ""


def interpretar(respuesta):
    """Lee la respuesta del mensaje; devuelve el id o lanza ErrorEscritura."""
    datos = _leer_cuerpo(respuesta)
    if datos is None:
        raise ErrorEscritura(Motivo.NO_CONFIRMO)
    codigo = datos.get("status_code")
    if codigo == 0:
        datos_msg = datos.get("data")
        if isinstance(datos_msg, dict) and datos_msg.get("msg_id_str"):
            return datos_msg["msg_id_str"]
        raise ErrorEscritura(Motivo.NO_CONFIRMO)
    if codigo is None:
        raise ErrorEscritura(Motivo.NO_CONFIRMO)
    raise ErrorEscritura(Motivo.RECHAZADO, _detalle(datos))


def _leer_cuerpo(respuesta):
    if not isinstance(respuesta, dict) or respuesta.get("status") != 200:
        return None
    cuerpo = respuesta.get("body")
    if not isinstance(cuerpo, str) or not cuerpo.strip():
        return None
    try:
        datos = json.loads(cuerpo)
    except (TypeError, ValueError):
        return None
    return datos if isinstance(datos, dict) else None


def _leer_sala(respuesta):
    datos = _leer_cuerpo(respuesta)
    if datos is None:
        raise ErrorEscritura(Motivo.PAGINA_NO_CARGO)
    cuerpo = datos.get("data")
    usuario = cuerpo.get("user") if isinstance(cuerpo, dict) else None
    sala = usuario.get("roomId") if isinstance(usuario, dict) else None
    directo = cuerpo.get("liveRoom") if isinstance(cuerpo, dict) else None
    estado = directo.get("status") if isinstance(directo, dict) else None
    if not sala or estado != 2:
        raise ErrorEscritura(Motivo.NO_EN_DIRECTO)
    return sala


def _leer_entrada(respuesta):
    datos = _leer_cuerpo(respuesta)
    if datos is None:
        raise ErrorEscritura(Motivo.PAGINA_NO_CARGO)
    codigo = datos.get("status_code")
    if codigo is None:
        raise ErrorEscritura(Motivo.PAGINA_NO_CARGO)
    if codigo != 0:
        raise ErrorEscritura(Motivo.RECHAZADO, _detalle(datos))


def _antes(funcion, *datos):
    try:
        return funcion(*datos)
    except Exception as error:
        raise ErrorEscritura(Motivo.PAGINA_NO_CARGO) from error


def _mirar_sesion(edge):
    if not _antes(edge.tiene_sesion):
        from guyrapu.capture import tiktok_sesion
        tiktok_sesion.olvidar_sesion()
        raise ErrorEscritura(Motivo.SIN_SESION)


def _enviar_en_edge(edge, usuario, texto, salas):
    _mirar_sesion(edge)
    sala = _leer_sala(_antes(edge.evaluar, _JS_SALA, usuario))
    if sala not in salas:
        _leer_entrada(_antes(edge.evaluar, _JS_ENTRAR, sala))
        salas.add(sala)
    try:
        respuesta = edge.evaluar(_JS_MENSAJE, sala, texto)
    except Exception as error:
        raise ErrorEscritura(Motivo.NO_CONFIRMO) from error
    logger.debug("TikTok publicó el mensaje")
    return interpretar(respuesta)


class EscritorTikTok:
    """Cola de envíos con un solo hilo dueño de Edge y su reposo."""

    def __init__(self, crear_edge, reloj, reposo=60):
        self._crear_edge = crear_edge
        self._reloj = reloj
        self._reposo = reposo
        self._cond = threading.Condition(threading.Lock())
        self._pendientes = collections.deque()
        self._hilo = None
        self._edge = None
        self._salas = set()
        self._ultimo_uso = None
        self._ultimo_inicio = None
        self._quiere_preparar = False
        self._pidiendo_cierre = False

    def _asegurar_hilo(self):
        if self._hilo is None or not self._hilo.is_alive():
            self._hilo = diagnostico.crear_hilo(
                self._trabajar, "TikTokEscritura")
            self._hilo.start()

    def preparar(self):
        """Pide abrir Edge sin bloquear y renueva el tiempo de reposo."""
        with self._cond:
            self._ultimo_uso = self._reloj()
            self._pidiendo_cierre = False
            if self._edge is None:
                self._quiere_preparar = True
            self._asegurar_hilo()
            self._cond.notify_all()

    def enviar(self, usuario, texto):
        """Encola un mensaje y devuelve el Future con su resultado o error."""
        futuro = Future()
        with self._cond:
            self._ultimo_uso = self._reloj()
            self._pidiendo_cierre = False
            self._pendientes.append((usuario, texto, futuro))
            self._asegurar_hilo()
            self._cond.notify_all()
        return futuro

    def cerrar(self):
        """Termina el hilo, cierra Edge y cancela los mensajes en espera."""
        with self._cond:
            self._pidiendo_cierre = True
            self._quiere_preparar = False
            while self._pendientes:
                self._pendientes.popleft()[2].cancel()
            self._cond.notify_all()
            hilo = self._hilo
        if hilo is not None and hilo is not threading.current_thread():
            hilo.join(timeout=25.0)

    def _espera(self, desde, plazo):
        if desde is None:
            return 0.0
        return max(0.0, desde + plazo - self._reloj())

    def _separar_edge(self):
        edge = self._edge
        self._edge = None
        self._salas = set()
        return edge

    def _tomar_pedido(self):
        while self._pendientes:
            usuario, texto, futuro = self._pendientes.popleft()
            if futuro.set_running_or_notify_cancel():
                self._ultimo_inicio = self._reloj()
                return ("enviar", (usuario, texto, futuro))
        return ("esperar", None)

    def _siguiente_accion(self):
        with self._cond:
            if self._pidiendo_cierre:
                if self._edge is None:
                    self._hilo = None
                    return None
                return ("cerrar", self._separar_edge())
            if self._edge is None:
                if self._pendientes or self._quiere_preparar:
                    con_pedido = bool(self._pendientes)
                    self._quiere_preparar = False
                    return ("abrir", con_pedido)
                self._hilo = None
                return None
            if self._pendientes:
                espera = self._espera(
                    self._ultimo_inicio, INTERVALO_ENTRE_ENVIOS)
                if espera > 0:
                    self._cond.wait(timeout=espera)
                    return ("esperar", None)
                return self._tomar_pedido()
            espera = self._espera(self._ultimo_uso, self._reposo)
            if espera > 0:
                self._cond.wait(timeout=espera)
                return ("esperar", None)
            return ("cerrar", self._separar_edge())

    def _trabajar(self):
        actual = None
        try:
            while True:
                accion = self._siguiente_accion()
                if accion is None:
                    return
                tipo, dato = accion
                actual = dato[2] if tipo == "enviar" else None
                if tipo == "abrir":
                    self._abrir_edge(dato)
                elif tipo == "cerrar":
                    self._cerrar_edge(dato)
                elif tipo == "enviar":
                    self._enviar_pendiente(dato)
                actual = None
        except Exception:
            logger.debug("el hilo de escritura de TikTok se detuvo")
            self._caer(actual)
        finally:
            with self._cond:
                if self._hilo is threading.current_thread():
                    self._hilo = None

    def _caer(self, actual=None):
        with self._cond:
            edge = self._separar_edge()
        self._cerrar_edge(edge)
        with self._cond:
            pendientes = list(self._pendientes)
            self._pendientes.clear()
            self._hilo = None
        error = ErrorEscritura(Motivo.PAGINA_NO_CARGO)
        futuros = [pedido[2] for pedido in pendientes]
        if actual is not None:
            futuros.append(actual)
        for futuro in futuros:
            if futuro.running() or futuro.set_running_or_notify_cancel():
                futuro.set_exception(error)

    def _abrir_edge(self, con_pedido):
        edge = None
        try:
            edge = self._crear_edge()
            edge.abrir()
            if edge.tiene_sesion():
                from guyrapu.capture import tiktok_sesion
                tiktok_sesion.marcar_sesion(
                    edge.usuario(), edge.identificador())
        except Exception as error:
            self._cerrar_edge(edge)
            motivo = error if isinstance(error, ErrorEscritura) else (
                ErrorEscritura(Motivo.PAGINA_NO_CARGO))
            with self._cond:
                self._quiere_preparar = False
                if con_pedido:
                    while self._pendientes:
                        pedido = self._pendientes.popleft()
                        if pedido[2].set_running_or_notify_cancel():
                            pedido[2].set_exception(motivo)
                            break
                self._ultimo_uso = self._reloj()
            return
        with self._cond:
            self._edge = edge
            self._salas = set()
            self._quiere_preparar = False
            self._ultimo_uso = self._reloj()

    def _cerrar_edge(self, edge):
        if edge is not None:
            try:
                edge.cerrar()
            except Exception:
                logger.debug("no se pudo cerrar el Edge de TikTok")
        with self._cond:
            self._ultimo_uso = self._reloj()

    def _enviar_pendiente(self, pedido):
        usuario, texto, futuro = pedido
        with self._cond:
            edge = self._edge
            salas = self._salas
        resultado = None
        error = None
        try:
            resultado = _enviar_en_edge(edge, usuario, texto, salas)
        except ErrorEscritura as exc:
            error = exc
        except Exception:
            error = ErrorEscritura(Motivo.PAGINA_NO_CARGO)
        descartar = None
        with self._cond:
            if error is not None and error.motivo in _DESCARTAN and self._edge is edge:
                descartar = self._separar_edge()
            self._ultimo_uso = self._reloj()
        if descartar is not None:
            self._cerrar_edge(descartar)
        if error is not None:
            futuro.set_exception(error)
        else:
            futuro.set_result(resultado)


def compartido():
    """El único EscritorTikTok de la aplicación, creado la primera vez."""
    global _compartido
    with _bloqueo_compartido:
        if _compartido is None:
            from guyrapu.capture.tiktok_edge import ORIGEN, EdgeInvisible
            from guyrapu.core import rutas_tiktok
            _compartido = EscritorTikTok(lambda: EdgeInvisible(
                rutas_tiktok.perfil(), ORIGEN), time.monotonic)
        return _compartido


def cerrar_compartido():
    """Cierra el EscritorTikTok compartido si ya existe, sin crearlo."""
    with _bloqueo_compartido:
        escritor = _compartido
    if escritor is not None:
        escritor.cerrar()

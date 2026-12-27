# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué comprueba cada caso del simulacro de envío a YouTube y TikTok.

Sin abrir ventanas ni Edge. Única razón para cambiar: qué se espera de cada
caso y cómo se lee lo anotado. El montaje vive en `simulacro_redes.py`.
"""

from __future__ import annotations

import json

from guyrapu.capture import redaccion, tiktok_textos
from guyrapu.capture.tiktok_escritura import ErrorEscritura, Motivo
from guyrapu.core import plataformas
from guyrapu.ui import envio_redes
from guyrapu.youtube import youtube_api

TEXTO_UNO = "Mensaje de prueba"
TEXTO_DOS = "Mensaje siguiente"
CUENTA = "cuenta_uno"
DIRECTO_AJENO = "otro_directo"
UID_PROPIO = "1001"
UID_AJENO = "2002"
DETALLE_RECHAZO = "No puedes escribir ahora"
ERROR_YOUTUBE = "falla de prueba YouTube"
REASON_TIKTOK = redaccion.motivo_chat(True, True, True, True, False, True)
OPCION_TIKTOK = redaccion.etiqueta_con_motivo(
    plataformas.nombre(plataformas.TIKTOK), REASON_TIKTOK)
RECHAZO = tiktok_textos.texto(
    ErrorEscritura(Motivo.RECHAZADO, DETALLE_RECHAZO))
NO_CONFIRMO = tiktok_textos.texto(ErrorEscritura(Motivo.NO_CONFIRMO))
ERROR_YT = youtube_api.mensaje_error_api(RuntimeError(ERROR_YOUTUBE))


def _confirmacion(*redes):
    return envio_redes._mensaje_resultado(list(redes), [])


def _aviso(*bien, fallo=None):
    fallos = [] if fallo is None else [fallo]
    return envio_redes._mensaje_resultado(list(bien), fallos)


CONFIRMACION_DOS = _confirmacion(
    plataformas.YOUTUBE, plataformas.TIKTOK)
CONFIRMA_YOUTUBE = _confirmacion(plataformas.YOUTUBE)
CONFIRMA_TIKTOK = _confirmacion(plataformas.TIKTOK)
AVISO_RECHAZO = _aviso(
    plataformas.YOUTUBE,
    fallo=(plataformas.TIKTOK,
           ErrorEscritura(Motivo.RECHAZADO, DETALLE_RECHAZO)))
AVISO_FALLO_YOUTUBE = _aviso(
    plataformas.TIKTOK,
    fallo=(plataformas.YOUTUBE, RuntimeError(ERROR_YOUTUBE)))
AVISO_NO_CONFIRMO = _aviso(
    plataformas.YOUTUBE,
    fallo=(plataformas.TIKTOK, ErrorEscritura(Motivo.NO_CONFIRMO)))
AVISO_CUENTA = " ".join((
    plataformas.nombre(plataformas.TIKTOK), CUENTA, DIRECTO_AJENO))

CASOS = (
    (1, "A las dos redes"),
    (2, "El mensaje propio no se repite"),
    (3, "TikTok rechaza"),
    (4, "YouTube falla"),
    (5, "TikTok no confirma"),
    (6, "La sesión de TikTok venció"),
    (7, "La cuenta de TikTok no es la del directo"),
    (8, "El directo de otro en TikTok"),
)
NOMBRES = dict(CASOS)


class Anotado:
    """Registro en orden de lo que la app anuncia y de lo que suena."""

    def __init__(self):
        self._oido = []

    def anunciar(self, texto, urgente=True):
        self._oido.append(("anuncio", str(texto)))

    def sonar(self, evento):
        self._oido.append(("sonido", str(evento)))

    def registros(self):
        return list(self._oido)

    def limpiar(self):
        self._oido.clear()


def leer_anotado(registros):
    """Convierte lo anotado en pares (clase, valor), en orden."""
    salida = []
    for registro in registros or ():
        if isinstance(registro, dict):
            clase = registro.get("clase", "")
            valor = registro.get("valor", "")
        else:
            clase, valor = registro
        salida.append((str(clase), str(valor)))
    return tuple(salida)


def leer_tiktok(pedidos_chat, pedidos_sala):
    """Textos que llegaron a TikTok y destino del último pedido de sala."""
    textos = []
    for pedido in pedidos_chat or ():
        try:
            datos = json.loads(pedido.get("cuerpo") or "{}")
        except ValueError:
            continue
        textos.append(str(datos.get("content", "")))
    if not pedidos_sala:
        return textos, ""
    consulta = (pedidos_sala[-1] or {}).get("consulta") or {}
    destino = (consulta.get("uniqueId") or [""])[0]
    return textos, str(destino)


def _anuncios(oido):
    return [valor for clase, valor in oido if clase == "anuncio"]


def _sonidos(oido):
    return [valor for clase, valor in oido if clase == "sonido"]


def _dicho(anuncios, fragmento):
    return any(fragmento in anuncio for anuncio in anuncios)


def _cuenta(anuncios, fragmento):
    return sum(1 for anuncio in anuncios if fragmento in anuncio)


def _exigir(errores, condicion, motivo):
    if not condicion:
        errores.append(motivo)


def _resultado(errores, detalle):
    if errores:
        return (False, ", ".join(errores))
    return (True, detalle)


def _foco_bien(datos, errores):
    _exigir(errores, bool(datos.get("foco")),
            "el foco no está en el cuadro de escribir")


def _cuadro_intro(datos, errores):
    cuadros = [c for c in datos.get("cuadros", ())
               if c.get("tecla") == "intro"]
    _exigir(errores, bool(cuadros),
            "no apareció un cuadro de error cerrado con Intro")


def _vuelta_bien(datos, texto, red, indice, errores):
    vuelta = datos.get("vuelta") or {}
    _exigir(errores, vuelta.get("cuadro") == texto,
            "el texto no volvió al cuadro")
    _exigir(errores, list(vuelta.get("redes") or ()) == [red],
            "el texto no volvió con el destino en " + red)
    _exigir(errores, vuelta.get("seleccion") == indice,
            "el cuadro Enviar a no quedó en la red esperada")


def _caso_1(datos):
    oido = leer_anotado(datos.get("oido"))
    anuncios = _anuncios(oido)
    errores = []
    _exigir(errores, datos.get("youtube") == [TEXTO_UNO],
            "YouTube no recibió el mensaje una vez")
    _exigir(errores, datos.get("tiktok") == [TEXTO_UNO],
            "TikTok no recibió el mensaje una vez")
    confirmaciones = [a for a in anuncios
                      if a in (CONFIRMACION_DOS, CONFIRMA_YOUTUBE,
                               CONFIRMA_TIKTOK)]
    _exigir(errores, confirmaciones == [CONFIRMACION_DOS],
            "hubo avisos de confirmación encontrados: "
            + repr(confirmaciones))
    _exigir(errores, _sonidos(oido).count("enviado") == 1,
            "el sonido de enviado no sonó una sola vez")
    _foco_bien(datos, errores)
    return _resultado(errores, "un Enter escribió en las dos redes")


def _caso_2(datos):
    errores = []
    _exigir(errores, datos.get("youtube") == [TEXTO_UNO],
            "YouTube no recibió el mensaje una vez")
    _exigir(errores, datos.get("tiktok") == [TEXTO_UNO],
            "TikTok no recibió el mensaje una vez")
    propios = [fila for fila in datos.get("lista_tras_propio", ())
               if TEXTO_UNO in fila]
    _exigir(errores, not propios,
            "el mensaje propio volvió a la lista del chat")
    ajenos = [fila for fila in datos.get("lista_tras_ajeno", ())
              if TEXTO_UNO in fila]
    _exigir(errores, len(ajenos) == 1,
            "el mismo texto de otra persona aparece " + str(len(ajenos))
            + " veces")
    _foco_bien(datos, errores)
    return _resultado(errores, "el propio no se repite y el ajeno sí aparece")


def _caso_3(datos):
    oido = leer_anotado(datos.get("oido"))
    anuncios = _anuncios(oido)
    errores = []
    _exigir(errores,
            datos.get("youtube") == [TEXTO_UNO, TEXTO_DOS],
            "YouTube debió recibir el primer mensaje y el siguiente")
    _exigir(errores,
            datos.get("tiktok") == [TEXTO_UNO, TEXTO_UNO, TEXTO_DOS],
            "TikTok debió recibir el rechazado, el reintento y el siguiente")
    _vuelta_bien(datos, TEXTO_UNO, "tiktok", 2, errores)
    _exigir(errores, _cuenta(anuncios, AVISO_RECHAZO) == 1,
            "el aviso no dice el motivo que dio TikTok")
    _exigir(errores, _dicho(anuncios, CONFIRMA_TIKTOK),
            "el reintento no confirmó que llegó a TikTok")
    _exigir(errores, _dicho(anuncios, CONFIRMACION_DOS),
            "el mensaje siguiente no confirmó las dos redes")
    _cuadro_intro(datos, errores)
    _foco_bien(datos, errores)
    return _resultado(errores, "TikTok rechazó y el reintento fue solo a TikTok")


def _caso_4(datos):
    oido = leer_anotado(datos.get("oido"))
    anuncios = _anuncios(oido)
    errores = []
    _exigir(errores,
            datos.get("youtube") == [TEXTO_UNO, TEXTO_UNO, TEXTO_DOS],
            "YouTube debió fallar, recibir el reintento y el siguiente")
    _exigir(errores,
            datos.get("tiktok") == [TEXTO_UNO, TEXTO_DOS],
            "TikTok debió recibir el primero y el siguiente sin el reintento")
    _vuelta_bien(datos, TEXTO_UNO, "youtube", 1, errores)
    _exigir(errores, _cuenta(anuncios, AVISO_FALLO_YOUTUBE) == 1,
            "el aviso no dice el motivo de YouTube")
    _exigir(errores, _dicho(anuncios, CONFIRMACION_DOS),
            "el mensaje siguiente no confirmó las dos redes")
    _cuadro_intro(datos, errores)
    _foco_bien(datos, errores)
    return _resultado(errores, "YouTube falló y el reintento fue solo a YouTube")


def _caso_5(datos):
    oido = leer_anotado(datos.get("oido"))
    anuncios = _anuncios(oido)
    errores = []
    _exigir(errores, datos.get("youtube") == [TEXTO_UNO],
            "YouTube no recibió el mensaje una vez")
    _exigir(errores, datos.get("tiktok") == [TEXTO_UNO],
            "TikTok no hizo un solo intento: se reenvió solo")
    _vuelta_bien(datos, TEXTO_UNO, "tiktok", 2, errores)
    _exigir(errores, _cuenta(anuncios, AVISO_NO_CONFIRMO) == 1,
            "el aviso no pide mirar el chat antes de volver a enviarlo")
    _cuadro_intro(datos, errores)
    _foco_bien(datos, errores)
    return _resultado(errores, "TikTok no confirmó y no se reenvió solo")


def _caso_6(datos):
    opciones = list(datos.get("opciones") or ())
    errores = []
    _exigir(errores, datos.get("youtube") == [TEXTO_UNO],
            "YouTube no recibió el mensaje una vez")
    _exigir(errores, not datos.get("tiktok"),
            "TikTok recibió un mensaje con la sesión vencida")
    _exigir(errores, OPCION_TIKTOK in opciones,
            "la opción TikTok no dice el motivo por el que no se puede")
    _exigir(errores, datos.get("motivo_tiktok") == REASON_TIKTOK,
            "al elegir TikTok el motivo no dice por qué no se puede")
    _foco_bien(datos, errores)
    return _resultado(errores, "con Todas salió por YouTube y TikTok dice por qué no")


def _indice_evento(oido, evento):
    for indice, actual in enumerate(oido):
        if actual == evento:
            return indice
    return -1


def _caso_7(datos):
    oido = leer_anotado(datos.get("oido"))
    anuncios = _anuncios(oido)
    errores = []
    _exigir(errores, datos.get("youtube") == [TEXTO_UNO],
            "YouTube no recibió el mensaje una vez")
    _exigir(errores, datos.get("tiktok") == [TEXTO_UNO],
            "TikTok no recibió el mensaje una vez")
    avisos = [a for a in anuncios
              if CUENTA in a and DIRECTO_AJENO in a
              and plataformas.nombre(plataformas.TIKTOK) in a]
    _exigir(errores, len(avisos) == 1,
            "el aviso de cuenta distinta no salió una vez")
    _exigir(errores, _sonidos(oido).count("aviso") == 1,
            "el sonido de aviso de cuenta no sonó una vez")
    aviso = oido.index(("anuncio", avisos[0])) if avisos else -1
    envio = _indice_evento(oido, ("anuncio", CONFIRMACION_DOS))
    _exigir(errores, 0 <= aviso < envio,
            "el aviso de cuenta no salió antes del primer mensaje")
    _foco_bien(datos, errores)
    return _resultado(errores, "avisó una vez la cuenta distinta y el mensaje salió")


def _caso_8(datos):
    errores = []
    _exigir(errores, not datos.get("envio_visible"),
            "apareció el cuadro Enviar a en un directo ajeno")
    _exigir(errores, list(datos.get("redes") or ()) == ["tiktok"],
            "el destino no era el directo de TikTok")
    _exigir(errores, not datos.get("youtube"),
            "con un directo de TikTok no debía escribir en YouTube")
    _exigir(errores, datos.get("tiktok") == [TEXTO_UNO],
            "TikTok no recibió el mensaje una vez")
    _exigir(errores, datos.get("tiktok_destino") == DIRECTO_AJENO,
            "el destino de TikTok no era el directo conectado")
    _foco_bien(datos, errores)
    return _resultado(errores, "sin Enviar a y el mensaje llegó al directo")


_EVALUADORES = {
    1: _caso_1, 2: _caso_2, 3: _caso_3, 4: _caso_4,
    5: _caso_5, 6: _caso_6, 7: _caso_7, 8: _caso_8,
}


def resultado_caso(numero, datos):
    """Juicio del caso: (bien, detalle), con el motivo si falló."""
    evaluador = _EVALUADORES.get(numero)
    if evaluador is None:
        return (False, "no existe el caso " + str(numero))
    return evaluador(datos or {})


def codigo_salida(resultados):
    """Cero solo si hay casos y todos dieron bien."""
    resultados = list(resultados)
    if not resultados:
        return 1
    return 0 if all(resultado[1] for resultado in resultados) else 1


def linea_caso(numero, bien, detalle):
    """Una línea de texto llano con el número, el resultado y el motivo."""
    nombre = NOMBRES.get(numero, "Caso " + str(numero))
    estado = "bien" if bien else "mal"
    return f"Caso {numero} ({nombre}): {estado} - {detalle}"

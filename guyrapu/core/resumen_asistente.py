# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El resumen del último paso del Asistente de configuración inicial, sin wx.

Recibe los datos ya leídos y devuelve el título, las faltas por filas y las
líneas en orden: las teclas, lo que se hará al terminar, lo elegido y dónde
se cambia.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from guyrapu.core.idioma import N_, _

TITULO_LISTO = N_("Todo listo")
TITULO_FALTA = N_("Falta poco")
GRUPO_TECLAS = N_("Teclas:")
AL_TERMINAR = N_("Al terminar:")
ELEGIDO = N_("Elegido:")

SIN_VOZ_FILA = N_("Sin voz")
SIN_SESION_FILA = N_("Sin sesión iniciada")
SIN_CONFIGURAR = N_("Sin configurar: {pasos}")
RESUELVE_PASOS = N_(
    "Se resuelve en Ayuda, Asistente de configuración inicial.")
SIN_VOZ_FALTA = N_(
    "No hay ninguna voz. Se resuelve en Preferencias, Voces.")
SIN_SESION_FALTA = N_(
    "Sin sesión iniciada en YouTube ni en TikTok. Se resuelve en "
    "Preferencias, YouTube y TikTok.")

MISMA_VENTANA = N_(
    "En la ventana principal están también Música, Descargas y los "
    "comentarios de los vídeos.")
TECLAS = (
    ("pausa", N_("pausar o reanudar la lectura")),
    ("silenciar_lectura", N_("silenciar la lectura")),
    ("anunciar_estado", N_("anunciar el estado")),
    ("region_siguiente", N_("pasar entre las partes de la ventana")),
    ("manual", N_("abrir el manual")),
)
TECLAS_FIJAS = {"region_siguiente": "F6", "manual": "F1"}
PLANTILLA_TECLA = N_("{tecla}: {accion}")

SIN_VOZ = N_("sin voz")
VOZ = N_("Voz: {voz}")
VELOCIDAD = N_("Velocidad: {velocidad}")
ANUNCIAR_NOMBRE = N_("Anunciar nombre de quien escribe: {valor}")
EMOJIS = N_("Omitir emojis en la lista y al leer: {valor}")
ENLACES = N_("Omitir enlaces al leer: {valor}")
TEMA = N_("Tema de sonido: {tema}")
GUY = N_("Guy suena por su cuenta de vez en cuando: {valor}")
PERMISO_IA = N_("Permitir que una aplicación de IA use Guyrapu: {valor}")
TRANSMITIR = N_("Transmitir desde este equipo: {valor}")
DISENO_CHAT = N_("Diseño del chat en el vídeo: {diseno}.")
SESION_AMBOS = N_("Sesión iniciada: YouTube y TikTok.")
SESION_YOUTUBE = N_("Sesión iniciada: YouTube.")
SESION_TIKTOK = N_("Sesión iniciada: TikTok.")
SIN_SESION = N_("Sin sesión iniciada en YouTube ni en TikTok.")

AL_TERMINAR_INSTALA = N_("Se instala OBS.")
AL_TERMINAR_PERFILES = N_("Se preparan los perfiles.")
AL_TERMINAR_AMBOS = N_("Se instala OBS y se preparan los perfiles.")
AL_TERMINAR_NADA = N_("No se prepara ningún perfil.")
AL_TERMINAR_EQUIPO = N_("Se agrega a OBS: {equipo}.")
MICROFONO = N_("micrófono")
CAMARA = N_("cámara")

CAMBIO = N_("Se cambia en Preferencias, Voces, Lectura y Guy.")
CAMBIO_IA = N_(
    "Se cambia en Preferencias, Voces, Lectura, Guy y Aplicaciones de IA.")


@dataclass(frozen=True)
class Datos:
    """Lo que el paso final ya leyó de la configuración y del equipo."""

    omitidos: tuple[str, ...] = ()
    omitidos_ids: tuple[str, ...] = ()
    voz: str = ""
    velocidad: object = ""
    dice_nombre: bool = False
    limpiar_emojis: bool = False
    eliminar_urls: bool = False
    tema: str = ""
    guy_todo: bool = False
    con_ia: bool = False
    mcp_activo: bool = False
    transmitir: bool = False
    diseno_chat: str = ""
    obs_omitido: bool = False
    equipo_omitido: bool = False
    obs_instalado: bool = False
    prepara_perfiles: bool = True
    microfono: bool = False
    camara: bool = False
    hay_youtube: bool = False
    hay_tiktok: bool = False
    teclas: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Resumen:
    """El título, las líneas y las filas de lo que falta del último paso."""

    titulo: str
    lineas: tuple[str, ...]
    faltas: tuple[tuple[str, str, str], ...] = ()


def _si_no(valor) -> str:
    return _("Sí") if valor else _("No")


def _faltas(datos: Datos) -> tuple[tuple[str, str, str], ...]:
    faltas = []
    con_fila = set()
    if not str(datos.voz or "").strip():
        faltas.append((_(SIN_VOZ_FILA), "voz", _("Voz")))
        con_fila.add("voz")
    if datos.transmitir and not (datos.hay_youtube or datos.hay_tiktok):
        faltas.append((_(SIN_SESION_FILA), "cuentas", _("Cuentas")))
        con_fila.add("cuentas")
    ids = datos.omitidos_ids
    restantes = [
        (ids[indice] if indice < len(ids) else "", nombre)
        for indice, nombre in enumerate(datos.omitidos)
        if (ids[indice] if indice < len(ids) else "") not in con_fila
    ]
    if restantes:
        pasos = ", ".join(nombre for _id, nombre in restantes)
        primero_id, primero = restantes[0]
        faltas.append((
            _(SIN_CONFIGURAR).format(pasos=pasos), primero_id, primero))
    return tuple(faltas)


def _teclas(datos: Datos) -> tuple[str, ...]:
    lineas = []
    for accion, etiqueta in TECLAS:
        tecla = TECLAS_FIJAS.get(accion) or str(
            datos.teclas.get(accion) or "")
        if not tecla:
            continue
        lineas.append(_(PLANTILLA_TECLA).format(
            tecla=tecla, accion=_(etiqueta)))
    return tuple(lineas)


def _al_terminar(datos: Datos) -> tuple[str, ...]:
    if not datos.transmitir:
        return ()
    lineas = []
    if not datos.obs_omitido:
        if not datos.obs_instalado and datos.prepara_perfiles:
            lineas.append(_(AL_TERMINAR_AMBOS))
        elif not datos.obs_instalado:
            lineas.append(_(AL_TERMINAR_INSTALA))
        elif datos.prepara_perfiles:
            lineas.append(_(AL_TERMINAR_PERFILES))
        else:
            lineas.append(_(AL_TERMINAR_NADA))
    if not datos.equipo_omitido and (datos.microfono or datos.camara):
        partes = []
        if datos.microfono:
            partes.append(_(MICROFONO))
        if datos.camara:
            partes.append(_(CAMARA))
        lineas.append(_(AL_TERMINAR_EQUIPO).format(
            equipo=_(" y ").join(partes)))
    return tuple(lineas)


def _sesion(datos: Datos) -> str:
    if datos.hay_youtube and datos.hay_tiktok:
        return _(SESION_AMBOS)
    if datos.hay_youtube:
        return _(SESION_YOUTUBE)
    if datos.hay_tiktok:
        return _(SESION_TIKTOK)
    return _(SIN_SESION)


def _elegido(datos: Datos) -> tuple[str, ...]:
    voz = str(datos.voz or "").strip() or _(SIN_VOZ)
    lineas = [
        _(VOZ).format(voz=voz),
        _(VELOCIDAD).format(velocidad=datos.velocidad),
        _(ANUNCIAR_NOMBRE).format(valor=_si_no(datos.dice_nombre)),
        _(EMOJIS).format(valor=_si_no(datos.limpiar_emojis)),
        _(ENLACES).format(valor=_si_no(datos.eliminar_urls)),
        _(TEMA).format(tema=datos.tema),
        _(GUY).format(valor=_si_no(datos.guy_todo)),
    ]
    if datos.con_ia:
        lineas.append(_(PERMISO_IA).format(
            valor=_si_no(datos.mcp_activo)))
    lineas.append(_(TRANSMITIR).format(valor=_si_no(datos.transmitir)))
    if datos.transmitir:
        lineas.append(_(DISENO_CHAT).format(diseno=datos.diseno_chat))
    lineas.append(_sesion(datos))
    return tuple(lineas)


def _con_grupos(grupos) -> tuple[str, ...]:
    lineas = []
    for nombre, contenido in grupos:
        if not contenido:
            continue
        if lineas:
            lineas.append("")
        if nombre:
            lineas.append(_(nombre))
        lineas.extend(contenido)
    return tuple(lineas)


def armar(datos: Datos) -> Resumen:
    """Devuelve el título, las líneas y las faltas del último paso."""
    faltas = _faltas(datos)
    cambio = _(CAMBIO_IA if datos.con_ia else CAMBIO)
    lineas = _con_grupos((
        (GRUPO_TECLAS, _teclas(datos)),
        (AL_TERMINAR, _al_terminar(datos)),
        (ELEGIDO, _elegido(datos)),
        (None, (cambio, _(MISMA_VENTANA))),
    ))
    titulo = _(TITULO_FALTA if faltas else TITULO_LISTO)
    return Resumen(titulo=titulo, lineas=lineas, faltas=faltas)

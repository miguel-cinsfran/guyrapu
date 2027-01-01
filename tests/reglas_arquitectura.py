# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Reglas de arquitectura declaradas como tabla.

Cada regla dice qué está prohibido, quién es su único dueño y qué archivos
quedan pendientes con su motivo. Los detectores de la mayoría de las
reglas y la revisión viven en tests/reglas_detectores.py.
"""

from __future__ import annotations

import ast
from collections.abc import Callable
from dataclasses import dataclass

from tests.reglas_controles import (
    detectar_cuadro_sin_escape,
    detectar_mnemonico,
    detectar_nombres_de_control,
    detectar_pestana_sin_anuncio,
    detectar_predeterminado,
)
from tests.reglas_diseno import (
    PENDIENTES_BORDES,
    PENDIENTES_COLORES,
    PENDIENTES_FUENTES,
    PENDIENTES_TAMANOS,
    PIEZAS,
    _ui,
    detectar_bordes,
    detectar_colores,
    detectar_colores_de_paleta,
    detectar_fuentes,
    detectar_tamanos,
)
from tests.reglas_detectores import (
    Hallazgo,
    _controles,
    _esperas,
    _interaccion,
    _menus_de_la_barra,
    _paquete,
    _todo,
    detectar_bibliotecas_voz,
    detectar_capas,
    detectar_controles,
    detectar_cuadros,
    detectar_dialogos_de_entrada,
    detectar_escape,
    detectar_esperas,
    detectar_interaccion,
    detectar_red,
    detectar_rotulos_de_menu,
)
from tests.reglas_plataformas import detectar_ids_de_plataforma
from tests.reglas_sonido import detectar_avisar, detectar_avisar_error
from guyrapu.obs import tipos_obs


@dataclass(frozen=True)
class Pendiente:
    cantidad: int
    motivo: str


@dataclass(frozen=True)
class Regla:
    id: str
    prohibido: str
    detectar: Callable[[str, ast.Module], list[Hallazgo]]
    pendientes: dict[str, Pendiente]
    duenos: tuple[str, ...] = ()
    ambito: Callable[[str], bool] = _todo


def _pendientes(motivo: str, casos: dict[str, int]) -> dict[str, Pendiente]:
    return {archivo: Pendiente(cantidad, motivo)
            for archivo, cantidad in casos.items()}


def _a_pendientes(casos: dict[str, tuple[int, str]]) -> dict[str, Pendiente]:
    return {archivo: Pendiente(cantidad, motivo)
            for archivo, (cantidad, motivo) in casos.items()}


def _importa_zipfile(nombre: str) -> bool:
    return nombre == "zipfile" or nombre.startswith("zipfile.")


def _modulo_traduccion_prohibido(nombre: str) -> bool:
    raices = ("wx", "guyrapu.ui", "guyrapu.capture")
    return any(nombre == raiz or nombre.startswith(raiz + ".")
               for raiz in raices)


def detectar_traduccion(archivo: str, arbol: ast.Module) -> list[Hallazgo]:
    hallazgos = []
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            hallazgos.extend(
                Hallazgo(archivo, nodo.lineno)
                for alias in nodo.names
                if _modulo_traduccion_prohibido(alias.name))
        elif (isinstance(nodo, ast.ImportFrom)
              and _modulo_traduccion_prohibido(nodo.module or "")):
            hallazgos.append(Hallazgo(archivo, nodo.lineno))
    return sorted(hallazgos, key=lambda hallazgo: hallazgo.linea)


_NOMBRES_LOCALES = ("phonon", "piper")


def detectar_nombres_de_motores_locales(archivo: str,
                                        arbol: ast.Module) -> list[Hallazgo]:
    """Los ids de los motores locales solo viven en su proveedor y fuente."""
    hallazgos = [
        Hallazgo(archivo, nodo.lineno)
        for nodo in ast.walk(arbol)
        if isinstance(nodo, ast.Constant) and nodo.value in _NOMBRES_LOCALES
    ]
    return sorted(hallazgos, key=lambda hallazgo: hallazgo.linea)


_LITERALES_DE_FABRICA = ("sapi", "gemini")


def detectar_literales_de_fabrica(archivo: str,
                                  arbol: ast.Module) -> list[Hallazgo]:
    """El motor y el proveedor de fábrica solo son literales en sus dueños."""
    hallazgos = [
        Hallazgo(archivo, nodo.lineno)
        for nodo in ast.walk(arbol)
        if isinstance(nodo, ast.Constant) and nodo.value in _LITERALES_DE_FABRICA
    ]
    return sorted(hallazgos, key=lambda hallazgo: hallazgo.linea)


def detectar_ids_de_proveedor(archivo: str,
                              arbol: ast.Module) -> list[Hallazgo]:
    """El id de un proveedor de voz registrado no se escribe como texto."""
    from guyrapu.voice import proveedores
    ids = {proveedor.id for proveedor in proveedores.PROVEEDORES}
    hallazgos = [
        Hallazgo(archivo, nodo.lineno)
        for nodo in ast.walk(arbol)
        if isinstance(nodo, ast.Constant)
        and isinstance(nodo.value, str) and nodo.value in ids
    ]
    return sorted(hallazgos, key=lambda hallazgo: hallazgo.linea)


def _interfaz_o_mcp(archivo: str) -> bool:
    return archivo.startswith(("guyrapu/ui/", "guyrapu/mcp/"))


def _traduccion(archivo: str) -> bool:
    return archivo.startswith("guyrapu/translation/")


def detectar_zipfile(archivo: str, arbol: ast.Module) -> list[Hallazgo]:
    hallazgos = []
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            hallazgos.extend(Hallazgo(archivo, nodo.lineno)
                             for alias in nodo.names
                             if _importa_zipfile(alias.name))
        elif (isinstance(nodo, ast.ImportFrom) and nodo.level == 0
                and _importa_zipfile(nodo.module or "")):
            hallazgos.append(Hallazgo(archivo, nodo.lineno))
    return sorted(hallazgos, key=lambda hallazgo: hallazgo.linea)


def detectar_deslizador(archivo: str, arbol: ast.Module) -> list[Hallazgo]:
    hallazgos = []
    for nodo in ast.walk(arbol):
        if (isinstance(nodo, ast.Call)
                and isinstance(nodo.func, ast.Attribute)
                and nodo.func.attr == "Slider"
                and isinstance(nodo.func.value, ast.Name)
                and nodo.func.value.id == "wx"):
            hallazgos.append(Hallazgo(archivo, nodo.lineno))
    return sorted(hallazgos, key=lambda hallazgo: hallazgo.linea)


def _es_wx_choice(nodo: ast.expr) -> bool:
    if not isinstance(nodo, ast.Attribute) or nodo.attr != "Choice":
        return False
    if isinstance(nodo.value, ast.Name):
        return nodo.value.id == "wx"
    return isinstance(nodo.value, ast.Attribute) and nodo.value.attr == "wx"


def _pasa_wx_choice(llamada: ast.Call) -> bool:
    """Si la llamada recibe `wx.Choice` para que otro lo cree."""
    nombre = getattr(llamada.func, "id", None)
    return nombre not in ("isinstance", "issubclass") and any(
        _es_wx_choice(argumento) for argumento in llamada.args)


def detectar_choice(archivo: str, arbol: ast.Module) -> list[Hallazgo]:
    hallazgos = []
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Call) and (
                _es_wx_choice(nodo.func) or _pasa_wx_choice(nodo)):
            hallazgos.append(Hallazgo(archivo, nodo.lineno))
        elif (isinstance(nodo, ast.ClassDef)
              and any(_es_wx_choice(base) for base in nodo.bases)):
            hallazgos.append(Hallazgo(archivo, nodo.lineno))
    return sorted(hallazgos, key=lambda hallazgo: hallazgo.linea)


def detectar_set_column_width(archivo: str, arbol: ast.Module) -> list[Hallazgo]:
    hallazgos = [
        Hallazgo(archivo, nodo.lineno)
        for nodo in ast.walk(arbol)
        if isinstance(nodo, ast.Call)
        and isinstance(nodo.func, ast.Attribute)
        and nodo.func.attr == "SetColumnWidth"
    ]
    return sorted(hallazgos, key=lambda hallazgo: hallazgo.linea)


def detectar_set_window_subclass(archivo: str,
                                 arbol: ast.Module) -> list[Hallazgo]:
    """Escuchar los mensajes de una ventana se hace solo con skin/subclase."""
    hallazgos = [
        Hallazgo(archivo, nodo.lineno)
        for nodo in ast.walk(arbol)
        if (isinstance(nodo, ast.Attribute)
            and nodo.attr == "SetWindowSubclass")
        or (isinstance(nodo, ast.Name)
            and nodo.id == "SetWindowSubclass")
    ]
    return sorted(hallazgos, key=lambda hallazgo: hallazgo.linea)


def detectar_cliente_obs(archivo: str, arbol: ast.Module) -> list[Hallazgo]:
    hallazgos = [
        Hallazgo(archivo, nodo.lineno)
        for nodo in ast.walk(arbol)
        if isinstance(nodo, ast.Call)
        and ((isinstance(nodo.func, ast.Attribute)
              and nodo.func.attr == "ClienteObs")
             or (isinstance(nodo.func, ast.Name)
                 and nodo.func.id == "ClienteObs"))
    ]
    return sorted(hallazgos, key=lambda hallazgo: hallazgo.linea)


def detectar_temporizadores_wx(archivo: str, arbol: ast.Module) -> list[Hallazgo]:
    """Los temporizadores de wx solo se crean en su pieza."""
    hallazgos = []
    for nodo in ast.walk(arbol):
        if not (isinstance(nodo, ast.Attribute)
                and nodo.attr in ("Timer", "CallLater")):
            continue
        valor = nodo.value
        if ((isinstance(valor, ast.Name) and valor.id == "wx")
                or (isinstance(valor, ast.Attribute) and valor.attr == "wx")):
            hallazgos.append(Hallazgo(archivo, nodo.lineno))
    return sorted(hallazgos, key=lambda hallazgo: hallazgo.linea)


def detectar_popup_menu(archivo: str, arbol: ast.Module) -> list[Hallazgo]:
    """PopupMenu se llama diciendo dónde abrir el menú."""
    hallazgos = []
    for nodo in ast.walk(arbol):
        if not (isinstance(nodo, ast.Call)
                and isinstance(nodo.func, ast.Attribute)
                and nodo.func.attr == "PopupMenu"):
            continue
        if len(nodo.args) + len(nodo.keywords) < 2:
            hallazgos.append(Hallazgo(archivo, nodo.lineno))
    return sorted(hallazgos, key=lambda hallazgo: hallazgo.linea)


def _musica(archivo: str) -> bool:
    return archivo.startswith("guyrapu/music/")


def _mcp(archivo: str) -> bool:
    return archivo.startswith("guyrapu/mcp/")


def detectar_mcp_sin_wx(archivo: str, arbol: ast.Module) -> list[Hallazgo]:
    hallazgos = []
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            hallazgos.extend(
                Hallazgo(archivo, nodo.lineno)
                for alias in nodo.names
                if alias.name == "wx" or alias.name.startswith("wx."))
        elif (isinstance(nodo, ast.ImportFrom)
              and (nodo.module or "").startswith("wx")):
            hallazgos.append(Hallazgo(archivo, nodo.lineno))
    return sorted(hallazgos, key=lambda hallazgo: hallazgo.linea)


def detectar_tipos_de_obs(archivo: str, arbol: ast.Module) -> list[Hallazgo]:
    """El nombre de cada tipo de fuente de OBS solo vive en tipos_obs.py."""
    if archivo == "guyrapu/obs/tipos_obs.py":
        return []
    hallazgos = [
        Hallazgo(archivo, nodo.lineno)
        for nodo in ast.walk(arbol)
        if isinstance(nodo, ast.Constant)
        and isinstance(nodo.value, str)
        and tipos_obs.es_tipo(nodo.value)
    ]
    return sorted(hallazgos, key=lambda hallazgo: hallazgo.linea)


_TEXTOS_DE_DESTINO = frozenset({"video", "chat", "ambos"})
_TEXTOS_QUE_SUENAN = frozenset({"sonido", "video"})
_DUENOS_DE_LISTAS = ("guyrapu/interaction/destinos.py",
                     "guyrapu/interaction/medios.py")


def _textos_de_coleccion(nodo: ast.expr) -> list[str]:
    textos = []
    for elemento in nodo.elts:
        if isinstance(elemento, ast.Constant) and isinstance(elemento.value, str):
            textos.append(elemento.value)
        elif isinstance(elemento, (ast.Tuple, ast.List, ast.Set)):
            textos.extend(_textos_de_coleccion(elemento))
    return textos


def detectar_listas_de_destinos(archivo: str, arbol: ast.Module) -> list[Hallazgo]:
    """Las listas de destinos y de tipos que suenan solo viven en su módulo."""
    if archivo in _DUENOS_DE_LISTAS:
        return []
    hallazgos = []
    for nodo in ast.walk(arbol):
        if not isinstance(nodo, (ast.Tuple, ast.List, ast.Set)):
            continue
        textos = set(_textos_de_coleccion(nodo))
        if (len(textos & _TEXTOS_DE_DESTINO) >= 2
                or _TEXTOS_QUE_SUENAN <= textos):
            hallazgos.append(Hallazgo(archivo, nodo.lineno))
    return sorted(hallazgos, key=lambda hallazgo: hallazgo.linea)


def detectar_volumen_sin_atenuar(archivo: str, arbol: ast.Module) -> list[Hallazgo]:
    """Todo volumen que llega a VLC pasa por `atenuado`, salvo el 0 del fundido."""
    hallazgos = []
    for nodo in ast.walk(arbol):
        if not (isinstance(nodo, ast.Call)
                and isinstance(nodo.func, ast.Attribute)
                and nodo.func.attr == "audio_set_volume" and nodo.args):
            continue
        valor = nodo.args[0]
        pasa_por_atenuado = (
            isinstance(valor, ast.Call)
            and ((isinstance(valor.func, ast.Name) and valor.func.id == "atenuado")
                 or (isinstance(valor.func, ast.Attribute)
                     and valor.func.attr == "atenuado")))
        if pasa_por_atenuado or (isinstance(valor, ast.Constant)
                                 and valor.value == 0):
            continue
        hallazgos.append(Hallazgo(archivo, nodo.lineno))
    return sorted(hallazgos, key=lambda hallazgo: hallazgo.linea)


REGLAS = (
    Regla(
        id="R1",
        prohibido="wx.MessageBox y wx.MessageDialog solo en guyrapu/ui/confirmar.py",
        detectar=detectar_cuadros,
        pendientes={},
        duenos=("guyrapu/ui/confirmar.py",),
    ),
    Regla(
        id="R2",
        prohibido="guyrapu.ui se importa solo desde guyrapu/ui/, main.py y el reproductor",
        detectar=detectar_capas,
        pendientes=_pendientes(
            "recibir funciones en vez de importar la ventana", {
                "guyrapu/capture/chat_adicional.py": 1,
                "guyrapu/restream/chat_restream.py": 3,
                "guyrapu/restream/ganchos.py": 5,
            }),
        duenos=("guyrapu/ui/", "main.py", "guyrapu/player/reproductor.py",
                "guyrapu/player/pantalla_completa.py"),
    ),
    Regla(
        id="R3",
        prohibido="urllib.request, httpx y requests no se importan en guyrapu/",
        detectar=detectar_red,
        pendientes={},
        duenos=("guyrapu/core/red.py", "guyrapu/core/red_httpx.py",
                "guyrapu/translation/proveedores/google.py"),
        ambito=_paquete,
    ),
    Regla(
        id="R4",
        prohibido="WXK_ESCAPE no aparece en guyrapu/",
        detectar=detectar_escape,
        pendientes={},
        duenos=("guyrapu/ui/tecla_escape.py",),
        ambito=_paquete,
    ),
    Regla(
        id="R5",
        prohibido="avisar recibe como sonido un evento literal de EVENTOS",
        detectar=detectar_avisar,
        pendientes={
            "guyrapu/restream/ganchos.py": Pendiente(
                1, "el sonido llega por un cierre desde _anunciar_de_frame y "
                   "no se puede saber leyendo la llamada"),
            "guyrapu/ui/comando_directo.py": Pendiente(
                1, "el sonido lo calcula obs_estado.sonido_resultado y no se "
                   "puede saber leyendo el código"),
            "guyrapu/ui/gui_musica.py": Pendiente(
                1, "el sonido es el atributo aviso.sonido de otro módulo y no "
                   "se sigue entre módulos"),
        },
    ),
    Regla(
        id="R6",
        prohibido="no se deshabilita un control con Disable() ni con Enable(False)",
        detectar=detectar_controles,
        pendientes={},
        duenos=("guyrapu/ui/menu_habilitado.py",),
        ambito=_controles,
    ),
    Regla(
        id="R7",
        prohibido="usar guyrapu.core.esperas o guyrapu.core.vigilancia",
        detectar=detectar_esperas,
        pendientes={
            "guyrapu/obs/candado_obs.py": Pendiente(
                2, "el candado de OBS no espera a un servicio"),
            "guyrapu/obs/reacciones_supervisor.py": Pendiente(
                1, "repite esperar_salida, que ya usa guyrapu.core.esperas"),
        },
        duenos=("guyrapu/core/tiempo.py", "guyrapu/core/esperas.py",
                "guyrapu/core/vigilancia.py",
                # No espera a un servicio: reproduce cuadros a su hora.
                "guyrapu/obs/animador.py"),
        ambito=_esperas,
    ),
    Regla(
        id="R8",
        prohibido="prism, ptts, piper, onnxruntime y sounddevice se importan solo en sus dueños",
        detectar=detectar_bibliotecas_voz,
        pendientes={},
        duenos=("guyrapu/voice/proveedores/",
                "guyrapu/voice/reproductor_pcm.py",
                "guyrapu/voice/lector.py",
                "guyrapu/voice/nivel_entrada.py",
                "guyrapu/core/autocomprobacion.py"),
        ambito=_paquete,
    ),
    Regla(
        id="R9",
        prohibido="los rótulos de la barra de menús salen de textos fijos del código",
        detectar=detectar_rotulos_de_menu,
        pendientes={},
        ambito=_menus_de_la_barra,
    ),
    Regla(
        id="R10",
        prohibido="avisar con error=True no usa un sonido de una familia que no sea error, desconexión o espera",
        detectar=detectar_avisar_error,
        pendientes={},
    ),
    Regla(
        id="R11",
        prohibido="preguntar se llama sin predeterminado_si explícito",
        detectar=detectar_predeterminado,
        pendientes={},
    ),
    Regla(
        id="R12",
        prohibido="un constructor de control interactivo de wx queda sin name= no vacío ni nombre_accesible",
        detectar=detectar_nombres_de_control,
        pendientes={},
        ambito=_paquete,
    ),
    Regla(
        id="R13",
        prohibido="un rótulo _() literal de botón, casilla o radio no lleva exactamente un &",
        detectar=detectar_mnemonico,
        pendientes={},
    ),
    Regla(
        id="R14",
        prohibido="un wx.Notebook no se pasa a enlazar_anuncio_de_pestana en su archivo",
        detectar=detectar_pestana_sin_anuncio,
        pendientes={},
        ambito=_paquete,
    ),
    Regla(
        id="R15",
        prohibido="un cuadro de wx no tiene en su clase ninguna vía para cerrar con Escape",
        detectar=detectar_cuadro_sin_escape,
        pendientes={},
        ambito=_paquete,
    ),
    Regla(
        id="R16",
        prohibido="guyrapu/interaction/ no importa guyrapu.capture, guyrapu.youtube, guyrapu.ui ni wx",
        detectar=detectar_interaccion,
        pendientes={},
        ambito=_interaccion,
    ),
    Regla(
        id="R17",
        prohibido="zipfile se importa solo en guyrapu/interaction/paquetes.py, guyrapu/core/actualizacion.py y guyrapu/obs/complemento_fondo.py",
        detectar=detectar_zipfile,
        pendientes={},
        duenos=("guyrapu/interaction/paquetes.py",
                "guyrapu/core/actualizacion.py",
                "guyrapu/obs/complemento_fondo.py"),
        ambito=_paquete,
    ),
    Regla(
        id="R18",
        prohibido="guyrapu/translation/ no importa guyrapu.capture, guyrapu.ui ni wx",
        detectar=detectar_traduccion,
        pendientes={},
        ambito=_traduccion,
    ),
    Regla(
        id="R19",
        prohibido="el nivel en un rango va por deslizador_accesible",
        detectar=detectar_deslizador,
        pendientes={},
        duenos=("guyrapu/ui/deslizador.py", "guyrapu/player/reproductor.py"),
        ambito=_paquete,
    ),
    Regla(
        id="R20",
        prohibido="phonon y piper solo son literales en su proveedor y su fuente",
        detectar=detectar_nombres_de_motores_locales,
        pendientes={},
        duenos=("guyrapu/voice/proveedores/phonon.py",
                "guyrapu/voice/proveedores/piper.py"),
        ambito=_paquete,
    ),
    Regla(
        id="R21",
        prohibido="sapi y gemini solo son literales en su registro y sus dueños",
        detectar=detectar_literales_de_fabrica,
        pendientes={},
        duenos=("guyrapu/voice/proveedores/",
                "guyrapu/voice/escala_voz.py",
                "guyrapu/core/autocomprobacion.py",
                "guyrapu/ai/proveedores.py",
                "guyrapu/ai/protocolos.py",
                "guyrapu/core/config_predeterminada.py"),
        ambito=_paquete,
    ),
    Regla(
        id="R22",
        prohibido="los bordes de un sizer y los nombres numéricos solo viven en las piezas comunes de guyrapu/ui/",
        detectar=detectar_bordes,
        pendientes=_a_pendientes(PENDIENTES_BORDES),
        duenos=PIEZAS,
        ambito=_ui,
    ),
    Regla(
        id="R23",
        prohibido="los tamaños de control y wx.Size solo viven en las piezas comunes de guyrapu/ui/",
        detectar=detectar_tamanos,
        pendientes=_a_pendientes(PENDIENTES_TAMANOS),
        duenos=PIEZAS,
        ambito=_ui,
    ),
    Regla(
        id="R24",
        prohibido="los tamaños de letra de wx.Font y SetPointSize solo viven en las piezas comunes de guyrapu/ui/",
        detectar=detectar_fuentes,
        pendientes=_a_pendientes(PENDIENTES_FUENTES),
        duenos=PIEZAS,
        ambito=_ui,
    ),
    Regla(
        id="R25",
        prohibido="los colores de wx.Colour y de primer plano o fondo solo viven en las piezas comunes de guyrapu/ui/",
        detectar=detectar_colores,
        pendientes=_a_pendientes(PENDIENTES_COLORES),
        duenos=PIEZAS,
        ambito=_ui,
    ),
    Regla(
        id="R26",
        prohibido="en guyrapu/music/, audio_set_volume recibe un valor sin atenuar",
        detectar=detectar_volumen_sin_atenuar,
        pendientes={},
        ambito=_musica,
    ),
    Regla(
        id="R27",
        prohibido="el id de una plataforma se escribe solo en su registro",
        detectar=detectar_ids_de_plataforma,
        pendientes={
            **_pendientes(
                "id de plataforma: usar plataformas.YOUTUBE o TIKTOK", {
                    "guyrapu/obs/overlay_datos.py": 2,
                    "guyrapu/player/reproductor.py": 1,
                    "guyrapu/restream/chat_restream.py": 1,
                    "guyrapu/restream/ganchos.py": 2,
                    "guyrapu/restream/perfiles.py": 5,
                    "guyrapu/restream/transmitir.py": 5,
                    "guyrapu/ui/gui_historial.py": 3,
                    "guyrapu/ui/recientes_inicio.py": 1,
                    "guyrapu/ui/restream_perfil.py": 4,
                    "main.py": 2,
                }),
            **_pendientes("no es un id de plataforma", {
                "guyrapu/core/autocomprobacion.py": 1,
                "guyrapu/core/avisos_tiktok.py": 4,
                "guyrapu/core/config_lectura.py": 5,
                "guyrapu/core/config_predeterminada.py": 1,
                "guyrapu/downloads/busqueda_youtube.py": 1,
                "guyrapu/ui/gui_transmitir.py": 1,
                "guyrapu/ui/preferencias_eventos.py": 4,
                "guyrapu/youtube/cuota.py": 1,
            }),
        },
    ),
    Regla(
        id="R28",
        prohibido="guyrapu/mcp/ no importa wx",
        detectar=detectar_mcp_sin_wx,
        pendientes={},
        ambito=_mcp,
    ),
    Regla(
        id="R29",
        prohibido="wx.TextEntryDialog y wx.SingleChoiceDialog no se usan en guyrapu/: usar pedir_texto y elegir_de_lista",
        detectar=detectar_dialogos_de_entrada,
        pendientes={},
        ambito=_paquete,
    ),
    Regla(
        id="R30",
        prohibido="el nombre de un tipo de fuente de OBS solo se escribe en guyrapu/obs/tipos_obs.py",
        detectar=detectar_tipos_de_obs,
        pendientes={},
        duenos=("guyrapu/obs/tipos_obs.py",),
        ambito=_paquete,
    ),
    Regla(
        id="R31",
        prohibido="las listas de destinos y de tipos de medio que suenan solo se escriben en guyrapu/interaction/destinos.py y guyrapu/interaction/medios.py",
        detectar=detectar_listas_de_destinos,
        pendientes={},
        duenos=_DUENOS_DE_LISTAS,
        ambito=_paquete,
    ),
    Regla(
        id="R32",
        prohibido="el id de un proveedor de voz registrado no se escribe como texto en guyrapu/ui/ ni guyrapu/mcp/",
        detectar=detectar_ids_de_proveedor,
        pendientes={},
        ambito=_interfaz_o_mcp,
    ),
    Regla(
        id="R33",
        prohibido="wx.Choice se crea solo en guyrapu/ui/desplegable.py y "
                  "hereda en guyrapu/ui/preferencias_comun.py",
        detectar=detectar_choice,
        pendientes={},
        duenos=("guyrapu/ui/desplegable.py",
                "guyrapu/ui/preferencias_comun.py"),
        ambito=_paquete,
    ),
    Regla(
        id="R34",
        prohibido="SetColumnWidth se llama solo en guyrapu/ui/columnas.py, "
                  "guyrapu/ui/preferencias_comun.py y "
                  "guyrapu/ui/skin/categorias.py",
        detectar=detectar_set_column_width,
        pendientes={},
        duenos=("guyrapu/ui/columnas.py",
                "guyrapu/ui/preferencias_comun.py",
                "guyrapu/ui/skin/categorias.py"),
        ambito=_paquete,
    ),
    Regla(
        id="R35",
        prohibido="ClienteObs se llama solo en los dueños que mantienen "
                  "abierta su conexión con OBS",
        detectar=detectar_cliente_obs,
        pendientes={},
        duenos=("guyrapu/ui/capa_video.py",
                "guyrapu/ui/guia_encuadre.py",
                "guyrapu/ui/encuadre_camara.py",
                "guyrapu/ui/ia_agregar_captura.py"),
        ambito=_ui,
    ),
    Regla(
        id="R36",
        prohibido="wx.Timer y wx.CallLater se usan solo en guyrapu/ui/temporizador.py",
        detectar=detectar_temporizadores_wx,
        pendientes=_pendientes(
            "temporizador de ventana manual: migrar a temporizador.repetido "
            "o temporizador.una_vez", {
                "guyrapu/player/reproductor.py": 5,
                "guyrapu/ui/aviso_diferido.py": 1,
                "guyrapu/ui/aviso_progreso.py": 1,
                "guyrapu/ui/comando_directo.py": 2,
                "guyrapu/ui/descargas_acciones.py": 1,
                "guyrapu/ui/gui.py": 3,
                "guyrapu/ui/gui_actualizar_app.py": 3,
                "guyrapu/ui/gui_cierre.py": 1,
                "guyrapu/ui/gui_construccion.py": 2,
                "guyrapu/ui/gui_musica.py": 3,
                "guyrapu/ui/guy/boton.py": 2,
                "guyrapu/ui/metas_en_vivo.py": 1,
                "guyrapu/ui/obs_preparar.py": 1,
                "guyrapu/ui/skin/iconos_vivos.py": 1,
            }),
        duenos=("guyrapu/ui/temporizador.py",),
    ),
    Regla(
        id="R37",
        prohibido="PopupMenu se llama solo desde guyrapu/ui/menu_de_fila.py o diciendo dónde",
        detectar=detectar_popup_menu,
        pendientes={},
        duenos=("guyrapu/ui/menu_de_fila.py",),
        ambito=_paquete,
    ),
    Regla(
        id="R38",
        prohibido="los colores de _T se ponen solo con tema._pintar, que se apaga con el alto contraste",
        detectar=detectar_colores_de_paleta,
        pendientes={},
        duenos=("guyrapu/ui/tema.py", "guyrapu/ui/skin/"),
        ambito=_paquete,
    ),
    Regla(
        id="R39",
        prohibido="SetWindowSubclass se usa solo en guyrapu/ui/skin/subclase.py",
        detectar=detectar_set_window_subclass,
        pendientes={},
        duenos=("guyrapu/ui/skin/subclase.py",),
        ambito=_paquete,
    ),
)

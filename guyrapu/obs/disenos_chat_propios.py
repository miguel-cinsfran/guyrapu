# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Diseños propios del chat en el vídeo: valores, archivo y operaciones.

Sin wx, sin red y sin OBS. Cada diseño parte de uno de fábrica y guarda solo
los valores con nombre que cambia, nunca CSS libre. El contraste y el gusto no
se validan: una persona con baja visión puede querer otra combinación.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import re

from guyrapu.core import archivos, diagnostico
from guyrapu.core.idioma import _
from guyrapu.obs import disenos_chat

logger = diagnostico.obtener_logger(__name__)

_COLOR_RE = re.compile(r"#[0-9A-Fa-f]{6}")
_SOMBRA_CAJA = ("0 12px 26px -10px rgba(0,0,0,.75), "
                "0 2px 6px rgba(0,0,0,.4)")

# Cuando falta uno de la pareja, el otro sale del diseño del que se parte.
_COMPLEMENTOS = {
    "burbujas": {"fondo": "#FFFFFF", "opacidad_fondo": 100},
    "tarjetas": {"fondo": "#1A2022", "opacidad_fondo": 100},
    "subtitulos": {"fondo": "#FFFFFF", "opacidad_fondo": 0},
}


@dataclass(frozen=True)
class Valor:
    """Un valor con nombre que puede cambiar un diseño propio."""

    nombre: str
    tipo: str
    variables: tuple[str, ...]
    minimo: int | None = None
    maximo: int | None = None
    opciones: tuple[str, ...] = ()


VALORES: tuple[Valor, ...] = (
    Valor("fondo", "color", ("--msg-fondo",)),
    Valor("opacidad_fondo", "entero", ("--msg-fondo",), 0, 100),
    Valor("radio", "entero", ("--radio",), 0, 40),
    Valor("letra", "entero", ("--cuerpo",), 12, 48),
    Valor("letra_nombre", "entero", ("--nombre",), 10, 48),
    Valor("color_texto", "color", ("--txt-color",)),
    Valor("color_nombre", "color_persona", ("--nom-color",),
          opciones=("persona",)),
    Valor("contorno", "entero", ("--txt-sombra", "--nom-sombra"), 0, 4),
    Valor("color_contorno", "color", ("--txt-sombra", "--nom-sombra")),
    Valor("inicial", "booleano", ("--av-display", "--msg-columnas")),
    Valor("plataforma", "booleano", ("--eti-display",)),
    Valor("sombra_caja", "booleano", ("--msg-sombra",)),
    Valor("color_destacado", "color", ("--oro",)),
    Valor("fondo_destacado", "color", ("--dona-fondo",)),
)

VARIABLES: tuple[str, ...] = tuple(dict.fromkeys(
    variable for valor in VALORES for variable in valor.variables))


def _buscar(propios, clave):
    return next((p for p in propios if p.get("clave") == clave), None)


def _ultimo_de(datos, propios) -> int:
    numeros = []
    for propio in propios:
        clave = str(propio.get("clave", ""))
        if clave.startswith("propio-"):
            try:
                numeros.append(int(clave[len("propio-"):]))
            except ValueError:
                pass
    try:
        guardado = int(datos.get("ultimo", 0))
    except (TypeError, ValueError):
        guardado = 0
    return max([guardado, *numeros])


def _leer_datos(ruta) -> tuple[list, int]:
    try:
        with open(ruta, "r", encoding="utf-8") as archivo:
            datos = json.load(archivo)
    except FileNotFoundError:
        return [], 0
    except (OSError, ValueError, UnicodeError) as exc:
        logger.warning("No se pudieron leer los diseños propios del chat: %s",
                       exc)
        return [], 0
    if not isinstance(datos, dict):
        logger.warning("El archivo de diseños propios del chat no tiene la "
                       "forma esperada: %s", ruta)
        return [], 0
    entrada = datos.get("disenos")
    if not isinstance(entrada, list):
        return [], _ultimo_de(datos, [])
    propios = [propio for propio in entrada if isinstance(propio, dict)]
    return propios, _ultimo_de(datos, propios)


def cargar(ruta) -> list[dict]:
    """Los diseños propios guardados, o una lista vacía si no se pueden leer."""
    return _leer_datos(ruta)[0]


def _guardar(ruta, propios, ultimo) -> None:
    archivos.escribir_json_atomico(
        ruta, {"disenos": propios, "ultimo": ultimo}, indent=2)


def _identidad(nombre, descripcion, base, propios, propia_clave=None) -> str:
    nombre = str(nombre or "").strip()
    if not nombre:
        return _("El diseño necesita un nombre.")
    if not str(descripcion or "").strip():
        return _("El diseño necesita una descripción.")
    if base not in disenos_chat.CLAVES:
        return _("La base debe ser un diseño de fábrica.")
    existentes = [diseno.nombre for diseno in disenos_chat.DISENOS]
    existentes += [str(propio.get("nombre", "")) for propio in propios
                   if propio.get("clave") != propia_clave]
    for existente in existentes:
        if str(existente).strip().casefold() == nombre.casefold():
            return _("Ya hay un diseño llamado {nombre}.").format(
                nombre=str(existente).strip())
    return ""


def _validar_un_valor(valor, entrada) -> str:
    if entrada.opciones and valor in entrada.opciones:
        return ""
    if entrada.tipo in ("color", "color_persona"):
        if _COLOR_RE.fullmatch(str(valor)):
            return ""
        if entrada.tipo == "color_persona":
            return _("El valor {clave} debe ser un color o persona.").format(
                clave=entrada.nombre)
        return _("El valor {clave} debe ser un color como #RRGGBB.").format(
            clave=entrada.nombre)
    if entrada.tipo == "entero":
        if isinstance(valor, bool) or not str(valor).strip().lstrip(
                "+-").isdigit():
            return _("El valor {clave} debe ser un número entero.").format(
                clave=entrada.nombre)
        if not entrada.minimo <= int(valor) <= entrada.maximo:
            return _("El valor {clave} debe estar entre {minimo} y "
                     "{maximo}.").format(clave=entrada.nombre,
                                         minimo=entrada.minimo,
                                         maximo=entrada.maximo)
        return ""
    if isinstance(valor, bool):
        return ""
    return _("El valor {clave} debe ser verdadero o falso.").format(
        clave=entrada.nombre)


def validar_valores(valores) -> str:
    """El motivo por el que los valores no sirven, o cadena vacía."""
    if not isinstance(valores, dict):
        return _("Los valores del diseño deben tener nombres y valores.")
    por_nombre = {valor.nombre: valor for valor in VALORES}
    for clave, valor in valores.items():
        entrada = por_nombre.get(clave)
        if entrada is None:
            return _("El valor {clave} no existe.").format(clave=clave)
        motivo = _validar_un_valor(valor, entrada)
        if motivo:
            return motivo
    return ""


def crear(ruta, nombre, descripcion, base, valores=None) -> tuple[str, str]:
    """Guarda un diseño nuevo y devuelve su clave y un motivo vacío."""
    propios, ultimo = _leer_datos(ruta)
    motivo = _identidad(nombre, descripcion, base, propios)
    if motivo:
        return None, motivo
    motivo = validar_valores(valores or {})
    if motivo:
        return None, motivo
    clave = f"propio-{ultimo + 1}"
    propios.append({
        "clave": clave,
        "nombre": str(nombre).strip(),
        "descripcion": str(descripcion).strip(),
        "base": base,
        "valores": dict(valores or {}),
    })
    _guardar(ruta, propios, ultimo + 1)
    return clave, ""


def _sin_clave() -> str:
    return _("No hay un diseño propio con esa clave.")


def cambiar(ruta, clave, valores, descripcion=None) -> str:
    """Cambia los valores de un diseño propio; devuelve el motivo si falla."""
    propios, ultimo = _leer_datos(ruta)
    propio = _buscar(propios, clave)
    if propio is None:
        return _sin_clave()
    motivo = validar_valores(valores or {})
    if motivo:
        return motivo
    if descripcion is not None:
        if not str(descripcion).strip():
            return _("El diseño necesita una descripción.")
        propio["descripcion"] = str(descripcion).strip()
    propio["valores"] = dict(valores or {})
    _guardar(ruta, propios, ultimo)
    return ""


def renombrar(ruta, clave, nombre) -> str:
    """Cambia el nombre sin tocar la clave; devuelve el motivo si falla."""
    propios, ultimo = _leer_datos(ruta)
    propio = _buscar(propios, clave)
    if propio is None:
        return _sin_clave()
    motivo = _identidad(nombre, propio.get("descripcion", ""),
                        propio.get("base", ""), propios, clave)
    if motivo:
        return motivo
    propio["nombre"] = str(nombre).strip()
    _guardar(ruta, propios, ultimo)
    return ""


def eliminar(ruta, clave) -> str:
    """Elimina un diseño propio sin reutilizar su clave en este archivo."""
    propios, ultimo = _leer_datos(ruta)
    if _buscar(propios, clave) is None:
        return _sin_clave()
    _guardar(ruta, [p for p in propios if p.get("clave") != clave], ultimo)
    return ""


def _rgba(color, opacidad) -> str:
    return "rgba({}, {}, {}, {})".format(
        int(str(color)[1:3], 16), int(str(color)[3:5], 16),
        int(str(color)[5:7], 16), f"{opacidad / 100:g}")


def _sombra(ancho, color) -> str:
    if not ancho:
        return "none"
    n = f"{int(ancho)}px"
    c = color or "#000000"
    return ", ".join(f"{dx} {dy} 0 {c}" for dx, dy in (
        ("0", f"-{n}"), ("0", n), (f"-{n}", "0"), (n, "0"),
        (f"-{n}", f"-{n}"), (n, f"-{n}"), (f"-{n}", n), (n, n)))


def variables_para(base, valores) -> dict[str, str]:
    """Los valores ya traducidos a variables CSS que entiende la página."""
    valores = valores or {}
    resultado = {}
    if "fondo" in valores or "opacidad_fondo" in valores:
        complemento = _COMPLEMENTOS.get(base, _COMPLEMENTOS["tarjetas"])
        fondo = valores.get("fondo", complemento["fondo"])
        opacidad = valores.get("opacidad_fondo",
                               complemento["opacidad_fondo"])
        resultado["--msg-fondo"] = _rgba(fondo, opacidad)
    if "radio" in valores:
        resultado["--radio"] = f"{valores['radio']}px"
    if "letra" in valores:
        resultado["--cuerpo"] = f"{valores['letra']}px"
    if "letra_nombre" in valores:
        resultado["--nombre"] = f"{valores['letra_nombre']}px"
    if "color_texto" in valores:
        resultado["--txt-color"] = valores["color_texto"]
    if valores.get("color_nombre") and valores["color_nombre"] != "persona":
        resultado["--nom-color"] = valores["color_nombre"]
    if "contorno" in valores or "color_contorno" in valores:
        sombra = _sombra(valores.get("contorno", 0),
                         valores.get("color_contorno"))
        resultado["--txt-sombra"] = sombra
        resultado["--nom-sombra"] = sombra
    if "inicial" in valores:
        resultado["--av-display"] = "grid" if valores["inicial"] else "none"
        resultado["--msg-columnas"] = ("36px 1fr" if valores["inicial"]
                                       else "1fr")
    if "plataforma" in valores:
        resultado["--eti-display"] = ("inline-block" if valores["plataforma"]
                                      else "none")
    if "sombra_caja" in valores:
        resultado["--msg-sombra"] = (_SOMBRA_CAJA if valores["sombra_caja"]
                                     else "none")
    if "color_destacado" in valores:
        resultado["--oro"] = valores["color_destacado"]
    if "fondo_destacado" in valores:
        resultado["--dona-fondo"] = valores["fondo_destacado"]
    return resultado

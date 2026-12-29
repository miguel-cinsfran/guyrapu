# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo se presenta el catálogo de paquetes de voces al usuario.

Junta el catálogo y lo instalado, filtra, ordena y arma los textos de las
filas, las voces y los detalles. No lee red ni disco y no sabe de ventanas:
la única razón de este módulo para cambiar es cómo se presentan las voces.
"""

from __future__ import annotations

from typing import NamedTuple

from guyrapu.core import atributos_voz
from guyrapu.core import paquetes_catalogo
from guyrapu.core import voces_naturales_fichas
from guyrapu.core.idioma import N_, _, idioma_actual, ngettext
from guyrapu.voice import proveedores

_MEGA = 1024 * 1024

_IDIOMAS = {
    "es": N_("español"),
    "en": N_("inglés"),
    "pt": N_("portugués"),
    "es-ES": N_("español (España)"),
    "es-MX": N_("español (México)"),
    "es-AR": N_("español (Argentina)"),
    "en-US": N_("inglés (Estados Unidos)"),
    "en-GB": N_("inglés (Reino Unido)"),
    "pt-BR": N_("portugués (Brasil)"),
    "pt-PT": N_("portugués (Portugal)"),
}

_GENEROS = {
    "female": N_("femenina"),
    "male": N_("masculina"),
    "femenina": N_("femenina"),
    "masculina": N_("masculina"),
}

_ESTADOS = {
    "sin_descargar": N_("disponible"),
    "instalado": N_("instalado"),
    "actualizable": N_("actualización disponible"),
    "fuera_del_catalogo": N_("instalado"),
}

_USO_FILA = {
    "no_comercial": N_("uso no comercial"),
    "investigacion": N_("solo investigación"),
    "sin_confirmar": N_("uso sin confirmar"),
}

_USO_DETALLE = {
    "libre": N_("Uso: libre, también comercial."),
    "no_comercial": N_(
        "Uso: solo no comercial. Un directo con ingresos es uso comercial."),
    "investigacion": N_(
        "Uso: solo investigación. La voz parte de datos con licencia de "
        "investigación."),
    "sin_confirmar": N_(
        "Uso: sin confirmar. La ficha de la voz no indica su licencia o de "
        "qué datos parte."),
}

_MOTOR_NATURAL = N_("Naturales de Windows")
_DETALLE_NATURAL = N_(
    "Origen: voz de Microsoft, publicada por un tercero. Puede dejar de "
    "funcionar.")
_USO_NATURAL = N_("Para usarla: motor de voz Windows SAPI 5.")


def _orden_motor(codigo) -> int:
    """Puesto del motor; naturales va antes del último proveedor."""
    ids = tuple(proveedor.id for proveedor in proveedores.PROVEEDORES)
    if codigo == voces_naturales_fichas.PROVEEDOR:
        return max(0, len(ids) - 1)
    if codigo not in ids:
        return len(ids) + 1
    puesto = ids.index(codigo)
    return puesto + 1 if puesto >= len(ids) - 1 else puesto


class PaqueteVoz(NamedTuple):
    """Un paquete del catálogo y su ficha instalada, si la tiene."""

    catalogo: dict | None
    instalado: dict | None


def _ficha(entrada):
    if entrada.catalogo is not None:
        return entrada.catalogo
    return entrada.instalado or {}


def _base(codigo) -> str:
    return str(codigo or "").replace("_", "-").split("-", 1)[0].lower()


def _inicial(texto):
    return texto[:1].upper() + texto[1:] if texto else texto


def reunir(catalogo, instalados) -> list[PaqueteVoz]:
    """Junta el catálogo con lo instalado, también lo que ya no está en él."""
    por_id = {ficha.get("id"): ficha for ficha in instalados or []
              if isinstance(ficha, dict)}
    entradas = []
    vistos = set()
    for paquete in catalogo or []:
        if not isinstance(paquete, dict):
            continue
        identificador = paquete.get("id")
        vistos.add(identificador)
        entradas.append(PaqueteVoz(paquete, por_id.get(identificador)))
    for ficha in instalados or []:
        if isinstance(ficha, dict) and ficha.get("id") not in vistos:
            entradas.append(PaqueteVoz(None, ficha))
    return entradas


def identificador(entrada):
    return _ficha(entrada).get("id")


def nombre(entrada) -> str:
    return str(_ficha(entrada).get("nombre") or nombre_corto(entrada))


def motor_de(entrada) -> str:
    return str(_ficha(entrada).get("proveedor") or "")


def nombre_motor(entrada) -> str:
    motor = motor_de(entrada)
    if motor == voces_naturales_fichas.PROVEEDOR:
        return _(_MOTOR_NATURAL)
    proveedor = proveedores.obtener(motor)
    if proveedor is not None:
        return proveedor.nombre_corto
    return motor.capitalize()


def voces(entrada) -> list[dict]:
    listado = _ficha(entrada).get("voces")
    if not isinstance(listado, list):
        return []
    return [voz for voz in listado if isinstance(voz, dict)]


def nombre_corto(entrada) -> str:
    listado = voces(entrada)
    if len(listado) == 1:
        nombre_voz = listado[0].get("nombre")
        if isinstance(nombre_voz, str) and nombre_voz.strip():
            return nombre_voz
    return nombre_motor(entrada)


def nombre_idioma(codigo) -> str:
    """«español (España)», «español» o el código tal cual."""
    texto = str(codigo or "").strip()
    if not texto:
        return ""
    normalizado = texto.replace("_", "-")
    elegido = _IDIOMAS.get(normalizado)
    if elegido is None:
        minusculas = normalizado.lower()
        for clave, valor in _IDIOMAS.items():
            if clave.lower() == minusculas:
                elegido = valor
                break
    if elegido is not None:
        return _(elegido)
    base = _base(normalizado)
    if base in _IDIOMAS:
        return _(_IDIOMAS[base])
    return texto


def _idioma_de(entrada) -> str:
    codigo = _ficha(entrada).get("idioma")
    if isinstance(codigo, str) and codigo.strip():
        return codigo
    listado = voces(entrada)
    if listado:
        return str(listado[0].get("idioma") or "")
    return ""


def idioma_mostrado(entrada) -> str:
    listado = voces(entrada)
    codigos = {str(voz.get("idioma")) for voz in listado
               if isinstance(voz.get("idioma"), str) and voz.get("idioma")}
    if len(codigos) == 1:
        return nombre_idioma(codigos.pop())
    if codigos:
        return nombre_idioma(_base(_idioma_de(entrada)))
    return nombre_idioma(_idioma_de(entrada))


def tamano(entrada) -> str:
    total = 0
    archivos = _ficha(entrada).get("archivos")
    if isinstance(archivos, list):
        total = sum(archivo.get("bytes", 0) for archivo in archivos
                    if isinstance(archivo, dict)
                    and isinstance(archivo.get("bytes"), int))
    megas = round(total / _MEGA)
    if megas < 1:
        return _("menos de 1 MB")
    return _("{n} MB").format(n=megas)


def estado_codigo(entrada) -> str:
    return paquetes_catalogo.estado(entrada.catalogo, entrada.instalado)


def estado(entrada) -> str:
    return _(_ESTADOS[estado_codigo(entrada)])


def aviso_uso(entrada) -> str:
    if voces_naturales_fichas.es_natural(entrada):
        return ""
    aviso = _USO_FILA.get(paquetes_catalogo.uso_de(_ficha(entrada)))
    return _(aviso) if aviso else ""


def fila(entrada) -> str:
    listado = voces(entrada)
    if len(listado) == 1:
        partes = [nombre_corto(entrada), nombre_motor(entrada)]
    else:
        partes = [nombre_motor(entrada)]
    partes.append(idioma_mostrado(entrada))
    if len(listado) > 1:
        partes.append(
            ngettext("{n} voz", "{n} voces", len(listado)).format(
                n=len(listado)))
    partes.extend((tamano(entrada), estado(entrada), aviso_uso(entrada)))
    return ", ".join(parte for parte in partes if parte)


def nombre_genero(genero) -> str:
    return _(_GENEROS.get(str(genero or "").lower(), ""))


def _idiomas_distintos(entrada) -> list[str]:
    idiomas = []
    vistos = set()
    for voz in voces(entrada):
        codigo = str(voz.get("idioma") or "")
        if codigo and codigo not in vistos:
            vistos.add(codigo)
            idiomas.append(nombre_idioma(codigo))
    if not idiomas:
        idiomas.append(nombre_idioma(_idioma_de(entrada)))
    return idiomas


def detalles(entrada, indice=0) -> str:
    ficha = _ficha(entrada)
    listado = voces(entrada)
    idiomas = _inicial(", ".join(_idiomas_distintos(entrada)))
    motor = nombre_motor(entrada)
    voz = listado[indice] if 0 <= indice < len(listado) else None
    lineas = [
        "{} {}".format(_("Nombre:"), nombre(entrada)),
        "{} {}".format(_("Motor de voz:"), motor),
    ]
    lineas.extend(atributos_voz.lineas_detalles(
        voz.get("atributos") if voz is not None else None, motor))
    lineas.extend((
        "{} {}".format(_("Idioma:"), idiomas),
        "{} {}".format(_("Voces:"), len(listado)),
        "{} {}".format(_("Tamaño:"), tamano(entrada)),
    ))
    if len(listado) > 1:
        lineas.append(_("Phonon instala todas las voces del idioma juntas."))
    lineas.append("{} {}".format(_("Estado:"), estado(entrada)))
    if voces_naturales_fichas.es_natural(entrada):
        lineas.extend((_(_DETALLE_NATURAL), _(_USO_NATURAL)))
        return "\n".join(lineas)
    lineas.extend((
        "{} {}".format(_("Licencia:"), str(ficha.get("licencia") or "")),
    ))
    lineas.append(_(_USO_DETALLE[paquetes_catalogo.uso_de(ficha)]))
    lineas.append("{} {}".format(
        _("Enlace de la licencia:"), str(ficha.get("licencia_url") or "")))
    return "\n".join(lineas)


# Traductores: fila de carga en las listas de motores y voces.
VACIO_CARGANDO = N_(
    "Cargando paquetes de voces. Aquí aparecen los motores y las voces "
    "disponibles. Espera a que termine la carga.")
# Traductores: fila cuando el idioma elegido deja la lista vacía.
VACIO_FILTRO = N_(
    "No hay paquetes de voces con este filtro. Aquí aparecen los motores y las "
    "voces del idioma elegido. Prueba con otro idioma.")
# Traductores: fila cuando falló la consulta del catálogo.
VACIO_FALLO = N_(
    "No hay paquetes de voces instalados. Aquí aparecen los motores y las "
    "voces disponibles. Revisa la conexión y usa Reintentar.")
# Traductores: fila sin paquetes instalados.
VACIO_SIN_PAQUETES = N_(
    "No hay paquetes de voces. Aquí aparecen los motores y las voces "
    "disponibles. Instala un paquete de voces para verlos.")
# Traductores: fila de «Voces» sin coincidencias; {texto} es lo escrito en Buscar voz.
VACIO_BUSQUEDA = N_(
    "No hay voces que coincidan con «{texto}». Aquí aparecen las voces del "
    "motor y del idioma elegidos. Prueba con otro texto en Buscar voz.")
# Traductores: fila de «Voces» cuando la lista de motores ya explica el motivo.
VACIO_VOCES = N_("Aquí aparecen las voces del motor elegido.")


def texto_vacio(cargando, fallo, con_filtro) -> str:
    """La línea de una lista sin paquetes, según lo que esté pasando."""
    if cargando:
        return _(VACIO_CARGANDO)
    if con_filtro:
        return _(VACIO_FILTRO)
    if fallo:
        return _(VACIO_FALLO)
    return _(VACIO_SIN_PAQUETES)


def texto_vacio_voces() -> str:
    """La línea de «Voces» cuando los motores ya dicen por qué no hay nada."""
    return _(VACIO_VOCES)


def texto_vacio_con_busqueda(texto: str) -> str:
    """La línea de «Voces» cuando la búsqueda no coincide."""
    return _(VACIO_BUSQUEDA).format(texto=texto)


def opciones_idioma(entradas) -> list[tuple[str, str]]:
    nombres = {}
    for entrada in entradas:
        base = _base(_idioma_de(entrada))
        if base and base not in nombres:
            nombres[base] = _inicial(nombre_idioma(base))
    opciones = [(_("Todos los idiomas"), "")]
    opciones.extend((nombres[base], base) for base in
                    sorted(nombres, key=lambda codigo: nombres[codigo].casefold()))
    return opciones


def opciones_motor(entradas) -> list[tuple[str, str]]:
    nombres = {}
    for entrada in entradas:
        codigo = motor_de(entrada)
        if codigo and codigo not in nombres:
            nombres[codigo] = nombre_motor(entrada)

    def _orden(codigo):
        return (_orden_motor(codigo), nombres[codigo].casefold())

    opciones = [(_("Todos los motores"), "")]
    opciones.extend((nombres[codigo], codigo)
                    for codigo in sorted(nombres, key=_orden))
    return opciones


def idioma_inicial(entradas) -> str:
    base = _base(idioma_actual())
    if any(_base(_idioma_de(entrada)) == base for entrada in entradas):
        return base
    return ""


def filtrar(entradas, idioma="", motor="") -> list[PaqueteVoz]:
    return [entrada for entrada in entradas
            if (not idioma or _base(_idioma_de(entrada)) == idioma)
            and (not motor or motor_de(entrada) == motor)]


def ordenar(entradas) -> list[PaqueteVoz]:
    interfaz = _base(idioma_actual())

    def _clave(entrada):
        base = _base(_idioma_de(entrada))
        motor = motor_de(entrada)
        return (0 if base == interfaz else 1,
                nombre_idioma(base).casefold(),
                 _orden_motor(motor), nombre_corto(entrada).casefold())

    return sorted(entradas, key=_clave)

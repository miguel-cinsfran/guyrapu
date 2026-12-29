# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué se le exige a una ventana recorrida por la galería, sin abrirla.

Recibe los datos simples de una página —las paradas del foco y los controles
visibles— y devuelve un hallazgo por cada incumplimiento, con la muestra, la
página, el control y la regla. No toca la interfaz ni el sistema.
"""

from __future__ import annotations

import re

REGLAS = {
    "sin_nombre": "la parada no tiene nombre accesible",
    "fuera_del_tab": "el control toma foco del teclado y Tab no llega",
    "vuelta_distinta": "la vuelta no recorre las mismas paradas al revés",
    "letra_repetida": "dos controles de la página comparten letra de acceso",
    "nombre_distinto": "el nombre accesible no es el que declara la app",
    "foco_trabado": "el foco se queda trabado o se sale de la ventana",
    "fallo_muestra": "la muestra no se pudo armar o recorrer",
}

_TEXTO_FIJO = "wxStaticText"
_SIN_CONTENIDO = frozenset((
    "a", "al", "ante", "bajo", "cabe", "con", "contra", "de", "del",
    "desde", "durante", "el", "en", "entre", "hacia", "hasta", "la", "las",
    "lo", "los", "mediante", "para", "por", "según", "sin", "so", "sobre",
    "tras", "un", "una", "unos", "unas", "versus", "vía",
))
_INTERNOS_WX = frozenset((
    "button", "checkbox", "choice", "combobox", "dialog", "frame", "gauge",
    "listbox", "listctrl", "notebook", "panel", "progressbar", "radiobutton",
    "radiobox", "scrolledwindow", "slider", "spin", "spinctrl", "staticbox",
    "statictext", "text", "textctrl", "togglebutton", "tree", "treectrl",
    "window",
))


def hallazgo(muestra, pagina, control, regla, detalle="") -> dict:
    """Un incumplimiento con los cuatro datos de su renglón."""
    return {
        "muestra": muestra,
        "pagina": pagina,
        "control": control,
        "regla": regla,
        "detalle": detalle,
    }


def formatear(dato) -> str:
    """El renglón de un incumplimiento: muestra, página, control y regla."""
    detalle = dato.get("detalle") or REGLAS.get(dato.get("regla"), "")
    return (
        f"{dato.get('muestra')} · {dato.get('pagina') or 'base'} · "
        f"{dato.get('control') or 'ventana'} · {dato.get('regla')}: {detalle}")


def fallo_recorrido(muestra, pagina, motivo) -> dict:
    """Lo que se anota cuando el foco no se puede recorrer entero."""
    return hallazgo(muestra, pagina, "ventana", "foco_trabado", str(motivo))


def fallo_muestra(muestra, motivo) -> dict:
    """Lo que se anota cuando la muestra ni siquiera se pudo armar."""
    return hallazgo(muestra, None, "ventana", "fallo_muestra", str(motivo))


def letra_de_etiqueta(etiqueta) -> str | None:
    """La letra tras el primer `&` simple de un rótulo, en minúscula."""
    texto = str(etiqueta or "")
    indice = 0
    while indice < len(texto):
        if texto[indice] != "&":
            indice += 1
            continue
        if indice + 1 < len(texto) and texto[indice + 1] == "&":
            indice += 2
            continue
        siguiente = texto[indice + 1] if indice + 1 < len(texto) else ""
        return siguiente.casefold() if siguiente.isalpha() else None
    return None


def letra_de_atajo(atajo) -> str | None:
    """La letra de un atajo MSAA del tipo `Alt+x`, en minúscula."""
    partes = [parte.strip() for parte in str(atajo or "").split("+")
              if parte.strip()]
    if len(partes) < 2:
        return None
    if not any(parte.casefold() in ("alt", "alt gr", "altgr")
               for parte in partes[:-1]):
        return None
    ultima = partes[-1]
    if len(ultima) == 1 and ultima.isalpha():
        return ultima.casefold()
    return None


def _id_de(datos):
    for clave in ("id", "hwnd"):
        valor = datos.get(clave)
        if valor not in (None, ""):
            return valor
    return None


def _clave(datos, indice):
    ident = _id_de(datos)
    return ("id", ident) if ident is not None else ("n", indice)


def _describir_control(control, indice=0) -> str:
    nombre = str(control.get("nombre") or "").strip()
    etiqueta = str(control.get("etiqueta") or "").replace("&", "").strip()
    clase = str(control.get("clase") or "control")
    texto = nombre or etiqueta
    ident = _id_de(control)
    if texto and ident is not None:
        return f"{texto} (#{ident})"
    if texto:
        return texto
    if ident is not None:
        return f"{clase} #{ident}"
    return f"{clase} {indice + 1}"


def _describir_parada(parada) -> str:
    nombre = str(parada.get("nombre") or "").strip()
    if nombre:
        return nombre
    rol = parada.get("rol")
    ident = _id_de(parada)
    return f"sin nombre (rol={rol}, id={ident})"


def _es_radio(control) -> bool:
    return bool(control.get("boton_opcion")) or str(
        control.get("clase") or "").endswith("RadioButton")


def _es_grupo_opcion(control) -> bool:
    return str(control.get("clase") or "").endswith("RadioBox")


def _radios_permitidos(controles) -> set:
    """Un solo botón de opción por grupo es parada de Tab: el elegido, o el primero."""
    grupos = {}
    for indice, control in enumerate(controles):
        if _es_radio(control):
            grupo = control.get("grupo_opcion") or control.get("padre") or 0
            grupos.setdefault(grupo, []).append((indice, control))
    permitidos = set()
    for items in grupos.values():
        elegidos = [indice for indice, control in items
                    if control.get("elegido")]
        if elegidos:
            permitidos.update(elegidos)
            continue
        for indice, control in items:
            if (control.get("visible", True)
                    and control.get("habilitado", True)
                    and control.get("enfocable", True)):
                permitidos.add(indice)
                break
    return permitidos


def sin_nombre(datos) -> list:
    """Una parada del foco sin nombre accesible, una vez por control."""
    muestra = datos.get("muestra")
    pagina = datos.get("pagina")
    vistos = set()
    salida = []
    for indice, parada in enumerate(datos.get("paradas") or []):
        clave = _clave(parada, indice)
        if clave in vistos:
            continue
        vistos.add(clave)
        if str(parada.get("nombre") or "").strip():
            continue
        salida.append(hallazgo(
            muestra, pagina, _describir_parada(parada), "sin_nombre",
            REGLAS["sin_nombre"]))
    return salida


def _alcanzados(focos, controles) -> set:
    alcanzados = {_clave(parada, indice)
                  for indice, parada in enumerate(focos)}
    padres = {}
    for control in controles:
        ident = _id_de(control)
        if ident is not None:
            padres[ident] = control.get("padre")
    pendientes = [ident for ident in
                  {_id_de(parada) for parada in focos}
                  if ident is not None]
    while pendientes:
        ident = pendientes.pop()
        padre = padres.get(ident)
        if padre is None or ("id", padre) in alcanzados:
            continue
        alcanzados.add(("id", padre))
        pendientes.append(padre)
    return alcanzados


def fuera_del_tab(datos) -> list:
    """Un control visible, habilitado y enfocable al que Tab no llega."""
    muestra = datos.get("muestra")
    pagina = datos.get("pagina")
    paradas = datos.get("paradas") or []
    ida = [parada for parada in paradas if parada.get("fase") == "ida"]
    focos = ida if ida else paradas
    controles = datos.get("controles") or []
    alcanzados = _alcanzados(focos, controles)
    radios = _radios_permitidos(controles)
    salida = []
    for indice, control in enumerate(controles):
        if not (control.get("visible", True)
                and control.get("habilitado", True)
                and control.get("enfocable", True)):
            continue
        if control.get("misma_parada") is False:
            continue
        if _es_grupo_opcion(control):
            continue
        if _es_radio(control) and indice not in radios:
            continue
        if _clave(control, indice) in alcanzados:
            continue
        salida.append(hallazgo(
            muestra, pagina, _describir_control(control, indice),
            "fuera_del_tab", REGLAS["fuera_del_tab"]))
    return salida


def vuelta_distinta(datos) -> list:
    """La vuelta con Mayús+Tab tiene que dar las paradas de la ida al revés."""
    muestra = datos.get("muestra")
    pagina = datos.get("pagina")
    paradas = datos.get("paradas") or []
    ida = [parada for parada in paradas if parada.get("fase") == "ida"]
    vuelta = [parada for parada in paradas if parada.get("fase") == "vuelta"]
    if not ida and not vuelta:
        return []
    secuencia_ida = [_clave(parada, indice)
                     for indice, parada in enumerate(ida)]
    secuencia_vuelta = [_clave(parada, indice)
                        for indice, parada in enumerate(vuelta)]
    if secuencia_ida and secuencia_vuelta:
        primera = secuencia_ida[-1]
        if ([primera] + secuencia_vuelta) == list(
                reversed([primera] + secuencia_ida)):
            return []
    return [hallazgo(
        muestra, pagina, "recorrido", "vuelta_distinta",
        REGLAS["vuelta_distinta"])]


def _es_texto_fijo(control) -> bool:
    return str(control.get("clase") or "") == _TEXTO_FIJO


def _siguiente_etiquetado(controles, desde):
    for indice in range(desde + 1, len(controles)):
        control = controles[indice]
        if not (control.get("visible", True)
                and control.get("habilitado", True)):
            continue
        if _es_texto_fijo(control):
            continue
        if control.get("enfocable", True):
            return indice
    return None


def letra_repetida(datos) -> list:
    """Dos controles distintos, a la vista y habilitados, con la misma letra."""
    muestra = datos.get("muestra")
    pagina = datos.get("pagina")
    controles = datos.get("controles") or []
    letras = [set() for _ in controles]
    for indice, control in enumerate(controles):
        if not (control.get("visible", True)
                and control.get("habilitado", True)):
            continue
        letra = letra_de_etiqueta(control.get("etiqueta"))
        if _es_texto_fijo(control):
            if letra:
                destino = _siguiente_etiquetado(controles, indice)
                if destino is not None:
                    letras[destino].add(letra)
            continue
        if letra:
            letras[indice].add(letra)
        letra_atajo = letra_de_atajo(control.get("atajo"))
        if letra_atajo:
            letras[indice].add(letra_atajo)
    por_letra = {}
    for indice, conjunto in enumerate(letras):
        if not conjunto:
            continue
        control = controles[indice]
        clave = _clave(control, indice)
        for letra in conjunto:
            entradas = por_letra.setdefault(letra, [])
            if not any(anterior[0] == clave for anterior in entradas):
                entradas.append((clave, indice, control))
    salida = []
    for letra in sorted(por_letra):
        entradas = por_letra[letra]
        if len(entradas) < 2:
            continue
        nombres = [_describir_control(control, indice)
                   for _clave_, indice, control in entradas]
        salida.append(hallazgo(
            muestra, pagina, " y ".join(nombres), "letra_repetida",
            f"la letra «{letra.upper()}» la comparten {len(nombres)} controles"))
    return salida


def normalizar_nombre(texto) -> str:
    """Las palabras con contenido del nombre, en minúscula y sin signos."""
    palabras = re.findall(r"\w+", str(texto or "").replace("&", "").casefold())
    return " ".join(palabra for palabra in palabras
                    if palabra not in _SIN_CONTENIDO)


def _es_nombre_interno_wx(texto) -> bool:
    return str(texto or "").strip().casefold() in _INTERNOS_WX


def _es_identificador_camel(texto) -> bool:
    limpio = str(texto or "").strip()
    if not limpio or any(caracter.isspace() for caracter in limpio):
        return False
    return ("_" in limpio
            or any(caracter.isupper() for caracter in limpio[1:]))


def _compara_nombre(parada) -> bool:
    declarado = str(parada.get("declarado") or "").strip()
    if not declarado or not str(parada.get("nombre") or "").strip():
        return False
    if parada.get("elegido") or parada.get("rol") in (33, 34, 45, 60):
        return False
    # Un botón se lee por su texto, que cambia con el estado o el motivo.
    if parada.get("rol") == 43 and normalizar_nombre(parada.get("nombre")):
        return False
    clase = str(parada.get("clase") or "")
    if parada.get("boton_opcion") or clase.endswith(
            ("RadioButton", "RadioBox", "ListBox", "ListCtrl", "ListView")):
        return False
    if _es_nombre_interno_wx(declarado):
        return False
    return not _es_identificador_camel(declarado)


def nombre_distinto(datos) -> list:
    """El nombre accesible no coincide con el que declara la app con GetName."""
    muestra = datos.get("muestra")
    pagina = datos.get("pagina")
    sancionados = set()
    salida = []
    for indice, parada in enumerate(datos.get("paradas") or []):
        clave = _clave(parada, indice)
        if clave in sancionados or not _compara_nombre(parada):
            continue
        sancionados.add(clave)
        nombre = str(parada.get("nombre") or "")
        declarado = str(parada.get("declarado") or "").strip()
        palabras_lector = set(normalizar_nombre(nombre).split())
        palabras_declaradas = set(normalizar_nombre(declarado).split())
        if palabras_declaradas <= palabras_lector:
            continue
        ident = _id_de(parada)
        control = (f"{declarado} (#{ident})" if ident is not None
                   else declarado)
        salida.append(hallazgo(
            muestra, pagina, control, "nombre_distinto",
            f"el lector dice «{nombre}» y la app declara «{declarado}»"))
    return salida


def analizar(datos) -> list:
    """Todos los incumplimientos de una página recorrida."""
    hallazgos = []
    for funcion in (sin_nombre, fuera_del_tab, vuelta_distinta,
                    letra_repetida, nombre_distinto):
        hallazgos.extend(funcion(datos))
    return hallazgos

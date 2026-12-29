# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo se lee lo que Windows entrega en cada parada de una ventana.

Corre dentro de la aplicación: lee por MSAA el control que tiene el foco,
recorre la ventana con la cadena de foco de wx y arma una lista de paradas.
La línea de cada parada se arma con una función pura, también usable fuera.
"""

from __future__ import annotations

import ctypes
from ctypes import wintypes

from qa import valores_de_la_pc
from qa.nvda import ficha_acciones, ficha_contorno, ficha_opciones, transcripcion

TOPE_PARADAS = 150
OBJID_CLIENT = 0xFFFFFFFC
CHILDID_SELF = 0

_ESTADOS_MSAA = (
    (0x1, "UNAVAILABLE"), (0x2, "SELECTED"), (0x4, "FOCUSED"),
    (0x10, "CHECKED"), (0x20, "MIXED"), (0x40, "READONLY"),
    (0x80, "HOTTRACKED"), (0x100, "DEFAULT"), (0x200, "EXPANDED"),
    (0x400, "COLLAPSED"), (0x800, "BUSY"), (0x1000, "FLOATING"),
    (0x2000, "MARQUEED"), (0x4000, "ANIMATED"), (0x8000, "INVISIBLE"),
    (0x10000, "OFFSCREEN"), (0x20000, "SIZEABLE"),
    (0x40000, "MOVEABLE"), (0x80000, "SELFVOICING"),
    (0x100000, "FOCUSABLE"), (0x200000, "SELECTABLE"),
    (0x400000, "LINKED"), (0x800000, "TRAVERSED"),
    (0x1000000, "MULTISELECTABLE"), (0x2000000, "EXTSELECTABLE"),
    (0x4000000, "ALERT_LOW"), (0x8000000, "ALERT_MEDIUM"),
    (0x10000000, "ALERT_HIGH"), (0x20000000, "PROTECTED"),
    (0x40000000, "HASPOPUP"),
)

_MODULO_OLEACC = None
_USUARIO = ctypes.WinDLL("user32", use_last_error=True)
_USUARIO.GetFocus.restype = wintypes.HWND


def _hwnd_con_foco() -> int:
    return int(_USUARIO.GetFocus() or 0)


def estados_de(mascara) -> list[str]:
    """Los nombres MSAA de la máscara, ordenados y sin FOCUSED."""
    if not isinstance(mascara, int):
        return []
    return sorted(
        nombre for bit, nombre in _ESTADOS_MSAA
        if mascara & bit and nombre != "FOCUSED")


def _modulo_oleacc():
    global _MODULO_OLEACC
    if _MODULO_OLEACC is None:
        import comtypes.client
        _MODULO_OLEACC = comtypes.client.GetModule("oleacc.dll")
    return _MODULO_OLEACC


def _obtener_accesible(hwnd):
    modulo = _modulo_oleacc()
    from comtypes import GUID

    puntero = ctypes.POINTER(modulo.IAccessible)()
    funcion = ctypes.oledll.oleacc.AccessibleObjectFromWindow
    funcion.argtypes = [
        wintypes.HWND, wintypes.DWORD, ctypes.POINTER(GUID),
        ctypes.POINTER(ctypes.POINTER(modulo.IAccessible))]
    funcion.restype = ctypes.HRESULT
    funcion(hwnd, OBJID_CLIENT,
            ctypes.byref(modulo.IAccessible._iid_),
            ctypes.byref(puntero))
    return puntero


def _valor_variante(valor):
    from comtypes.automation import VARIANT
    return valor.value if isinstance(valor, VARIANT) else valor


def _leer_propiedad(objeto, nombre, hijo=CHILDID_SELF):
    try:
        valor = getattr(objeto, nombre)
        if callable(valor):
            valor = valor() if hijo is None else valor(hijo)
    except Exception:
        return None
    return _valor_variante(valor)


def _cadena(valor) -> str:
    return "" if valor is None else str(valor)


def _entero(valor):
    if valor is None or valor == "":
        return ""
    try:
        return int(valor)
    except (TypeError, ValueError):
        return ""


def _leer_propiedades(objeto, hijo=CHILDID_SELF) -> dict:
    estados = _entero(_leer_propiedad(objeto, "accState", hijo))
    return {
        "nombre": _cadena(_leer_propiedad(objeto, "accName", hijo)),
        "rol": _entero(_leer_propiedad(objeto, "accRole", hijo)),
        "estados": estados_de(estados if isinstance(estados, int) else 0),
        "valor": _cadena(_leer_propiedad(objeto, "accValue", hijo)),
        "descripcion": _cadena(
            _leer_propiedad(objeto, "accDescription", hijo)),
        "atajo": _cadena(_leer_propiedad(objeto, "accKeyboardShortcut", hijo)),
    }


def _normalizar_seleccion(valor):
    if isinstance(valor, (tuple, list)):
        return next((normal for item in valor
                     if (normal := _normalizar_seleccion(item)) is not None),
                    None)
    if isinstance(valor, int) and not isinstance(valor, bool):
        return ("hijo", valor) if valor > 0 else None
    return None if valor is None else ("objeto", valor)


def _leer_elegido(accesible, seleccion):
    if seleccion is None:
        return None
    tipo, valor = seleccion
    if tipo == "hijo":
        datos = _leer_propiedades(accesible, valor)
    else:
        if not hasattr(valor, "accName"):
            try:
                valor = valor.QueryInterface(_modulo_oleacc().IAccessible)
            except Exception:
                return None
        datos = _leer_propiedades(valor, CHILDID_SELF)
    return {"nombre": datos["nombre"], "rol": datos["rol"],
            "estados": datos["estados"]}


def _elegido_desplegable(accesible):
    total = _entero(_leer_propiedad(accesible, "accChildCount", None))
    for indice in range(1, (total if isinstance(total, int) else 0) + 1):
        hijo = _leer_propiedad(accesible, "accChild", indice)
        try: lista = hijo.accNavigate(7, CHILDID_SELF)
        except Exception: continue
        if lista is None:
            continue
        cantidad = _entero(_leer_propiedad(lista, "accChildCount", None))
        for item in range(1, (cantidad if isinstance(cantidad, int) else 0)
                          + 1):
            datos = _leer_propiedades(lista, item)
            if "SELECTED" in datos["estados"]:
                return {clave: datos[clave]
                        for clave in ("nombre", "rol", "estados")}
    return None


def _vacio() -> dict:
    return {"nombre": "", "rol": "", "estados": [], "valor": "",
            "descripcion": "", "atajo": "", "grupo": "",
            "dentro_de": [], "renglon": None, "elegido": None}


def _propiedades_de(hwnd) -> dict:
    try: return _leer_propiedades(_obtener_accesible(hwnd))
    except Exception: return {}


def leer_msaa(hwnd) -> dict:
    """Lo que MSAA entrega del objeto cliente de una ventana."""
    datos = _vacio()
    datos["grupo"] = ficha_contorno.grupo_de(hwnd)
    datos["renglon"] = ficha_contorno.renglon_del_cursor(hwnd)
    datos["dentro_de"] = ficha_contorno.contenedores_de(hwnd, _propiedades_de)
    try:
        accesible = _obtener_accesible(hwnd)
    except Exception:
        return datos
    datos.update(_leer_propiedades(accesible, CHILDID_SELF))
    try:
        seleccion = _normalizar_seleccion(
            _leer_propiedad(accesible, "accSelection", None))
        if seleccion is None and datos["rol"] == 46:
            elegido = _elegido_desplegable(accesible)
        else:
            elegido = _leer_elegido(accesible, seleccion)
    except Exception:
        elegido = None
    datos["elegido"] = elegido
    return datos


def leer_control(control) -> dict:
    try:
        hwnd = control.GetHandle()
    except Exception:
        return _vacio()
    if not hwnd:
        return _vacio()
    datos = leer_msaa(hwnd)
    if datos.get("rol") == 52:
        foco = _hwnd_con_foco()
        if foco and foco != hwnd:
            datos = leer_msaa(foco)
    if datos.get("rol") == 60:
        indice = control.GetSelection()
        if 0 <= indice < control.GetPageCount():
            datos["nombre"] = str(control.GetPageText(indice))
    datos["acciones"] = ficha_acciones.leer(control)
    datos["opciones"] = ficha_opciones.leer_control(control, datos.get("rol"))
    return datos


def _normalizar(valor, valores) -> str:
    texto = "" if valor is None else str(valor)
    return valores_de_la_pc.normalizar(transcripcion._sin_temporal(texto), valores)


def _estados(valores) -> list[str]:
    return sorted(
        str(estado) for estado in valores or ()
        if str(estado).casefold() != "focused")


def renglon(parada, valor_variable=(), valores=()) -> str:
    """Arma el renglón de una parada, con los valores de la PC ya puestos."""
    nombre = _normalizar(parada.get("nombre"), valores)
    variable = parada.get("nombre") in valor_variable
    rol = parada.get("rol")
    rol = "" if rol is None else rol
    valor = "" if variable else _normalizar(parada.get("valor"), valores)
    descripcion = _normalizar(parada.get("descripcion"), valores)
    atajo = _normalizar(parada.get("atajo"), valores)
    grupo = _normalizar(parada.get("grupo"), valores)
    linea = (
        f"fase={parada.get('fase')} nombre={nombre!r} rol={rol!r} "
        f"estados={_estados(parada.get('estados'))!r} valor={valor!r} "
        f"descripcion={descripcion!r} atajo={atajo!r} grupo={grupo!r}")
    dentro = [(rol_c, _normalizar(nombre_c, valores))
              for rol_c, nombre_c in parada.get("dentro_de") or ()]
    linea += f" dentro_de={dentro!r}"
    if parada.get("renglon") is not None and not variable:
        linea += f" renglon={_normalizar(parada['renglon'], valores)!r}"
    elegido = parada.get("elegido")
    if elegido:
        nombre_e = _normalizar(elegido.get("nombre"), valores)
        rol_e = elegido.get("rol")
        rol_e = "" if rol_e is None else rol_e
        linea += (
            f" elegido_nombre={nombre_e!r} elegido_rol={rol_e!r} "
            f"elegido_estados={_estados(elegido.get('estados'))!r}")
    normalizar = lambda valor: _normalizar(valor, valores)
    extras = ficha_acciones.armar(parada.get("acciones"), normalizar)
    if not variable:
        extras += ficha_opciones.armar(parada.get("opciones"), normalizar)
    for extra in extras:
        linea += "\n" + extra
    return linea


def texto(cuadro, paradas, valor_variable=()) -> str:
    """La ficha entera: cabecera, un renglón por parada y salto final."""
    valores = valores_de_la_pc.calcular()
    lineas = ficha_contorno.lineas_cuadro(
        cuadro, valor_variable, lambda valor: _normalizar(valor, valores))
    lineas.extend(renglon(parada, valor_variable, valores)
                  for parada in paradas)
    return "\n".join(lineas) + "\n"


def _es_libro(control) -> bool:
    return all(hasattr(control, nombre) for nombre in
               ("GetPageCount", "GetPage", "GetCurrentPage", "GetSelection"))


def _libro_de(control):
    actual = control
    while actual is not None:
        if _es_libro(actual):
            return actual
        try:
            actual = actual.GetParent()
        except Exception:
            return None
    return None


def _pagina_de(control, libro):
    actual = control
    while actual is not None and actual is not libro:
        try:
            indice = libro.FindPage(actual)
        except Exception:
            return -1
        if indice >= 0:
            return indice
        actual = actual.GetParent()
    return -1


def _foco(ventana, invertir=False):
    hijos = list(ventana.GetChildren())
    if invertir:
        hijos.reverse()
    for hijo in hijos:
        try:
            if not hijo.IsEnabled() or not ficha_contorno.visible(hijo):
                continue
            if hijo.AcceptsFocus() and hijo.AcceptsFocusFromKeyboard():
                return hijo
        except Exception:
            continue
        encontrado = _foco(hijo, invertir)
        if encontrado is not None:
            return encontrado
    return None


def _navegar(ctrl, atras: bool):
    import wx

    bandera = (wx.NavigationKeyEvent.IsBackward if atras
               else wx.NavigationKeyEvent.IsForward)
    try: return bool(ctrl.Navigate(bandera))
    except Exception: return False


def _mover_foco(objetivo, atras: bool):
    import wx

    ctrl = wx.Window.FindFocus()
    if ctrl is None or wx.GetTopLevelParent(ctrl) is not objetivo:
        ctrl = _foco(objetivo)
        if ctrl is None:
            raise RuntimeError("la ventana no tiene controles que tomen foco")
        ctrl.SetFocus()
        ctrl = wx.Window.FindFocus() or ctrl
    if isinstance(ctrl, wx.Notebook) and not atras:
        pagina = ctrl.GetCurrentPage()
        destino = _foco(pagina) if pagina is not None else None
        if destino is not None:
            destino.SetFocus()
            return wx.Window.FindFocus() or destino
    _navegar(ctrl, atras)
    despues = wx.Window.FindFocus()
    if despues is None or wx.GetTopLevelParent(despues) is not objetivo:
        raise RuntimeError("el foco salió de la ventana recorrida")
    return despues


def _hwnd(control) -> int:
    try: return int(control.GetHandle() or 0)
    except Exception: return 0


def _sentido(objetivo, paradas, inicial, atras, fase) -> None:
    import wx

    for _ in range(TOPE_PARADAS):
        control = _mover_foco(objetivo, atras)
        paradas.append({"fase": fase, **leer_control(control)})
        wx.SafeYield()
        if _hwnd(control) == inicial:
            return
    raise RuntimeError(
        f"{fase} no volvió al primer control en {TOPE_PARADAS} paradas")


def recorrer(ventana, titulo) -> dict:
    """Recorre la ventana con foco: ida con Tab, vuelta al revés."""
    import wx

    objetivo = ficha_contorno.ventana_por_titulo(ventana, titulo)
    cuadro = ficha_contorno.leer_cuadro(objetivo)
    foco = wx.Window.FindFocus()
    libro = _libro_de(foco) if foco is not None else None
    if (libro is not None
            and _pagina_de(foco, libro) not in (-1, libro.GetSelection())):
        pagina = libro.GetCurrentPage()
        if pagina is not None:
            foco = _foco(pagina) or foco
    if (foco is None or wx.GetTopLevelParent(foco) is not objetivo
            or not ficha_contorno.visible(foco)):
        foco = _foco(objetivo)
    if foco is None:
        raise RuntimeError("la ventana no tiene controles que tomen foco")
    if wx.Window.FindFocus() is not foco:
        foco.SetFocus()
        foco = wx.Window.FindFocus() or foco
    inicial = _hwnd(foco)
    if not inicial:
        raise RuntimeError("el primer control no tiene ventana")
    paradas = []
    _sentido(objetivo, paradas, inicial, False, "ida")
    _sentido(objetivo, paradas, inicial, True, "vuelta")
    return {"cuadro": cuadro, "paradas": paradas}

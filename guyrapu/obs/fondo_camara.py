# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo se pone, se lee y se mide el fondo de una cámara en OBS.

Una sola razón para cambiar: qué filtro y qué fuente de fondo dejan a una
cámara con el fondo pedido, cómo se lee ese estado de OBS y cómo se mide la
captura. Recibe un cliente con `pedir(tipo, datos=None, parada=None)` como
`obs_camara` y no crea conexiones ni decide nada de vivo ni de MCP.
"""

from __future__ import annotations

import base64
import os
from dataclasses import dataclass

from guyrapu.core import esperas
from guyrapu.core.idioma import N_, _
from guyrapu.obs import (fondo_geometria, fondo_lectura, formas_fondo,
                         obs_cliente, obs_png, tipos_obs)

# Fijo, sin traducir: es un identificador dentro de OBS y así se reconoce el
# filtro de Guyrapu en cualquier idioma.
FILTRO = "Guyrapu fondo"
# Clave propia en los ajustes del fondo con el UUID de la cámara; no cambia
# si la cámara cambia de nombre.
CLAVE_CAMARA = "guyrapu_camara"

# Traductores: nombre visible de la fuente de fondo, con la cámara.
NOMBRE_FONDO = N_("Fondo de {camara}")

# OBS dibuja con el filtro nuevo un momento después de aplicarlo: la medida
# se vuelve a pedir hasta un segundo y medio antes de responder.
ESPERA_MEDIDA = 1.5
PASO_MEDIDA = 0.25

MONITOR_NINGUNA = "OBS_MONITORING_TYPE_NONE"
_CLASES = {"imagen": tipos_obs.IMAGEN, "video": tipos_obs.VIDEO}

FALTA_FORMA = N_(
    "Falta el complemento de IA o una tela verde para eliminar el fondo de "
    "la cámara.")
ARCHIVO_FALTA = N_("No se encuentra el archivo del fondo: {archivo}.")
ARCHIVO_MODO = N_(
    "El archivo {archivo} no es del tipo {modo} que se pidió para el fondo.")
CAPTURA_ILEGIBLE = N_(
    "La captura de la cámara no se pudo leer: no se puede saber.")


@dataclass(frozen=True, slots=True)
class Estado:
    """Cómo está el fondo de una cámara, leído de lo que hay en OBS."""

    modo: str = "ninguno"
    forma: str = ""
    intensidad: float = 0.0
    archivo: str = ""


def _datos(cliente, tipo, datos=None, parada=None):
    respuesta = cliente.pedir(tipo, datos, parada)
    return (respuesta or {}).get("responseData", respuesta or {})


def _entradas(cliente):
    return _datos(cliente, "GetInputList").get("inputs", ()) or ()


def _uuid(cliente, camara):
    for entrada in _entradas(cliente):
        if entrada.get("inputName", "") == camara:
            return entrada.get("inputUuid", "")
    return ""


def _clase(cliente, nombre):
    for entrada in _entradas(cliente):
        if entrada.get("inputName", "") == nombre:
            return entrada.get("inputKind", "")
    return ""


def _nombre_fondo(camara):
    return _(NOMBRE_FONDO).format(camara=camara)


def forma_por_defecto(cliente, modo):
    """La primera forma de la tabla que OBS ofrece para ese modo."""
    kinds = set(_datos(cliente, "GetSourceFilterKindList").get(
        "sourceFilterKinds", ()) or ())
    for forma in formas_fondo.FORMAS:
        tipo = forma.filtros.get(modo)
        if tipo and tipo in kinds:
            return forma
    return None


def _elegir_forma(cliente, modo, forma_id):
    forma = formas_fondo.forma(forma_id) if forma_id else None
    if forma_id and (forma is None or modo not in forma.filtros):
        return None
    return forma or forma_por_defecto(cliente, modo)


def _factoria(cliente, tipo):
    return _datos(cliente, "GetSourceFilterDefaultSettings", {
        "filterKind": tipo}).get("defaultFilterSettings", {}) or {}


def _filtro_propio(filtros):
    return next((filtro for filtro in filtros
                 if filtro.get("filterName") == FILTRO), None)


def _dejar_filtro(cliente, camara, filtros, forma, modo, intensidad):
    """Deja el filtro de Guyrapu con la forma y los ajustes pedidos."""
    tipo = forma.filtros[modo]
    ajustes = formas_fondo.ajustes(
        forma, modo, intensidad, _factoria(cliente, tipo))
    propio = _filtro_propio(filtros)
    if propio is not None and propio.get("filterKind") != tipo:
        _datos(cliente, "RemoveSourceFilter",
               {"sourceName": camara, "filterName": FILTRO})
        propio = None
    if propio is None:
        _datos(cliente, "CreateSourceFilter", {
            "sourceName": camara, "filterName": FILTRO,
            "filterKind": tipo, "filterSettings": ajustes})
    else:
        _datos(cliente, "SetSourceFilterSettings", {
            "sourceName": camara, "filterName": FILTRO,
            "filterSettings": ajustes, "overlay": False})


def _ajustes_fondo(modo, archivo, uuid):
    if modo == "imagen":
        return {"file": archivo, CLAVE_CAMARA: uuid}
    return {
        "is_local_file": True, "local_file": archivo,
        "looping": True, "restart_on_activate": True,
        "close_when_inactive": True, CLAVE_CAMARA: uuid,
    }


def _entradas_fondo(cliente, uuid):
    """Los nombres de las entradas de fondo de esa cámara, por su UUID."""
    nombres = []
    for entrada in _entradas(cliente):
        nombre = entrada.get("inputName", "")
        if not nombre:
            continue
        ajustes = _datos(cliente, "GetInputSettings", {
            "inputName": nombre}).get("inputSettings", {}) or {}
        if ajustes.get(CLAVE_CAMARA) == uuid:
            nombres.append(nombre)
    return nombres


def _limpiar_fondos(cliente, uuid):
    # RemoveInput no borra una entrada que sigue en una escena: solo la saca
    # de la escena al aire y responde éxito (medido el 05/12/2026 contra OBS
    # 33.0.3). Se quita el elemento de cada escena y después la entrada, como
    # `obs_camara_nueva._quitar_sonda`.
    for nombre in _entradas_fondo(cliente, uuid):
        for escena in _datos(cliente, "GetSceneList").get(
                "scenes", ()) or ():
            nombre_escena = escena.get("sceneName", "")
            elementos = _datos(cliente, "GetSceneItemList", {
                "sceneName": nombre_escena}).get("sceneItems", ()) or ()
            for elemento in elementos:
                if (elemento.get("sourceName") == nombre
                        and elemento.get("sceneItemId") is not None):
                    _datos(cliente, "RemoveSceneItem", {
                        "sceneName": nombre_escena,
                        "sceneItemId": elemento.get("sceneItemId")})
        _datos(cliente, "RemoveInput", {"inputName": nombre})


def _escenas_con(cliente, camara):
    escenas = []
    for escena in _datos(cliente, "GetSceneList").get("scenes", ()) or ():
        nombre = escena.get("sceneName", "")
        elementos = _datos(cliente, "GetSceneItemList",
                           {"sceneName": nombre}).get("sceneItems", ()) or ()
        if any(elemento.get("sourceName") == camara for elemento in elementos):
            escenas.append(nombre)
    return escenas


def _poner_fondo(cliente, camara, uuid, modo, archivo):
    """Crea o cambia la fuente de fondo y la deja detrás de la cámara."""
    clase = _CLASES[modo]
    existente = _entradas_fondo(cliente, uuid)
    if existente and _clase(cliente, existente[0]) != clase:
        _datos(cliente, "RemoveInput", {"inputName": existente[0]})
        existente = []
    if existente:
        nombre = existente[0]
        _datos(cliente, "SetInputSettings", {
            "inputName": nombre,
            "inputSettings": _ajustes_fondo(modo, archivo, uuid)})
    else:
        escenas = _escenas_con(cliente, camara)
        nombre = _nombre_fondo(camara)
        _datos(cliente, "CreateInput", {
            "sceneName": escenas[0] if escenas else "",
            "inputName": nombre, "inputKind": clase,
            "inputSettings": _ajustes_fondo(modo, archivo, uuid),
            "sceneItemEnabled": True})
    if modo == "video":
        _datos(cliente, "SetInputMute",
               {"inputName": nombre, "inputMuted": True})
        _datos(cliente, "SetInputAudioMonitorType",
               {"inputName": nombre, "monitorType": MONITOR_NINGUNA})
    _detras_de_camara(cliente, camara, nombre)


def _detras_de_camara(cliente, camara, nombre):
    for escena in _escenas_con(cliente, camara):
        elementos = _datos(cliente, "GetSceneItemList",
                           {"sceneName": escena}).get("sceneItems", ()) or ()
        if not any(elemento.get("sourceName") == nombre
                   for elemento in elementos):
            _datos(cliente, "CreateSceneItem", {
                "sceneName": escena, "sourceName": nombre})
            elementos = _datos(cliente, "GetSceneItemList",
                               {"sceneName": escena}).get(
                                   "sceneItems", ()) or ()
        for tipo, datos in fondo_geometria.pedidos_fondo(
                elementos, camara, nombre):
            _datos(cliente, tipo, {"sceneName": escena, **datos})


def _comprobar_archivo(modo, archivo):
    if not archivo or not os.path.isfile(archivo):
        raise obs_cliente.ObsError(_(ARCHIVO_FALTA).format(archivo=archivo))
    if formas_fondo.modo_de_archivo(archivo) != modo:
        raise obs_cliente.ObsError(
            _(ARCHIVO_MODO).format(archivo=archivo, modo=modo))


def aplicar(cliente, camara, modo, archivo=None, forma="", intensidad=50):
    """Deja la cámara con el fondo pedido, o sin fondo con `ninguno`."""
    if modo not in formas_fondo.MODOS:
        raise ValueError("modo de fondo desconocido: %r" % (modo,))
    filtros = _datos(cliente, "GetSourceFilterList",
                     {"sourceName": camara}).get("filters", ()) or ()
    uuid = _uuid(cliente, camara)
    if modo == "ninguno":
        if _filtro_propio(filtros) is not None:
            _datos(cliente, "RemoveSourceFilter",
                   {"sourceName": camara, "filterName": FILTRO})
        _limpiar_fondos(cliente, uuid)
        return
    con_archivo = modo in formas_fondo.EXTENSIONES
    modo_filtro = "quitar" if con_archivo else modo
    elegida = _elegir_forma(cliente, modo_filtro, forma)
    if elegida is None:
        raise obs_cliente.ObsError(_(FALTA_FORMA))
    if con_archivo:
        _comprobar_archivo(modo, archivo)
    _dejar_filtro(cliente, camara, filtros, elegida, modo_filtro, intensidad)
    if con_archivo:
        _poner_fondo(cliente, camara, uuid, modo, archivo)


def _forma_de(filtro, modo):
    tipo = (filtro or {}).get("filterKind")
    for forma in formas_fondo.FORMAS:
        if forma.filtros.get(modo) == tipo:
            return forma
    return None


def _modo_del_filtro(propio, ajustes):
    tipo = propio.get("filterKind")
    if tipo == "nv_background_blur_filter":
        return "desenfocar"
    if tipo == "background_removal":
        if ajustes.get("v2_BlurBg") or float(
                ajustes.get("blur_background", 0) or 0) > 0:
            return "desenfocar"
    return "quitar"


def _intensidad(cliente, modo, forma, ajustes):
    if forma is None:
        return 0.0
    fabrica = _factoria(cliente, forma.filtros[modo])
    for valor in range(0, 101):
        if formas_fondo.ajustes(forma, modo, valor, fabrica) == ajustes:
            return float(valor)
    return 0.0


def estado(cliente, camara) -> Estado:
    """Cómo está el fondo de la cámara, a partir de lo que hay en OBS."""
    filtros = _datos(cliente, "GetSourceFilterList",
                     {"sourceName": camara}).get("filters", ()) or ()
    propio = _filtro_propio(filtros)
    forma_id = ""
    intensidad = 0.0
    modo = "ninguno"
    if propio is not None:
        ajustes = _datos(cliente, "GetSourceFilter", {
            "sourceName": camara, "filterName": FILTRO}).get(
                "filterSettings", {}) or {}
        modo = _modo_del_filtro(propio, ajustes)
        forma = _forma_de(propio, modo)
        if forma is not None:
            forma_id = forma.id
            intensidad = _intensidad(cliente, modo, forma, ajustes)
    fondo = next((n for n in _entradas_fondo(cliente, _uuid(cliente, camara))
                  if _clase(cliente, n) in (tipos_obs.IMAGEN,
                                            tipos_obs.VIDEO)), None)
    if fondo:
        modo = ("imagen" if _clase(cliente, fondo) == tipos_obs.IMAGEN
                else "video")
        ajustes_fondo = _datos(cliente, "GetInputSettings", {
            "inputName": fondo}).get("inputSettings", {}) or {}
        clave = "file" if modo == "imagen" else "local_file"
        return Estado(modo, forma_id, intensidad, ajustes_fondo.get(clave, ""))
    return Estado(modo, forma_id, intensidad, "")


def medir(cliente, camara):
    """La medida del alfa de la captura de la cámara y su frase."""
    try:
        datos = _datos(cliente, "GetSourceScreenshot", {
            "sourceName": camara, "imageFormat": "png"})
        png = _decodificar(datos.get("imageData", ""))
        medida = obs_png.medir_alfa(png)
    except Exception:
        medida = None
    if medida is None:
        return None, _(CAPTURA_ILEGIBLE)
    return medida, fondo_lectura.frase(medida)


def medir_con_espera(cliente, camara, modo, parada=None):
    """El estado y la medida, esperando a que OBS dibuje con el filtro nuevo.

    Vuelve a leer hasta que el fondo quedó en `modo` y la captura se puede
    medir, hasta un segundo y medio. Devuelve (estado, frase).
    """
    def consultar():
        return (estado(cliente, camara), medir(cliente, camara))

    resultado = esperas.esperar(
        consultar,
        lambda valor: valor[0].modo == modo and valor[1][0] is not None,
        cadencia=esperas.Fija(PASO_MEDIDA), parada=parada,
        plazo=ESPERA_MEDIDA)
    nuevo, (medida, frase) = resultado.valor
    if medida is None:
        frase = _(CAPTURA_ILEGIBLE)
    return nuevo, frase


def _decodificar(texto):
    texto = str(texto or "")
    if "," in texto:
        texto = texto.split(",", 1)[1]
    return base64.b64decode(texto)

# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Disposiciones propias: una foto de cómo quedó acomodada una escena.

Única razón para cambiar: qué es una disposición propia y cómo se saca, se
guarda y se vuelve a poner. No habla con wx. La foto de cada fuente es la
misma que restablece la app y se repone con su misma función.
"""

from __future__ import annotations

from guyrapu.core import archivos, diagnostico, rutas_escena
from guyrapu.obs import disenos_guardados, restablecimiento

logger = diagnostico.obtener_logger(__name__)

_RESTAURADOR = restablecimiento.RegistroRestablecimiento()


def _ruta_de(ruta):
    return ruta or rutas_escena.disposiciones_propias()


def capturar(gestor, escena):
    """La foto de la escena: el lienzo y cada fuente con lo que se restablece."""
    lienzo = gestor.instantanea(escena)
    return {
        "escena": escena,
        "ancho": lienzo.lienzo_ancho,
        "alto": lienzo.lienzo_alto,
        "fuentes": [
            {"nombre": fuente,
             "foto": restablecimiento.instantanea(gestor, escena, fuente)}
            for fuente in gestor.fuentes(escena)],
    }


def aplicar(gestor, disposicion, escena) -> tuple:
    """Repone la foto en la escena. Devuelve las que faltan y las sin foto.

    Las fuentes de la foto que ya no están se saltan, y las de la escena que
    la foto no trae quedan como estaban. Las capas se reponen de atrás hacia
    adelante para que el orden final sea el guardado.
    """
    actuales = gestor.fuentes(escena)
    en_escena = set(actuales)
    en_foto = {entrada["nombre"] for entrada in disposicion["fuentes"]}
    saltadas = [entrada["nombre"] for entrada in disposicion["fuentes"]
                if entrada["nombre"] not in en_escena]
    sin_foto = [nombre for nombre in actuales if nombre not in en_foto]
    for entrada in disposicion["fuentes"]:
        if entrada["nombre"] in en_escena:
            _RESTAURADOR.restaurar_forma(
                gestor, escena, entrada["nombre"], entrada["foto"])
    for entrada in reversed(disposicion["fuentes"]):
        foto = entrada["foto"]
        if foto["capa"] is not None and entrada["nombre"] in en_escena:
            gestor.mover_capa(escena, foto["capa"], fuente=entrada["nombre"])
    return saltadas, sin_foto


def _motivo_de_descarte(datos):
    """El motivo por el que una entrada no sirve, o None si es válida."""
    if not isinstance(datos, dict):
        return "la entrada no es un objeto"
    nombre = datos.get("nombre")
    if not isinstance(nombre, str) or not nombre.strip():
        return "la entrada no tiene nombre"
    if not isinstance(datos.get("escena"), str):
        return f"la escena de la disposición {nombre.strip()} no es texto"
    for campo in ("ancho", "alto"):
        valor = datos.get(campo)
        if isinstance(valor, bool) or not isinstance(valor, int):
            return f"el {campo} de la disposición {nombre.strip()} no es un entero"
    fuentes = datos.get("fuentes")
    if not isinstance(fuentes, list):
        return f"las fuentes de la disposición {nombre.strip()} no son una lista"
    for entrada in fuentes:
        if not isinstance(entrada, dict):
            return f"una fuente de la disposición {nombre.strip()} no es un objeto"
        if not isinstance(entrada.get("nombre"), str):
            return f"una fuente de la disposición {nombre.strip()} no tiene nombre"
        if not isinstance(entrada.get("foto"), dict):
            return f"una foto de la disposición {nombre.strip()} no es un objeto"
    return None


def cargar(ruta=None) -> list:
    """Las disposiciones como pares (nombre, entrada), en su orden.

    Un archivo que falta, está roto o no es una lista se lee como lista
    vacía. Las entradas inválidas se descartan y se registran, sin tirar las
    que sí sirven ni lanzar.
    """
    datos = archivos.leer_json(_ruta_de(ruta), [])
    if not isinstance(datos, list):
        logger.warning("El archivo de disposiciones propias no es una lista")
        return []
    disposiciones = []
    for indice, entrada in enumerate(datos, 1):
        motivo = _motivo_de_descarte(entrada)
        if motivo is not None:
            logger.warning(
                "Se descartó la disposición número %s: %s", indice, motivo)
            continue
        disposiciones.append((entrada["nombre"].strip(), entrada))
    return disposiciones


def guardar(nombre, disposicion, ruta=None) -> list:
    """Guarda la disposición con ese nombre y devuelve la lista nueva.

    Un nombre que ya existe, sin distinguir mayúsculas, se reemplaza en su
    lugar y conserva el orden.
    """
    nombre = disenos_guardados._normalizar_nombre(nombre)
    if not nombre:
        raise ValueError("El nombre de la disposición no puede estar vacío")
    disposicion = dict(disposicion, nombre=nombre)
    disposiciones = cargar(ruta)
    for indice, (existente, _entrada) in enumerate(disposiciones):
        if existente.casefold() == nombre.casefold():
            disposiciones[indice] = (nombre, disposicion)
            break
    else:
        disposiciones.append((nombre, disposicion))
    _escribir(disposiciones, ruta)
    return disposiciones


def borrar(nombre, ruta=None) -> list:
    """Saca la disposición con ese nombre y devuelve la lista nueva."""
    buscado = disenos_guardados._normalizar_nombre(nombre).casefold()
    disposiciones = [
        par for par in cargar(ruta) if par[0].casefold() != buscado]
    _escribir(disposiciones, ruta)
    return disposiciones


def _escribir(disposiciones, ruta) -> None:
    archivos.escribir_json_atomico(
        _ruta_de(ruta), [entrada for _nombre, entrada in disposiciones],
        ensure_ascii=False)

# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué se sabe de cada ajuste de config.ini, en una sola declaración.

Las entradas viven en un módulo por categoría de Preferencias, dentro de
`ajustes_categorias`, y este módulo las junta siguiendo su registro. Cada una
dice: sección, clave del ini, nombre en la config en memoria, tipo, el rótulo
con que lo llama la interfaz, la categoría de Preferencias donde vive y,
cuando corresponde, el rango del control, los valores permitidos, la escala en
que se muestra un decimal o la fuente de la que salen las opciones al pedirlas.
El valor de fábrica no se copia acá: sale de `config_predeterminada`,
convertido al tipo de la entrada.

Puro: sin wx, para que lo lean la interfaz, la aplicación de IA y las pruebas
sin entorno gráfico.
"""

from __future__ import annotations

from guyrapu.core import ajustes_categorias
from guyrapu.core import config_predeterminada
from guyrapu.core import musica_decir
from guyrapu.core.ajuste import Ajuste
from guyrapu.core.ajuste import FUENTE_MOTORES_PRINCIPAL
from guyrapu.core.ajuste import FUENTE_MOTORES_SECUNDARIA
from guyrapu.core.ajuste import FUENTE_VOCES_PRINCIPAL
from guyrapu.core.ajuste import FUENTE_VOCES_SECUNDARIA


AJUSTES: tuple[Ajuste, ...] = tuple(
    entrada
    for modulo in ajustes_categorias.MODULOS
    for entrada in modulo.AJUSTES
)


def ajuste(seccion: str, clave: str) -> Ajuste:
    """La entrada de una sección y clave, o KeyError si no existe."""
    for entrada in AJUSTES:
        if entrada.seccion == seccion and entrada.clave == clave:
            return entrada
    raise KeyError((seccion, clave))


def rango(seccion: str, clave: str) -> tuple[int | float | None, int | float | None]:
    """El mínimo y el máximo de una entrada, para pasarlos al lector."""
    entrada = ajuste(seccion, clave)
    return entrada.minimo, entrada.maximo


def entero(p, seccion: str, clave: str):
    """Lee un entero acotado al rango declarado de la entrada."""
    from guyrapu.core.ini_tipado import leer_entero
    minimo, maximo = rango(seccion, clave)
    return leer_entero(p, seccion, clave, minimo, maximo)


def fabrica(entrada: Ajuste):
    """Valor de fábrica de la entrada, en la escala que se muestra."""
    texto = config_predeterminada.obtener(entrada.seccion, entrada.clave)
    return mostrado_desde_memoria(entrada, _convertir(entrada, texto))


def memoria_desde_ini(entrada: Ajuste, texto: str):
    """El valor en memoria que guarda un texto del ini para la entrada."""
    if entrada.escala is None:
        return convertir(entrada, texto)
    if not isinstance(texto, str):
        raise ValueError("el valor debe ser texto")
    valor = float(texto.strip())
    if not 0 <= valor <= 1:
        raise ValueError("valor fuera del rango de la escala")
    return round(valor, 2)


def mostrado_desde_memoria(entrada: Ajuste, valor):
    """El valor en la escala en que lo muestra Preferencias."""
    if entrada.escala is None:
        return valor
    return int(round(valor * entrada.escala))


def fila(atributo: str, seccion: str, clave: str) -> tuple:
    """La fila de una tabla de Preferencias, con los datos de la entrada."""
    entrada = ajuste(seccion, clave)
    return (atributo, entrada.seccion, entrada.clave, entrada.en_memoria,
            entrada.tipo, fabrica(entrada))


def convertir(entrada: Ajuste, texto: str):
    """El valor del tipo de la entrada, dentro de su rango y sus opciones.

    Levanta ValueError si el texto no sirve. Es la misma validación para lo
    que llega de Preferencias y de una aplicación de IA.
    """
    if not isinstance(texto, str):
        raise ValueError("el valor debe ser texto")
    crudo = texto.strip()
    if entrada.tipo is bool:
        if crudo.lower() == "true":
            return True
        if crudo.lower() == "false":
            return False
        raise ValueError("se esperaba true o false")
    if entrada.tipo is int:
        valor = int(crudo)
    elif entrada.tipo is float:
        valor = float(crudo)
    else:
        if entrada.opciones is not None and crudo not in entrada.opciones:
            raise ValueError("valor fuera de las opciones")
        return crudo
    if entrada.minimo is not None and valor < entrada.minimo:
        raise ValueError("valor por debajo del mínimo")
    if entrada.maximo is not None and valor > entrada.maximo:
        raise ValueError("valor por encima del máximo")
    return valor


def texto_ini(entrada: Ajuste, valor) -> str:
    """El valor como se escribe en config.ini, con el tipo de la entrada."""
    if entrada.tipo is bool:
        return "true" if valor else "false"
    if entrada.escala is not None:
        return f"{int(valor) / entrada.escala:.2f}"
    return str(valor)


def _convertir(entrada: Ajuste, texto: str):
    if entrada.escala is not None:
        return float(texto)
    if entrada.tipo is bool:
        return texto.strip().lower() in ("true", "yes", "1", "on")
    if entrada.tipo is int:
        return int(texto)
    if entrada.tipo is float:
        return float(texto)
    # Las conversiones especiales se toman de quien ya las define, no se copian.
    if entrada.clave == "repetir":
        from guyrapu.core.config import normalizar_repetir
        return normalizar_repetir(texto)
    if entrada.clave == "decir":
        return musica_decir.normalizar(texto)
    return texto

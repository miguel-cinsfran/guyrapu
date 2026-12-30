# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La entrada del carril para el aviso de directo sin finalizar.

El aviso se abre por el cierre de la aplicación, como cuando se elige Salir.
El estado preparado deja pendiente un directo inventado y el cierre sin
efecto; la entrada lee lo que NVDA dice al abrir el cuadro y lo cierra.
"""

from __future__ import annotations

import time

from qa.nvda import dobles_cierre, recorrido

ESPERA_PRINCIPAL = "Enlace del directo o vídeo"


def _entrada():
    return {
        "nombre": "directo_sin_finalizar",
        "menu": "Archivo > Salir",
        "titulo": "Directo sin finalizar",
        "primero": "Aceptar",
        "anuncio_inicial": True,
        "preparar": [{"clase": "estado", "nombre": dobles_cierre.ESTADO}],
        "deshacer": [{"clase": "estado", "nombre": dobles_cierre.SOLTAR}],
        "acciones": [
            {"control": "Aceptar", "gesto": "enter",
             "espera": ESPERA_PRINCIPAL, "cierra": True},
        ],
    }


def abrir(banco, entrada, cliente):
    """Abre la entrada y guarda el paso con lo dicho al abrir el cuadro."""
    from qa.nvda import app

    marca = cliente.marca() if entrada.get("anuncio_inicial") else None
    if not isinstance(marca, int):
        marca = None
    app._abrir_entrada(banco, entrada)
    if marca is None:
        return None
    recorrido._esperar_silencio(cliente, time.sleep)
    eventos = cliente.desde(marca)
    habla = [evento for evento in eventos
             if evento.get("tipo") == "habla"]
    if not habla:
        return None
    return {
        "tecla": "abrir",
        "fase": "pulsar",
        "habla": habla,
        "foco": cliente.foco_completo().get("foco") or {},
        "agotado": False,
        "ms_habla": None,
        "sonidos": [],
    }


def conducir(cliente, datos_ventana, apertura, **opciones):
    """Conduce la ventana y antepone el anuncio de apertura si lo hay."""
    datos = recorrido.conducir(cliente, datos_ventana, **opciones)
    if apertura is not None:
        datos["pasos"] = [apertura] + list(datos.get("pasos") or ())
    return datos


VENTANAS = (_entrada(),)

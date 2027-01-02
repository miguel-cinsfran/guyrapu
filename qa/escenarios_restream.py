# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Escenario de la ventana de Restream."""

from banco_app import Aplicacion, Resultado
from banco_auditoria import auditar_dialogo


def escenario_restream(app: Aplicacion, args, res: Resultado):
    """La ventana de Restream: la pestaña que abre sola y la de destinos.

    La ventana abre en Cuenta; después se elige Destinos con la orden
    `pestanas`. Los controles de una pestaña que no está seleccionada no
    existen para el servicio de accesibilidad de Windows.
    """
    cuenta = ("Estado de la cuenta", "Conectar", "Cerrar")
    auditar_dialogo(app, res, "Transmisión > Restream…", "Restream",
                    vueltas_tab=12, esperados=cuenta,
                    esperados_en_tab=cuenta)
    # Con la cuenta conectada se agregan destinos; sin ella, se la conecta.
    destinos = ("Destinos", "Agregar destino|Conectar cuenta",
                "Actualizar|Conectar cuenta", "Cerrar")
    auditar_dialogo(app, res, "Transmisión > Restream…", "Restream",
                    vueltas_tab=12, esperados_en_tab=destinos,
                    pestana="Destinos")

# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Estilos y medios guardados que necesitan los cuadros de Interacción.

Puro y sin wx. Única razón para cambiar: qué opciones de estilo y de medio
se ofrecen en los cuadros, sus índices y sus claves.
"""

from __future__ import annotations

from guyrapu.core import paths
from guyrapu.interaction import estilo_elegido, medios_guardados
from guyrapu.obs import estilo_segun_chat, estilos_aviso


class OpcionesGuardadas:
    """Los estilos y medios de un uso, cargados una vez por cuadro."""

    def __init__(self, uso):
        usuario = estilos_aviso.cargar_estilos(paths.estilos_avisos())
        por_tipo = estilo_segun_chat.predeterminados()
        self._estilos = estilos_aviso.todos(usuario)
        self._opciones = estilo_elegido.opciones(usuario, por_tipo, uso)
        self._medios = [
            str(medio.get("nombre", ""))
            for medio in medios_guardados.cargar(paths.medios())]

    def opciones_estilo(self) -> list[str]:
        return list(self._opciones)

    def indice_de_estilo(self, clave) -> int:
        return estilo_elegido.indice_de(clave, self._estilos)

    def clave_de_estilo(self, indice) -> str:
        return estilo_elegido.clave_de(indice, self._estilos)

    def nombres_medios(self) -> list[str]:
        return list(self._medios)

    def indice_de_medio(self, nombre) -> int:
        try:
            return self._medios.index(nombre) + 1
        except ValueError:
            return 0

    def nombre_de_medio(self, indice) -> str:
        if indice <= 0 or indice > len(self._medios):
            return ""
        return self._medios[indice - 1]

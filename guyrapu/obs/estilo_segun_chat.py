# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué estilo de aviso usa un tipo que sigue al diseño del chat.

Sin wx, sin red y sin OBS. Su única razón para cambiar es completar los
predeterminados que nadie marcó a partir del diseño del chat guardado.
"""

from __future__ import annotations

import configparser

from guyrapu.core import config, paths, rutas_escena
from guyrapu.core.ini_tipado import leer_booleano, leer_texto
from guyrapu.obs import disenos_chat, disenos_chat_propios, estilos_aviso


def resolver(marcados, diseno, propios=()) -> dict:
    """Completa con el estilo del diseño los tipos que no tienen uno marcado."""
    de_fabrica = disenos_chat.por_clave(diseno, propios).estilo_avisos
    marcados = marcados or {}
    return {tipo: marcados.get(tipo) or de_fabrica
            for tipo, _nombre in estilos_aviso.TIPOS}


def _diseno_que_siguen() -> str:
    """El diseño que siguen los avisos, sin escribir nada en config.ini.

    Quien ya usaba la app sigue en Clásico, que es el de Subtítulos.

    Corre en cada aviso y desde el hilo de OBS: `cargar_configuracion` migra
    y completa el archivo, y termina el hilo si no lo puede leer.
    """
    p = config._mk_parser()
    try:
        if not p.read(paths.config_ini(), encoding="utf-8"):
            return disenos_chat.POR_DEFECTO
    except (configparser.Error, OSError, UnicodeDecodeError):
        return disenos_chat.POR_DEFECTO
    if not p.has_option("sesion", "avisos_siguen_chat") \
            or not leer_booleano(p, "sesion", "avisos_siguen_chat"):
        return disenos_chat.SUBTITULOS
    return leer_texto(p, "overlay", "diseno_chat").lower()


def predeterminados() -> dict:
    """Los predeterminados de cada tipo, ya resueltos con el diseño guardado."""
    marcados = estilos_aviso.cargar_por_tipo(paths.estilos_avisos())
    propios = disenos_chat_propios.cargar(rutas_escena.disenos_chat_propios())
    return resolver(marcados, _diseno_que_siguen(), propios)


def para(clave, tipo) -> dict:
    """El estilo que le toca a algo guardado de ese tipo."""
    if tipo == "metas":
        tipo = "meta"
    usuario = estilos_aviso.cargar_estilos(paths.estilos_avisos())
    por_tipo = predeterminados()
    return estilos_aviso.buscar_para(clave, tipo, usuario, por_tipo)

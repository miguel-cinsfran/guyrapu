# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El tema de sonido: cómo se elige, se prueba con una muestra y se guarda."""

from __future__ import annotations

import wx

from guyrapu.core import config as cfg
from guyrapu.core import diagnostico
from guyrapu.core import paths
from guyrapu.core.idioma import N_, _
from guyrapu.ui import formulario
from guyrapu.ui.desplegable import crear
from guyrapu.ui.preferencias_comun import fila_label
from guyrapu.ui.tema import _tc
from guyrapu.voice import sound_player as _snd

logger = diagnostico.obtener_logger(__name__)

ETIQUETA = N_("&Tema de sonido:")
NOMBRE = N_("Tema de sonido")


def nombre_visible_tema(tema: str) -> str:
    """Nombre que muestra el combinado: traducido el predeterminado y
    con mayúscula inicial cualquier otro."""
    if tema == "default":
        # Traductores: nombre visible del tema de sonido predeterminado.
        return _("Predeterminado")
    if tema == "suave":
        # Traductores: nombre visible del tema de sonido suave.
        return _("Suave")
    return tema[:1].upper() + tema[1:]


class TemaDeSonido:
    """Rótulo y desplegable del tema, su muestra, si cambió y su guardado."""

    def __init__(self):
        self.cho_tema = None
        self._temas = []
        self._tema_inicial = ""

    def crear(self, panel, vs, etiqueta=None):
        rotulo = fila_label(panel, _(etiqueta or ETIQUETA))
        temas = cfg.listar_temas_sonido()
        self._temas = temas
        visibles = [nombre_visible_tema(t) for t in temas]
        actual = cfg.tema_sonido_actual()
        self._tema_inicial = actual
        self.cho_tema = crear(panel, _(NOMBRE), visibles,
                              temas.index(actual) if actual in temas else 0)
        _tc(self.cho_tema)
        self.cho_tema.Bind(wx.EVT_CHOICE, self._al_elegir)
        formulario.agregar_fila(vs, rotulo, self.cho_tema)

    def elegido(self) -> str:
        indice = self.cho_tema.GetSelection()
        if 0 <= indice < len(self._temas):
            return self._temas[indice]
        return cfg.tema_sonido_actual()

    def cambio(self) -> bool:
        """Si el combinado difiere del tema guardado en sounds.ini."""
        return self.elegido() != self._tema_inicial

    def _al_elegir(self, evento):
        """Suena la muestra del tema elegido sin cambiar el tema activo."""
        try:
            tema = self.elegido()
            if tema:
                _snd.reproducir_archivo(cfg.ruta_muestra_tema(tema))
        except Exception as exc:
            logger.warning("Sonidos: no se pudo oír la muestra: %s", exc)
        evento.Skip()

    def guardar(self) -> bool:
        """Escribe el tema en sounds.ini. Sin cambio no escribe."""
        tema = self.elegido()
        if tema == self._tema_inicial:
            return True
        if not cfg.guardar_opcion(paths.sounds_ini(), "sonidos", "tema", tema):
            return False
        self._tema_inicial = tema
        return True

    def recargar(self):
        """Recarga los sonidos en memoria con el tema ya guardado."""
        try:
            _snd.cargar(cfg.cargar_sonidos())
        except Exception as exc:
            logger.warning("recargar sonidos: %s", exc)

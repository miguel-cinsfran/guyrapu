# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Comandos de grabación del menú OBS, sin abrir el panel."""

from guyrapu.core import eventos_sonido
from guyrapu.core.idioma import _
from guyrapu.obs import grabaciones, obs_estado, obs_grabacion
from guyrapu.obs import perfil_grabacion
from guyrapu.ui import orden_de_obs


def alternar_grabacion_obs(gestor, perfil):
    """Inicia o detiene la grabación en un gestor ya conectado."""
    activa, ruta, aviso = perfil_grabacion.alternar(gestor._cliente, perfil)
    accion = "grabacion_iniciada" if activa else "grabacion_detenida"
    frase = (obs_estado.frase_resultado(accion) if activa
             else grabaciones.anotar_y_decir(ruta))
    if activa and aviso:
        frase = f"{aviso} {frase}"
    return frase, obs_estado.sonido_resultado(accion), activa


def alternar_grabacion(frame):
    """Inicia o detiene la grabación de OBS, como el botón del panel."""
    def _operacion(gestor):
        frase, sonido, _activa = alternar_grabacion_obs(
            gestor, frame._config.get("perfil_grabar", ""))
        return frase, sonido, eventos_sonido.es_problema(sonido)
    orden_de_obs.correr(_operacion, "GrabacionObs")


def alternar_pausa_obs(gestor):
    """Pausa o reanuda una grabación en curso; sin ninguna, lo dice."""
    estado = gestor.estado_grabacion()
    if not estado.get("outputActive"):
        return _("No hay ninguna grabación en curso."), "error", False
    cambio, en_pausa = gestor.alternar_pausa_grabacion()
    if cambio is None:
        return obs_grabacion.frase_fallo_pausa(en_pausa), "error", en_pausa
    accion = "grabacion_en_pausa" if cambio else "grabacion_reanudada"
    return (obs_estado.frase_resultado(accion),
            obs_estado.sonido_resultado(accion), cambio)


def alternar_pausa_grabacion(frame):
    """Pausa o reanuda la grabación; sin ninguna en curso, lo dice."""
    def _operacion(gestor):
        frase, sonido, _cambio = alternar_pausa_obs(gestor)
        return frase, sonido, eventos_sonido.es_problema(sonido)
    orden_de_obs.correr(_operacion, "GrabacionObs")

# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué hacen los atajos de cámara y dónde valen.

Alt+F3 oculta o muestra la cámara elegida en la escena al aire de OBS. Los
tres atajos de cámara (los dos del encuadre y el de la cámara) pueden valer
en cualquier programa si la casilla de Preferencias lo pide.
"""

from __future__ import annotations

from guyrapu.core import diagnostico
from guyrapu.core.idioma import N_, _
from guyrapu.obs import obs_activacion, obs_camara, obs_cliente
from guyrapu.obs.obs_camara import CamaraNoEncontrada
from guyrapu.ui import encuadre_camara, grupo_de_atajos
from guyrapu.ui.accesibilidad import anunciar
from guyrapu.ui.atajos_globales import combinacion_funcion


logger = diagnostico.obtener_logger(__name__)

# Traductores: respuesta al atajo que oculta la cámara.
TEXTO_CAMARA_OCULTA = N_("Cámara oculta")
# Traductores: respuesta al atajo que vuelve a mostrar la cámara.
TEXTO_CAMARA_VISIBLE = N_("Cámara visible")
# Traductores: confirmación de que los atajos de cámara valen fuera de la app.
TEXTO_ACTIVOS = N_("Atajos de cámara en cualquier aplicación")
# Traductores: confirmación de que los atajos de cámara valen solo en la app.
_TEXTO_SOLO = N_("Atajos de cámara solo en {app}")

# Acciones de cámara con atajo global, en orden: el índice da el id.
ORDEN = ("anunciar_encuadre", "avisos_encuadre", "camara_visible")

# Base de los ids propios para `RegisterHotKey`, lejos de los de música.
BASE_IDS = 0xB200


def alternar_camara(frame) -> None:
    """Oculta o muestra la cámara de la escena al aire, en un hilo."""
    try:
        diagnostico.crear_hilo(
            lambda: _alternar_en_hilo(frame), "AlternarCamara").start()
    except Exception:
        logger.exception("No se pudo lanzar el cambio de cámara")


def _alternar_en_hilo(frame) -> None:
    from guyrapu.ui import ia_agregar_captura
    if not obs_activacion.obs_esta_en_ejecucion():
        anunciar(_(ia_agregar_captura.TEXTO_OBS_CERRADO))
        return
    cliente = None
    cambio = False
    try:
        cliente = obs_cliente.ClienteObs(obs_cliente.leer_ajustes())
        cliente.conectar()
        fuente = str(frame._config.get("camara_fuente", "") or "")
        visible = obs_camara.alternar_camara(cliente, fuente)
        cambio = True
        texto = _(TEXTO_CAMARA_VISIBLE if visible else TEXTO_CAMARA_OCULTA)
    except CamaraNoEncontrada as fallo:
        texto = str(fallo)
    except Exception as fallo:
        texto = obs_cliente.mensaje_de_fallo_obs(fallo)
    finally:
        if cliente is not None:
            try:
                cliente.cerrar()
            except Exception as fallo:
                logger.warning("CamaraAtajos: no se pudo cerrar OBS: %s",
                               fallo)
    anunciar(texto)
    if cambio:
        encuadre_camara.olvidar_camara(frame)


class CamaraAtajos(grupo_de_atajos.GrupoDeAtajos):
    """Los atajos de cámara dentro de la app o en todo el sistema.

    `frame` es la ventana principal: de ella salen los atajos configurados,
    la configuración y la ventana que registra las combinaciones. Nunca
    lanza: registrar o soltar puede fallar y se informa con el anuncio.
    """

    def __init__(self, frame) -> None:
        acciones = {
            "anunciar_encuadre":
                lambda: encuadre_camara.anunciar_encuadre(frame),
            "avisos_encuadre":
                lambda: encuadre_camara.alternar_avisos(frame),
            "camara_visible": lambda: alternar_camara(frame),
        }
        super().__init__(
            frame, acciones, ORDEN, BASE_IDS, combinacion_funcion,
            lambda: grupo_de_atajos.textos_de_la_ventana(frame, ORDEN),
            getattr(frame, "_config", {}),
            clave="camara_atajos_globales",
            texto_activos=TEXTO_ACTIVOS, texto_solo=_TEXTO_SOLO)

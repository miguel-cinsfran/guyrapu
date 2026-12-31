# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Muestras del Asistente de configuración inicial en una pantalla chica.

Cada muestra usa un área útil de 910 por 472 píxeles, la de una pantalla de
1366 por 768 al 150 %. El área se simula antes de armar la ventana para que
el alto y la barra de cada paso salgan como en esa pantalla.
"""

from __future__ import annotations

from qa import galeria_pantalla

ANCHO = 910
ALTO = 472
MUESTRAS = []


def _con_area_chica(datos):
    """Simula la pantalla chica mientras dure la muestra."""
    datos.pila.enter_context(galeria_pantalla.simular(ANCHO, ALTO))


def _preparar(datos, paso_id):
    """Arma el asistente en el paso pedido con el área útil chica."""
    import galeria_muestras_varios

    _con_area_chica(datos)
    return galeria_muestras_varios._preparar_paso(datos, paso_id)


def _registrar(nombre, variante, armar):
    MUESTRAS.append((nombre, "VentanaPreparar", variante, armar))


def _voz(datos):
    """Paso de la voz con la pantalla chica."""
    return _preparar(datos, "voz")


def _obs(datos):
    """Paso de OBS y perfiles con la pantalla chica."""
    return _preparar(datos, "obs")


def _equipo(datos):
    """Paso de cámara y micrófono con la pantalla chica."""
    return _preparar(datos, "equipo")


def _equipo_con_estado(datos, estado, chica=False):
    """Paso de cámara y micrófono midiendo o con el resultado escrito."""
    from guyrapu.core.idioma import _
    from guyrapu.obs import nivel_microfono
    from guyrapu.ui import prueba_microfono_windows

    if chica:
        ventana = _preparar(datos, "equipo")
    else:
        import galeria_muestras_varios as varios
        ventana = varios._preparar_paso(datos, "equipo")
    paso = ventana.pasos[ventana._indice]
    prueba = paso._prueba_microfono
    if estado == "midiendo":
        prueba._poner_frase(_(prueba_microfono_windows.INSTRUCCION))
        prueba._fijar_motivo(True)
        prueba.medidor.Show(True)
        prueba.medidor.poner(-15.0)
        prueba._acomodar()
    else:
        nivel = nivel_microfono.nivel_de_pico(-18.0)
        prueba._poner_frase(nivel_microfono.frase_de_tramo(nivel))
    return ventana


def _descripciones(datos, chica=False, con_clave=False):
    """Paso de descripciones con IA, con la pantalla normal o la chica."""
    import shutil
    from pathlib import Path
    from unittest import mock

    import galeria_muestras_varios as varios
    from guyrapu.ui import preferencias_ia_clave

    shutil.copyfile(
        Path(__file__).resolve().parent.parent / "catalogo_ia.json",
        datos.carpeta / "catalogo_ia.json")
    original = varios._config_de_paso

    def con_camino(paso_id, transmitir=None):
        texto = original(paso_id, transmitir)
        return texto.replace(
            "asistente_camino =", "asistente_camino = paso", 1)

    datos.pila.enter_context(mock.patch.object(
        varios, "_config_de_paso", side_effect=con_camino))
    datos.pila.enter_context(mock.patch.object(
        preferencias_ia_clave.claves, "leer",
        return_value="AIza" + "a" * 35 if con_clave else ""))
    if chica:
        return _preparar(datos, "descripciones")
    return varios._preparar_paso(datos, "descripciones")


def _final(datos):
    """Resumen final con la pantalla chica."""
    return _preparar(datos, "final")


_registrar("preparar_voz_chica", "paso_voz_chica", _voz)
_registrar("preparar_obs_chica", "paso_obs_chica", _obs)
_registrar("preparar_equipo_chica", "paso_equipo_chica", _equipo)
_registrar("preparar_equipo_midiendo", "paso_equipo_midiendo",
           lambda datos: _equipo_con_estado(datos, "midiendo"))
_registrar("preparar_equipo_resultado", "paso_equipo_resultado",
           lambda datos: _equipo_con_estado(datos, "resultado"))
_registrar("preparar_descripciones", "paso_descripciones",
           lambda datos: _descripciones(datos))
_registrar("preparar_descripciones_chica", "paso_descripciones_chica",
           lambda datos: _descripciones(datos, chica=True))
_registrar("preparar_descripciones_guardada",
           "paso_descripciones_guardada",
           lambda datos: _descripciones(datos, con_clave=True))
_registrar("preparar_final_chica", "paso_final_chica", _final)

# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Distinción de los sonidos: las familias y sus cabezas, sin duplicados.

Dentro de cada tema no hay dos WAV con el mismo contenido (md5), todo
evento resuelve a un archivo que existe en cada tema de fábrica y no sobra
ningún WAV. Lee los WAV del disco, sin ventanas y sin reproducir nada.
"""

import hashlib
import struct
import unittest
import wave
from pathlib import Path
from unittest import mock

from guyrapu.core import config, eventos_sonido, sonidos_tema

RAIZ = Path(__file__).resolve().parent.parent
TEMAS_DIR = RAIZ / "sounds" / "themes"

# Evento y archivo de la cabeza de su familia, en los dos temas de fábrica.
ASIGNACIONES = {
    "voz_cambiada": "copiar",
    "enviado": "copiar",
    "comentario": "copiar",
    "moderacion": "copiar",
    "cola_vaciada": "copiar",
    "clip": "copiar",
    "ia_captura": "copiar",
    "busqueda_resultados": "copiar",
    "busqueda_sin_resultados": "copiar",
    "descarga_encolada": "copiar",
    "actualizacion_lista": "copiar",
    "ia_error": "error",
    "busqueda_fallida": "error",
    "formatos_fallidos": "error",
    "ia_imagen_negra": "error",
    "conectando": "espera",
    "transporte_en_curso": "espera",
    "ia_enviada": "espera",
    "busqueda_iniciada": "espera",
    "formatos_cargando": "espera",
    "tiktok_limitado": "espera",
    "conectado": "reanudar",
    "grabacion_iniciada": "reanudar",
    "grabacion_reanudada": "reanudar",
    "desconectado": "pausa",
    "grabacion_detenida": "pausa",
    "grabacion_en_pausa": "pausa",
    "ia_cancelada": "pausa",
    "descarga_cancelada": "pausa",
    "grabacion_problema": "aviso",
    "destinos_de_mas": "aviso",
    "atajos_ocupados": "aviso",
    "restream_senal_debil": "aviso",
    "reconectando_directo": "transmision_problema",
    "directo_con_cortes": "transmision_problema",
    "restream_destino_caido": "transmision_problema",
    "restream_sin_senal": "transmision_problema",
    "restream_destino_vuelve": "transmision_recuperada",
    "restream_senal_vuelve": "transmision_recuperada",
    "directo_finalizado": "fin_directo",
    "descarga_iniciada": "descarga_avance",
    "descarga_procesando": "descarga_avance",
    "descarga_parcial": "descarga_fallida",
}

# Los doce avisos con sonido propio (más directo_finalizado y
# la vuelta de la conexión), los cinco de música y los siete de la IA.
EVENTOS_NUEVOS = [
    "descarga_iniciada", "descarga_completada", "descarga_fallida",
    "descarga_cancelada", "al_aire", "transmision_detenida",
    "transmision_problema", "transmision_recuperada", "aviso",
    "grabacion_problema",
    "actualizacion_disponible", "actualizacion_lista", "directo_finalizado",
    "musica_tema", "musica_fin", "musica_fallo", "musica_igualando",
    "musica_igualada",
    "ia_enviada", "ia_respuesta", "ia_error",
    "espera", "ia_analizando", "ia_captura", "ia_cancelada",
    "ia_imagen_negra", "atajos_ocupados",
    "microfono_sin_senal", "microfono_bien", "microfono_revisar",
    "directo_pausado", "directo_reanudado",
    "busqueda_iniciada", "busqueda_resultados", "busqueda_sin_resultados",
    "busqueda_fallida",
    "formatos_cargando", "formatos_fallidos",
    "descarga_encolada", "descarga_procesando",
    "cola_descargas_terminada", "descarga_parcial",
    "tiktok_limitado",
    "encuadre_fuera", "encuadre_dentro",
    "grabacion_iniciada", "grabacion_detenida",
    "grabacion_en_pausa", "grabacion_reanudada",
    "reconectando_directo", "directo_con_cortes",
    "restream_destino_caido", "restream_destino_vuelve",
    "restream_sin_senal", "restream_senal_vuelve", "restream_senal_debil",
    "destinos_de_mas",
    "descarga_avance", "descarga_quieta",
    "encuesta", "encuesta_fin",
    "meta", "batalla", "batalla_fin",
    "guy_campana", "guy_martillo", "guy_aleteo", "guy_plumas",
    "guy_fruta", "guy_bostezo", "guy_risa", "guy_trino",
    "guy_gran_campanada", "guy_eco", "guy_despegue",
]

# Tope de duración por evento: la espera de la IA lleva una figura melódica
# de hasta 1,2 segundos porque se repite cada 2 segundos sin tapar al lector.
DURACION_MAXIMA = {
    "ia_analizando": 1.2,
    "guy_aleteo": 1.40,
    "guy_bostezo": 1.05,
    "guy_campana": 1.60,
    "guy_despegue": 2.45,
    "guy_eco": 2.80,
    "guy_fruta": 0.77,
    "guy_gran_campanada": 3.05,
    "guy_martillo": 2.15,
    "guy_plumas": 1.05,
    "guy_risa": 0.85,
}


def _md5(ruta: Path) -> str:
    return hashlib.md5(ruta.read_bytes()).hexdigest()


def _duracion(ruta: Path) -> float:
    with wave.open(str(ruta), "rb") as wav:
        return wav.getnframes() / float(wav.getframerate() or 44100)


def _canal_izquierdo(ruta: Path) -> tuple[list[int], int]:
    with wave.open(str(ruta), "rb") as wav:
        canales = wav.getnchannels()
        ancho = wav.getsampwidth()
        frecuencia = wav.getframerate()
        crudo = wav.readframes(wav.getnframes())
    if ancho != 2:
        raise AssertionError(f"{ruta.name}: se esperaba 16 bits")
    enteros = struct.unpack(f"<{len(crudo) // 2}h", crudo)
    return list(enteros[0::canales]), frecuencia


def _rms(muestras: list[int]) -> float:
    if not muestras:
        return 0.0
    return (sum(m * m for m in muestras) / len(muestras)) ** 0.5


class PruebasSonidosDistintos(unittest.TestCase):
    def test_cada_evento_resuelve_a_un_wav_existente_en_cada_tema(self):
        temas = sorted(d.name for d in TEMAS_DIR.iterdir() if d.is_dir())
        faltantes = []
        for tema in temas:
            for evento in config._EVENTOS_SONIDO:
                if not sonidos_tema.ruta_evento(TEMAS_DIR / tema,
                                                evento).is_file():
                    faltantes.append(f"{tema}/{evento}")
        self.assertEqual(faltantes, [])

    def test_los_eventos_de_cada_familia_suenan_con_la_cabeza(self):
        for evento, cabeza in ASIGNACIONES.items():
            with self.subTest(evento=evento):
                self.assertEqual(eventos_sonido.SONIDOS.get(evento), cabeza)
                for tema in ("default", "suave"):
                    ruta = TEMAS_DIR / tema / f"{cabeza}.wav"
                    self.assertTrue(ruta.is_file(), f"falta {ruta}")
                    self.assertEqual(
                        sonidos_tema.ruta_evento(TEMAS_DIR / tema, evento),
                        ruta)

    def test_cargar_sonidos_usa_la_cabeza_de_cada_familia(self):
        with mock.patch.object(config.paths, "sounds_ini",
                               return_value=RAIZ / "sounds.ini"):
            sonidos = config.cargar_sonidos()["eventos"]
        for evento, cabeza in ASIGNACIONES.items():
            with self.subTest(evento=evento):
                self.assertEqual(
                    sonidos[evento],
                    TEMAS_DIR / "default" / f"{cabeza}.wav")

    def test_ningun_tema_de_fabrica_tiene_wav_sobrante(self):
        propios = set(config._EVENTOS_SONIDO) - set(eventos_sonido.SONIDOS)
        sobrantes = []
        for tema in ("default", "suave"):
            for ruta in sorted((TEMAS_DIR / tema).glob("*.wav")):
                if ruta.stem not in propios:
                    sobrantes.append(f"{tema}/{ruta.name}")
        self.assertEqual(sobrantes, [])

    def test_sin_duplicados_dentro_de_cada_tema(self):
        temas = sorted(d.name for d in TEMAS_DIR.iterdir() if d.is_dir())
        for tema in temas:
            vistos: dict[str, str] = {}
            duplicados = []
            for ruta in sorted((TEMAS_DIR / tema).glob("*.wav")):
                firma = _md5(ruta)
                if firma in vistos:
                    duplicados.append(f"{vistos[firma]} == {ruta.name}")
                else:
                    vistos[firma] = ruta.name
            with self.subTest(tema=tema):
                self.assertEqual(duplicados, [])

    def test_los_eventos_nuevos_estan_en_la_lista_y_con_nombre(self):
        for evento in EVENTOS_NUEVOS:
            with self.subTest(evento=evento):
                self.assertIn(evento, eventos_sonido.EVENTOS)
                self.assertIn(evento, eventos_sonido.NOMBRES)

    def test_los_nuevos_duran_entre_015_y_07_segundos(self):
        temas = sorted(d.name for d in TEMAS_DIR.iterdir() if d.is_dir())
        for tema in temas:
            for evento in EVENTOS_NUEVOS:
                if evento in eventos_sonido.SONIDOS:
                    continue
                ruta = TEMAS_DIR / tema / f"{evento}.wav"
                with self.subTest(tema=tema, evento=evento):
                    self.assertTrue(ruta.exists(), f"falta {ruta.name}")
                    self.assertGreaterEqual(_duracion(ruta), 0.15, ruta.name)
                    self.assertLessEqual(
                        _duracion(ruta),
                        DURACION_MAXIMA.get(evento, 0.7), ruta.name)

    def test_los_sonidos_de_guy_no_terminan_en_seco(self):
        guy = [evento for evento in EVENTOS_NUEVOS
               if evento.startswith("guy_")]
        for tema in ("default", "suave"):
            for evento in guy:
                ruta = TEMAS_DIR / tema / f"{evento}.wav"
                with self.subTest(tema=tema, evento=evento):
                    muestras, _frecuencia = _canal_izquierdo(ruta)
                    pico = max(abs(m) for m in muestras)
                    self.assertGreater(pico, 0, ruta.name)
                    self.assertLess(abs(muestras[-1]) / pico, 0.01, ruta.name)

    def test_creditos_nombran_cada_sonido_de_guy_de_default(self):
        creditos = (RAIZ / "sounds" / "CREDITOS.md").read_text(
            encoding="utf-8")
        guy = sorted((TEMAS_DIR / "default").glob("guy_*.wav"))
        self.assertEqual(len(guy), 11)
        faltan = [ruta.name for ruta in guy if ruta.name not in creditos]
        self.assertEqual(faltan, [])

    def test_musica_tema_suena_suave_y_calido(self):
        for tema in ("default", "suave"):
            ruta = TEMAS_DIR / tema / "musica_tema.wav"
            with self.subTest(tema=tema):
                muestras, frecuencia = _canal_izquierdo(ruta)
                pico = max(abs(m) for m in muestras) / 32768.0
                self.assertLessEqual(pico, 0.40, ruta.name)
                self.assertLessEqual(_duracion(ruta), 0.6, ruta.name)
                fin_ataque = int(frecuencia * 0.010)
                desde = int(frecuencia * 0.020)
                hasta = int(frecuencia * 0.040)
                self.assertLess(
                    _rms(muestras[:fin_ataque]),
                    _rms(muestras[desde:hasta]) / 2,
                    f"{ruta.name}: el ataque no es lento")


if __name__ == "__main__":
    unittest.main()

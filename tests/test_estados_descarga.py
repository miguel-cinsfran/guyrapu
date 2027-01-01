# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Estados de una descarga: texto, barra, acciones, filtros, cola y sonido."""

from __future__ import annotations

import unittest
from unittest import mock

from guyrapu.downloads import descargas, filas_descargas
from guyrapu.downloads.descargas import ItemDescarga
from guyrapu.ui import barra_progreso, descargas_listas, gui_descargas

ESTADOS = ("en_cola", "descargando", "completado", "parcial", "cancelado",
           "error")
DESCONOCIDO = "desconocido"
TODOS = (*ESTADOS, DESCONOCIDO)
FINALES_HOY = ("completado", "parcial", "cancelado", "error")

TEXTOS_HOY = {
    "en_cola": "en cola",
    "descargando": "descargando",
    "completado": "completado",
    "parcial": "con errores",
    "cancelado": "cancelado",
    "error": "error",
    DESCONOCIDO: "desconocido",
}


def _fila(estado, item=None, mensaje="motivo", progreso=50.0):
    return filas_descargas.Fila(
        "k", estado, progreso, "video.mp4", "",
        "https://www.youtube.com/watch?v=abc",
        "C:/D/video.mp4", "C:/D", mensaje, item)


def _item(estado, mensaje=""):
    return ItemDescarga(
        "id", "https://www.youtube.com/watch?v=abc", "video",
        estado=estado, nombre="video.mp4", mensaje=mensaje,
        carpeta="C:/D")


class TestTextoDeCelda(unittest.TestCase):
    """Fija lo que hoy muestra la columna Estado de cada estado."""

    def test_texto_estado_con_y_sin_mensaje(self):
        for estado in TODOS:
            with self.subTest(estado=estado):
                self.assertEqual(
                    descargas_listas._texto_estado(estado, ""),
                    TEXTOS_HOY[estado])
                esperado = (f"{TEXTOS_HOY[estado]}: motivo"
                            if estado in FINALES_HOY else TEXTOS_HOY[estado])
                self.assertEqual(
                    descargas_listas._texto_estado(estado, "motivo"), esperado)

    def test_texto_de_item_por_estado(self):
        for estado in TODOS:
            esperado = (f"{TEXTOS_HOY[estado]}: motivo"
                        if estado in FINALES_HOY else TEXTOS_HOY[estado])
            with self.subTest(estado=estado):
                self.assertEqual(
                    descargas_listas.texto_de_item(
                        _item(estado, "motivo")), esperado)

    def test_texto_progreso_y_estado_de_fila(self):
        for estado in TODOS:
            fila = _fila(estado)
            if estado in ("descargando", "en_cola"):
                progreso = "50 %"
            elif estado == "completado":
                progreso = "100 %"
            else:
                progreso = ""
            base = TEXTOS_HOY[estado]
            celda = base[:1].upper() + base[1:]
            esperado = (f"{celda}: motivo"
                        if estado in FINALES_HOY else celda)
            with self.subTest(estado=estado):
                self.assertEqual(
                    descargas_listas._texto_progreso(fila), progreso)
                self.assertEqual(
                    descargas_listas._texto_estado_fila(fila), esperado)

    def test_celda_estado_empieza_con_mayuscula(self):
        for estado in TODOS:
            with self.subTest(estado=estado):
                base = TEXTOS_HOY[estado]
                esperado = base[:1].upper() + base[1:]
                if estado in FINALES_HOY:
                    esperado = f"{esperado}: motivo"
                self.assertEqual(
                    descargas_listas._celdas(_fila(estado))[1], esperado)
        item = _item("descargando")
        item.velocidad = 850 * 1024
        item.eta = 120
        self.assertEqual(
            descargas_listas._celdas(_fila("descargando", item=item))[1],
            "Descargando, 850 KB/s, quedan 2 minutos")
        self.assertEqual(
            descargas_listas._celdas(
                _fila("error", mensaje="sin espacio en el disco"))[1],
            "Error: sin espacio en el disco")

    def test_celda_estado_vacia_con_traduccion_vacia(self):
        with mock.patch.object(descargas_listas, "_", return_value=""):
            for estado in TODOS:
                with self.subTest(estado=estado):
                    self.assertEqual(
                        descargas_listas._celdas(
                            _fila(estado, mensaje=""))[1], "")
            self.assertEqual(
                descargas_listas._celdas(
                    _fila("descargando", item=_item("descargando")))[1], "")


class TestBarraYAcciones(unittest.TestCase):
    """Fija el tramo de la barra y las acciones de cada estado."""

    def test_tramo_de_la_barra_por_estado(self):
        esperados = {estado: -1 for estado in TODOS}
        esperados.update({"descargando": 10, "en_cola": 10,
                          "completado": 20})
        for estado in TODOS:
            with self.subTest(estado=estado):
                self.assertEqual(
                    barra_progreso.tramo(estado, 50), esperados[estado])

    def test_acciones_por_estado(self):
        esperadas = {
            "descargando": ("cancelar", "copiar"),
            "en_cola": ("cancelar", "copiar"),
            "completado": ("abrir_archivo", "abrir_carpeta",
                           "volver_a_descargar", "copiar", "eliminar"),
            "parcial": ("abrir_carpeta", "reintentar", "copiar", "eliminar"),
            "cancelado": ("reintentar", "copiar", "eliminar"),
            "error": ("reintentar", "copiar", "eliminar"),
            DESCONOCIDO: ("reintentar", "copiar", "eliminar"),
        }
        for estado in TODOS:
            with self.subTest(estado=estado):
                self.assertEqual(
                    filas_descargas.acciones(_fila(estado)),
                    esperadas[estado])


class TestFiltrosYCantidades(unittest.TestCase):
    """Fija qué estados entran en cada filtro y cuántos cuenta."""

    def _filas(self):
        return [_fila(estado) for estado in TODOS]

    def test_filtrar_por_estado(self):
        filas = self._filas()
        casos = {
            filas_descargas.TODAS: list(TODOS),
            filas_descargas.EN_CURSO: ["descargando"],
            filas_descargas.EN_ESPERA: ["en_cola"],
            filas_descargas.COMPLETADAS: ["completado"],
            filas_descargas.CON_ERRORES: ["parcial", "error"],
        }
        for filtro, esperado in casos.items():
            with self.subTest(filtro=filtro):
                self.assertEqual(
                    [f.estado for f in filas_descargas.filtrar(filas, filtro)],
                    esperado)

    def test_cantidades(self):
        self.assertEqual(
            filas_descargas.cantidades(self._filas()),
            {filas_descargas.TODAS: len(TODOS),
             filas_descargas.EN_CURSO: 1,
             filas_descargas.EN_ESPERA: 1,
             filas_descargas.COMPLETADAS: 1,
             filas_descargas.CON_ERRORES: 2})


class TestColaYOlvidar(unittest.TestCase):
    """Fija qué estados cuentan como cola terminada y cuáles se olvidan."""

    def test_cola_terminada_por_estado(self):
        for estado in TODOS:
            with self.subTest(estado=estado):
                self.assertEqual(
                    filas_descargas.cola_terminada([_item(estado)]),
                    estado not in ("descargando", "en_cola"))

    def test_olvidar_por_estado(self):
        for estado in TODOS:
            gestor = descargas.GestorDescargas({"formato": "mp4"})
            item = _item(estado)
            gestor._items[item.id] = item
            gestor._orden.append(item.id)
            gestor.olvidar(item.id)
            with self.subTest(estado=estado):
                self.assertEqual(
                    gestor.obtener(item.id) is None,
                    estado in FINALES_HOY)


class TestSonidoYAvisoDeFin(unittest.TestCase):
    """Fija el sonido y el aviso de fin de cada estado."""

    def setUp(self):
        gui_descargas._registrados.clear()
        gui_descargas._dialogo_activo = None
        gui_descargas._finales_seguidos = 0
        gui_descargas._carpeta_a_ofrecer = ""
        self._sonido = mock.Mock()
        self._anunciar = mock.Mock()
        gestor = mock.Mock()
        gestor.lista.return_value = []
        parches = (
            mock.patch.object(gui_descargas.historial_descargas, "cargar",
                              return_value=[]),
            mock.patch.object(gui_descargas.historial_descargas, "guardar"),
            mock.patch.object(gui_descargas, "anunciar", self._anunciar),
            mock.patch.object(gui_descargas, "gestor", return_value=gestor),
            mock.patch.object(gui_descargas.cfg, "obtener_opciones_descarga",
                              return_value={"carpeta": "C:/D"}),
            mock.patch.object(gui_descargas, "ofrecer_carpeta"),
            mock.patch.object(gui_descargas._snd, "reproducir", self._sonido),
        )
        for parche in parches:
            parche.start()
            self.addCleanup(parche.stop)

    def tearDown(self):
        gui_descargas._registrados.clear()
        gui_descargas._dialogo_activo = None
        gui_descargas._finales_seguidos = 0
        gui_descargas._carpeta_a_ofrecer = ""

    def test_sonido_y_aviso_por_estado(self):
        casos = {
            "en_cola": (None, None),
            "descargando": ("descarga_iniciada", None),
            "completado": ("descarga_completada",
                           "Descarga completada: video.mp4"),
            "parcial": ("descarga_parcial",
                        "Descarga con errores: video.mp4, 1 de 2 vídeos"),
            "cancelado": ("descarga_cancelada", "Descarga cancelada"),
            "error": ("descarga_fallida", "Error en la descarga: motivo"),
            DESCONOCIDO: (None, None),
        }
        mensajes = {"parcial": "1 de 2 vídeos", "error": "motivo"}
        for estado in TODOS:
            with self.subTest(estado=estado):
                gui_descargas._registrados.clear()
                gui_descargas._finales_seguidos = 0
                self._sonido.reset_mock()
                self._anunciar.reset_mock()
                item = _item(estado, mensajes.get(estado, ""))
                gui_descargas._fin_descarga_en_gui(
                    estado, mensajes.get(estado, ""), item.nombre, item)
                sonido, aviso = casos[estado]
                if sonido is None:
                    self._sonido.assert_not_called()
                else:
                    self._sonido.assert_called_once_with(sonido)
                if aviso is None:
                    self._anunciar.assert_not_called()
                else:
                    self._anunciar.assert_called_once_with(aviso)


class TestTablaDeEstados(unittest.TestCase):
    """La tabla declara cada estado y de ella salen sus grupos."""

    @classmethod
    def setUpClass(cls):
        from guyrapu.downloads import estados_descarga
        cls.modulo = estados_descarga

    @classmethod
    def tearDownClass(cls):
        del cls.modulo

    def test_declara_clave_texto_sonido_y_grupo_de_cada_estado(self):
        filas = {estado.clave: estado for estado in self.modulo.ESTADOS}
        self.assertEqual(set(filas), set(ESTADOS))
        esperados = {
            "en_cola": ("en cola", None, True, False),
            "descargando": ("descargando", "descarga_iniciada", True, False),
            "completado": ("completado", "descarga_completada", False, False),
            "parcial": ("con errores", "descarga_parcial", False, True),
            "cancelado": ("cancelado", "descarga_cancelada", False, False),
            "error": ("error", "descarga_fallida", False, True),
        }
        for clave, (texto, sonido, activa, con_errores) in esperados.items():
            with self.subTest(clave=clave):
                fila = filas[clave]
                self.assertEqual(getattr(self.modulo, clave.upper()), clave)
                self.assertEqual(fila.texto, texto)
                self.assertEqual(fila.sonido, sonido)
                self.assertEqual(fila.activa, activa)
                self.assertEqual(fila.terminada, not activa)
                self.assertEqual(fila.con_errores, con_errores)

    def test_fila_congelada(self):
        import dataclasses
        fila = self.modulo.estado_de("descargando")
        self.assertTrue(dataclasses.is_dataclass(fila))
        with self.assertRaises(dataclasses.FrozenInstanceError):
            fila.texto = "otro"

    def test_grupos_salen_de_la_tabla(self):
        self.assertEqual(
            self.modulo.ACTIVAS,
            tuple(e.clave for e in self.modulo.ESTADOS if e.activa))
        self.assertEqual(
            self.modulo.FINALES,
            tuple(e.clave for e in self.modulo.ESTADOS if e.terminada))
        self.assertEqual(
            self.modulo.CON_ERRORES,
            tuple(e.clave for e in self.modulo.ESTADOS if e.con_errores))
        self.assertEqual(set(self.modulo.ACTIVAS), {"descargando", "en_cola"})
        self.assertEqual(set(self.modulo.FINALES), set(FINALES_HOY))
        self.assertEqual(set(self.modulo.CON_ERRORES), {"parcial", "error"})

    def test_estado_desconocido_no_tiene_fila(self):
        self.assertIsNone(self.modulo.estado_de(DESCONOCIDO))
        self.assertEqual(self.modulo.texto_de(DESCONOCIDO), DESCONOCIDO)
        for clave in ESTADOS:
            with self.subTest(clave=clave):
                self.assertEqual(self.modulo.texto_de(clave), TEXTOS_HOY[clave])

    def test_sonidos_son_eventos_del_catalogo(self):
        from guyrapu.core import eventos_sonido
        for fila in self.modulo.ESTADOS:
            if fila.sonido is not None:
                with self.subTest(clave=fila.clave):
                    self.assertIn(fila.sonido, eventos_sonido.EVENTOS)
        self.assertIn(self.modulo.SONIDO_PROCESANDO,
                      eventos_sonido.EVENTOS)


if __name__ == "__main__":
    unittest.main()

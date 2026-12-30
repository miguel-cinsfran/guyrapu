# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Dobles y ayudantes compartidos por las pruebas."""

from contextlib import contextmanager


class RelojFalso:
    def __init__(self):
        self.ahora = 0.0

    def reloj(self):
        return self.ahora

    def __call__(self):
        return self.ahora

    def dormir(self, segundos):
        self.ahora += segundos


class HiloInmediato:
    """Doble de `diagnostico.crear_hilo` que ejecuta el objetivo al arrancar."""

    def __init__(self, target, nombre="", **kwargs):
        self.target = target

    def start(self):
        self.target()


class EsperaFalsa:
    """Doble de `VentanaEspera` que anota lo que recibe."""

    instancias = []

    def __init__(self, padre, titulo, texto, parada=None):
        self.padre = padre
        self.titulo = titulo
        self.texto = texto
        self.parada = parada
        self.terminado = None
        self.end_modal = None
        self.destruida = False
        EsperaFalsa.instancias.append(self)

    def ShowModal(self):
        import wx
        return wx.ID_CANCEL

    def terminar(self, texto, error=False):
        self.terminado = (texto, error)

    def EndModal(self, codigo):
        self.end_modal = codigo

    def Destroy(self):
        self.destruida = True


def capturar(control):
    import wx
    from guyrapu.ui.skin import lienzo
    ancho, alto = control.GetSize()
    bitmap = wx.Bitmap(max(1, ancho), max(1, alto))
    dc = wx.MemoryDC(bitmap)
    dc.SetBackground(wx.Brush(lienzo.fondo_de(control)))
    dc.Clear()
    dc.SetBackgroundMode(wx.TRANSPARENT)
    gc = wx.GraphicsContext.Create(dc)
    control._pintar_skin(dc, gc, wx.Size(max(1, ancho), max(1, alto)))
    del gc
    dc.SelectObject(wx.NullBitmap)
    return bitmap.ConvertToImage()


def audio_de(ruta):
    valores = {}
    for linea in ruta.read_text(encoding="utf-8-sig").splitlines():
        limpia = linea.strip()
        if "=" not in limpia:
            continue
        clave, valor = limpia.split("=", 1)
        if clave.strip() in ("SampleRate", "ChannelSetup"):
            valores[clave.strip()] = valor.strip()
    return valores


@contextmanager
def en_ingles():
    import shutil
    import tempfile
    from pathlib import Path
    from guyrapu.core import idioma
    from scripts import traducciones
    with tempfile.TemporaryDirectory() as tmp:
        carpeta = Path(tmp)
        destino = traducciones.ruta_po(carpeta, "en")
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(traducciones.ruta_po(
            traducciones.CARPETA_IDIOMAS, "en"), destino)
        traducciones.compilar(carpeta_idiomas=carpeta)
        idioma.instalar("en", carpeta)
        try:
            yield
        finally:
            idioma._reiniciar()


def exigir_marcados(prueba, cantidad):
    prueba.assertEqual(len(prueba.captados), cantidad)
    for frase in prueba.captados:
        prueba.assertTrue(frase.startswith("[¡"), frase)
    del prueba.captados[:]


def avisar_de(anunciar, sonar):
    def _avisar(texto, sonido=None, *, error=False):
        anunciar(texto)
        if sonido:
            sonar(sonido)
    return _avisar

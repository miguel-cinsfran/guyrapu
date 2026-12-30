# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo el carril levanta la aplicación real y recorre sus ventanas.

La sonda del banco graba los anuncios y atiende las órdenes, pero su lector es
mudo. Acá se instala un doble que reenvía cada anuncio al lector de verdad y al
grabador de la sonda. Después se abre cada ventana de `ventanas_app` por el
menú, se conduce con el complemento de NVDA y se guarda su transcripción.
"""

from __future__ import annotations

import configparser
import logging
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from qa import banco_app, foco_ventanas, sonda
from qa.nvda import (
    preparaciones, recorrido, reglas, teclado_estado, transcripcion,
    ventanas_app, ventanas_principal, ventanas_cierre)
from qa.nvda.seleccion import (
    agregar_argumentos as agregar_argumentos_seleccion, lista, seleccion)
from qa.nvda.recorrido import InstrumentoRoto

RAIZ = Path(__file__).resolve().parent.parent.parent

COD_TRANSCRIPCION = 7
INTENTOS = 3
ESPERA_REINTENTO = 3
VAR_DATOS = "GUYRAPU_QA_DATOS"
VAR_FICHAS = "GUYRAPU_QA_FICHAS"
ESPACIO_CREDENCIALES = "GuyrapuCarril/"


class TranscripcionCambiada(RuntimeError):
    """Una transcripción aprobada cambió y la nueva no se aprobó."""

    def __init__(self, lineas):
        super().__init__("cambió una transcripción aprobada")
        self.lineas = lineas


class _SinFrente(RuntimeError):
    """El frente no se pudo tomar; lleva quién lo tenía y si se abrió."""

    def __init__(self, mensaje, abierta):
        self.plano = foco_ventanas.describir_primer_plano()
        if not abierta:
            mensaje += (f": primer plano {self.plano['proceso']!r} "
                        f"«{self.plano['titulo']}»")
        super().__init__(mensaje)
        self.abierta = abierta


class _GrabadorSonidos(logging.Handler):
    """Anota el nombre de cada sonido del catálogo que realmente sonó."""

    def __init__(self, ruta):
        super().__init__(level=logging.DEBUG)
        self._ruta = Path(ruta)

    def emit(self, registro):
        mensaje = registro.getMessage()
        if "SONIDO evento=" not in mensaje or "omitido" in mensaje:
            return
        evento = mensaje.split("SONIDO evento=", 1)[1].split()[0]
        try:
            with open(self._ruta, "a", encoding="utf-8") as archivo:
                archivo.write(evento + "\n")
        except OSError as exc:
            logging.getLogger(__name__).debug(
                "no se pudo anotar el sonido: %s", exc)


class DobleLector:
    """Le habla al lector real y deja la misma copia en la sonda."""

    def __init__(self, real, grabador):
        self._real = real
        self._grabador = grabador

    def speak(self, texto, interrupt=False):
        if self._real is not None:
            self._real.speak(texto, interrupt=interrupt)
        self._grabador.speak(texto, interrupt=interrupt)

    def braille(self, texto):
        if self._real is not None:
            self._real.braille(texto)
        self._grabador.braille(texto)


def falta_prism() -> bool:
    """Avisa por stderr si prism no se importa y dice cómo correr el carril."""
    try:
        import prism  # noqa: F401
    except ImportError:
        print("Falta el paquete prism: corré el carril con uv run python "
              "qa/nvda/correr.py.", file=sys.stderr)
        return True
    return False


def lanzar(args, ejecutar_modo, codigo_instrumento):
    """Atiende la lista de ventanas antes de tocar NVDA o la aplicación."""
    if getattr(args, "lista", False):
        return lista(args)
    if falta_prism():
        return codigo_instrumento
    return ejecutar_modo(args)


def _aislar_datos() -> None:
    """Deja la carpeta aislada con el INI de fábrica y los ajustes del carril."""
    ruta = os.environ.get(VAR_DATOS)
    if not ruta:
        return
    from guyrapu.core import config_predeterminada, paths

    carpeta = Path(ruta)
    carpeta.mkdir(parents=True, exist_ok=True)
    destino = carpeta / "config.ini"
    config_predeterminada.escribir(destino)
    ajustes = [ajuste for entrada in ventanas_app.VENTANAS
               for ajuste in entrada.get("ajustes") or ()]
    # Música lee [musica] carpeta del INI: vacía cae en la Música de Windows y
    # la transcripción cambia según la PC. Medido el 19/11/2026.
    carpeta_musica = carpeta / "musica"
    carpeta_musica.mkdir(exist_ok=True)
    ajustes.append({"seccion": "musica", "clave": "carpeta",
                    "valor": str(carpeta_musica)})
    if ajustes:
        parser = configparser.ConfigParser(interpolation=None,
                                           default_section="__none__")
        parser.read(destino, encoding="utf-8")
        for ajuste in ajustes:
            seccion = ajuste["seccion"]
            if not parser.has_section(seccion):
                parser.add_section(seccion)
            parser.set(seccion, ajuste["clave"], ajuste["valor"])
        with open(destino, "w", encoding="utf-8") as salida:
            parser.write(salida)
    paths.carpeta_datos = lambda: carpeta


def _aislar_claves() -> None:
    """Apunta las claves de IA al espacio del carril, sin tocar las reales."""
    from guyrapu.ai import claves

    original = claves._destino

    def _destino_carril(proveedor, prefijo):
        return ESPACIO_CREDENCIALES + original(proveedor, prefijo)

    claves._destino = _destino_carril


def preparar() -> None:
    """Aísla datos y claves, instala la sonda y deja el lector real tras un doble."""
    _aislar_datos()
    _aislar_claves()
    ruta_sonidos = os.environ.get(recorrido.VAR_SONIDOS)
    if ruta_sonidos:
        logger_sonidos = logging.getLogger("guyrapu.sound_player")
        logger_sonidos.setLevel(logging.DEBUG)
        logger_sonidos.addHandler(_GrabadorSonidos(ruta_sonidos))
    from guyrapu.ui import accesibilidad, gui
    from guyrapu.voice import sound_player

    mudo = bool(os.environ.get(VAR_FICHAS))
    originales = None
    if not mudo:
        originales = (gui._lector_init, accesibilidad._lector_init)
    sonda.instalar()
    if mudo:
        sound_player.silenciar_todo(True)
        return
    sound_player.silenciar_todo(False)
    grabador = accesibilidad._lector

    def _con_doble(original):
        def _init():
            original()
            accesibilidad._lector = DobleLector(accesibilidad._lector,
                                                grabador)
        return _init

    gui._lector_init = _con_doble(originales[0])
    accesibilidad._lector_init = _con_doble(originales[1])


def arrancar(ruta_main) -> None:
    """Prepara la sonda y cede el control a `main.py` como si nada."""
    preparar()
    ventanas_principal.instalar()
    import runpy
    runpy.run_path(str(ruta_main), run_name="__main__")


class Aplicacion(banco_app.Aplicacion):
    """La aplicación real, con la sonda del banco y la salida al lector."""

    def arrancar(self) -> None:
        entorno = dict(os.environ)
        datos = self.anuncios_ruta.parent / "datos"
        datos.mkdir(parents=True, exist_ok=True)
        entorno[VAR_DATOS] = str(datos)
        entorno[sonda.VAR_DESTINO] = str(self.anuncios_ruta)
        entorno[sonda.VAR_ORDENES] = str(self.ordenes_ruta)
        entorno[sonda.VAR_RESULTADOS] = str(self.resultados_ruta)
        sonidos = self.anuncios_ruta.parent / "sonidos.txt"
        entorno[recorrido.VAR_SONIDOS] = str(sonidos)
        os.environ[recorrido.VAR_SONIDOS] = str(sonidos)
        codigo = (
            "import sys; sys.path.insert(0, r'%s'); "
            "import qa.nvda.app as carril; carril.arrancar(r'%s')"
            % (RAIZ, RAIZ / "main.py")
        )
        # La salida de la aplicación NO se tira: wx escribe ahí sus avisos de
        # widgets mal construidos, y hoy no los lee nadie.
        self._salida = open(self.salida_ruta, "w", encoding="utf-8",
                            errors="replace")
        self.proceso = subprocess.Popen(
            [sys.executable, "-c", codigo], cwd=str(RAIZ), env=entorno,
            stdout=self._salida, stderr=subprocess.STDOUT)


def agregar_argumentos(analizador) -> None:
    analizador.add_argument("--aprobar", action="store_true",
                            help="aprueba las transcripciones nuevas")
    agregar_argumentos_seleccion(analizador)
    analizador.add_argument("--pasadas", type=int, default=2,
                            help="pasadas para las ventanas no recorridas")
    analizador.add_argument("--confirmar", action="store_true",
                            help="relee en la sesión las transcripciones "
                                 "distintas")


def _pid(banco) -> int:
    pid = int(banco.pedir("pid").get("datos", {}).get("pid") or 0)
    if not pid:
        raise InstrumentoRoto("la aplicación no dijo su pid")
    return pid


_paginas_de_interaccion = ventanas_principal.paginas_de_interaccion


def _contestar_cuadro_previo(entrada):
    """Contesta el cuadro que algunas ventanas abren antes que la ventana."""
    if "contestar_cuadro" not in entrada:
        return
    cuadro = banco_app.dialogo_nativo(entrada["titulo"], segundos=8)
    if cuadro is None:
        return
    if not banco_app.pulsar_boton_nativo(cuadro, entrada["contestar_cuadro"]):
        raise InstrumentoRoto(
            f"no se encontró el botón «{entrada['contestar_cuadro']}» "
            f"en el cuadro «{entrada['titulo']}»")


def _abrir_entrada(banco, entrada):
    """Trae la app al frente y abre la ventana o enfoca su primer control."""
    titulo = entrada["titulo"]
    # Si otra ventana tiene el primer plano, el diálogo se construye sin él y
    # el SetFocus de su __init__ no llega al lector. Medido el 19/11/2026 con
    # Música y un terminal en primer plano.
    if not banco.al_frente():
        raise _SinFrente(
            f"no se pudo traer al frente la app para «{titulo}»", False)
    if not entrada.get("menu"):
        ventanas_principal.enfocar(banco, entrada)
        return
    banco.pedir("menu_click", etiqueta=entrada["menu"], tiempo=10.0)
    _contestar_cuadro_previo(entrada)
    titulo_menu = entrada.get("titulo_menu") or titulo
    if banco.esperar_ventana(titulo_menu, segundos=15.0) is None:
        raise InstrumentoRoto(f"no se abrió la ventana «{titulo_menu}»")
    if not banco.al_frente():
        raise _SinFrente(
            f"no se pudo traer al frente la ventana «{titulo}»", True)


def _intentar_ventana(banco, cliente, entrada, pid, catalogo, aprobar,
                      resultado=None):
    from qa.nvda.correr import _lineas_de_ventana

    nombre = entrada["nombre"]
    apertura = ventanas_cierre.abrir(banco, entrada, cliente)
    datos_ventana = {
        "nombre": nombre,
        "pid": pid,
        "primero": entrada["primero"],
    }
    for clave in ("primero_lista", "pulsar", "pagina", "acciones"):
        if entrada.get(clave):
            datos_ventana[clave] = entrada[clave]
            if clave == "pagina":
                datos_ventana["paginas"] = (
                    entrada["paginas"] if "paginas" in entrada
                    else _paginas_de_interaccion())
    opciones = {"tope": entrada["tope"]} if "tope" in entrada else {}
    datos = ventanas_cierre.conducir(cliente, datos_ventana, apertura, **opciones)
    cierre = (recorrido.ventana_a_cerrar(entrada)
              if entrada.get("menu") else None)
    if cierre:
        banco.pedir("cerrar_ventana", ventana=cierre, tiempo=10.0)
    hallazgos = reglas.analizar(datos, catalogo)
    lineas = _lineas_de_ventana(nombre, datos, hallazgos)
    texto_nuevo = transcripcion.texto(
        datos, entrada.get("valor_variable") or ())
    if resultado is not None:
        resultado.setdefault("lecturas", {})[nombre] = texto_nuevo
    diferencia = transcripcion.comparar(nombre, texto_nuevo, aprobar)
    if diferencia:
        lineas.append(f"transcripción distinta en «{nombre}»:")
        lineas.extend(diferencia.splitlines())
        return lineas, True
    return lineas, False


def _ventana(banco, cliente, entrada, pid, catalogo, aprobar,
             resultado=None):
    """Recorre la ventana y reintenta si el primer plano se pierde."""
    with preparaciones.preparada(banco, entrada):
        for intento in range(INTENTOS):
            try:
                return _intentar_ventana(
                    banco, cliente, entrada, pid, catalogo, aprobar,
                    resultado)
            except _SinFrente as falla:
                if intento == INTENTOS - 1:
                    raise InstrumentoRoto(str(falla)) from None
                plano = falla.plano
                print(f"reintento de {entrada['nombre']}: primer plano "
                      f"{plano['proceso']} «{plano['titulo']}»", flush=True)
                if falla.abierta:
                    banco.pedir("cerrar_ventana", ventana=entrada["titulo"],
                                tiempo=10.0)
                time.sleep(ESPERA_REINTENTO)


def recorrer_pasada(cliente, args, lineas, revisar=None, resultado=None,
                    perdonar=False):
    """Arranca la app, recorre sus ventanas y escribe en `lineas`."""
    aprobar = bool(getattr(args, "aprobar", False))
    catalogo = reglas.leer_catalogo_ingles()
    if resultado is not None:
        resultado.setdefault("recorridas", set())
        resultado.setdefault("diferentes", set())
        resultado.setdefault("lecturas", {})
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as base:
        banco = Aplicacion(Path(base))
        try:
            with teclado_estado.con_bloq_mayus_apagado():
                banco.arrancar()
                if not banco.esperar_lista():
                    raise InstrumentoRoto(
                        "la aplicación no abrió su ventana principal")
                pid = _pid(banco)
                for entrada in seleccion(args):
                    print(f"ventana {entrada['nombre']}", flush=True)
                    if revisar is not None:
                        revisar()
                    try:
                        if resultado is None:
                            nuevas, distinta = _ventana(
                                banco, cliente, entrada, pid, catalogo,
                                aprobar)
                        else:
                            nuevas, distinta = _ventana(
                                banco, cliente, entrada, pid, catalogo,
                                aprobar, resultado)
                    except InstrumentoRoto as exc:
                        if not perdonar:
                            raise
                        motivo = f"sin recorrer {entrada['nombre']}: {exc}"
                        print(motivo, flush=True)
                        lineas.append(motivo)
                        continue
                    if resultado is not None:
                        resultado["recorridas"].add(entrada["nombre"])
                        if distinta:
                            resultado["diferentes"].add(entrada["nombre"])
                    lineas.extend(nuevas)
        finally:
            banco.cerrar()
    return lineas


def recorrer(cliente, args, iniciales=(), revisar=None) -> list:
    lineas = list(iniciales)
    lineas.append("== ventanas de la aplicación ==")
    recorrer_pasada(cliente, args, lineas, revisar)
    if any("transcripción distinta" in linea for linea in lineas):
        raise TranscripcionCambiada(lineas)
    return lineas

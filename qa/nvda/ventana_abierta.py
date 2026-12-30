# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La ventana que queda abierta entre una entrada del carril y la siguiente.

Una página de la misma ventana se recorre sin cerrarla y abrirla de nuevo. La
función pura decide si la entrada siguiente puede usar la ventana abierta; el
estado recuerda cuál quedó abierta y cuántas veces se reutilizó. Ante la duda,
la ventana se cierra y se abre de nuevo.
"""

from __future__ import annotations

import time

from qa import banco_app, foco_ventanas
from qa.nvda import (
    preparaciones, recorrido, reglas, transcripcion, ventanas_cierre,
    ventanas_principal)

INTENTOS = 3
ESPERA_REINTENTO = 3
CLAVES_PROHIBIDAS = (
    "pulsar", "titulo_menu", "contestar_cuadro", "anuncio_inicial",
    "preparar", "deshacer",
)
CLAVES_IGUALES = ("menu", "titulo", "paginas")


class SinFrente(RuntimeError):
    """El frente no se pudo tomar; lleva quién lo tenía y si se abrió."""

    def __init__(self, mensaje, abierta):
        self.plano = foco_ventanas.describir_primer_plano()
        if not abierta:
            mensaje += (f": primer plano {self.plano['proceso']!r} "
                        f"«{self.plano['titulo']}»")
        super().__init__(mensaje)
        self.abierta = abierta


def _tiene_cierre(entrada):
    return any(accion.get("cierra")
               for accion in entrada.get("acciones") or ())


def _compartible(entrada):
    if any(clave in entrada for clave in CLAVES_PROHIBIDAS):
        return False
    if not entrada.get("pagina") or not entrada.get("menu"):
        return False
    if not entrada.get("titulo"):
        return False
    return not _tiene_cierre(entrada)


def puede_reutilizar(anterior, siguiente):
    """Verdadero si `siguiente` puede recorrer la ventana de `anterior`."""
    if not anterior or not siguiente:
        return False
    if not (_compartible(anterior) and _compartible(siguiente)):
        return False
    return all(anterior.get(clave) == siguiente.get(clave)
               for clave in CLAVES_IGUALES)


class VentanaAbierta:
    """Guarda cuál quedó abierta y cuántas veces se reutilizó."""

    def __init__(self):
        self.entrada = None
        self.reutilizadas = 0

    def disponible(self, entrada):
        """Verdadero si `entrada` puede usar la ventana que quedó abierta."""
        return puede_reutilizar(self.entrada, entrada)

    def anotar(self, entrada):
        self.entrada = entrada

    def soltar(self):
        entrada, self.entrada = self.entrada, None
        return entrada

    def contar_reutilizacion(self):
        self.reutilizadas += 1


def contestar_cuadro_previo(entrada):
    """Contesta el cuadro que algunas ventanas abren antes que la ventana."""
    if "contestar_cuadro" not in entrada:
        return
    cuadro = banco_app.dialogo_nativo(entrada["titulo"], segundos=8)
    if cuadro is None:
        return
    if not banco_app.pulsar_boton_nativo(cuadro, entrada["contestar_cuadro"]):
        raise recorrido.InstrumentoRoto(
            f"no se encontró el botón «{entrada['contestar_cuadro']}» "
            f"en el cuadro «{entrada['titulo']}»")


def abrir_entrada(banco, entrada):
    """Trae la app al frente y abre la ventana o enfoca su primer control."""
    titulo = entrada["titulo"]
    # Si otra ventana tiene el primer plano, el diálogo se construye sin él y
    # el SetFocus de su __init__ no llega al lector. Medido el 19/11/2026 con
    # Música y un terminal en primer plano.
    if not banco.al_frente():
        raise SinFrente(
            f"no se pudo traer al frente la app para «{titulo}»", False)
    if not entrada.get("menu"):
        ventanas_principal.enfocar(banco, entrada)
        return
    banco.pedir("menu_click", etiqueta=entrada["menu"], tiempo=10.0)
    contestar_cuadro_previo(entrada)
    titulo_menu = entrada.get("titulo_menu") or titulo
    if banco.esperar_ventana(titulo_menu, segundos=15.0) is None:
        raise recorrido.InstrumentoRoto(
            f"no se abrió la ventana «{titulo_menu}»")
    if not banco.al_frente():
        raise SinFrente(
            f"no se pudo traer al frente la ventana «{titulo}»", True)


def traer_al_frente(banco, entrada):
    """Trae al frente la ventana abierta o falla como al abrirla."""
    if not banco.al_frente():
        raise SinFrente(
            f"no se pudo traer al frente la ventana «{entrada['titulo']}»",
            True)


def cerrar(banco, entrada):
    """Pide cerrar la ventana que la entrada deja abierta, si corresponde."""
    cierre = (recorrido.ventana_a_cerrar(entrada)
              if entrada.get("menu") else None)
    if cierre:
        banco.pedir("cerrar_ventana", ventana=cierre, tiempo=10.0)


def cerrar_por_fallo(banco, entrada):
    """Cierra la ventana que la entrada tenía abierta al fallar."""
    if not entrada.get("menu"):
        return
    cierre = recorrido.ventana_a_cerrar(entrada) or entrada.get("titulo")
    if cierre:
        banco.pedir("cerrar_ventana", ventana=cierre, tiempo=10.0)


def cerrar_abierta(banco, estado):
    """Cierra la ventana que `estado` recuerda abierta y la olvida."""
    entrada = estado.soltar()
    if entrada is not None:
        cerrar(banco, entrada)


def _datos_de_ventana(entrada, pid):
    datos = {
        "nombre": entrada["nombre"],
        "pid": pid,
        "primero": entrada["primero"],
    }
    for clave in ("primero_lista", "pulsar", "pagina", "acciones"):
        if entrada.get(clave):
            datos[clave] = entrada[clave]
            if clave == "pagina":
                datos["paginas"] = (
                    entrada["paginas"] if "paginas" in entrada
                    else ventanas_principal.paginas_de_interaccion())
    return datos


def intentar_ventana(banco, cliente, entrada, pid, catalogo, aprobar,
                     resultado=None, estado=None, reutilizada=False,
                     mantener=False):
    from qa.nvda.correr import _lineas_de_ventana

    if reutilizada:
        traer_al_frente(banco, entrada)
        apertura = None
    else:
        apertura = ventanas_cierre.abrir(banco, entrada, cliente)
    datos_ventana = _datos_de_ventana(entrada, pid)
    opciones = {"tope": entrada["tope"]} if "tope" in entrada else {}
    nombre = entrada["nombre"]
    try:
        datos = ventanas_cierre.conducir(
            cliente, datos_ventana, apertura, **opciones)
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
    except BaseException:
        if reutilizada and estado is not None:
            cerrar_abierta(banco, estado)
        else:
            cerrar_por_fallo(banco, entrada)
        raise
    if reutilizada and estado is not None:
        estado.contar_reutilizacion()
    if mantener and estado is not None:
        estado.anotar(entrada)
    else:
        cerrar(banco, entrada)
        if reutilizada and estado is not None:
            estado.soltar()
    return lineas, bool(diferencia)


def ventana(banco, cliente, entrada, pid, catalogo, aprobar,
            resultado=None, estado=None, mantener=False):
    """Recorre la ventana y reintenta si el primer plano se pierde."""
    with preparaciones.preparada(banco, entrada):
        reutilizada = estado is not None and estado.disponible(entrada)
        if estado is not None and not reutilizada:
            cerrar_abierta(banco, estado)
        if reutilizada:
            try:
                return intentar_ventana(
                    banco, cliente, entrada, pid, catalogo, aprobar,
                    resultado, estado, True, mantener)
            except Exception as exc:
                print(f"{entrada['nombre']}: se repite con la ventana recién "
                      f"abierta: {exc}", flush=True)
                cerrar_abierta(banco, estado)
        for intento in range(INTENTOS):
            try:
                return intentar_ventana(
                    banco, cliente, entrada, pid, catalogo, aprobar,
                    resultado, estado, False, mantener)
            except SinFrente as falla:
                if intento == INTENTOS - 1:
                    if falla.abierta:
                        banco.pedir("cerrar_ventana",
                                    ventana=entrada["titulo"], tiempo=10.0)
                    raise recorrido.InstrumentoRoto(str(falla)) from None
                plano = falla.plano
                print(f"reintento de {entrada['nombre']}: primer plano "
                      f"{plano['proceso']} «{plano['titulo']}»", flush=True)
                if falla.abierta:
                    banco.pedir("cerrar_ventana", ventana=entrada["titulo"],
                                tiempo=10.0)
                time.sleep(ESPERA_REINTENTO)

# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La conducta de Guy: gestos, cosquillas, espera y sueño, sin wx ni reloj."""
import random

from guyrapu.ui.guy import estados, figura
from guyrapu.ui.guy.gestos_monte import SUENA_A
from guyrapu.ui.guy.gestos_viaje import SUBIR
from guyrapu.ui.guy.momento import DIA
from guyrapu.ui.guy.movimiento import ADORMILADO, DORMIDO, GESTOS
from guyrapu.ui.guy.textos import (
    texto_con_datos, texto_de_gesto, texto_de_situacion)

SIN_CONEXION = "sin_conexion"
LEYENDO = "leyendo"
EN_PAUSA = "en_pausa"
AL_AIRE = "al_aire"
TODO = "todo"
AL_TOCAR = "al_tocar"
NINGUNO = "ninguno"
SOLO_DE_DIA = ("estornudo",)
SOLO_DE_NOCHE = ("luciernaga",)

_ESPERA = (
    "ladear", "mirar_atras", "acicalar_pecho", "acicalar_ala", "sacudirse",
    "frotarse", "estirar_ala", "bostezar", "abanicar_cola", "inflarse",
    "pasear", "escuchar", "limpiar_pico", "una_pata", "vigilar",
    "sacar_pecho", "mudarse")
_BOLSA = (
    "cantar", "martillear", "gran_campanada", "coro", "afinar",
    "media_vuelta", "picada", "planear", "desplegar", "capa", "reverencia",
    "estirar_ala", "acicalar_ala", "sacudirse", "bostezar", "mirar_atras",
    "comer_fruta", "semilla", "terere", "bailar", "tambalear", "inflarse",
    "arpa", "trueno", "gota", "luciernaga", "estornudo", "pluma_suelta",
    "esconderse", "crujido", "aprendiz", "visita")
LARGOS = ("aprendiz", "visita", "mudarse", "arpa", "terere", "trueno")
CON_SONIDO_PROPIO = (
    "cantar", "gran_campanada", "coro", "afinar", "arpa", "estornudo",
    "trueno")
ALTOS = {
    "cantar": "cantar_alto",
    "gran_campanada": "gran_campanada_alto",
    "afinar": "afinar_alto",
}
_ABAJO = {alto: abajo for abajo, alto in ALTOS.items()}
# Con menos escena a la vista, Guy subiría a cantar fuera del cuadro.
ALTO_DE_LA_RAMA = 240


def _familias():
    familias = {g: "trino" for g in GESTOS}
    grupos = (
        ("campana", ("cantar", "cantar_alto")),
        ("gran_campanada", ("gran_campanada", "gran_campanada_alto")),
        ("afinar", ("afinar", "afinar_alto")),
        ("martillo", ("martillear",)),
        ("aleteo", ("aletear", "media_vuelta", "saludar", "tambalear",
                    "reverencia", "desplegar")),
        ("despegue", ("vuelo", "picada", "planear")),
        ("eco", ("eco",)),
        ("plumas", ("estirar_ala", "acicalar_pecho", "acicalar_ala",
                    "sacudirse", "frotarse", "abanicar_cola", "inflarse",
                    "despertar", "contra_viento", "pluma_suelta")),
        ("fruta", ("comer_fruta",)),
        ("bostezo", ("bostezar",)),
        ("risa", ("cosquillas",)),
        ("ronquido", ("roncar",)),
        ("vuelo", ("mudarse",)),
    )
    grupos += tuple((g, (g,)) for g in (
        "coro", "capa", "semilla", "terere", "arpa",
        "trueno", "gota", "estornudo", "crujido", "aprendiz", "visita"))
    for familia, gestos in grupos:
        for gesto in gestos:
            familias[gesto] = familia
    return familias


FAMILIA_DE_SONIDO = _familias()


def demora_del_sonido(gesto):
    """Cuántos segundos tarda en empezar el sonido de un gesto."""
    if gesto in SUENA_A:
        return SUENA_A[gesto] / 1000.0
    if gesto in ALTOS.values():
        return SUBIR[0] / 1000.0
    return 0.0


def gesto_que_entra(gesto, ancho, alto):
    """El gesto pedido, o el mismo en la rama de abajo si la de arriba no se ve."""
    if alto * figura.ANCHO >= ALTO_DE_LA_RAMA * ancho:
        return gesto
    return _ABAJO.get(gesto, gesto)


class Vida:
    """La mascota: qué hace al tocarla, al esperar y al cambiar la situación."""

    def __init__(self, situacion=SIN_CONEXION, movimiento=TODO, azar=None,
                 ahora=0.0):
        self.situacion = situacion
        self.movimiento = movimiento
        self.momento = DIA
        self.azar = azar if azar is not None else random.Random()
        self.sueno = "despierto"
        self._ultima = ahora
        self._bolsa = []
        self._bolsa_espera = []
        self._bolsa_grande = []
        self._turnos = []
        self._ultimo = None
        self._primero = True
        self._toques = []
        self._toco_dormido = False
        self._esperas_dormido = 0
        self._mudo_anterior = False
        self._ultimo_festejo = None

    def cambiar_momento(self, nuevo):
        self.momento = nuevo

    def _permitido(self, gesto):
        if self.momento == DIA:
            return gesto not in SOLO_DE_NOCHE
        return gesto not in SOLO_DE_DIA

    def _salida(self, gesto, texto, familia):
        if gesto is not None:
            self._ultimo = gesto
        if self.movimiento == NINGUNO:
            gesto = None
        return gesto, texto, familia

    def _siguiente_de_bolsa(self):
        while True:
            if not self._bolsa:
                permitidos = [g for g in _BOLSA if self._permitido(g)]
                self.azar.shuffle(permitidos)
                if (self._ultimo is not None and len(permitidos) > 1
                        and permitidos[0] == self._ultimo):
                    permitidos[0], permitidos[1] = permitidos[1], permitidos[0]
                self._bolsa = permitidos
                if self._primero:
                    self._primero = False
                    self._bolsa.remove("cantar")
                    return "cantar"
            gesto = self._bolsa.pop(0)
            if self._permitido(gesto):
                return gesto

    def _respuesta(self, gesto, primero, puede_sonar, datos=None):
        familia = FAMILIA_DE_SONIDO[gesto]
        mudo = (puede_sonar and not primero and not self._mudo_anterior)
        if mudo and self.azar.random() < .25:
            self._mudo_anterior = True
            return None, familia
        self._mudo_anterior = False
        if datos and self.azar.random() < .25:
            dato = texto_con_datos(datos, self.azar)
            if dato is not None:
                return dato, familia
        if self.azar.random() < .35:
            texto = texto_de_situacion(self.situacion, self.azar, self.momento)
        else:
            texto = texto_de_gesto(gesto, self.azar, self.momento)
        return texto, familia

    def responder(self, ahora=None):
        if ahora is not None:
            self._ultima = ahora
        return texto_de_situacion(self.situacion, self.azar, self.momento)

    def tocar(self, ahora, puede_sonar=True, gesto=None, datos=None):
        if gesto in LARGOS:
            return None, self.responder(ahora), None
        self._ultima = ahora
        self._toques = [t for t in self._toques if ahora - t < 2.5]
        self._toques.append(ahora)
        if self.sueno == "dormido":
            if not self._toco_dormido:
                self._toco_dormido = True
                self._mudo_anterior = False
                texto = texto_de_gesto("dormitar", self.azar, self.momento)
                return self._salida("dormitar", texto, None)
            self.sueno = "despierto"
            self._toco_dormido = False
            self._esperas_dormido = 0
            self._mudo_anterior = False
            return self._salida(
                "despertar",
                texto_de_gesto("despertar", self.azar, self.momento),
                FAMILIA_DE_SONIDO["despertar"])
        if self.sueno == "adormilado":
            self.sueno = "despierto"
            self._esperas_dormido = 0
            self._mudo_anterior = False
            return self._salida(
                "despertar",
                texto_de_gesto("despertar", self.azar, self.momento),
                FAMILIA_DE_SONIDO["despertar"])
        if len(self._toques) >= 4:
            self._toques = []
            self._mudo_anterior = False
            return self._salida(
                "cosquillas",
                texto_de_gesto("cosquillas", self.azar, self.momento),
                FAMILIA_DE_SONIDO["cosquillas"])
        primero = self._primero
        gesto = self._siguiente_de_bolsa()
        texto, familia = self._respuesta(gesto, primero, puede_sonar, datos)
        return self._salida(gesto, texto, familia)

    @staticmethod
    def _mismo(uno, otro):
        if uno is None or otro is None:
            return False
        return uno.removesuffix("_alto") == otro.removesuffix("_alto")

    def _siguiente_de_espera(self):
        while True:
            if not self._bolsa_espera:
                permitidos = [g for g in _ESPERA if self._permitido(g)]
                if self.situacion in (AL_AIRE, LEYENDO):
                    permitidos.append("bailar")
                self.azar.shuffle(permitidos)
                if (self._ultimo in permitidos and len(permitidos) > 1):
                    i = permitidos.index(self._ultimo)
                    j = 0 if i else 1
                    permitidos[i], permitidos[j] = permitidos[j], permitidos[i]
                self._bolsa_espera = permitidos
            while self._bolsa_espera:
                gesto = self._bolsa_espera.pop(0)
                if not self._permitido(gesto):
                    continue
                if (gesto == "bailar"
                        and self.situacion not in (AL_AIRE, LEYENDO)):
                    continue
                if self._mismo(gesto, self._ultimo):
                    if self._bolsa_espera:
                        self._bolsa_espera.append(gesto)
                    continue
                return gesto

    def _vale_en_bolsa(self, gesto, sonar):
        return (self._permitido(gesto)
                and (gesto in CON_SONIDO_PROPIO) == sonar
                and (gesto != "bailar"
                     or self.situacion in (AL_AIRE, LEYENDO)))

    def _siguiente_de_bolsa_grande(self, sonar):
        while True:
            if not self._bolsa_grande:
                permitidos = [g for g in _BOLSA
                              if self._vale_en_bolsa(g, sonar)]
                self.azar.shuffle(permitidos)
                if (self._ultimo in permitidos and len(permitidos) > 1):
                    i = permitidos.index(self._ultimo)
                    j = 0 if i else 1
                    permitidos[i], permitidos[j] = permitidos[j], permitidos[i]
                self._bolsa_grande = permitidos
                if not self._bolsa_grande:
                    return None
            elegido = None
            for i, g in enumerate(self._bolsa_grande):
                if not self._vale_en_bolsa(g, sonar):
                    self._bolsa_grande.pop(i)
                    break
                if self._mismo(g, self._ultimo):
                    if len(self._bolsa_grande) > 1:
                        continue
                    self._bolsa_grande.pop(i)
                    break
                elegido = self._bolsa_grande.pop(i)
                break
            if elegido is not None:
                return elegido

    def esperar(self, ahora, sonar=False):
        intervalo = self.azar.uniform(10, 18)
        if self.movimiento != TODO:
            return None, intervalo
        gesto = None
        if self.situacion == SIN_CONEXION:
            if self.sueno == "despierto" and ahora - self._ultima >= 180:
                self.sueno = "adormilado"
                self._esperas_dormido = 0
                self._toco_dormido = False
                gesto = "adormecerse"
            elif self.sueno == "adormilado":
                self.sueno = "dormido"
                self._esperas_dormido = 0
                self._toco_dormido = False
                gesto = "dormirse"
            elif self.sueno == "dormido":
                self._esperas_dormido += 1
                if self._esperas_dormido % 3 == 0:
                    veces = self._esperas_dormido // 3
                    gesto = "roncar" if veces % 2 == 0 else "dormitar"
        if gesto is None and self.sueno == "despierto":
            if sonar:
                gesto = self._siguiente_de_bolsa_grande(True)
            else:
                if not self._turnos:
                    self._turnos = [True] * 3 + [False] * 2
                    self.azar.shuffle(self._turnos)
                if self._turnos.pop():
                    gesto = self._siguiente_de_espera()
                else:
                    gesto = self._siguiente_de_bolsa_grande(False)
        if gesto is None:
            return None, intervalo
        self._ultimo = gesto
        if sonar:
            return ALTOS.get(gesto, gesto), intervalo
        return gesto, intervalo

    def cambiar_situacion(self, nueva, ahora, gesto=None):
        if nueva == self.situacion:
            return None
        anterior = self.situacion
        self.situacion = nueva
        self._ultima = ahora
        nuevo = None
        if self.sueno in ("adormilado", "dormido"):
            self.sueno = "despierto"
            self._toco_dormido = False
            self._esperas_dormido = 0
            nuevo = "despertar"
        elif anterior == SIN_CONEXION and nueva == LEYENDO:
            nuevo = "cantar_alto"
        elif nueva == AL_AIRE:
            nuevo = "salir_al_aire"
        if self.movimiento != TODO or gesto in LARGOS:
            return None
        if nuevo is not None:
            self._ultimo = nuevo
            self._mudo_anterior = False
        return nuevo

    def festejar(self, ahora, gesto=None):
        if (self.movimiento != TODO or self.sueno == "dormido"
                or gesto in LARGOS):
            return None
        if (self._ultimo_festejo is not None
                and ahora - self._ultimo_festejo < 8):
            return None
        self._ultimo_festejo = ahora
        self._ultimo = "gran_campanada"
        return "gran_campanada_alto"

    def base(self):
        if self.sueno == "adormilado":
            return dict(ADORMILADO)
        if self.sueno == "dormido":
            return dict(DORMIDO)
        return dict(estados.BASES[self.situacion])

# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del recorrido de una ventana y del pid que escribe al abrirse.

La conducción usa un cliente de mentira que devuelve paradas y habla fijas.
La prueba del pid lanza un proceso mínimo de verdad; ninguna abre ventanas ni
toca NVDA.
"""

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from qa import foco_ventanas
from qa.nvda import recorrido, transcripcion


class ClienteFalso:
    """Una ventana cíclica de nombres conocidos, sin NVDA de por medio."""

    def __init__(self, nombres, pid=7, ajeno=False):
        self.nombres = list(nombres)
        self.pos = 0
        self.pid = pid
        self.ajeno = ajeno
        self.pasos = []
        self.esperas = []

    def marca(self):
        return len(self.pasos)

    def desde(self, indice):
        return []

    def esperar_frase(self, frase, desde, plazo_s=5.0):
        self.esperas.append((frase, desde, plazo_s, len(self.pasos)))
        return {"oida": True,
                "eventos": [{"tipo": "habla", "texto": frase}]}

    def _foco(self):
        nombre = self.nombres[self.pos]
        return {"nombre": nombre, "rol_nombre": "PUSH_BUTTON",
                "hwnd": self.pos + 1, "pid": self.pid, "estados": [],
                "atajo": "", "texto": nombre,
                "padre": "Lista de categorías"}

    def foco_completo(self):
        plano = {
            "pid": 99 if self.ajeno else self.pid,
            "nombre": "Ventana ajena" if self.ajeno else "Ventana del carril",
        }
        return {"ok": True, "foco": self._foco(), "primer_plano": plano}

    def paso(self, tecla, silencio_ms=400, tope_ms=10000):
        self.pasos.append(tecla)
        if tecla == "tab":
            self.pos = (self.pos + 1) % len(self.nombres)
        elif tecla == "shift+tab":
            self.pos = (self.pos - 1) % len(self.nombres)
        texto = (self.nombres[self.pos]
                 if tecla in ("tab", "shift+tab") else "listo")
        return {
            "tecla": tecla,
            "agotado": False,
            "hora": 1.0,
            "eventos": [{"tipo": "habla", "texto": texto,
                         "partes": [texto], "hora": 1.05}],
            "foco": self._foco(),
        }


class ClienteConFoco:
    """Un foco fijo, para probar la espera del primer control."""

    def __init__(self, foco):
        self.foco = foco

    def foco_completo(self):
        return {"ok": True, "foco": self.foco}


class ClienteConFila(ClienteFalso):
    """La primera fila de la lista toma el foco al abrir la ventana."""

    def _foco(self):
        return {"nombre": "Phonon, español", "rol_nombre": "LISTITEM",
                "padre": "Paquetes de voces", "hwnd": self.pos + 1,
                "pid": self.pid, "estados": [], "atajo": "",
                "texto": "Phonon, español"}


class ClienteFilaDistinta:
    """Tab vuelve a la lista en otra fila, con otro hwnd y otro texto."""

    def __init__(self):
        self.focos = [
            {"nombre": "Phonon, español", "rol_nombre": "LISTITEM",
             "padre": "Paquetes de voces", "hwnd": 1, "pid": 7,
             "estados": [], "atajo": ""},
            {"nombre": "Instalar", "rol_nombre": "BUTTON",
             "hwnd": 2, "pid": 7, "estados": [], "atajo": ""},
            {"nombre": "Otra fila, 3 voces", "rol_nombre": "LISTITEM",
             "padre": "Paquetes de voces", "hwnd": 9, "pid": 7,
             "estados": [], "atajo": ""},
        ]
        self.pos = 0

    def marca(self):
        return self.pos

    def desde(self, indice):
        return []

    def foco_completo(self):
        return {"ok": True, "foco": self.focos[self.pos],
                "primer_plano": {"pid": 7, "nombre": "Ventana del carril"}}

    def paso(self, tecla, silencio_ms=400, tope_ms=10000):
        if tecla == "tab":
            self.pos = (self.pos + 1) % len(self.focos)
        elif tecla == "shift+tab":
            self.pos = (self.pos - 1) % len(self.focos)
        return {"tecla": tecla, "agotado": False, "hora": 1.0,
                "eventos": [], "foco": self.focos[self.pos]}


class ClienteConMismoNombre:
    """Dos controles iguales: solo el hwnd distingue al primero."""

    def __init__(self):
        self.focos = [
            {"nombre": "Uno", "rol_nombre": "PUSH_BUTTON", "hwnd": 1,
             "pid": 7, "estados": [], "atajo": ""},
            {"nombre": "Uno", "rol_nombre": "PUSH_BUTTON", "hwnd": 2,
             "pid": 7, "estados": [], "atajo": ""},
        ]
        self.pos = 0

    def marca(self):
        return self.pos

    def desde(self, indice):
        return []

    def foco_completo(self):
        return {"ok": True, "foco": self.focos[self.pos],
                "primer_plano": {"pid": 7, "nombre": "Ventana del carril"}}

    def paso(self, tecla, silencio_ms=400, tope_ms=10000):
        if tecla == "tab":
            self.pos = (self.pos + 1) % len(self.focos)
        elif tecla == "shift+tab":
            self.pos = (self.pos - 1) % len(self.focos)
        return {"tecla": tecla, "agotado": False, "hora": 1.0,
                "eventos": [], "foco": self.focos[self.pos]}


class ClienteSinVuelta(ClienteFalso):
    """Cada Tab deja un control nuevo: nunca vuelve a la primera parada."""

    def _foco(self):
        return {"nombre": f"Control {self.pos}", "rol_nombre": "PUSH_BUTTON",
                "hwnd": self.pos + 1, "pid": self.pid, "estados": [],
                "atajo": "", "texto": f"Control {self.pos}"}

    def paso(self, tecla, silencio_ms=400, tope_ms=10000):
        self.pos += 1
        return {
            "tecla": tecla,
            "agotado": False,
            "hora": 1.0,
            "eventos": [],
            "foco": self._foco(),
        }


class ClienteHablaAlEsperar(ClienteFalso):
    """El gesto no trae habla; NVDA habla mientras se espera la frase."""

    def __init__(self, nombres, foco):
        super().__init__(nombres)
        self.foco = foco
        self.hablo = False

    def esperar_frase(self, frase, desde, plazo_s=5.0):
        self.hablo = True
        return super().esperar_frase(frase, desde, plazo_s)

    def foco_completo(self):
        foco = self.foco if self.hablo else self._foco()
        return {"ok": True, "foco": foco,
                "primer_plano": {"pid": self.pid,
                                 "nombre": "Ventana del carril"}}

    def paso(self, tecla, silencio_ms=400, tope_ms=10000):
        datos = super().paso(tecla, silencio_ms, tope_ms)
        if tecla in ("tab", "shift+tab"):
            return datos
        datos["eventos"] = []
        datos["foco"] = {"nombre": "", "rol": "UNKNOWN"}
        return datos


class ClienteHablaAntes(ClienteFalso):
    """El gesto trae habla y foco; la espera trae otra habla y otro foco."""

    def __init__(self, nombres, foco):
        super().__init__(nombres)
        self.foco = foco
        self.hablo = False

    def esperar_frase(self, frase, desde, plazo_s=5.0):
        self.hablo = True
        return {"oida": True,
                "eventos": [{"tipo": "habla", "texto": "otra cosa"}]}

    def foco_completo(self):
        foco = self.foco if self.hablo else self._foco()
        return {"ok": True, "foco": foco,
                "primer_plano": {"pid": self.pid,
                                 "nombre": "Ventana del carril"}}


def ventana(nombres, acciones=()):
    return {"nombre": "prueba", "titulo": "Prueba", "pid": 7,
            "primero": nombres[0], "acciones": list(acciones)}


def _nombres(pasos):
    return [paso["foco"]["nombre"] for paso in pasos]


def _sin_dormir(_segundos):
    pass


class TestIda(unittest.TestCase):

    def test_la_ida_vuelve_a_la_primera_parada(self):
        cliente = ClienteFalso(["Uno", "Dos", "Tres"])
        datos = recorrido.conducir(cliente, ventana(["Uno", "Dos", "Tres"]),
                                   dormir=_sin_dormir)
        ida = [p for p in datos["pasos"] if p["fase"] == "ida"]
        self.assertEqual(_nombres(ida), ["Dos", "Tres", "Uno"])
        self.assertEqual(datos["primero"]["nombre"], "Uno")

    def test_la_ida_se_corta_en_el_tope_si_no_vuelve(self):
        cliente = ClienteSinVuelta(["Control 0"])
        datos = recorrido.conducir(
            cliente, ventana(["Control 0"]), tope=3, dormir=_sin_dormir)
        ida = [p for p in datos["pasos"] if p["fase"] == "ida"]
        self.assertEqual(len(ida), 3)
        self.assertNotEqual(_nombres(ida)[-1], "Control 0")


class TestVuelta(unittest.TestCase):

    def test_la_vuelta_da_las_mismas_paradas_al_reves(self):
        nombres = ["Uno", "Dos", "Tres"]
        datos = recorrido.conducir(ClienteFalso(nombres), ventana(nombres),
                                   dormir=_sin_dormir)
        vuelta = [p for p in datos["pasos"] if p["fase"] == "vuelta"]
        self.assertEqual(_nombres(vuelta), ["Tres", "Dos", "Uno"])


class TestAccion(unittest.TestCase):

    def test_una_accion_sin_control_manda_el_gesto_desde_el_foco(self):
        nombres = ["Uno", "Dos"]
        foco = {"nombre": "Dos", "rol_nombre": "LISTITEM", "hwnd": 99}
        cliente = ClienteHablaAlEsperar(nombres, foco)
        datos = recorrido.conducir(
            cliente, ventana(nombres, [
                {"gesto": "alt+c", "espera": "Agregar", "cierra": True}]),
            dormir=_sin_dormir)
        self.assertNotIn("navegacion",
                         [paso["fase"] for paso in datos["pasos"]])
        accion = [paso for paso in datos["pasos"]
                  if paso["fase"] == "accion"]
        self.assertEqual(len(accion), 1)
        self.assertEqual(accion[0]["tecla"], "alt+c")
        self.assertEqual(accion[0]["espera"], "Agregar")
        self.assertTrue(accion[0]["oida"])
        self.assertEqual(accion[0]["espera_dicho"], "Agregar")
        self.assertEqual(accion[0]["foco"], foco)
        self.assertEqual(cliente.esperas[0][0], "Agregar")

    def test_una_accion_sin_control_ni_gesto_es_error_de_la_tabla(self):
        cliente = ClienteFalso(["Uno"])
        with self.assertRaises(recorrido.InstrumentoRoto) as capturado:
            recorrido.conducir(
                cliente, ventana(["Uno"], [{"espera": "listo"}]),
                dormir=_sin_dormir)
        self.assertIn("prueba", str(capturado.exception))
        self.assertEqual(cliente.pasos, [])

    def test_una_accion_con_control_y_sin_gesto_sigue_mandando_space(self):
        nombres = ["Uno", "Dos"]
        datos = recorrido.conducir(
            ClienteFalso(nombres), ventana(nombres, [{"control": "Dos"}]),
            dormir=_sin_dormir)
        accion = [paso for paso in datos["pasos"]
                  if paso["fase"] == "accion"]
        self.assertEqual(accion[0]["tecla"], "space")

    def test_cierra_en_una_accion_que_no_es_la_ultima_es_error_de_la_tabla(
            self):
        cliente = ClienteFalso(["Uno"])
        acciones = [
            {"control": "Uno", "gesto": "alt+c", "cierra": True},
            {"control": "Uno", "gesto": "alt+c"},
        ]
        with self.assertRaises(recorrido.InstrumentoRoto) as capturado:
            recorrido.conducir(
                cliente, ventana(["Uno"], acciones), dormir=_sin_dormir)
        self.assertIn("prueba", str(capturado.exception))
        self.assertEqual(cliente.pasos, [])

    def test_llega_con_tab_al_control_y_manda_el_gesto(self):
        nombres = ["Uno", "Dos", "Tres"]
        datos = recorrido.conducir(
            ClienteFalso(nombres), ventana(
                nombres, [{"control": "Dos", "gesto": "space"}]),
            dormir=_sin_dormir)
        accion = [p for p in datos["pasos"] if p["fase"] == "accion"]
        self.assertEqual(len(accion), 1)
        self.assertEqual(accion[0]["tecla"], "space")
        self.assertEqual(accion[0]["foco"]["nombre"], "Dos")
        self.assertEqual(accion[0]["habla"][0]["texto"], "listo")

    def test_guarda_los_milisegundos_hasta_la_ultima_habla(self):
        nombres = ["Uno", "Dos"]
        datos = recorrido.conducir(ClienteFalso(nombres), ventana(nombres),
                                   dormir=_sin_dormir)
        self.assertEqual(datos["pasos"][0]["ms_habla"], 50)

    def test_la_espera_toma_la_marca_antes_del_gesto(self):
        nombres = ["Uno", "Dos"]
        cliente = ClienteFalso(nombres)
        datos = recorrido.conducir(cliente, ventana(nombres, [{
            "control": "Dos", "gesto": "space", "espera": "listo"}]),
            dormir=_sin_dormir)
        frase, desde, plazo, al_esperar = cliente.esperas[0]
        self.assertEqual(frase, "listo")
        self.assertEqual(plazo, 5.0)
        self.assertLess(desde, al_esperar)
        accion = [p for p in datos["pasos"] if p["fase"] == "accion"][0]
        self.assertEqual(accion["espera"], "listo")
        self.assertTrue(accion["oida"])
        self.assertEqual(accion["espera_dicho"], "listo")

    def test_la_habla_de_la_espera_repone_la_lectura_y_el_foco(self):
        nombres = ["Uno", "Dos"]
        foco = {"nombre": "Dos", "rol_nombre": "LISTITEM", "hwnd": 99}
        cliente = ClienteHablaAlEsperar(nombres, foco)
        datos = recorrido.conducir(
            cliente, ventana(nombres, [{
                "control": "Dos", "gesto": "escape", "espera": "listo"}]),
            dormir=_sin_dormir)
        accion = [p for p in datos["pasos"] if p["fase"] == "accion"][0]
        self.assertEqual(accion["habla"], [{"tipo": "habla", "texto": "listo"}])
        self.assertEqual(accion["foco"], foco)

    def test_la_habla_del_paso_no_se_cambia_por_lo_que_traiga_la_espera(self):
        nombres = ["Uno", "Dos"]
        foco = {"nombre": "Dos", "rol_nombre": "LISTITEM", "hwnd": 99}
        cliente = ClienteHablaAntes(nombres, foco)
        datos = recorrido.conducir(
            cliente, ventana(nombres, [{
                "control": "Dos", "gesto": "escape", "espera": "otra cosa"}]),
            dormir=_sin_dormir)
        accion = [p for p in datos["pasos"] if p["fase"] == "accion"][0]
        self.assertEqual(accion["habla"][0]["texto"], "listo")
        self.assertEqual(accion["foco"]["hwnd"], 2)
        self.assertEqual(accion["foco"]["rol_nombre"], "PUSH_BUTTON")
        self.assertEqual(accion["espera_dicho"], "otra cosa")

    def test_sin_espera_no_llama_a_esperar_frase(self):
        nombres = ["Uno"]
        cliente = ClienteFalso(nombres)
        recorrido.conducir(cliente, ventana(
            nombres, [{"control": "Uno", "gesto": "space"}]),
            dormir=_sin_dormir)
        self.assertEqual(cliente.esperas, [])

    def test_los_sonidos_nuevos_se_ponen_en_cada_paso(self):
        nombres = ["Uno", "Dos"]
        with tempfile.TemporaryDirectory() as base:
            ruta = Path(base) / "sonidos.txt"
            ruta.write_text("anterior\n", encoding="utf-8")
            cliente = ClienteFalso(nombres)
            paso_original = cliente.paso

            def con_sonido(tecla, silencio_ms=400, tope_ms=10000):
                with open(ruta, "a", encoding="utf-8") as archivo:
                    archivo.write("listo\n")
                return paso_original(tecla, silencio_ms, tope_ms)

            cliente.paso = con_sonido
            with mock.patch.dict(os.environ,
                                 {recorrido.VAR_SONIDOS: str(ruta)}):
                datos = recorrido.conducir(cliente, ventana(nombres),
                                           dormir=_sin_dormir)
        self.assertEqual(datos["pasos"][0]["sonidos"], ["listo"])
        self.assertTrue(all("anterior" not in p["sonidos"]
                            for p in datos["pasos"]))


class TestVentanaACerrar(unittest.TestCase):

    def test_una_entrada_sin_menu_no_pide_cerrar(self):
        self.assertIsNone(recorrido.ventana_a_cerrar(
            {"nombre": "principal", "titulo": "Ventana principal",
             "primero": "Enlace del directo o vídeo"}))

    def test_decide_la_ventana_a_cerrar_segun_la_tabla(self):
        casos = [
            ("sin_cierra",
             {"titulo": "Agregar comando",
              "acciones": [{"control": "Aceptar", "gesto": "space"}]},
             "Agregar comando"),
            ("con_cierra_y_titulo_menu",
             {"titulo": "Agregar comando", "titulo_menu": "Interacción",
              "acciones": [{"gesto": "alt+c", "cierra": True}]},
             "Interacción"),
            ("con_cierra_sin_titulo_menu",
             {"titulo": "Agregar comando",
              "acciones": [{"gesto": "alt+c", "cierra": True}]},
             None),
        ]
        for nombre, entrada, esperada in casos:
            with self.subTest(nombre=nombre):
                self.assertEqual(recorrido.ventana_a_cerrar(entrada),
                                 esperada)


class ClienteDePaginas:
    """La ventana Interacción: el contenido, la lista de páginas y sus flechas."""

    def __init__(self, paginas, primeras, actual, pid=7, rol="LISTITEM"):
        self.rol = rol
        self.siguiente, self.anterior = {
            "LISTITEM": ("downArrow", "upArrow"),
            "TAB": ("rightArrow", "leftArrow")}[rol]
        self.paginas = list(paginas)
        self.primeras = dict(primeras)
        self.indice = self.paginas.index(actual)
        self.en_lista = False
        self.entro = False
        self.pid = pid
        self.pasos = []

    def marca(self):
        return len(self.pasos)

    def desde(self, indice):
        return []

    def _foco(self):
        if self.en_lista:
            nombre = self.paginas[self.indice]
        else:
            nombre = self.primeras[self.paginas[self.indice]]
        return {"nombre": nombre, "rol_nombre": self.rol, "pid": self.pid,
                "estados": [], "atajo": "", "texto": nombre}

    def foco_completo(self):
        return {"ok": True, "foco": self._foco(),
                "primer_plano": {"pid": self.pid, "nombre": "Interacción"}}

    def paso(self, tecla, silencio_ms=400, tope_ms=10000):
        self.pasos.append(tecla)
        if tecla == "shift+tab" and not self.entro:
            self.en_lista = True
        elif tecla == self.siguiente and self.en_lista:
            self.indice = min(self.indice + 1, len(self.paginas) - 1)
        elif tecla == self.anterior and self.en_lista:
            self.indice = max(self.indice - 1, 0)
        elif tecla == "tab" and self.en_lista:
            self.en_lista = False
            self.entro = True
        nombre = self._foco()["nombre"]
        return {
            "tecla": tecla,
            "agotado": False,
            "hora": 1.0,
            "eventos": [{"tipo": "habla", "texto": nombre,
                         "partes": [nombre], "hora": 1.05}],
            "foco": self._foco(),
        }


class TestPagina(unittest.TestCase):

    PAGINAS = ["Mensajes automáticos", "Comandos", "Encuestas", "Medios",
               "Estilos", "Palabras bloqueadas"]

    def _cliente(self, actual, rol="LISTITEM"):
        return ClienteDePaginas(
            self.PAGINAS,
            {pagina: f"primero de {pagina}" for pagina in self.PAGINAS},
            actual, rol=rol)

    def test_la_pagina_se_elige_con_flechas_y_se_entra_con_tab(self):
        for rol, actual, destino, flechas in (
                ("LISTITEM", "Comandos", "Palabras bloqueadas",
                 ["downArrow"] * 4),
                ("LISTITEM", "Medios", "Encuestas", ["upArrow"]),
                ("TAB", "Comandos", "Medios", ["rightArrow"] * 2),
                ("TAB", "Medios", "Encuestas", ["leftArrow"])):
            with self.subTest(rol=rol, destino=destino):
                cliente = self._cliente(actual, rol)
                datos = recorrido.conducir(cliente, {
                    "nombre": "pagina",
                    "pid": 7,
                    "primero": f"primero de {destino}",
                    "pagina": destino,
                    "paginas": self.PAGINAS,
                }, tope=10, dormir=_sin_dormir)
                pagina = [paso["tecla"] for paso in datos["pasos"]
                          if paso["fase"] == "pagina"]
                self.assertEqual(pagina, ["shift+tab"] + flechas + ["tab"])
                self.assertEqual(datos["primero"]["nombre"],
                                 f"primero de {destino}")

    def test_una_pagina_que_no_esta_termina_con_instrumento_roto(self):
        cliente = self._cliente("Comandos")
        with self.assertRaises(recorrido.InstrumentoRoto) as capturado:
            recorrido.conducir(cliente, {
                "nombre": "palabras",
                "pid": 7,
                "primero": "primero de Palabras bloqueadas",
                "pagina": "Palabras bloqueadas",
                "paginas": self.PAGINAS[:4],
            }, tope=10, dormir=_sin_dormir)
        self.assertIn("Palabras bloqueadas", str(capturado.exception))
        self.assertEqual(cliente.pasos, [])

    def test_la_transcripcion_de_la_pagina_es_igual_venga_de_donde_venga(
            self):
        destino = "Palabras bloqueadas"
        ventana = {
            "nombre": "palabras",
            "pid": 7,
            "primero": f"primero de {destino}",
            "pagina": destino,
            "paginas": self.PAGINAS,
        }
        recien_abierta = recorrido.conducir(
            self._cliente("Mensajes automáticos"), ventana, tope=10,
            dormir=_sin_dormir)
        desde_otra_pagina = recorrido.conducir(
            self._cliente("Comandos"), ventana, tope=10,
            dormir=_sin_dormir)
        self.assertNotEqual(
            [paso for paso in recien_abierta["pasos"]
             if paso["fase"] == "pagina"],
            [paso for paso in desde_otra_pagina["pasos"]
             if paso["fase"] == "pagina"])
        self.assertEqual(
            transcripcion.texto(desde_otra_pagina),
            transcripcion.texto(recien_abierta))


class TestPrimerPlano(unittest.TestCase):

    def test_un_primer_plano_ajeno_corta_con_instrumento_roto(self):
        cliente = ClienteFalso(["Uno"], ajeno=True)
        with self.assertRaises(recorrido.InstrumentoRoto) as capturado:
            recorrido.conducir(cliente, ventana(["Uno"]),
                               dormir=_sin_dormir)
        self.assertIn("Ventana ajena", str(capturado.exception))
        self.assertEqual(cliente.pasos, [])

    def test_el_primer_plano_del_hijo_de_la_app_deja_seguir(self):
        cliente = mock.Mock()
        cliente.foco_completo.return_value = {
            "primer_plano": {"pid": 99, "nombre": "Guyrapu"}}
        with mock.patch.object(foco_ventanas, "arbol_de_procesos",
                               return_value={99: 7}):
            recorrido._comprobar_primer_plano(cliente, 7)

    def test_el_primer_plano_de_la_ventana_deja_seguir(self):
        datos = recorrido.conducir(
            ClienteFalso(["Uno"]), ventana(["Uno"]), dormir=_sin_dormir)
        self.assertEqual(len(datos["pasos"]), 2)


class TestEsperaDeFoco(unittest.TestCase):

    def test_si_el_primer_control_no_toma_el_foco_es_instrumento_roto(self):
        cliente = ClienteFalso(["Otro"])
        with self.assertRaises(recorrido.InstrumentoRoto) as capturado:
            recorrido.conducir(cliente, ventana(["Esperado"]),
                               tope_foco_s=0.01, dormir=_sin_dormir)
        mensaje = str(capturado.exception)
        self.assertIn("nombre='Otro'", mensaje)
        self.assertIn("rol=None", mensaje)
        self.assertIn("rol_nombre='PUSH_BUTTON'", mensaje)
        self.assertIn("padre='Lista de categorías'", mensaje)
        self.assertEqual(cliente.pasos, [])

    def _foco(self, nombre="Phonon, español", rol="LISTITEM",
              padre="Paquetes de voces"):
        return {"nombre": nombre, "rol_nombre": rol, "padre": padre}

    def _esperar(self, foco):
        return recorrido._esperar_foco(
            ClienteConFoco(foco), "Paquetes de voces", 0.01,
            lambda _segundos: None, "Paquetes de voces")

    def test_acepta_una_fila_de_la_lista_declarada(self):
        foco = self._foco()
        self.assertIs(self._esperar(foco), foco)

    def test_conducir_da_por_bueno_la_fila_de_la_lista(self):
        datos = recorrido.conducir(
            ClienteConFila(["Phonon, español"]),
            {"nombre": "voces", "pid": 7, "primero": "Paquetes de voces",
             "primero_lista": "Paquetes de voces"}, tope_foco_s=0.01,
            dormir=_sin_dormir)
        self.assertEqual(datos["primero"]["rol_nombre"], "LISTITEM")
        self.assertEqual(datos["primero"]["nombre"], "Phonon, español")

    def test_rechaza_una_fila_de_otra_lista(self):
        with self.assertRaises(recorrido.InstrumentoRoto) as capturado:
            self._esperar(self._foco(padre="Otra lista"))
        self.assertIn("Otra lista", str(capturado.exception))

    def test_rechaza_un_foco_en_otro_control(self):
        for foco in (self._foco(rol="PUSH_BUTTON"),
                     self._foco(nombre="Instalar", rol="PUSH_BUTTON")):
            with self.subTest(foco=foco), self.assertRaises(
                    recorrido.InstrumentoRoto):
                self._esperar(foco)


class TestPulsar(unittest.TestCase):

    def test_pulsa_el_boton_despues_de_la_pagina_y_antes_del_primer_foco(self):
        primero = {"nombre": "Nombre", "pid": 7}
        llamadas = []

        def paso(_cliente, tecla, fase, *_args, **_kwargs):
            llamadas.append(fase)
            return {"tecla": tecla, "fase": fase, "foco": primero,
                    "habla": [], "agotado": False, "ms_habla": 0}

        def ir_a(_cliente, nombre, *_args, **_kwargs):
            llamadas.append(("ir_a", nombre))

        cliente = mock.Mock()
        cliente.marca.return_value = 0
        cliente.desde.return_value = []
        with (
            mock.patch.object(
                recorrido, "_pasos_de_pagina",
                side_effect=lambda *_a: llamadas.append("pagina") or []),
            mock.patch.object(recorrido, "_ir_a", side_effect=ir_a),
            mock.patch.object(recorrido, "_paso", side_effect=paso),
            mock.patch.object(
                recorrido, "_esperar_foco",
                side_effect=lambda *_a: (
                    llamadas.append("esperar_foco") or primero)),
        ):
            datos = recorrido.conducir(cliente, {
                "pid": 7, "primero": "Nombre", "pulsar": "Agregar",
            }, tope=1, tope_foco_s=0.01, dormir=_sin_dormir)
        self.assertEqual(llamadas[:3], ["pagina", ("ir_a", "Agregar"),
                                        "pulsar"])
        self.assertLess(llamadas.index("pulsar"),
                        llamadas.index("esperar_foco"))
        self.assertTrue(any(paso["fase"] == "pulsar"
                            for paso in datos["pasos"]))


class TestCierreDelCiclo(unittest.TestCase):

    def test_sin_lista_no_cierra_en_otro_control_del_mismo_nombre(self):
        datos = recorrido.conducir(
            ClienteConMismoNombre(),
            {"nombre": "prueba", "pid": 7, "primero": "Uno"}, tope=4,
            tope_foco_s=0.01, dormir=_sin_dormir)
        ida = [p for p in datos["pasos"] if p["fase"] == "ida"]
        self.assertEqual(len(ida), 2)


class TestVueltaALaLista(unittest.TestCase):

    def test_conducir_cierra_la_ida_y_la_vuelta_en_otra_fila(self):
        datos = recorrido.conducir(
            ClienteFilaDistinta(),
            {"nombre": "voces", "pid": 7, "primero": "Paquetes de voces",
             "primero_lista": "Paquetes de voces"}, tope=6,
            tope_foco_s=0.01, dormir=_sin_dormir)
        ida = [p for p in datos["pasos"] if p["fase"] == "ida"]
        vuelta = [p for p in datos["pasos"] if p["fase"] == "vuelta"]
        self.assertEqual(len(ida), 2)
        self.assertEqual(len(vuelta), 2)
        self.assertEqual(datos["primero_lista"], "Paquetes de voces")


HABLA_VIEJA = "Preferencias diálogo Categorías lista General 1 de 18"
HABLA_TRAS_HUECO = "Buscar voz edición Alt+ b en blanco 25 voces"


class ClienteConHablaInicial(ClienteFalso):
    """Suelta habla vieja en las consultas dadas, como NVDA al abrir."""

    def __init__(self, nombres, habla=None, siempre=False):
        super().__init__(nombres)
        self.eventos = []
        self.consultas = 0
        self.consultas_primero = None
        self.siempre = siempre
        self.habla = dict(habla or {1: HABLA_VIEJA, 2: HABLA_VIEJA})

    def marca(self):
        return len(self.eventos)

    def desde(self, indice):
        self.consultas += 1
        texto = HABLA_VIEJA if self.siempre else self.habla.get(self.consultas)
        if texto:
            self.eventos.append({"tipo": "habla", "texto": texto,
                                 "hora": 0.1})
        return list(self.eventos[int(indice):])

    def paso(self, tecla, silencio_ms=400, tope_ms=10000):
        if self.consultas_primero is None:
            self.consultas_primero = self.consultas
        antes = self.marca()
        datos = super().paso(tecla, silencio_ms, tope_ms)
        texto = datos["eventos"][0]["texto"]
        self.eventos.append({"tipo": "habla", "texto": texto, "hora": 1.05})
        datos["eventos"] = self.desde(antes)
        return datos


class TestEsperaDeSilencio(unittest.TestCase):

    def test_el_primer_paso_no_incluye_lo_dicho_al_abrir(self):
        nombres = ["Uno", "Dos"]
        cliente = ClienteConHablaInicial(nombres)
        datos = recorrido.conducir(cliente, ventana(nombres),
                                   dormir=_sin_dormir)
        habla = " ".join(str(evento.get("texto") or "")
                         for paso in datos["pasos"]
                         for evento in paso["habla"])
        self.assertNotIn(HABLA_VIEJA, habla)

    def test_si_nvda_no_calla_termina_en_el_tope_y_el_recorrido_sigue(self):
        nombres = ["Uno", "Dos"]
        cliente = ClienteConHablaInicial(nombres, siempre=True)
        datos = recorrido.conducir(cliente, ventana(nombres),
                                   dormir=_sin_dormir)
        self.assertGreaterEqual(cliente.consultas, 40)
        self.assertEqual(datos["pasos"][0]["fase"], "ida")

    def test_un_hueco_breve_no_termina_la_espera(self):
        nombres = ["Uno", "Dos"]
        cliente = ClienteConHablaInicial(
            nombres, habla={1: HABLA_VIEJA, 3: HABLA_TRAS_HUECO})
        datos = recorrido.conducir(cliente, ventana(nombres),
                                   dormir=_sin_dormir)
        self.assertGreater(cliente.consultas_primero, 2)
        habla = " ".join(str(evento.get("texto") or "")
                         for paso in datos["pasos"]
                         for evento in paso["habla"])
        self.assertNotIn(HABLA_TRAS_HUECO, habla)


class TestPadreEnTranscripcion(unittest.TestCase):

    def test_el_nombre_del_padre_no_cambia_la_transcripcion(self):
        datos = {"pasos": [{"tecla": "tab", "fase": "ida",
                            "habla": [{"texto": "Phonon botón"}],
                            "foco": {"nombre": "Phonon",
                                     "rol_nombre": "LISTITEM",
                                     "estados": []}}]}
        sin_padre = transcripcion.texto(datos)
        datos["pasos"][0]["foco"]["padre"] = "Paquetes de voces"
        con_padre = transcripcion.texto(datos)
        self.assertEqual(con_padre, sin_padre)
        self.assertNotIn("Paquetes de voces", con_padre)


class TestSonidosVariables(unittest.TestCase):
    """Los eventos que la entrada declara variables no llegan a la transcripción."""

    def _conducir(self, nombre, sonidos_por_paso, variables=None):
        with tempfile.TemporaryDirectory() as base:
            ruta = Path(base) / "sonidos.txt"
            cliente = ClienteFalso(["Uno", "Dos"])
            paso_original = cliente.paso
            veces = [0]

            def con_sonidos(tecla, silencio_ms=400, tope_ms=10000):
                indice = min(veces[0], len(sonidos_por_paso) - 1)
                with open(ruta, "a", encoding="utf-8") as archivo:
                    for sonido in sonidos_por_paso[indice]:
                        archivo.write(sonido + "\n")
                veces[0] += 1
                return paso_original(tecla, silencio_ms, tope_ms)

            cliente.paso = con_sonidos
            datos_ventana = {
                "nombre": nombre, "titulo": "Prueba", "pid": 7,
                "primero": "Uno", "acciones": [],
            }
            if variables is not None:
                datos_ventana["sonidos_variables"] = list(variables)
            with mock.patch.dict(os.environ,
                                 {recorrido.VAR_SONIDOS: str(ruta)}):
                return recorrido.conducir(cliente, datos_ventana,
                                          dormir=_sin_dormir)

    def test_un_sonido_declarado_variable_no_llega_y_uno_comun_si(self):
        pasos = self._conducir(
            "prueba", [["espera", "listo"], ["ia_analizando", "listo"]],
            variables=["espera", "ia_analizando"])
        self.assertTrue(all(paso["sonidos"] == ["listo"]
                            for paso in pasos["pasos"]))
        pasos = self._conducir(
            "prueba", [["espera", "listo"], ["ia_analizando", "listo"]])
        self.assertTrue(all("espera" in paso["sonidos"]
                            or "ia_analizando" in paso["sonidos"]
                            for paso in pasos["pasos"]))

    def test_la_entrada_de_espera_filtra_aunque_conducir_no_reciba_la_lista(
            self):
        pasos = self._conducir(
            "espera_ia", [["espera", "ia_analizando", "listo"]])
        self.assertTrue(all(paso["sonidos"] == ["listo"]
                            for paso in pasos["pasos"]))

    def test_dos_lecturas_con_espera_de_distinta_cantidad_quedan_iguales(self):
        primera = self._conducir(
            "prueba", [["espera"], ["espera", "listo"]],
            variables=["espera"])
        segunda = self._conducir(
            "prueba", [["espera", "espera"], ["espera", "listo"]],
            variables=["espera"])
        self.assertEqual([paso["sonidos"] for paso in primera["pasos"]],
                         [paso["sonidos"] for paso in segunda["pasos"]])


class TestPidDeLaVentana(unittest.TestCase):

    GUION = """import os
import pathlib
import sys
import time

ruta = pathlib.Path(sys.argv[sys.argv.index("--pid-file") + 1])
ruta.write_text(str(os.getpid()), encoding="utf-8")
segunda = os.environ.get("GUYRAPU_PID_ESCRITOR")
if segunda:
    pathlib.Path(segunda).write_text(str(os.getpid()), encoding="utf-8")
tercera = os.environ.get("GUYRAPU_PID_PADRE")
if tercera:
    pathlib.Path(tercera).write_text(str(os.getppid()), encoding="utf-8")
time.sleep(0.5)
"""

    def test_recorrer_usa_el_pid_que_escribio_la_ventana(self):
        with tempfile.TemporaryDirectory() as base:
            carpeta = Path(base)
            guion = carpeta / "escribe_pid.py"
            guion.write_text(self.GUION, encoding="utf-8")
            escritor = carpeta / "escritor.pid"
            padre = carpeta / "padre.pid"
            datos = {"nombre": "prueba",
                     "comando": [sys.executable, str(guion)],
                     "primero": "Uno", "acciones": []}
            visto = {}

            def conducir_falso(cliente, ventana, *args, **kwargs):
                visto["pid"] = ventana["pid"]
                return {"ventana": "prueba", "pid": ventana["pid"],
                        "primero": {}, "pasos": []}

            with (
                mock.patch.dict(os.environ, {
                    "GUYRAPU_PID_ESCRITOR": str(escritor),
                    "GUYRAPU_PID_PADRE": str(padre)}),
                mock.patch.object(recorrido, "conducir",
                                  side_effect=conducir_falso),
                mock.patch.object(recorrido, "cerrar"),
            ):
                recorrido.recorrer(datos, None, tope_pid_s=2.0)

            pid_escritor = int(escritor.read_text(encoding="utf-8"))
            pid_padre = int(padre.read_text(encoding="utf-8"))
            self.assertEqual(visto["pid"], pid_escritor)
            if pid_escritor == pid_padre:
                print("El venv no interpuso un lanzador: el pid es el del "
                      "proceso lanzado.")

    def test_si_no_aparece_el_pid_es_instrumento_roto(self):
        with tempfile.TemporaryDirectory() as base:
            guion = Path(base) / "no_escribe.py"
            guion.write_text("import time\ntime.sleep(5)\n",
                             encoding="utf-8")
            datos = {"nombre": "prueba",
                     "comando": [sys.executable, str(guion)],
                     "primero": "Uno", "acciones": []}
            with self.assertRaises(recorrido.InstrumentoRoto):
                recorrido.recorrer(datos, None, tope_pid_s=0.2)


if __name__ == "__main__":
    unittest.main()

# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del doble del lector y de la lista de ventanas de la aplicación.

No se abre ninguna ventana: se comprueba que cada anuncio se reenvíe al lector
real y al grabador de la sonda, que el inicializador deje ese doble donde
`anunciar` lo encuentra y que la lista de ventanas traiga lo que pide el
carril.
"""

import configparser
import ctypes
import gettext
import logging
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from guyrapu.ai import claves
from guyrapu.core import config_predeterminada, migracion_nombre, paths
from guyrapu.interaction import comandos
from guyrapu.obs import obs_lanzador
from guyrapu.ui import accesibilidad, comando_cuadro, gui
from guyrapu.voice import sound_player
from qa.nvda import (
    app, cliente, preparaciones, recorrido, ventana_abierta, ventanas_app)

_DESTINO_ORIGINAL = claves._destino


def tearDownModule():
    claves._destino = _DESTINO_ORIGINAL


def _leer_config(ruta):
    """Los valores del ini del carril como sección -> clave -> valor."""
    parser = configparser.ConfigParser(interpolation=None,
                                       default_section="__none__")
    parser.read(ruta, encoding="utf-8")
    return {sec: dict(parser.items(sec)) for sec in parser.sections()}


class _TecladoFalso:
    """Administrador de contexto que anota cuándo envuelve el recorrido."""

    def __init__(self):
        self.activo = False
        self.entradas = 0
        self.salidas = 0

    @contextmanager
    def abrir(self):
        self.activo = True
        self.entradas += 1
        try:
            yield
        finally:
            self.activo = False
            self.salidas += 1


class TestVentanas(unittest.TestCase):

    def setUp(self):
        self.teclado = _TecladoFalso()
        parche = mock.patch.object(
            app.teclado_estado, "con_bloq_mayus_apagado", self.teclado.abrir)
        parche.start()
        self.addCleanup(parche.stop)

    def test_la_tabla_tiene_una_entrada_por_ventana_con_sus_campos(self):
        self.assertEqual(
            [entrada["nombre"] for entrada in ventanas_app.VENTANAS],
             ["preferencias", "interaccion", "comandos", "comando", "estilos",
              "historial", "descargas", "musica", "ia", "voces", "obs",
              "ensayo", "palabras", "encuestas", "preguntas",
              "medios", "disparador", "mensaje", "encuesta", "meta",
              "estilo", "enlace", "lista_musica", "preferencias_interfaz",
              "preferencias_guy", "preferencias_sonidos",
             "preferencias_atajos", "preferencias_voces",
             "preferencias_lectura", "preferencias_cola_de_lectura",
             "preferencias_eventos_del_directo", "preferencias_filtros",
             "preferencias_estado_f2", "preferencias_conexion",
             "preferencias_youtube", "preferencias_tiktok",
             "preferencias_inteligencia_artificial",
             "preferencias_aplicaciones_ia",
             "preferencias_obs", "preferencias_camara",
             "preferencias_reproductor", "preferencias_musica",
             "preferencias_descargas", "informe_problema", "avisos_recientes",
             "obs_transmision",
             "buscar", "espera_ia", "espera_elevenlabs", "espera_youtube",
             "preparar", "actualizacion",
             "principal", "principal_youtube", "principal_dos_redes",
             "principal_comentarios_sin_clave", "principal_comentarios",
             "principal_comentarios_cerrados", "principal_informacion",
             "chat_buscar", "chat_participacion", "directo_sin_finalizar",
             "cortina_captura"])
        for entrada in ventanas_app.VENTANAS:
            campos = {"nombre", "titulo", "primero"}
            for clave in ("menu", "pagina", "paginas", "acciones", "ajustes",
                          "tope", "primero_lista", "valor_variable",
                          "titulo_menu", "pulsar", "contestar_cuadro",
                          "grupo", "preparar", "deshacer", "desde",
                          "sonidos_variables", "anuncio_inicial"):
                if clave in entrada:
                    campos.add(clave)
            self.assertEqual(set(entrada), campos)
            self.assertTrue(all(entrada[clave]
                                for clave in ("nombre", "titulo")))
            if "menu" in entrada:
                self.assertTrue(entrada["menu"])
        self.assertEqual(
            len({entrada["nombre"] for entrada in ventanas_app.VENTANAS}), 63)
        self.assertEqual(ventanas_app.VENTANAS[0]["titulo"], "Preferencias")
        self.assertEqual(ventanas_app.VENTANAS[0]["primero"], "General")
        self.assertEqual(ventanas_app.VENTANAS[1]["titulo"], "Interacción")

    def test_las_entradas_de_hoy_conservan_su_orden(self):
        de_hoy = [
            "preferencias", "interaccion", "comandos", "comando", "estilos",
            "historial", "descargas", "musica", "ia", "voces", "obs",
            "ensayo", "palabras", "encuestas", "preguntas", "medios",
            "disparador", "mensaje", "encuesta", "meta", "estilo", "enlace",
            "lista_musica", "preferencias_interfaz", "preferencias_guy",
            "preferencias_sonidos",
            "preferencias_atajos", "preferencias_voces",
            "preferencias_lectura", "preferencias_cola_de_lectura",
            "preferencias_eventos_del_directo", "preferencias_filtros",
            "preferencias_estado_f2", "preferencias_conexion",
            "preferencias_youtube", "preferencias_tiktok",
            "preferencias_inteligencia_artificial",
            "preferencias_aplicaciones_ia", "preferencias_obs",
            "preferencias_camara", "preferencias_reproductor",
            "preferencias_musica", "preferencias_descargas",
            "informe_problema"]
        self.assertEqual(
            [e["nombre"] for e in ventanas_app.VENTANAS][:len(de_hoy)],
            de_hoy)

    def test_el_primero_de_las_listas_vacias_es_el_texto_de_la_app(self):
        from guyrapu.core.idioma import _
        from guyrapu.ui import (
            encuestas_ventana, gui_historial, medios_ventana,
            mensajes_automaticos_ventana, palabras_bloqueadas_ventana,
            preguntas_ventana)

        textos = {
            "interaccion": _(mensajes_automaticos_ventana.VACIO),
            "historial": _(gui_historial.VACIO).format(plataforma="YouTube"),
            "palabras": _(palabras_bloqueadas_ventana.VACIO),
            "encuestas": _(encuestas_ventana.VACIO),
            "preguntas": _(preguntas_ventana.VACIO),
            "medios": _(medios_ventana.VACIO),
        }
        por_nombre = {entrada["nombre"]: entrada
                      for entrada in ventanas_app.VENTANAS}
        for nombre, texto in textos.items():
            with self.subTest(nombre=nombre):
                self.assertEqual(por_nombre[nombre]["primero"], texto)

    def test_el_carril_fija_las_aplicaciones_de_ia_con_dobles(self):
        from guyrapu.mcp import clientes_equipo
        from qa.nvda import dobles_aplicaciones_ia

        nombres = ("presentes", "estado", "agregar", "quitar")
        originales = {nombre: getattr(clientes_equipo, nombre)
                      for nombre in nombres}
        dobles_aplicaciones_ia.poner()
        try:
            self.assertEqual(clientes_equipo.presentes(), ["claude_code"])
            for nombre in ("estado", "agregar", "quitar"):
                resultado = getattr(clientes_equipo, nombre)("claude_code")
                self.assertTrue(resultado.ok)
                self.assertEqual(resultado.codigo,
                                 clientes_equipo.SIN_AGREGAR)
        finally:
            dobles_aplicaciones_ia.devolver()
        self.assertEqual(
            {nombre: getattr(clientes_equipo, nombre) for nombre in nombres},
            originales)
        entrada = next(item for item in ventanas_app.VENTANAS
                       if item["nombre"] == "preferencias_aplicaciones_ia")
        self.assertEqual(
            entrada["preparar"],
            [{"clase": "estado", "nombre": dobles_aplicaciones_ia.ESTADO}])
        self.assertEqual(
            entrada["deshacer"],
            [{"clase": "estado", "nombre": dobles_aplicaciones_ia.SOLTAR}])

    def test_musica_e_ia_estan_en_la_tabla_con_su_menu_titulo_y_primero(self):
        from guyrapu.core.idioma import _
        from guyrapu.ui import ia_ventana, musica_ventana

        por_nombre = {entrada["nombre"]: entrada
                      for entrada in ventanas_app.VENTANAS}
        self.assertEqual(len(por_nombre), len(ventanas_app.VENTANAS))
        self.assertEqual(
            por_nombre["musica"]["titulo"], _(musica_ventana.TITULO))
        self.assertEqual(
            por_nombre["ia"]["titulo"], _(ia_ventana.TITULO))
        for nombre, menu, primero in (
                ("musica", "Música > Elegir música…", "Buscar en la música"),
                ("ia", "Inteligencia artificial > Preguntar a la IA sobre la imagen…",
                 "Mensaje")):
            with self.subTest(nombre=nombre):
                entrada = por_nombre[nombre]
                self.assertEqual(entrada["menu"], menu)
                self.assertEqual(entrada["primero"], primero)
                self.assertTrue(entrada["titulo"])

    def test_voces_abre_administrar_voces_y_recorre_la_ventana(self):
        por_nombre = {entrada["nombre"]: entrada
                      for entrada in ventanas_app.VENTANAS}
        entrada = por_nombre["voces"]
        self.assertEqual(entrada["menu"], "Voz > Administrar voces…")
        self.assertEqual(entrada["titulo"], "Administrar voces")
        self.assertEqual(entrada["primero"], "Motor de voz")
        self.assertEqual(entrada["primero_lista"], "Motor de voz")

    def test_obs_abre_el_panel_y_recorre_la_pestana_general(self):
        por_nombre = {entrada["nombre"]: entrada
                      for entrada in ventanas_app.VENTANAS}
        entrada = por_nombre["obs"]
        self.assertEqual(entrada["menu"], "OBS > Panel de OBS…")
        self.assertEqual(entrada["titulo"], "Panel de OBS")
        self.assertEqual(entrada["primero"], "Estado")
        self.assertEqual(entrada["primero_lista"], "Estado")
        self.assertEqual(entrada["valor_variable"], ["Estado"])

    def test_ensayo_y_disparador_estan_en_la_tabla_con_su_menu_y_primero(self):
        por_nombre = {entrada["nombre"]: entrada
                      for entrada in ventanas_app.VENTANAS}
        ensayo = por_nombre["ensayo"]
        self.assertEqual(ensayo["menu"], "Interacción > Probar sin directo…")
        self.assertEqual(ensayo["titulo"], "Prueba sin directo")
        self.assertEqual(ensayo["primero"], "Mensaje")
        self.assertEqual(ensayo["contestar_cuadro"], "Continuar sin OBS")
        disparador = por_nombre["disparador"]
        self.assertEqual(disparador["menu"],
                         "Interacción > Abrir Interacción…")
        self.assertEqual(disparador["titulo"], "Agregar alerta")
        self.assertEqual(disparador["titulo_menu"], "Interacción")
        self.assertEqual(disparador["pagina"], "Alertas")
        self.assertEqual(disparador["pulsar"], "Agregar")
        self.assertEqual(disparador["primero"], "Nombre")

    def test_el_cuadro_de_un_comando_prueba_aceptar_sin_palabra(self):
        entrada = next(item for item in ventanas_app.VENTANAS
                       if item["nombre"] == "comando")
        self.assertEqual(entrada["titulo"], comando_cuadro.TITULO_AGREGAR)
        self.assertEqual(entrada["titulo_menu"], "Interacción")
        self.assertEqual(entrada["pulsar"], "Agregar")
        accion = entrada["acciones"][0]
        self.assertEqual(accion["control"], "Aceptar")
        self.assertIn(accion["espera"],
                      comandos.validar(comandos.Comando("", (), ""), ()))

    def test_los_cuadros_de_interaccion_cierran_con_alt_c_y_esperan_agregar(self):
        por_nombre = {entrada["nombre"]: entrada
                      for entrada in ventanas_app.VENTANAS}
        cierre = {"gesto": "alt+c", "espera": "Agregar", "cierra": True}
        for nombre in ("comando", "disparador", "mensaje", "encuesta",
                       "meta", "estilo"):
            with self.subTest(nombre=nombre):
                acciones = por_nombre[nombre]["acciones"]
                self.assertEqual(acciones[-1], cierre)
                self.assertNotIn("control", acciones[-1])
                self.assertTrue(all(not accion.get("cierra")
                                    for accion in acciones[:-1]))
        comando = por_nombre["comando"]["acciones"]
        self.assertEqual(len(comando), 2)
        self.assertEqual(comando[0]["control"], "Aceptar")
        self.assertIn(comando[0]["espera"],
                      comandos.validar(comandos.Comando("", (), ""), ()))

    def test_los_cuadros_de_musica_cierran_con_alt_l_y_vuelven_a_su_boton(self):
        por_nombre = {entrada["nombre"]: entrada
                      for entrada in ventanas_app.VENTANAS}
        for nombre, boton in (("enlace", "Abrir enlace…"),
                              ("lista_musica", "Nueva lista…")):
            with self.subTest(nombre=nombre):
                self.assertEqual(por_nombre[nombre]["pulsar"], boton)
                self.assertEqual(
                    por_nombre[nombre]["acciones"],
                    [{"gesto": "alt+l", "espera": boton, "cierra": True}])

    def test_historial_activa_conectar_y_eliminar_con_el_vacio(self):
        historial = next(entrada for entrada in ventanas_app.VENTANAS
                         if entrada["nombre"] == "historial")
        self.assertEqual(
            [(accion["control"], accion["espera"])
             for accion in historial["acciones"]],
            [("Conectar (el historial está vacío)",
              "el historial está vacío"),
             ("Eliminar (el historial está vacío)",
              "el historial está vacío"),
             (historial["primero"], "Contexto"),
             ("Contexto", "Conectar"),
             ("Conectar\tIntro", historial["primero"])])

    def test_las_cuatro_paginas_de_interaccion_tienen_su_entrada(self):
        esperadas = {
            "palabras": "Palabras bloqueadas",
            "encuestas": "Encuestas",
            "preguntas": "Preguntas",
            "medios": "Medios",
        }
        por_nombre = {entrada["nombre"]: entrada
                      for entrada in ventanas_app.VENTANAS}
        for nombre, pagina in esperadas.items():
            with self.subTest(nombre=nombre):
                entrada = por_nombre[nombre]
                self.assertEqual(entrada["pagina"], pagina)
                self.assertEqual(entrada["menu"],
                                 "Interacción > Abrir Interacción…")
                self.assertTrue(entrada["primero"])

    def test_una_entrada_por_pagina_de_preferencias_salvo_general(self):
        entradas = [entrada for entrada in ventanas_app.VENTANAS
                    if entrada["nombre"].startswith("preferencias_")]
        self.assertEqual([entrada["pagina"] for entrada in entradas],
                         list(ventanas_app.PAGINAS_PREFERENCIAS[1:]))
        self.assertEqual(len({e["nombre"] for e in entradas}), len(entradas))
        for entrada in entradas:
            with self.subTest(entrada=entrada["nombre"]):
                self.assertEqual(entrada["menu"], "Herramientas > Preferencias")
                self.assertEqual(entrada["titulo"], "Preferencias")
                self.assertIs(entrada["paginas"],
                              ventanas_app.PAGINAS_PREFERENCIAS)
                self.assertTrue(entrada["primero"])

    def test_las_paginas_de_preferencias_coinciden_con_las_de_la_app(self):
        from guyrapu.ui import gui_preferencias

        falso = SimpleNamespace(
            _envolver=lambda _titulo, fabrica: fabrica,
            _pagina_de=lambda *args: None,
            _config={}, _ruta="", _pag_interfaz=None, _pag_cola=None,
            _pag_filtros=None, _pag_estado=None, _pag_conexion=None,
            _pag_reproductor=None)
        etiquetas = [etiqueta for etiqueta, _fabrica in
                     gui_preferencias.PreferenciasDialog._entradas(falso)]
        self.assertEqual(list(ventanas_app.PAGINAS_PREFERENCIAS), etiquetas)

    def test_las_acciones_de_sonidos_siguen_el_orden_del_catalogo(self):
        from guyrapu.core.eventos_sonido import CATALOGO, FAMILIAS, NOMBRES
        from guyrapu.core.idioma import _
        from guyrapu.ui.busqueda_lista import buscar_prefijo

        familias = dict(FAMILIAS)
        filas = [(_(NOMBRES[evento.clave]),
                  _(familias[evento.familia]))
                 for evento in CATALOGO]
        nombres = [nombre for nombre, _familia in filas]
        visibles = [f"{nombre}; Familia: {familia}"
                    for nombre, familia in filas]
        primera = buscar_prefijo(nombres, 1, "n")
        fin_cola = buscar_prefijo(nombres, primera + 1, "f")
        self.assertEqual(nombres[fin_cola], _(NOMBRES["musica_fin"]))

        por_nombre = {entrada["nombre"]: entrada
                      for entrada in ventanas_app.VENTANAS}
        self.assertEqual(por_nombre["preferencias_sonidos"]["acciones"], [
            {"control": visibles[0], "gesto": "shift+f10",
             "espera": "Contexto"},
            {"control": "Contexto", "gesto": "downArrow",
             "espera": "Reproducir sonido"},
            {"control": "Reproducir sonido", "gesto": "escape",
             "espera": visibles[0]},
            {"control": visibles[0], "gesto": "n",
             "espera": nombres[primera]},
            {"control": visibles[primera], "gesto": "space",
             "espera": "sin marcar"},
            {"control": visibles[primera], "gesto": "f",
             "espera": nombres[fin_cola]},
        ])

    def test_preferencias_atajos_activa_cada_atajo_fijo(self):
        from guyrapu.core import config as cfg
        from guyrapu.ui import atajos_captura

        por_nombre = {entrada["nombre"]: entrada
                      for entrada in ventanas_app.VENTANAS}
        accion = por_nombre["preferencias_atajos"]
        self.assertEqual(
            [paso["control"] for paso in accion["acciones"]],
            list(ventanas_app.ATAJOS_FIJOS))
        self.assertEqual(
            {paso["espera"] for paso in accion["acciones"]},
            {"Este atajo es fijo"})
        defaults = cfg.todos_los_atajos_default()
        sin_teclado = {"chat_filtro_anterior", "chat_filtro_siguiente"}
        esperados = []
        for _titulo, acciones in cfg.ATAJOS_GRUPOS:
            for nombre in acciones:
                if nombre not in cfg.ATAJOS_FIJOS or nombre in sin_teclado:
                    continue
                etiqueta = atajos_captura.etiqueta_boton(
                    atajos_captura.etiqueta_de_accion(nombre),
                    defaults[nombre])
                esperados.append(etiqueta + " (fija)")
        self.assertEqual(list(ventanas_app.ATAJOS_FIJOS), esperados)

    def test_preferencias_youtube_empieza_por_el_boton_de_la_cuenta(self):
        por_nombre = {entrada["nombre"]: entrada
                      for entrada in ventanas_app.VENTANAS}
        entrada = por_nombre["preferencias_youtube"]
        self.assertEqual(entrada["primero"], "Iniciar sesión")
        self.assertNotIn("acciones", entrada)

    def test_filtros_empieza_por_un_rotulo_que_existe_en_la_pagina(self):
        from guyrapu.ui import preferencias_filtros

        primero, _pagina = ventanas_app._PAGINAS_SIMPLES["preferencias_filtros"]
        with open(preferencias_filtros.__file__, encoding="utf-8") as f:
            self.assertIn(f'"&{primero}"', f.read())

    def test_tiktok_sin_sesion_no_busca_el_boton_de_cerrarla(self):
        por_nombre = {entrada["nombre"]: entrada
                      for entrada in ventanas_app.VENTANAS}
        self.assertNotIn("acciones", por_nombre["preferencias_tiktok"])

    def test_descargas_con_audio_flac_muestra_la_calidad_sin_opciones(self):
        from guyrapu.downloads import opciones_formato

        valores = [valor for _etiqueta, valor in opciones_formato.FORMATOS]
        flechas = valores.index("flac") - valores.index("mp4")
        calidad = opciones_formato.etiquetas_de_calidad("flac")[0]
        por_nombre = {entrada["nombre"]: entrada
                      for entrada in ventanas_app.VENTANAS}
        self.assertEqual(
            por_nombre["descargas"]["acciones"],
            [{"control": "Formato", "gesto": "downArrow"}] * flechas
            + [{"control": "Formato", "gesto": "tab", "espera": calidad}])

    def test_historial_abre_su_menu_contextual(self):
        from guyrapu.core.idioma import _

        por_nombre = {entrada["nombre"]: entrada
                      for entrada in ventanas_app.VENTANAS}
        # La tecla sale del catálogo con el que la app arma sus menús.
        try:
            intro = gettext.translation(
                "teclas_wx", str(paths.carpeta_idiomas()), ["es"]).pgettext(
                    "keyboard key", "Enter")
        except FileNotFoundError:
            from babel.messages import pofile

            ruta = (paths.carpeta_idiomas() / "es" / "LC_MESSAGES"
                    / "teclas_wx.po")
            with open(ruta, "rb") as archivo:
                catalogo = pofile.read_po(archivo)
            intro = next(mensaje.string for mensaje in catalogo
                         if mensaje.id == "Enter"
                         and mensaje.context == "keyboard key")
        casos = {
            "historial": (por_nombre["historial"]["primero"],
                          _("&Conectar").replace("&", ""), f"Conectar\t{intro}"),
            "interaccion": (por_nombre["interaccion"]["primero"],
                            _("A&gregar").replace("&", ""), "Agregar"),
        }
        for nombre, (vacio, primera, opcion) in casos.items():
            with self.subTest(nombre=nombre):
                menu, abrir, cierre = por_nombre[nombre]["acciones"][-3:]
                self.assertEqual(
                    (menu["control"], menu["gesto"], menu["espera"]),
                    (vacio, "shift+f10", "Contexto"))
                self.assertEqual(
                    (abrir["control"], abrir["gesto"], abrir["espera"]),
                    ("Contexto", "downArrow", primera))
                self.assertEqual(
                    (cierre["control"], cierre["gesto"], cierre["espera"]),
                    (opcion, "escape", vacio))

    def test_cada_pagina_de_interaccion_se_puede_pedir_sola(self):
        for pedida in ("palabras", "encuestas", "preguntas", "medios"):
            with self.subTest(pedida=pedida):
                banco = mock.Mock()
                banco.pedir.return_value = {"datos": {"pid": 7}}
                banco.esperar_lista.return_value = True
                conducidas = []

                def ventana(_banco, _cliente, entrada, _pid, _catalogo,
                            _aprobar, *_args, **_opciones):
                    conducidas.append(entrada["nombre"])
                    return [], False

                with (
                    mock.patch.object(app, "Aplicacion", return_value=banco),
                    mock.patch.object(app.reglas, "leer_catalogo_ingles",
                                      return_value=set()),
                    mock.patch.object(app, "_ventana", side_effect=ventana),
                ):
                    app.recorrer(mock.Mock(), SimpleNamespace(
                        ventana=[pedida], aprobar=False))
                self.assertEqual(conducidas, [pedida])

    def test_dos_ventanas_se_recorren_las_dos_en_el_orden_dado(self):
        banco = mock.Mock()
        banco.pedir.return_value = {"datos": {"pid": 7}}
        banco.esperar_lista.return_value = True
        conducidas = []

        def ventana(_banco, _cliente, entrada, _pid, _catalogo, _aprobar,
                    *_args, **_opciones):
            conducidas.append(entrada["nombre"])
            return [], False

        with (
            mock.patch.object(app, "Aplicacion", return_value=banco),
            mock.patch.object(app.reglas, "leer_catalogo_ingles",
                              return_value=set()),
            mock.patch.object(app, "_ventana", side_effect=ventana),
        ):
            app.recorrer(mock.Mock(), SimpleNamespace(
                ventana=["obs", "ensayo"], aprobar=False))
        self.assertEqual(conducidas, ["obs", "ensayo"])

    def test_ventana_comandos_elige_solo_esa(self):
        banco = mock.Mock()
        banco.pedir.return_value = {"datos": {"pid": 7}}
        banco.esperar_lista.return_value = True
        conducidas = []

        def ventana(_banco, _cliente, entrada, _pid, _catalogo, _aprobar,
                    *_args, **_opciones):
            conducidas.append(entrada["nombre"])
            return [], False

        with (
            mock.patch.object(app, "Aplicacion", return_value=banco),
            mock.patch.object(app.reglas, "leer_catalogo_ingles",
                              return_value=set()),
            mock.patch.object(app, "_ventana", side_effect=ventana),
        ):
            app.recorrer(mock.Mock(), SimpleNamespace(
                ventana=["comandos"], aprobar=False))
        self.assertEqual(conducidas, ["comandos"])


class BancoFalso:
    """Anota las órdenes de `_ventana` y contesta lo justo."""

    def __init__(self, al_frente=True):
        self.resultado_frente = al_frente
        self.llamadas = []
        self.pedidos = []

    def pedir(self, op, **extra):
        self.llamadas.append(op)
        self.pedidos.append((op, extra))
        return {"datos": {}}

    def esperar_ventana(self, titulo, segundos=15.0):
        self.llamadas.append("esperar_ventana")
        return {"titulo": titulo, "visible": True}

    def al_frente(self):
        self.llamadas.append("al_frente")
        return self.resultado_frente


class BancoFrenteInestable(BancoFalso):
    """Contesta el frente con la serie de estados dada."""

    def __init__(self, estados):
        super().__init__()
        self.estados = list(estados)

    def al_frente(self):
        self.llamadas.append("al_frente")
        return self.estados.pop(0) if self.estados else True


class TestVentana(unittest.TestCase):

    def setUp(self):
        self.teclado = _TecladoFalso()
        parche = mock.patch.object(
            app.teclado_estado, "con_bloq_mayus_apagado", self.teclado.abrir)
        parche.start()
        self.addCleanup(parche.stop)

    def test_lleva_la_app_al_frente_antes_de_abrir_el_menu(self):
        banco = BancoFalso(True)
        with (
            mock.patch.object(app.recorrido, "conducir",
                              return_value={"pasos": []}),
            mock.patch.object(app.reglas, "analizar", return_value=[]),
            mock.patch.object(ventana_abierta.transcripcion, "comparar",
                              return_value=""),
        ):
            app._ventana(banco, mock.Mock(), ventanas_app.VENTANAS[0],
                         7, set(), False)
        self.assertLess(banco.llamadas.index("al_frente"),
                        banco.llamadas.index("menu_click"))

    def test_pide_el_frente_despues_de_esperar_y_antes_de_conducir(self):
        banco = BancoFalso(True)

        def conducir(_cliente, _datos):
            banco.llamadas.append("conducir")
            return {"pasos": []}

        with (
            mock.patch.object(app.recorrido, "conducir",
                              side_effect=conducir),
            mock.patch.object(app.reglas, "analizar", return_value=[]),
            mock.patch.object(ventana_abierta.transcripcion, "comparar",
                              return_value=""),
        ):
            app._ventana(banco, mock.Mock(), ventanas_app.VENTANAS[0],
                         7, set(), False)
        claves = [llamada for llamada in banco.llamadas
                  if llamada in ("esperar_ventana", "al_frente", "conducir")]
        self.assertEqual(claves,
                         ["al_frente", "esperar_ventana", "al_frente",
                          "conducir"])

    def test_pasa_las_acciones_de_la_entrada_a_conducir(self):
        entrada = next(item for item in ventanas_app.VENTANAS
                       if item["nombre"] == "historial")
        visto = {}

        def conducir(_cliente, datos):
            visto["acciones"] = datos.get("acciones")
            return {"pasos": []}

        with (
            mock.patch.object(app.recorrido, "conducir",
                              side_effect=conducir),
            mock.patch.object(app.reglas, "analizar", return_value=[]),
            mock.patch.object(ventana_abierta.transcripcion, "comparar",
                              return_value=""),
        ):
            app._ventana(BancoFalso(True), mock.Mock(), entrada,
                         7, set(), False)
        self.assertEqual(visto["acciones"], entrada["acciones"])

    def test_recorrer_pasada_perdonada_deja_el_motivo_en_las_lineas(self):
        for falla in (app.InstrumentoRoto, cliente.ErrorCliente):
            with self.subTest(falla=falla.__name__):
                self._pasada_que_falla(falla)

    def _pasada_que_falla(self, falla):
        entrada = ventanas_app.VENTANAS[0]
        lineas = []
        resultado = {}
        with (
            mock.patch.object(app, "Aplicacion", return_value=mock.Mock()),
            mock.patch.object(app, "seleccion", return_value=[entrada]),
            mock.patch.object(app, "_pid", return_value=7),
            mock.patch.object(
                app, "_ventana",
                side_effect=falla("no se llegó con Tab a X")),
            mock.patch.object(app.reglas, "leer_catalogo_ingles",
                              return_value=set()),
            mock.patch("builtins.print"),
        ):
            app.recorrer_pasada(
                mock.Mock(), SimpleNamespace(ventana=None, aprobar=False),
                lineas, perdonar=True, resultado=resultado)
        self.assertIn("sin recorrer preferencias: no se llegó con Tab a X",
                      lineas)
        self.assertNotIn("preferencias", resultado["recorridas"])

    def test_cierra_segun_la_tabla_la_ventana_que_quedo_abierta(self):
        base = {
            "nombre": "cuadro",
            "menu": "Interacción > Comandos del chat…",
            "titulo": "Agregar comando",
            "primero": "Palabra",
        }
        casos = [
            ("con_cierra_y_titulo_menu",
             {**base, "titulo_menu": "Interacción",
              "acciones": [{"gesto": "alt+c", "cierra": True}]},
             "Interacción"),
            ("con_cierra_sin_titulo_menu",
             {**base, "acciones": [{"gesto": "alt+c", "cierra": True}]},
             None),
            ("sin_cierra",
             {**base, "acciones": [{"control": "Palabra"}]},
             "Agregar comando"),
        ]
        for nombre, entrada, esperada in casos:
            with self.subTest(nombre=nombre):
                banco = mock.Mock()
                banco.pedir.return_value = {"datos": {}}
                banco.esperar_ventana.return_value = {"visible": True}
                banco.al_frente.return_value = True
                with (
                    mock.patch.object(app.recorrido, "conducir",
                                      return_value={"pasos": []}),
                    mock.patch.object(app.reglas, "analizar", return_value=[]),
                    mock.patch.object(ventana_abierta.transcripcion, "comparar",
                                      return_value=""),
                ):
                    app._ventana(banco, mock.Mock(), entrada, 7, set(), False)
                cierres = [llamada.kwargs for llamada in
                           banco.pedir.call_args_list
                           if llamada.args
                           and llamada.args[0] == "cerrar_ventana"]
                if esperada is None:
                    self.assertEqual(cierres, [])
                else:
                    self.assertEqual(cierres, [
                        {"ventana": esperada, "tiempo": 10.0}])

    def test_contesta_el_cuadro_previo_si_aparece(self):
        entrada = next(item for item in ventanas_app.VENTANAS
                       if item["nombre"] == "ensayo")
        cuadro = object()
        with (
            mock.patch.object(app.banco_app, "dialogo_nativo",
                              return_value=cuadro) as nativo,
            mock.patch.object(app.banco_app, "pulsar_boton_nativo",
                              return_value=True) as pulsar,
            mock.patch.object(app.recorrido, "conducir",
                              return_value={"pasos": []}),
            mock.patch.object(app.reglas, "analizar", return_value=[]),
            mock.patch.object(ventana_abierta.transcripcion, "comparar",
                              return_value=""),
        ):
            app._ventana(BancoFalso(True), mock.Mock(), entrada,
                         7, set(), False)
        nativo.assert_called_once_with("Prueba sin directo", segundos=8)
        pulsar.assert_called_once_with(cuadro, "Continuar sin OBS")

    def test_sin_cuadro_previo_sigue_como_hoy(self):
        entrada = next(item for item in ventanas_app.VENTANAS
                       if item["nombre"] == "ensayo")
        banco = BancoFalso(True)
        with (
            mock.patch.object(app.banco_app, "dialogo_nativo",
                              return_value=None),
            mock.patch.object(app.banco_app, "pulsar_boton_nativo") as pulsar,
            mock.patch.object(app.recorrido, "conducir",
                              return_value={"pasos": []}),
            mock.patch.object(app.reglas, "analizar", return_value=[]),
            mock.patch.object(ventana_abierta.transcripcion, "comparar",
                              return_value=""),
        ):
            app._ventana(banco, mock.Mock(), entrada, 7, set(), False)
        pulsar.assert_not_called()
        self.assertIn("esperar_ventana", banco.llamadas)

    def test_una_entrada_sin_cuadro_no_busca_nativo(self):
        with (
            mock.patch.object(app.banco_app, "dialogo_nativo") as nativo,
            mock.patch.object(app.recorrido, "conducir",
                              return_value={"pasos": []}),
            mock.patch.object(app.reglas, "analizar", return_value=[]),
            mock.patch.object(ventana_abierta.transcripcion, "comparar",
                              return_value=""),
        ):
            app._ventana(BancoFalso(True), mock.Mock(),
                         ventanas_app.VENTANAS[0], 7, set(), False)
        nativo.assert_not_called()

    def test_si_no_se_encuentra_el_boton_del_cuadro_falla_con_instrumento_roto(self):
        entrada = next(item for item in ventanas_app.VENTANAS
                       if item["nombre"] == "ensayo")
        with (
            mock.patch.object(app.banco_app, "dialogo_nativo",
                              return_value=object()),
            mock.patch.object(app.banco_app, "pulsar_boton_nativo",
                              return_value=False),
        ):
            with self.assertRaises(app.InstrumentoRoto) as salida:
                app._ventana(BancoFalso(True), mock.Mock(), entrada,
                             7, set(), False)
        self.assertIn("Continuar sin OBS", str(salida.exception))

    def test_espera_la_ventana_del_menu_que_declara_la_entrada(self):
        banco = mock.Mock()
        banco.pedir.return_value = {"datos": {}}
        banco.esperar_ventana.return_value = {"visible": True}
        banco.al_frente.return_value = True
        entrada = next(item for item in ventanas_app.VENTANAS
                       if item["nombre"] == "disparador")
        with (
            mock.patch.object(app.recorrido, "conducir",
                              return_value={"pasos": []}),
            mock.patch.object(app.reglas, "analizar", return_value=[]),
            mock.patch.object(ventana_abierta.transcripcion, "comparar",
                              return_value=""),
        ):
            app._ventana(banco, mock.Mock(), entrada, 7, set(), False)
        banco.esperar_ventana.assert_called_once_with(
            "Interacción", segundos=15.0)

    def test_pasa_el_boton_a_pulsar_de_la_entrada_a_conducir(self):
        entrada = next(item for item in ventanas_app.VENTANAS
                       if item["nombre"] == "disparador")
        visto = {}

        def conducir(_cliente, datos):
            visto["pulsar"] = datos.get("pulsar")
            return {"pasos": []}

        with (
            mock.patch.object(app.recorrido, "conducir",
                              side_effect=conducir),
            mock.patch.object(app.reglas, "analizar", return_value=[]),
            mock.patch.object(ventana_abierta.transcripcion, "comparar",
                              return_value=""),
        ):
            app._ventana(BancoFalso(True), mock.Mock(), entrada, 7, set(), False)
        self.assertEqual(visto["pulsar"], "Agregar")

    def test_pasa_el_primero_lista_de_la_entrada_a_conducir(self):
        entrada = next(item for item in ventanas_app.VENTANAS
                       if item["nombre"] == "voces")
        visto = {}

        def conducir(_cliente, datos):
            visto["primero_lista"] = datos.get("primero_lista")
            return {"pasos": []}

        with (
            mock.patch.object(app.recorrido, "conducir",
                              side_effect=conducir),
            mock.patch.object(app.reglas, "analizar", return_value=[]),
            mock.patch.object(ventana_abierta.transcripcion, "comparar",
                              return_value=""),
        ):
            app._ventana(BancoFalso(True), mock.Mock(), entrada,
                         7, set(), False)
        self.assertEqual(visto["primero_lista"], "Motor de voz")

    def test_la_transcripcion_de_obs_ignora_el_valor_del_estado(self):
        entrada = next(item for item in ventanas_app.VENTANAS
                       if item["nombre"] == "obs")
        datos = {"pasos": [{
            "tecla": "tab", "fase": "ida",
            "habla": [{"texto":
                       "Estado edición Alt+ e Revisa antes de transmitir"}],
            "foco": {"nombre": "Estado", "rol_nombre": "EDITABLETEXT",
                     "atajo": "Alt+E", "valor": "Revisa antes de transmitir"},
        }]}
        visto = {}

        def comparar(_nombre, nueva, _aprobar):
            visto["nueva"] = nueva
            return ""

        with (
            mock.patch.object(app.recorrido, "conducir", return_value=datos),
            mock.patch.object(app.reglas, "analizar", return_value=[]),
            mock.patch.object(ventana_abierta.transcripcion, "comparar",
                              side_effect=comparar),
        ):
            app._ventana(BancoFalso(True), mock.Mock(), entrada, 7, set(), False)
        self.assertIn("dijo='Estado edición Alt+ e'", visto["nueva"])
        self.assertNotIn("Revisa antes", visto["nueva"])

    def test_un_hallazgo_de_verdad_sale_en_la_linea_de_la_transcripcion(self):
        hallazgo = {"regla": "sin_nombre", "nivel": "aviso",
                    "ventana": "voces", "paso": 3, "tecla": "tab",
                    "detalle": "la parada no tiene nombre"}
        entrada = next(item for item in ventanas_app.VENTANAS
                       if item["nombre"] == "voces")
        with (
            mock.patch.object(app.recorrido, "conducir",
                              return_value={"pasos": []}),
            mock.patch.object(app.reglas, "analizar",
                              return_value=[hallazgo]),
            mock.patch.object(ventana_abierta.transcripcion, "comparar",
                              return_value=""),
        ):
            lineas, _ = app._ventana(BancoFalso(True), mock.Mock(), entrada,
                                     7, set(), False)
        self.assertTrue(any("hallazgo sin_nombre" in linea
                            for linea in lineas))

    def test_recorrer_anuncia_cada_ventana_con_flush(self):
        banco = mock.Mock()
        banco.pedir.return_value = {"datos": {"pid": 7}}
        banco.esperar_lista.return_value = True
        with (
            mock.patch.object(app, "Aplicacion", return_value=banco),
            mock.patch.object(app.reglas, "leer_catalogo_ingles",
                              return_value=set()),
            mock.patch.object(app, "_ventana", return_value=([], False)),
            mock.patch("builtins.print") as imprimir,
        ):
            app.recorrer(mock.Mock(), SimpleNamespace(
                ventana=None, aprobar=False))
        self.assertEqual(
            [llamada.args[0] for llamada in imprimir.call_args_list],
            [f"ventana {entrada['nombre']}"
             for entrada in ventanas_app.VENTANAS])
        self.assertTrue(all(llamada.kwargs.get("flush")
                            for llamada in imprimir.call_args_list))

    def test_recorrer_envuelve_la_lectura_con_el_teclado_apagado(self):
        banco = mock.Mock()
        banco.pedir.return_value = {"datos": {"pid": 7}}
        banco.esperar_lista.return_value = True
        vistos = []

        def ventana(_banco, _cliente, entrada, _pid, _catalogo, _aprobar,
                    *_args, **_opciones):
            vistos.append(self.teclado.activo)
            return [], False

        with (
            mock.patch.object(app, "Aplicacion", return_value=banco),
            mock.patch.object(app.reglas, "leer_catalogo_ingles",
                              return_value=set()),
            mock.patch.object(app, "_ventana", side_effect=ventana),
        ):
            app.recorrer(mock.Mock(), SimpleNamespace(
                ventana=["obs", "ensayo"], aprobar=False))
        self.assertEqual(vistos, [True, True])
        self.assertEqual(self.teclado.entradas, 1)
        self.assertEqual(self.teclado.salidas, 1)

    def test_pasa_el_tope_de_la_entrada_a_conducir(self):
        from guyrapu.core import config as cfg

        vistos = []

        def conducir(_cliente, _datos, **opciones):
            vistos.append(opciones)
            return {"pasos": []}

        with (
            mock.patch.object(app.recorrido, "conducir",
                              side_effect=conducir),
            mock.patch.object(app.reglas, "analizar", return_value=[]),
            mock.patch.object(ventana_abierta.transcripcion, "comparar",
                              return_value=""),
        ):
            atajos = next(item for item in ventanas_app.VENTANAS
                          if item["nombre"] == "preferencias_atajos")
            interfaz = next(item for item in ventanas_app.VENTANAS
                            if item["nombre"] == "preferencias_interfaz")
            app._ventana(BancoFalso(True), mock.Mock(), atajos, 7, set(),
                         False)
            app._ventana(BancoFalso(True), mock.Mock(), interfaz, 7, set(),
                         False)
        botones = sum(len(acciones) for _, acciones in cfg.ATAJOS_GRUPOS) + 1
        self.assertEqual(vistos[0]["tope"], atajos["tope"])
        # Además de los atajos, Tab pasa por el pie y la lista de categorías.
        self.assertGreaterEqual(atajos["tope"], botones + 10)
        self.assertEqual(vistos[1], {})

    def test_pasa_la_lista_de_paginas_de_la_entrada_a_conducir(self):
        visto = {}

        def conducir(_cliente, datos, **_opciones):
            visto["paginas"] = datos.get("paginas")
            return {"pasos": []}

        with (
            mock.patch.object(app.recorrido, "conducir",
                              side_effect=conducir),
            mock.patch.object(app.reglas, "analizar", return_value=[]),
            mock.patch.object(ventana_abierta.transcripcion, "comparar",
                              return_value=""),
        ):
            atajos = next(item for item in ventanas_app.VENTANAS
                          if item["nombre"] == "preferencias_atajos")
            palabras = next(item for item in ventanas_app.VENTANAS
                            if item["nombre"] == "palabras")
            app._ventana(BancoFalso(True), mock.Mock(), atajos, 7, set(), False)
            self.assertIs(visto["paginas"],
                          ventanas_app.PAGINAS_PREFERENCIAS)
            app._ventana(BancoFalso(True), mock.Mock(), palabras, 7, set(),
                         False)
            self.assertEqual(visto["paginas"], app._paginas_de_interaccion())

    def test_si_no_queda_al_frente_corta_sin_conducir(self):
        banco = BancoFalso(False)
        with (
            mock.patch.object(app.recorrido, "conducir") as conducir,
            mock.patch.object(app.reglas, "analizar", return_value=[]),
            mock.patch.object(ventana_abierta.transcripcion, "comparar",
                              return_value=""),
            mock.patch.object(
                ventana_abierta.foco_ventanas, "describir_primer_plano",
                return_value={"proceso": "ShellExperienceHost",
                              "titulo": "Notificación"}),
        ):
            with self.assertRaises(app.InstrumentoRoto) as capturado:
                app._ventana(banco, mock.Mock(), ventanas_app.VENTANAS[0],
                             7, set(), False)
        mensaje = str(capturado.exception)
        self.assertIn("no se pudo traer al frente la app para «Preferencias»",
                      mensaje)
        self.assertIn("ShellExperienceHost", mensaje)
        self.assertIn("Notificación", mensaje)
        conducir.assert_not_called()

    def test_reintenta_la_ventana_y_cierra_la_que_se_abrio(self):
        banco = BancoFrenteInestable([True, False, True, True])

        def conducir(_cliente, _datos):
            banco.llamadas.append("conducir")
            return {"pasos": []}

        with (
            mock.patch("time.sleep") as dormir,
            mock.patch.object(app.recorrido, "conducir", side_effect=conducir),
            mock.patch.object(app.reglas, "analizar", return_value=[]),
            mock.patch.object(ventana_abierta.transcripcion, "comparar", return_value=""),
            mock.patch.object(ventana_abierta.foco_ventanas, "describir_primer_plano",
                              return_value={"proceso": "node.exe",
                                            "titulo": "Terminal"}),
            mock.patch("builtins.print") as imprimir,
        ):
            app._ventana(banco, mock.Mock(), ventanas_app.VENTANAS[0],
                         7, set(), False)
        self.assertEqual(banco.llamadas.count("conducir"), 1)
        self.assertEqual(banco.llamadas.count("al_frente"), 4)
        self.assertEqual(dormir.call_args_list, [mock.call(3)])
        imprimir.assert_called_once_with(
            "reintento de preferencias: primer plano node.exe «Terminal»",
            flush=True)
        self.assertLess(banco.llamadas.index("cerrar_ventana"),
                        banco.llamadas.index("conducir"))

    def test_agotados_los_reintentos_sale_instrumento_roto(self):
        banco = BancoFrenteInestable([False, False, False])
        with (
            mock.patch("time.sleep") as dormir,
            mock.patch.object(app.recorrido, "conducir") as conducir,
            mock.patch.object(app.reglas, "analizar", return_value=[]),
            mock.patch.object(ventana_abierta.transcripcion, "comparar", return_value=""),
            mock.patch.object(ventana_abierta.foco_ventanas, "describir_primer_plano",
                              return_value={"proceso": "node.exe",
                                            "titulo": "Terminal"}),
            mock.patch("builtins.print"),
        ):
            with self.assertRaises(app.InstrumentoRoto) as capturado:
                app._ventana(banco, mock.Mock(), ventanas_app.VENTANAS[0],
                             7, set(), False)
        self.assertIn("no se pudo traer al frente la app para «Preferencias»",
                      str(capturado.exception))
        self.assertEqual(banco.llamadas.count("al_frente"), 3)
        self.assertEqual(dormir.call_count, 2)
        self.assertNotIn("cerrar_ventana", banco.llamadas)
        conducir.assert_not_called()


class TestPreparacionDeEntrada(unittest.TestCase):

    def setUp(self):
        self.teclado = _TecladoFalso()
        parche = mock.patch.object(
            app.teclado_estado, "con_bloq_mayus_apagado", self.teclado.abrir)
        parche.start()
        self.addCleanup(parche.stop)

    def test_una_preparacion_que_falla_en_el_segundo_paso_corre_la_vuelta(self):
        class BancoConFalla(BancoFalso):
            def __init__(self):
                super().__init__(True)
                self.metodos = []

            def pedir(self, op, **extra):
                self.llamadas.append(op)
                if op == "llamar":
                    self.metodos.append(extra.get("metodo"))
                    if extra.get("metodo") == "paso_dos":
                        raise app.InstrumentoRoto("falló el paso dos")
                return {"datos": {}}

        entrada = {
            "nombre": "prueba",
            "menu": "Herramientas > Preferencias",
            "titulo": "Prueba",
            "primero": "General",
            "preparar": [
                {"clase": "llamar", "metodo": "paso_uno"},
                {"clase": "llamar", "metodo": "paso_dos"},
            ],
            "deshacer": [{"clase": "llamar", "metodo": "vuelta"}],
        }
        banco = BancoConFalla()
        with (
            mock.patch.object(app.recorrido, "conducir") as conducir,
            mock.patch.object(app.reglas, "analizar", return_value=[]),
        ):
            with self.assertRaises(app.InstrumentoRoto) as capturado:
                app._ventana(banco, mock.Mock(), entrada, 7, set(), False)
        self.assertIn("falló el paso dos", str(capturado.exception))
        self.assertEqual(banco.metodos, ["paso_uno", "paso_dos", "vuelta"])
        self.assertNotIn("menu_click", banco.llamadas)
        conducir.assert_not_called()

    def test_la_vuelta_atras_corre_tambien_si_el_recorrido_falla(self):
        class Banco(BancoFalso):
            def __init__(self):
                super().__init__(True)
                self.metodos = []

            def pedir(self, op, **extra):
                self.llamadas.append(op)
                if op == "llamar":
                    self.metodos.append(extra.get("metodo"))
                return {"datos": {}}

        entrada = {
            "nombre": "prueba",
            "menu": "Herramientas > Preferencias",
            "titulo": "Prueba",
            "primero": "General",
            "preparar": [{"clase": "llamar", "metodo": "preparar_uno"}],
            "deshacer": [{"clase": "llamar", "metodo": "vuelta"}],
        }
        banco = Banco()
        with (
            mock.patch.object(
                app.recorrido, "conducir",
                side_effect=app.InstrumentoRoto("el recorrido falló")),
            mock.patch.object(app.reglas, "analizar", return_value=[]),
        ):
            with self.assertRaises(app.InstrumentoRoto) as capturado:
                app._ventana(banco, mock.Mock(), entrada, 7, set(), False)
        self.assertIn("el recorrido falló", str(capturado.exception))
        self.assertEqual(banco.metodos, ["preparar_uno", "vuelta"])

    def test_un_fallo_de_la_vuelta_se_informa_sin_tapar_el_primero(self):
        class Banco(BancoFalso):
            def pedir(self, op, **extra):
                self.llamadas.append(op)
                if op == "llamar" and extra.get("metodo") == "paso_dos":
                    raise app.InstrumentoRoto("falló el paso dos")
                if op == "llamar" and extra.get("metodo") == "vuelta":
                    raise app.InstrumentoRoto("falló la vuelta")
                return {"datos": {}}

        entrada = {
            "nombre": "prueba",
            "titulo": "Prueba",
            "primero": "General",
            "preparar": [
                {"clase": "llamar", "metodo": "paso_uno"},
                {"clase": "llamar", "metodo": "paso_dos"},
            ],
            "deshacer": [{"clase": "llamar", "metodo": "vuelta"}],
        }
        with mock.patch("builtins.print") as imprimir:
            with self.assertRaises(app.InstrumentoRoto) as capturado:
                app._ventana(Banco(True), mock.Mock(), entrada, 7, set(),
                             False)
        self.assertIn("falló el paso dos", str(capturado.exception))
        self.assertTrue(any("no se pudo deshacer" in str(llamada.args[0])
                            for llamada in imprimir.call_args_list
                            if llamada.args))

    def test_entrada_sin_menu_recorre_sin_menu_click_ni_cerrar_ventana(self):
        class BancoPasada(BancoFalso):
            def __init__(self):
                super().__init__(True)
                self.cerrada = False

            def arrancar(self):
                pass

            def esperar_lista(self, segundos=60.0):
                return True

            def esperar_ventana(self, titulo, segundos=15.0):
                self.llamadas.append("esperar_ventana")
                return None

            def pedir(self, op, **extra):
                self.llamadas.append(op)
                if op == "pid":
                    return {"datos": {"pid": 7}}
                return {"datos": {}}

            def cerrar(self):
                self.cerrada = True

        banco = BancoPasada()
        entrada = next(item for item in ventanas_app.VENTANAS
                       if item["nombre"] == "principal")
        visto = {}
        linea = []

        def conducir(_cliente, datos, **opciones):
            visto["datos"] = datos
            visto["opciones"] = opciones
            return {"ventana": datos["nombre"], "pid": datos["pid"],
                    "primero": {}, "pasos": []}

        with (
            mock.patch.object(app, "Aplicacion", return_value=banco),
            mock.patch.object(app.recorrido, "conducir", side_effect=conducir),
            mock.patch.object(app.reglas, "leer_catalogo_ingles",
                              return_value=set()),
            mock.patch.object(app.reglas, "analizar", return_value=[]),
            mock.patch.object(ventana_abierta.transcripcion, "comparar",
                              return_value=""),
            mock.patch.object(ventana_abierta.transcripcion, "texto", return_value=""),
            mock.patch("builtins.print"),
        ):
            app.recorrer_pasada(
                mock.Mock(), SimpleNamespace(
                    ventana=["principal"], grupo=None, aprobar=False),
                linea)
        self.assertIn("foco", banco.llamadas)
        self.assertNotIn("menu_click", banco.llamadas)
        self.assertNotIn("cerrar_ventana", banco.llamadas)
        self.assertNotIn("esperar_ventana", banco.llamadas)
        self.assertEqual(visto["opciones"].get("tope"), 60)
        self.assertEqual(visto["datos"]["primero"], entrada["primero"])
        self.assertTrue(banco.cerrada)


class TestEnfocarLaPrincipal(unittest.TestCase):

    def test_cada_entrada_pasa_por_otro_control_antes_del_primero(self):
        for entrada in app.ventanas_principal.VENTANAS:
            if entrada.get("menu"):
                continue
            banco = mock.Mock()
            app._abrir_entrada(banco, entrada)
            pedidos = [llamada.kwargs["nombre"]
                       for llamada in banco.pedir.call_args_list]
            self.assertEqual(pedidos, [entrada["desde"], entrada["primero"]])
            self.assertNotEqual(entrada["desde"], entrada["primero"])


class TestPasosDePreparacion(unittest.TestCase):

    def test_las_cuatro_clases_de_paso_van_por_las_ordenes_de_la_sonda(self):
        llamadas = []

        class Banco:
            def pedir(self, op, **extra):
                llamadas.append((op, extra))
                return {"datos": {}}

        pasos = [
            {"clase": "llamar", "metodo": "conectar_chat_adicional",
             "args": ["https://www.tiktok.com/@cuenta/live"], "kwargs": {}},
            {"clase": "pulsar", "nombre": "Agregar"},
            {"clase": "elegir", "nombre": "Formato:", "indice": 2},
            {"clase": "estado", "nombre": "directo_youtube"},
        ]
        preparaciones.aplicar(Banco(), "prueba", "preparación", pasos)
        self.assertEqual(llamadas, [
            ("llamar", {"metodo": "conectar_chat_adicional",
                        "args": ["https://www.tiktok.com/@cuenta/live"],
                        "kwargs": {}}),
            ("pulsar", {"nombre": "Agregar"}),
            ("elegir", {"nombre": "Formato:", "indice": 2}),
            ("llamar", {"metodo": "carril_estado",
                        "args": ["directo_youtube"]}),
        ])

    def test_una_preparacion_mal_escrita_nombra_la_entrada_y_el_paso(self):
        entrada = {
            "nombre": "principal",
            "preparar": [{"clase": "estado", "nombre": "sin_conexion"},
                         {"clase": "pulsar"}],
        }
        with self.assertRaises(app.InstrumentoRoto) as capturado:
            preparaciones.validar(entrada)
        mensaje = str(capturado.exception)
        self.assertIn("principal", mensaje)
        self.assertIn("paso 2", mensaje)
        self.assertIn("nombre", mensaje)

    def test_un_estado_que_no_existe_es_preparacion_mal_escrita(self):
        entrada = {"nombre": "principal",
                   "preparar": [{"clase": "estado", "nombre": "inventado"}]}
        with self.assertRaises(app.InstrumentoRoto) as capturado:
            preparaciones.validar(entrada)
        self.assertIn("inventado", str(capturado.exception))


class TestAplicacion(unittest.TestCase):

    def test_arrancar_pasa_la_carpeta_de_datos_del_carril(self):
        with tempfile.TemporaryDirectory() as base:
            carpeta = Path(base) / "carril"
            aplicacion = app.Aplicacion(carpeta)
            with (
                mock.patch.object(app.subprocess, "Popen") as popen,
                mock.patch("builtins.open"),
            ):
                aplicacion.arrancar()
            entorno = popen.call_args.kwargs["env"]
            self.assertTrue(
                Path(entorno[app.VAR_DATOS]).is_relative_to(carpeta))


class TestArrancarCarril(unittest.TestCase):

    def test_arrancar_no_abre_el_obs_de_la_pc(self):
        abiertos = []
        with (
            mock.patch.object(app, "preparar"),
            mock.patch.object(gui.VentanaPrincipal, "carril_estado", None,
                              create=True),
            mock.patch.object(gui.VentanaPrincipal, "carril_ficha", None,
                              create=True),
            mock.patch.object(obs_lanzador, "asegurar_obs"),
            mock.patch("runpy.run_path"),
        ):
            app.arrancar("main.py")
            hilo = threading.Thread(
                target=obs_lanzador.asegurar_obs, args=(lambda: False,),
                kwargs={"en_ejecucion": lambda: False,
                        "buscar": lambda: "obs64.exe",
                        "abrir": abiertos.append}, daemon=True)
            hilo.start()
            hilo.join(0.3)
        self.assertTrue(hilo.is_alive())
        self.assertEqual(abiertos, [])

    def test_arrancar_deja_carril_estado_en_la_ventana_principal(self):
        from qa.nvda import ventanas_principal

        tenia = "carril_estado" in gui.VentanaPrincipal.__dict__
        if tenia:
            self.skipTest("la clase ya tiene carril_estado")
        with (
            mock.patch.object(app, "preparar"),
            mock.patch.object(obs_lanzador, "asegurar_obs"),
            mock.patch("runpy.run_path") as correr,
        ):
            app.arrancar("main.py")
        self.assertIs(gui.VentanaPrincipal.carril_estado,
                      ventanas_principal.carril_estado)
        self.assertIs(gui.VentanaPrincipal.carril_ficha,
                      ventanas_principal.carril_ficha)
        delattr(gui.VentanaPrincipal, "carril_estado")
        delattr(gui.VentanaPrincipal, "carril_ficha")
        correr.assert_called_once_with("main.py", run_name="__main__")


class TestDobleLector(unittest.TestCase):

    def test_pasa_la_misma_frase_al_lector_real_y_al_grabador(self):
        real = mock.Mock()
        grabador = mock.Mock()
        app.DobleLector(real, grabador).speak("Mensaje")
        real.speak.assert_called_once_with("Mensaje", interrupt=False)
        grabador.speak.assert_called_once_with("Mensaje", interrupt=False)

    def test_tambien_manda_el_braille_a_los_dos(self):
        real = mock.Mock()
        grabador = mock.Mock()
        app.DobleLector(real, grabador).braille("Mensaje")
        real.braille.assert_called_once_with("Mensaje")
        grabador.braille.assert_called_once_with("Mensaje")


class _AdvapiFalsa:
    """Anota cada nombre pedido y dice que no hay ninguna credencial."""

    def __init__(self):
        self.nombres = []

    def CredReadW(self, nombre, tipo, banderas, puntero):
        self.nombres.append(nombre)
        ctypes.set_last_error(claves._NO_ENCONTRADO)
        return False


class TestAislarClaves(unittest.TestCase):

    def _aislar(self):
        self.addCleanup(setattr, claves, "_destino", claves._destino)
        app._aislar_claves()

    def test_el_destino_del_carril_usa_un_espacio_propio(self):
        self._aislar()
        destino = claves._destino("openai", claves.PREFIJO)
        self.assertTrue(destino.startswith("GuyrapuCarril/"))
        self.assertTrue(destino.endswith("Guyrapu/ia/openai"))

    def test_el_destino_del_carril_sigue_validando_el_proveedor(self):
        self._aislar()
        with self.assertRaises(ValueError):
            claves._destino("mal/proveedor", claves.PREFIJO)

    def test_la_migracion_solo_pide_nombres_del_carril(self):
        self._aislar()
        falsa = _AdvapiFalsa()
        with mock.patch.object(claves, "_advapi32", return_value=falsa):
            migracion_nombre.migrar_credenciales()
        self.assertTrue(falsa.nombres)
        self.assertTrue(all(nombre.startswith("GuyrapuCarril/")
                            for nombre in falsa.nombres))


class TestPreparar(unittest.TestCase):

    def test_preparar_aísla_también_las_claves_de_ia(self):
        with (
            mock.patch.object(app, "_aislar_claves") as aislar,
            mock.patch.object(gui, "_lector_init"),
            mock.patch.object(accesibilidad, "_lector_init"),
            mock.patch.object(app.sonda, "instalar"),
        ):
            app.preparar()
        aislar.assert_called_once_with()

    def test_la_carpeta_de_datos_del_carril_queda_aislada(self):
        with tempfile.TemporaryDirectory() as base:
            original = Path(base) / "original"
            original.mkdir()
            (original / "config.ini").write_text("[ui]\n", encoding="utf-8")
            aislada = Path(base) / "aislada"

            with (
                mock.patch.object(paths, "carpeta_datos",
                                  return_value=original),
                mock.patch.object(gui, "_lector_init"),
                mock.patch.object(accesibilidad, "_lector_init"),
                mock.patch.dict(os.environ,
                                {app.VAR_DATOS: str(aislada)}),
                mock.patch.object(app.sonda, "instalar"),
            ):
                app.preparar()
                self.assertTrue(paths.comandos().is_relative_to(aislada))
                esperado = config_predeterminada.datos()
                esperado["musica"]["preguntar_igualar"] = "false"
                esperado["musica"]["carpeta"] = str(aislada / "musica")
                esperado["mcp"]["activo"] = "true"
                esperado["guy"]["sonidos"] = "al_tocar"
                esperado["ui"]["asistente_camino"] = "paso"
                self.assertEqual(_leer_config(aislada / "config.ini"),
                                 esperado)

    def test_la_carpeta_aislada_usa_la_fabrica_y_no_el_ini_del_usuario(self):
        with tempfile.TemporaryDirectory() as base:
            original = Path(base) / "original"
            original.mkdir()
            (original / "config.ini").write_text(
                "[descargas]\nenumerar = true\n"
                "[raro]\nclave = valor_del_usuario\n", encoding="utf-8")
            aislada = Path(base) / "aislada"

            with (
                mock.patch.object(paths, "carpeta_datos",
                                  return_value=original),
                mock.patch.dict(os.environ, {app.VAR_DATOS: str(aislada)}),
            ):
                app._aislar_datos()

            esperado = config_predeterminada.datos()
            esperado["musica"]["preguntar_igualar"] = "false"
            esperado["musica"]["carpeta"] = str(aislada / "musica")
            esperado["mcp"]["activo"] = "true"
            esperado["guy"]["sonidos"] = "al_tocar"
            esperado["ui"]["asistente_camino"] = "paso"
            self.assertEqual(_leer_config(aislada / "config.ini"), esperado)

    def test_aislar_datos_aplica_los_ajustes_de_la_entrada_sin_tocar_el_real(self):
        musica = next(entrada for entrada in ventanas_app.VENTANAS
                      if entrada["nombre"] == "musica")
        self.assertEqual(
            musica["ajustes"],
            [{"seccion": "musica", "clave": "preguntar_igualar",
              "valor": "false"}])
        with tempfile.TemporaryDirectory() as base:
            original = Path(base) / "original"
            original.mkdir()
            (original / "config.ini").write_text("[ui]\n", encoding="utf-8")
            aislada = Path(base) / "aislada"

            with (
                mock.patch.object(paths, "carpeta_datos",
                                  return_value=original),
                mock.patch.dict(os.environ, {app.VAR_DATOS: str(aislada)}),
            ):
                app._aislar_datos()

            parser = configparser.ConfigParser(interpolation=None,
                                               default_section="__none__")
            parser.read(aislada / "config.ini", encoding="utf-8")
            self.assertEqual(parser.get("musica", "preguntar_igualar"),
                             "false")
            self.assertEqual(
                (original / "config.ini").read_text(encoding="utf-8"),
                "[ui]\n")

    def test_la_carpeta_de_musica_del_carril_no_es_la_del_usuario(self):
        with tempfile.TemporaryDirectory() as base:
            original = Path(base) / "original"
            original.mkdir()
            (original / "config.ini").write_text(
                "[musica]\ncarpeta = C:/Users/Alguien/Music\n", encoding="utf-8")
            aislada = Path(base) / "aislada"

            with (
                mock.patch.object(paths, "carpeta_datos",
                                  return_value=original),
                mock.patch.dict(os.environ, {app.VAR_DATOS: str(aislada)}),
            ):
                app._aislar_datos()

            parser = configparser.ConfigParser(interpolation=None,
                                               default_section="__none__")
            parser.read(aislada / "config.ini", encoding="utf-8")
            usada = parser.get("musica", "carpeta")
            self.assertNotEqual(usada, "C:/Users/Alguien/Music")
            self.assertEqual(Path(usada), aislada / "musica")
            self.assertTrue((aislada / "musica").is_dir())
            self.assertEqual(list((aislada / "musica").iterdir()), [])
            self.assertEqual(
                (original / "config.ini").read_text(encoding="utf-8"),
                "[musica]\ncarpeta = C:/Users/Alguien/Music\n")

    def test_con_la_variable_de_fichas_no_llama_al_lector_ni_habilita_sonidos(self):
        real_gui = mock.Mock()
        real_accesibilidad = mock.Mock()
        grabador = mock.Mock()
        self.addCleanup(setattr, accesibilidad, "_lector",
                        accesibilidad._lector)

        def _init_grabando():
            accesibilidad._lector = grabador

        with (
            mock.patch.dict(os.environ, {app.VAR_FICHAS: "1"}),
            mock.patch.object(gui, "_lector_init", real_gui),
            mock.patch.object(accesibilidad, "_lector_init",
                              real_accesibilidad),
            mock.patch.object(app.sonda, "instalar") as instalar,
            mock.patch.object(sound_player, "silenciar_todo") as silenciar,
        ):
            def _instalar():
                gui._lector_init = _init_grabando
                accesibilidad._lector_init = _init_grabando
                accesibilidad._lector = grabador

            instalar.side_effect = _instalar
            app.preparar()
            gui._lector_init()
        silenciar.assert_called_once_with(True)
        self.assertIs(accesibilidad._lector, grabador)
        real_gui.assert_not_called()
        real_accesibilidad.assert_not_called()

    def test_sin_la_variable_de_fichas_si_usa_el_lector_y_los_sonidos(self):
        real = mock.Mock()
        grabador = mock.Mock()
        self.addCleanup(setattr, accesibilidad, "_lector",
                        accesibilidad._lector)

        def _init_real():
            accesibilidad._lector = real

        def _instalar():
            accesibilidad._lector = grabador

        with (
            mock.patch.dict(os.environ, {app.VAR_FICHAS: ""}),
            mock.patch.object(gui, "_lector_init", _init_real),
            mock.patch.object(accesibilidad, "_lector_init", _init_real),
            mock.patch.object(app.sonda, "instalar",
                              side_effect=_instalar),
            mock.patch.object(sound_player, "silenciar_todo") as silenciar,
        ):
            app.preparar()
            gui._lector_init()
            doble = accesibilidad._lector
            self.assertIsInstance(doble, app.DobleLector)
            doble.speak("Hola")
        silenciar.assert_called_once_with(False)
        real.speak.assert_called_once_with("Hola", interrupt=False)
        grabador.speak.assert_called_once_with("Hola", interrupt=False)

    def test_el_inicializador_deja_el_doble_que_usa_anunciar(self):
        real = mock.Mock()
        grabador = mock.Mock()

        def init_gui():
            accesibilidad._lector = real

        def init_accesibilidad():
            accesibilidad._lector = real

        anterior = accesibilidad._lector
        self.addCleanup(setattr, accesibilidad, "_lector", anterior)

        def instalar():
            accesibilidad._lector = grabador

        with (
            mock.patch.object(gui, "_lector_init", init_gui),
            mock.patch.object(accesibilidad, "_lector_init",
                              init_accesibilidad),
            mock.patch.object(app.sonda, "instalar", side_effect=instalar),
        ):
            app.preparar()
            gui._lector_init()
            doble = accesibilidad._lector
            self.assertIsInstance(doble, app.DobleLector)
            doble.speak("Hola")

        real.speak.assert_called_once_with("Hola", interrupt=False)
        grabador.speak.assert_called_once_with("Hola", interrupt=False)


class TestGrabadorSonidos(unittest.TestCase):

    def tearDown(self):
        logger = logging.getLogger("guyrapu.sound_player")
        for manejador in list(logger.handlers):
            if isinstance(manejador, app._GrabadorSonidos):
                logger.removeHandler(manejador)

    def test_la_cadena_real_anota_el_sonido_con_la_sonda_instalada(self):
        with tempfile.TemporaryDirectory() as base:
            ruta = Path(base) / "sonidos.txt"
            entorno = dict(os.environ)
            entorno.update({
                recorrido.VAR_SONIDOS: str(ruta),
                app.VAR_DATOS: str(Path(base) / "datos"),
                app.sonda.VAR_DESTINO: str(Path(base) / "anuncios.txt"),
                app.sonda.VAR_ORDENES: str(Path(base) / "ordenes.json"),
                app.sonda.VAR_RESULTADOS: str(Path(base) / "resultados.txt"),
            })
            programa = (
                "from pathlib import Path;"
                "import qa.nvda.app as carril; carril.preparar();"
                "from guyrapu.core import config; config.configurar_logging();"
                "from guyrapu.voice import sound_player as snd;"
                "snd._eventos = {'orilla': Path('sin-archivo.wav')};"
                "snd.reproducir('orilla')"
            )
            proceso = subprocess.run(
                [sys.executable, "-B", "-c", programa],
                cwd=Path(__file__).resolve().parent.parent, env=entorno,
                capture_output=True, text=True, encoding="utf-8",
                errors="replace", timeout=30)
            self.assertEqual(proceso.returncode, 0, proceso.stderr)
            contenido = (ruta.read_text(encoding="utf-8") if ruta.exists()
                         else "")
            self.assertEqual(contenido, "orilla\n")

    def _preparar_con_sonidos(self, ruta):
        with (
            mock.patch.dict(os.environ, {recorrido.VAR_SONIDOS: str(ruta)}),
            mock.patch.object(gui, "_lector_init"),
            mock.patch.object(accesibilidad, "_lector_init"),
            mock.patch.object(app.sonda, "instalar"),
        ):
            app.preparar()

    def test_anota_el_evento_de_un_sonido_real_del_catalogo(self):
        with tempfile.TemporaryDirectory() as base:
            ruta = Path(base) / "sonidos.txt"
            self._preparar_con_sonidos(ruta)
            with (
                mock.patch.object(sound_player, "_eventos",
                                  {"listo": Path(base) / "listo.wav"}),
                mock.patch.object(sound_player, "_activo", True),
                mock.patch.object(sound_player, "_silenciado_usuario", False),
                mock.patch.object(sound_player, "_encolar"),
            ):
                sound_player.reproducir("listo")
            self.assertEqual(ruta.read_text(encoding="utf-8"), "listo\n")

    def test_no_anota_un_sonido_omitido(self):
        with tempfile.TemporaryDirectory() as base:
            ruta = Path(base) / "sonidos.txt"
            self._preparar_con_sonidos(ruta)
            with (
                mock.patch.object(sound_player, "_eventos",
                                  {"listo": Path(base) / "listo.wav"}),
                mock.patch.object(sound_player, "_activo", True),
                mock.patch.object(sound_player, "_silenciado_usuario", True),
                mock.patch.object(sound_player, "_encolar"),
            ):
                sound_player.reproducir("listo")
            self.assertFalse(ruta.exists())


class BancoRecorrido(BancoFalso):
    """Un banco que arranca la app, da su pid y se deja cerrar."""

    def __init__(self):
        super().__init__(True)
        self.cerrada = False

    def arrancar(self):
        pass

    def esperar_lista(self, segundos=60.0):
        return True

    def pedir(self, op, **extra):
        self.llamadas.append(op)
        self.pedidos.append((op, extra))
        if op == "pid":
            return {"datos": {"pid": 7}}
        return {"datos": {}}

    def cerrar(self):
        self.cerrada = True


class TestReutilizacionDeVentana(unittest.TestCase):

    def setUp(self):
        self.teclado = _TecladoFalso()
        parche = mock.patch.object(
            app.teclado_estado, "con_bloq_mayus_apagado", self.teclado.abrir)
        parche.start()
        self.addCleanup(parche.stop)

    def _entrada(self, nombre):
        return next(entrada for entrada in ventanas_app.VENTANAS
                    if entrada["nombre"] == nombre)

    def _recorrer(self, entradas, conducta=None, revisar=None, banco=None,
                  compartir=True):
        banco = banco or BancoRecorrido()
        lineas = []
        vistas = []

        def conducir(_cliente, datos, **_opciones):
            vistas.append(datos.get("pagina") or datos["nombre"])
            if conducta is not None:
                return conducta(datos)
            return {"ventana": datos["nombre"], "pid": datos["pid"],
                    "primero": {}, "pasos": []}

        with (
            mock.patch.object(app, "Aplicacion", return_value=banco),
            mock.patch.object(app, "seleccion", return_value=list(entradas)),
            mock.patch.object(app.reglas, "leer_catalogo_ingles",
                              return_value=set()),
            mock.patch.object(app.recorrido, "conducir",
                              side_effect=conducir),
            mock.patch.object(app.reglas, "analizar", return_value=[]),
            mock.patch.object(ventana_abierta.transcripcion, "texto", return_value=""),
            mock.patch.object(ventana_abierta.transcripcion, "comparar", return_value=""),
            mock.patch("builtins.print"),
        ):
            app.recorrer_pasada(
                mock.Mock(), SimpleNamespace(aprobar=False), lineas,
                revisar=revisar, compartir=compartir)
        return banco, lineas, vistas

    def _menu_clicks(self, banco):
        return [extra for op, extra in banco.pedidos if op == "menu_click"]

    def _cierres(self, banco):
        return [extra for op, extra in banco.pedidos
                if op == "cerrar_ventana"]

    def test_tres_paginas_seguidas_se_abren_una_sola_vez(self):
        entradas = [self._entrada(nombre) for nombre in (
            "preferencias_interfaz", "preferencias_guy", "preferencias_voces")]
        banco, lineas, vistas = self._recorrer(entradas)
        self.assertEqual(vistas, ["Interfaz", "Guy", "Voces"])
        self.assertEqual(self._menu_clicks(banco), [{
            "etiqueta": "Herramientas > Preferencias", "tiempo": 10.0}])
        self.assertEqual(self._cierres(banco), [{
            "ventana": "Preferencias", "tiempo": 10.0}])
        self.assertEqual(banco.llamadas.count("al_frente"), 4)
        self.assertIn("ventanas reutilizadas: 2", lineas)

    def test_una_entrada_distinta_corta_la_reutilizacion(self):
        for nombres, aperturas, vistas in (
                (("preferencias_interfaz", "preferencias_guy", "obs"),
                 2, ["Interfaz", "Guy", "obs"]),
                (("preferencias_interfaz", "obs", "preferencias_guy"),
                 3, ["Interfaz", "obs", "Guy"])):
            with self.subTest(nombres=nombres):
                entradas = [self._entrada(nombre) for nombre in nombres]
                banco, _lineas, recorridas = self._recorrer(entradas)
                self.assertEqual(recorridas, vistas)
                self.assertEqual(len(self._menu_clicks(banco)), aperturas)

    def test_una_pagina_con_accion_que_cierra_no_comparte_ventana(self):
        segunda = {**self._entrada("preferencias_guy"),
                   "acciones": [{"gesto": "alt+c", "cierra": True,
                                 "espera": "Preferencias"}]}
        entradas = [self._entrada("preferencias_interfaz"), segunda]
        banco, _lineas, vistas = self._recorrer(entradas)
        self.assertEqual(vistas, ["Interfaz", "Guy"])
        self.assertEqual(len(self._menu_clicks(banco)), 2)

    def test_un_fallo_en_pagina_reutilizada_la_repite_con_ventana_nueva(
            self):
        entradas = [self._entrada(nombre) for nombre in (
            "preferencias_interfaz", "preferencias_guy", "preferencias_voces")]
        fallo = {"hecho": False}

        def conducta(datos):
            if datos["pagina"] == "Guy" and not fallo["hecho"]:
                fallo["hecho"] = True
                raise recorrido.InstrumentoRoto("falló la página reutilizada")
            return {"ventana": "preferencias", "pid": datos["pid"],
                    "primero": {}, "pasos": []}

        banco, lineas, vistas = self._recorrer(entradas, conducta)
        self.assertEqual(vistas, ["Interfaz", "Guy", "Guy", "Voces"])
        self.assertEqual(len(self._menu_clicks(banco)), 2)
        operaciones = [op for op, _extra in banco.pedidos]
        segundo_menu = [indice for indice, op in enumerate(operaciones)
                        if op == "menu_click"][1]
        self.assertIn("cerrar_ventana", operaciones[:segundo_menu])
        self.assertIn("ventanas reutilizadas: 1", lineas)

    def test_sin_primer_plano_se_cierra_la_reutilizada_y_se_abre_otra(self):
        entradas = [self._entrada(nombre) for nombre in (
            "preferencias_interfaz", "preferencias_guy")]
        banco = BancoRecorrido()
        with (
            mock.patch.object(banco, "al_frente", side_effect=[
                True, True, False, True, True]),
            mock.patch.object(
                ventana_abierta.foco_ventanas, "describir_primer_plano",
                return_value={"proceso": "otro.exe", "titulo": "Otra"}),
        ):
            _banco, lineas, vistas = self._recorrer(entradas, banco=banco)
        self.assertEqual(vistas, ["Interfaz", "Guy"])
        self.assertEqual(
            [op for op, _extra in banco.pedidos
             if op in ("menu_click", "cerrar_ventana")],
            ["menu_click", "cerrar_ventana"] * 2)
        self.assertIn("ventanas reutilizadas: 0", lineas)

    def test_la_segunda_lectura_abre_la_ventana_de_nuevo(self):
        entradas = [self._entrada(nombre) for nombre in (
            "preferencias_interfaz", "preferencias_guy")]
        banco = BancoRecorrido()
        self._recorrer(entradas, banco=banco, compartir=False)
        self.assertEqual(len(self._menu_clicks(banco)), 2)
        self.assertEqual(len(self._cierres(banco)), 2)

    def test_una_excepcion_deja_todo_cerrado(self):
        entrada = self._entrada("preferencias_interfaz")

        def conducta(_datos):
            raise recorrido.InstrumentoRoto("se cayó la ventana")

        banco = BancoRecorrido()
        with self.assertRaises(recorrido.InstrumentoRoto):
            self._recorrer([entrada], conducta, banco=banco)
        self.assertEqual(self._cierres(banco), [{
            "ventana": "Preferencias", "tiempo": 10.0}])

        banco = BancoRecorrido()
        revisadas = []

        def revisar():
            revisadas.append(1)
            if len(revisadas) == 2:
                raise RuntimeError("cortado")

        entradas = [self._entrada(nombre) for nombre in (
            "preferencias_interfaz", "preferencias_guy")]
        with self.assertRaises(RuntimeError):
            self._recorrer(entradas, revisar=revisar, banco=banco)
        self.assertEqual(self._cierres(banco), [{
            "ventana": "Preferencias", "tiempo": 10.0}])

    def test_el_informe_dice_las_reutilizadas_y_la_duracion(self):
        entradas = [self._entrada(nombre) for nombre in (
            "preferencias_interfaz", "preferencias_guy", "preferencias_voces")]
        # Solo el reloj de `app`: el de todo el proceso lo leen otros hilos.
        reloj = mock.Mock(wraps=app.time)
        reloj.monotonic = mock.Mock(
            side_effect=[0.0, 0.25, 10.0, 10.5, 20.0, 20.75])
        with mock.patch.object(app, "time", reloj):
            _banco, lineas, _vistas = self._recorrer(entradas)
        self.assertIn("ventanas reutilizadas: 2", lineas)
        self.assertIn("duración de preferencias_interfaz: 0.250 s", lineas)
        self.assertIn("duración de preferencias_guy: 0.500 s", lineas)
        self.assertIn("duración de preferencias_voces: 0.750 s", lineas)


if __name__ == "__main__":
    unittest.main()

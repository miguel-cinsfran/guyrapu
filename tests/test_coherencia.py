# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Coherencia entre la fábrica, el código, Preferencias, los sonidos y el manual.

Cuatro reglas con una clase de pruebas por regla. Sin wx y sin ventanas:
todo se comprueba con `ast` sobre el código fuente y leyendo archivos de
texto, más los módulos puros (`config_predeterminada`, `config` y
`atajos_captura`), que no arrastran wx.
"""

import ast
import re
import unittest
from pathlib import Path
from unittest import mock

from guyrapu.core import tecla_fisica
from guyrapu.music import atenuacion

from guyrapu.core import avisos_tiktok
from guyrapu.core import config as cfg
from guyrapu.core import config_predeterminada as fabrica
from guyrapu.core import eventos_sonido
from guyrapu.ui import atajos_captura
from tests.coherencia_internas import INTERNAS

RAIZ = Path(__file__).resolve().parent.parent


def _arbol(ruta_relativa):
    """Árbol `ast` de un archivo del repositorio."""
    return ast.parse((RAIZ / ruta_relativa).read_text(encoding="utf-8"))


def _es_texto(nodo):
    return isinstance(nodo, ast.Constant) and isinstance(nodo.value, str)


_IDS_PLATAFORMA = {
    "plataformas.TIKTOK": "tiktok",
    "plataformas.YOUTUBE": "youtube",
}


def _texto_de_nodo(nodo):
    """Texto literal o id de plataforma escrito con su constante."""
    if _es_texto(nodo):
        return nodo.value
    if isinstance(nodo, ast.Attribute) and isinstance(nodo.value, ast.Name):
        return _IDS_PLATAFORMA.get(f"{nodo.value.id}.{nodo.attr}")
    return None


# ── Regla 1: F2 ─────────────────────────────────────────────────────────────

def _datos_f2():
    """COMPONENTES y ETIQUETAS viven en `componentes_estado.py`; claves del
    dict de render, campos del snapshot y campos dichos (`s.campo`) en
    `estado_sesion.py` y `estado_espectadores.py`. `formatear_estado` cuenta
    como render porque anuncia `transmision_supervisada`, que ningún
    `_render_*` toca por separado."""
    componentes, etiquetas = set(), set()
    arbol_cat = _arbol("guyrapu/capture/componentes_estado.py")
    for nodo in ast.walk(arbol_cat):
        if isinstance(nodo, (ast.Assign, ast.AnnAssign)):
            valor = nodo.value
            destinos = nodo.targets if isinstance(nodo, ast.Assign) else [nodo.target]
            if len(destinos) == 1 and isinstance(destinos[0], ast.Name):
                nombre = destinos[0].id
                if nombre == "COMPONENTES":
                    componentes = {ast.literal_eval(e) for e in valor.elts}
                elif nombre == "ETIQUETAS" and isinstance(valor, ast.Dict):
                    etiquetas = {k.value for k in valor.keys}
    render, campos, dichos = set(), set(), set()
    for ruta in ("guyrapu/capture/estado_sesion.py",
                 "guyrapu/capture/estado_espectadores.py"):
        for nodo in ast.walk(_arbol(ruta)):
            if isinstance(nodo, (ast.Assign, ast.AnnAssign)):
                valor = nodo.value
                destinos = nodo.targets if isinstance(nodo, ast.Assign) else [nodo.target]
                if len(destinos) == 1 and isinstance(destinos[0], ast.Name):
                    if (isinstance(valor, ast.Dict) and valor.keys and all(
                            _es_texto(k) and isinstance(v, ast.Name)
                            and v.id.startswith("_render")
                            for k, v in zip(valor.keys, valor.values))):
                        render = {k.value for k in valor.keys}
            elif isinstance(nodo, ast.ClassDef) and nodo.name == "SnapshotSesion":
                campos = {n.target.id for n in nodo.body
                          if isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name)}
            elif (isinstance(nodo, ast.FunctionDef)
                    and (nodo.name.startswith("_render")
                         or nodo.name == "formatear_estado")):
                parametros = nodo.args.args
                dueno = parametros[0].arg if parametros else ""
                dichos.update(sub.attr for sub in ast.walk(nodo)
                              if isinstance(sub, ast.Attribute)
                              and isinstance(sub.value, ast.Name)
                              and sub.value.id == dueno)
    return componentes, etiquetas, render, campos, dichos


class PruebaEstadoF2(unittest.TestCase):
    def test_conjuntos_iguales(self):
        componentes, etiquetas, render, _, _ = _datos_f2()
        candidatos = {
            "ETIQUETAS (guyrapu/capture/componentes_estado.py)": etiquetas,
            "render (guyrapu/capture/estado_sesion.py)": render,
            "[estado] (guyrapu/core/config_predeterminada.py)": set(
                fabrica.seccion("estado")),
        }
        problemas = []
        for nombre, conjunto in sorted(candidatos.items()):
            problemas.extend(f"falta {f!r} en {nombre}"
                             for f in sorted(componentes - conjunto))
            problemas.extend(f"sobra {s!r} en {nombre}"
                             for s in sorted(conjunto - componentes))
        self.assertEqual(problemas, [],
                         "F2 desparejo con COMPONENTES:\n" + "\n".join(problemas))

    def test_todo_campo_se_dice(self):
        _, _, _, campos, dichos = _datos_f2()
        mudos = sorted(campos - dichos)
        self.assertEqual(mudos, [],
                         "Campos de SnapshotSesion que ninguna función de render "
                         f"lee (guyrapu/capture/estado_sesion.py): {mudos}")


# ── Regla 2: sonidos ────────────────────────────────────────────────────────

def _ruta_punteada(nodo):
    partes = []
    while isinstance(nodo, ast.Attribute):
        partes.append(nodo.attr)
        nodo = nodo.value
    if isinstance(nodo, ast.Name):
        partes.append(nodo.id)
    return ".".join(reversed(partes))


def _nombres_y_dinamicos():
    """Nombres de eventos juntados con `ast` sobre `guyrapu/` y `main.py`:
    literales de `_snd.reproducir(...)` (o `sound_player` por otro nombre),
    segundo argumento literal o `sonido=` de `Aviso(...)`, y valores de las
    constantes `SONIDO*` (incluidos los dicts como `_SONIDO_POR_FIN`).
    Devuelve (nombres, dinámicos) donde dinámicos son "archivo:línea"."""
    nombres, dinamicos = set(), []
    archivos = sorted((RAIZ / "guyrapu").rglob("*.py")) + [RAIZ / "main.py"]
    for ruta in archivos:
        arbol = ast.parse(ruta.read_text(encoding="utf-8"))
        relativo = str(ruta.relative_to(RAIZ))
        for nodo in ast.walk(arbol):
            if not isinstance(nodo, ast.Call):
                continue
            punteo = _ruta_punteada(nodo.func)
            ultimo = punteo.rsplit(".", 1)[-1]
            if ultimo == "reproducir" and ("_snd" in punteo
                                           or "sound_player" in punteo
                                           or punteo == "reproducir"):
                if nodo.args and _es_texto(nodo.args[0]):
                    nombres.add(nodo.args[0].value)
                else:
                    dinamicos.append(f"{relativo}:{nodo.lineno}")
            elif ultimo == "Aviso":
                if len(nodo.args) >= 2 and _es_texto(nodo.args[1]):
                    nombres.add(nodo.args[1].value)
                for palabra in nodo.keywords:
                    if palabra.arg == "sonido" and _es_texto(palabra.value):
                        nombres.add(palabra.value.value)
        for stmt in arbol.body:
            if not isinstance(stmt, (ast.Assign, ast.AnnAssign)):
                continue
            destinos = stmt.targets if isinstance(stmt, ast.Assign) else [stmt.target]
            for destino in destinos:
                if not (isinstance(destino, ast.Name)
                        and (destino.id.startswith("SONIDO")
                             or destino.id.startswith("_SONIDO"))):
                    continue
                valor = stmt.value
                if _es_texto(valor):
                    nombres.add(valor.value)
                elif isinstance(valor, ast.Dict):
                    for item in valor.values:
                        if _es_texto(item):
                            nombres.add(item.value)
    return nombres, sorted(dinamicos)


def _eventos_sounds_ini():
    """Nombres de la lista comentada de eventos de `sounds.ini`: las líneas
    con `#` que traen comas (las de prosa no traen y se saltean)."""
    eventos = set()
    for linea in (RAIZ / "sounds.ini").read_text(encoding="utf-8").splitlines():
        if linea.startswith("#") and "," in linea:
            eventos.update(re.findall(r"[a-z_]+", linea))
    return eventos


def _eventos_generadores():
    """Evento por `.wav` de cada diccionario de `TEMAS` en `sound_gen.py`."""
    arbol = _arbol("scripts/sound_gen.py")
    temas = {}
    for nodo in ast.walk(arbol):
        destino = None
        if isinstance(nodo, ast.Assign) and len(nodo.targets) == 1:
            destino = nodo.targets[0]
        elif isinstance(nodo, ast.AnnAssign):
            destino = nodo.target
        if (isinstance(destino, ast.Name) and destino.id == "TEMAS"
                and isinstance(nodo.value, ast.Dict)):
            for clave, valor in zip(nodo.value.keys, nodo.value.values):
                archivo = ast.literal_eval(clave)
                temas[archivo] = {ast.literal_eval(k)[:-4] for k in valor.keys}
    return temas


class PruebaSonidos(unittest.TestCase):
    TEMAS = ("default", "suave")

    def test_usados_tienen_wav_en_temas(self):
        nombres, _ = _nombres_y_dinamicos()
        faltan = []
        for ev in sorted(nombres):
            archivo = eventos_sonido.SONIDOS.get(ev, ev)
            for tema in self.TEMAS:
                if not (RAIZ / "sounds" / "themes" / tema
                        / f"{archivo}.wav").exists():
                    faltan.append(f"{tema}/{archivo}.wav")
        self.assertEqual(faltan, [], "Sonidos usados sin .wav:\n" + "\n".join(faltan))

    def test_usados_en_generadores(self):
        nombres, _ = _nombres_y_dinamicos()
        generadores = _eventos_generadores()
        faltan = [f"{t}/{ev}" for ev in sorted(nombres) for t in self.TEMAS
                  if eventos_sonido.SONIDOS.get(ev, ev)
                  not in generadores.get(t, set())]
        self.assertEqual(faltan, [],
                         "Sonidos usados fuera de scripts/sound_gen.py:\n"
                         + "\n".join(faltan))

    def test_usados_en_sounds_ini(self):
        nombres, _ = _nombres_y_dinamicos()
        fisicos = {eventos_sonido.SONIDOS.get(nombre, nombre)
                   for nombre in nombres}
        faltan = sorted(fisicos - _eventos_sounds_ini())
        self.assertEqual(faltan, [],
                         "Sonidos usados fuera de la lista comentada de "
                         f"sounds.ini: {faltan}")

    def test_usados_en_lista_canonica(self):
        nombres, _ = _nombres_y_dinamicos()
        faltan = sorted(nombres - set(cfg._EVENTOS_SONIDO))
        self.assertEqual(faltan, [],
                          "Sonidos usados fuera de config._EVENTOS_SONIDO "
                          f"(guyrapu/core/config.py): {faltan}")


def _problemas_del_catalogo(catalogo):
    """Asignaciones que no se resuelven dentro del catálogo: un sonido tiene
    que ser la clave de otro evento y ese evento no puede tener sonido propio."""
    por_clave = {evento.clave: evento for evento in catalogo}
    problemas = []
    for evento in catalogo:
        if evento.sonido is None:
            continue
        if evento.sonido not in por_clave:
            problemas.append(
                f"{evento.clave} usa el sonido {evento.sonido!r}, que no es "
                "un evento del catálogo")
        elif por_clave[evento.sonido].sonido is not None:
            problemas.append(
                f"{evento.clave} apunta a {evento.sonido!r}, que a su vez "
                "tiene sonido asignado")
    return problemas


class PruebaCatalogoSonido(unittest.TestCase):
    def test_claves_unicas(self):
        claves = [evento.clave for evento in eventos_sonido.CATALOGO]
        repetidas = sorted({clave for clave in claves
                            if claves.count(clave) > 1})
        self.assertEqual(repetidas, [])

    def test_catalogo_real_sin_problemas(self):
        self.assertEqual(_problemas_del_catalogo(eventos_sonido.CATALOGO), [])

    def test_cadena_de_asignaciones(self):
        catalogo = (
            eventos_sonido.EventoSonido("uno", "Uno"),
            eventos_sonido.EventoSonido("dos", "Dos", "uno"),
            eventos_sonido.EventoSonido("tres", "Tres", "dos"),
        )
        self.assertNotEqual(_problemas_del_catalogo(catalogo), [])

    def test_sonido_inexistente(self):
        catalogo = (eventos_sonido.EventoSonido("uno", "Uno", "ajeno"),)
        self.assertNotEqual(_problemas_del_catalogo(catalogo), [])


class PruebaNombresSonido(unittest.TestCase):
    def test_nombres_no_se_repiten(self):
        nombres = list(eventos_sonido.NOMBRES.values())
        repetidos = sorted({n for n in nombres if nombres.count(n) > 1})
        self.assertEqual(repetidos, [])


# ── Regla 3: configuración ──────────────────────────────────────────────────

# Secciones que Preferencias arma recorriendo una lista: [estado] sale de
# COMPONENTES (regla 1) y [atajos] se edita en su página propia (regla 4).
_SECCIONES_CON_REGLA_PROPIA = {"estado", "atajos", "ventanas"}

# Pares que se leen fuera de `config.py`: dónde se lee cada uno.
LEIDAS_FUERA = {
    ("actualizaciones", "canal"): "la lee canal_app.canal_guardado (canal_app.py)",
    ("eventos", "superchat"): "la lee avisos_tiktok.opciones_eventos (avisos_tiktok.py)",
    ("eventos", "miembro"): "la lee avisos_tiktok.opciones_eventos (avisos_tiktok.py)",
    ("eventos", "entrada"): "la lee avisos_tiktok.opciones_eventos (avisos_tiktok.py)",
    ("eventos", "me_gusta"): "la lee avisos_tiktok.opciones_eventos (avisos_tiktok.py)",
    ("eventos", "seguir"): "la lee avisos_tiktok.opciones_eventos (avisos_tiktok.py)",
    ("eventos", "compartir"): "la lee avisos_tiktok.opciones_eventos (avisos_tiktok.py)",
    ("eventos", "cofre"): "la lee avisos_tiktok.opciones_eventos (avisos_tiktok.py)",
    ("eventos", "encuesta"): "la lee avisos_tiktok.opciones_eventos (avisos_tiktok.py)",
    ("eventos", "meta"): "la lee avisos_tiktok.opciones_eventos (avisos_tiktok.py)",
    ("eventos", "batalla"): "la lee avisos_tiktok.opciones_eventos (avisos_tiktok.py)",
    ("eventos", "comando"): "la lee avisos_tiktok.opciones_eventos (avisos_tiktok.py)",
    ("ia", "direccion"): "la lee ajustes_ia.leer (ajustes_ia.py:94)",
    ("ia", "largo"): "la lee ajustes_ia.leer (ajustes_ia.py:96)",
    ("ia", "modelo"): "la lee ajustes_ia.leer (ajustes_ia.py:93)",
    ("ia", "pregunta"): "la lee ajustes_ia.leer (ajustes_ia.py:89)",
    ("ia", "privacidad_aceptada"): "la lee ajustes_ia.leer (ajustes_ia.py:100)",
    ("ia", "proveedor"): "la lee ajustes_ia.leer (ajustes_ia.py:92)",
    ("ia", "solo_gratis"): "la lee ajustes_ia.leer (ajustes_ia.py:99)",
    ("ia", "tiempo_espera"): "la lee ajustes_ia.leer (ajustes_ia.py:98)",
    ("ia", "decir_analizando"): "la lee ajustes_ia.leer (ajustes_ia.py:101)",
    ("sesion", "avisos_siguen_chat"): "lo lee estilo_segun_chat.predeterminados (estilo_segun_chat.py)",
    ("sesion", "version_atajos"): "la lee y la escribe la migración de atajos (atajos.py:294 y 303)",
    ("sesion", "version_sonidos"): "la lee y la escribe la migración de sonidos (sonidos_fabrica.py)",
    ("sesion", "version_escena_global"): "la lee y la escribe la migración de escena fuera de la app (migracion_escena_global.py)",
    ("mcp", "activo"): "la lee config_mcp.activo (config_mcp.py)",
    ("mcp", "solo_mirar"): "la lee config_mcp.solo_mirar (config_mcp.py)",
    ("mcp", "fuentes_en_vivo"): "la lee config_mcp.fuentes_en_vivo (config_mcp.py)",
    ("mcp", "avisos"): "la lee config_mcp.avisos (config_mcp.py)",
    ("ui", "asistente_paso"): "lo recuerda asistente_avance.leer (asistente_avance.py)",
    ("ui", "asistente_uso"): "lo recuerda asistente_avance.leer (asistente_avance.py)",
    ("ui", "asistente_camino"): "lo recuerda asistente_avance.leer (asistente_avance.py)",
    ("ui", "buscar_recientes"): "lo lee y escribe busqueda_comandos (busqueda_comandos.py)",
}

# Pares sin control a propósito que solo migran configuraciones viejas.
MIGRACION = {
    ("musica", "decir_titulo"): "solo para migrar configuraciones viejas a [musica] decir (musica_decir.desde_ini, leída en config.py:622)",
    ("musica", "incluir_artista"): "solo para migrar configuraciones viejas a [musica] decir (musica_decir.desde_ini, leída en config.py:622)",
}

_LECTORAS_CONFIG = {"leer_texto", "leer_booleano", "leer_entero", "leer_decimal",
                    "entero"}
_LECTORAS_PARSER = {"get", "getboolean", "getint", "has_option"}


def _pares_de_atenuacion():
    """Las claves de las fuentes salen del registro, invisibles al AST."""
    return {("musica", f"atenuar_{fuente.id}")
            for fuente in atenuacion.FUENTES}


def _pares_leidos_en_config():
    """Pares (sección, clave) leídos en `config.py`, `config_descargas.py`,
    `config_musica.py`, `config_lectura.py`, `config_transmision.py` y
    `config_voz.py`: llamadas `leer_texto`, `leer_booleano`, `leer_entero`,
    `leer_decimal` y `entero` (literales en 2.º y 3.º lugar) y parecidas del
    parser (`get`, `getboolean`, ...) con literales en 1.º y 2.º lugar."""
    leidos = set()
    arboles = (_arbol("guyrapu/core/config.py"),
                _arbol("guyrapu/core/config_descargas.py"),
                _arbol("guyrapu/core/config_guy.py"),
                _arbol("guyrapu/core/config_musica.py"),
                _arbol("guyrapu/core/config_lectura.py"),
                _arbol("guyrapu/core/config_transmision.py"),
                _arbol("guyrapu/core/config_voz.py"))
    for arbol in arboles:
        for nodo in ast.walk(arbol):
            if not isinstance(nodo, ast.Call):
                continue
            funcion = nodo.func
            if (isinstance(funcion, ast.Name)
                    and funcion.id in _LECTORAS_CONFIG):
                invocados = nodo.args[1:3]
            elif (isinstance(funcion, ast.Attribute)
                    and funcion.attr in _LECTORAS_PARSER):
                invocados = nodo.args[0:2]
            else:
                continue
            if len(invocados) < 2:
                continue
            seccion = _texto_de_nodo(invocados[0])
            clave = _texto_de_nodo(invocados[1])
            if seccion and clave:
                leidos.add((seccion, clave))
    return leidos | _pares_de_atenuacion()


def _filas_de_tabla(nodo, tablas):
    """Filas (sección, clave) de una tabla: tupla de filas, suma con `+` o
    nombre de otra tabla (como `OPCIONES_MUSICA` dentro de `_OPCIONES_SIMPLES`)."""
    if (isinstance(nodo, ast.Tuple) and nodo.elts
            and _es_texto(nodo.elts[0])):
        seccion = _texto_de_nodo(nodo.elts[1])
        clave = _texto_de_nodo(nodo.elts[2])
        return [(seccion, clave)] if seccion and clave else []
    if isinstance(nodo, ast.Tuple):
        filas = []
        for elemento in nodo.elts:
            filas.extend(_filas_de_tabla(elemento, tablas))
        return filas
    if (isinstance(nodo, ast.Call) and len(nodo.args) == 1
            and isinstance(nodo.func, ast.Name)
            and nodo.func.id == "opciones_de"):
        return _filas_de_tabla(nodo.args[0], tablas)
    if isinstance(nodo, ast.Call) and len(nodo.args) >= 3:
        seccion = _texto_de_nodo(nodo.args[1])
        clave = _texto_de_nodo(nodo.args[2])
        return [(seccion, clave)] if seccion and clave else []
    if (isinstance(nodo, ast.Call) and isinstance(nodo.func, ast.Name)
            and nodo.func.id == "tuple" and len(nodo.args) == 1
            and isinstance(nodo.args[0], ast.GeneratorExp)):
        return _filas_de_tabla(nodo.args[0].generators[0].iter, tablas)
    if isinstance(nodo, ast.BinOp):
        return (_filas_de_tabla(nodo.left, tablas)
                + _filas_de_tabla(nodo.right, tablas))
    if isinstance(nodo, ast.Name) and nodo.id in tablas:
        return _filas_de_tabla(tablas[nodo.id], tablas)
    return []


def _pares_de_cambio(nodo):
    """Pares (sección, clave) de un `return [(sección, clave, valor), ...]`."""
    if not isinstance(nodo, ast.List):
        return []
    pares = []
    for elemento in nodo.elts:
        if (isinstance(elemento, ast.Tuple) and len(elemento.elts) >= 3
                and _es_texto(elemento.elts[0])
                and _es_texto(elemento.elts[1])):
            pares.append((elemento.elts[0].value, elemento.elts[1].value))
    return pares


def _pares_con_control():
    """Pares con control en Preferencias: tablas `_OPCIONES_SIMPLES`,
    `OPCIONES_GENERAL`, `OPCIONES_MUSICA`, `OPCIONES_LECTURA`,
    `OPCIONES_EVENTOS`, `OPCIONES_IA`, `OPCIONES_INTERFAZ`, `OPCIONES_COLA`,
    `OPCIONES_CONEXION` y `OPCIONES_REPRODUCTOR`, más llamadas literales
    `self._set(...)`, `fijar(...)`, `guardar_opcion(...)` y las devoluciones
    de las páginas con `cambios()`."""
    con_control = set()
    tablas = {}
    arboles = {rel: _arbol(rel) for rel in (
        "guyrapu/ui/gui_preferencias.py", "guyrapu/ui/preferencias_general.py",
        "guyrapu/ui/preferencias_musica.py",
        "guyrapu/ui/preferencias_lectura.py",
        "guyrapu/ui/preferencias_eventos.py", "guyrapu/ui/preferencias_ia.py",
        "guyrapu/ui/preferencias_voz.py",
        "guyrapu/ui/preferencias_voz_eleven.py",
        "guyrapu/ui/preferencias_voz_secundaria.py",
        "guyrapu/ui/preferencias_transmision.py",
        "guyrapu/ui/preferencias_camara.py",
        "guyrapu/ui/preferencias_interfaz.py",
        "guyrapu/ui/preferencias_guy.py",
        "guyrapu/ui/preferencias_cola.py",
        "guyrapu/ui/preferencias_conexion.py",
        "guyrapu/ui/preferencias_reproductor.py",
        "guyrapu/ui/preferencias_mcp.py",
        "guyrapu/ui/preferencias_estado.py",
        "guyrapu/ui/preferencias_filtros.py")}
    for arbol in arboles.values():
        for nodo in ast.walk(arbol):
            if not isinstance(nodo, (ast.Assign, ast.AnnAssign)):
                continue
            destinos = nodo.targets if isinstance(nodo, ast.Assign) else [nodo.target]
            for destino in destinos:
                if isinstance(destino, ast.Name) and destino.id in (
                        "_FILAS_SIMPLES", "_OPCIONES_SIMPLES", "OPCIONES_GENERAL",
                        "OPCIONES_MUSICA",
                        "OPCIONES_LECTURA", "OPCIONES_EVENTOS", "OPCIONES_IA",
                        "OPCIONES_INTERFAZ", "OPCIONES_COLA",
                        "OPCIONES_CONEXION", "OPCIONES_REPRODUCTOR",
                        "CONTROLES_INTERFAZ", "CONTROLES_CONEXION",
                        "CONTROLES_REPRODUCTOR", "OPCIONES_GUY",
                        "CONTROLES_GENERAL", "CONTROLES_LECTURA",
                        "CONTROLES_EVENTOS", "CONTROLES_GUY",
                        "CONTROLES_COLA", "CONTROLES_MCP",
                        "OPCIONES_MCP"):
                    tablas[destino.id] = nodo.value
    for tabla in tablas.values():
        con_control.update(_filas_de_tabla(tabla, tablas))
    for arbol in arboles.values():
        for nodo in ast.walk(arbol):
            if not isinstance(nodo, ast.Call):
                continue
            funcion = nodo.func
            if (isinstance(funcion, ast.Attribute) and funcion.attr == "_set"
                    and len(nodo.args) >= 2
                    and _es_texto(nodo.args[0]) and _es_texto(nodo.args[1])):
                con_control.add((nodo.args[0].value, nodo.args[1].value))
            if (isinstance(funcion, ast.Name) and funcion.id == "fijar"
                    and len(nodo.args) >= 2
                    and _es_texto(nodo.args[0]) and _es_texto(nodo.args[1])):
                con_control.add((nodo.args[0].value, nodo.args[1].value))
            if (isinstance(funcion, ast.Attribute)
                    and funcion.attr in ("guardar_opcion", "guardar_opciones")
                    and len(nodo.args) >= 3
                    and _es_texto(nodo.args[1]) and _es_texto(nodo.args[2])):
                con_control.add((nodo.args[1].value, nodo.args[2].value))
    for arbol in arboles.values():
        for nodo in ast.walk(arbol):
            if (isinstance(nodo, ast.FunctionDef)
                    and nodo.name.startswith("cambios")):
                for hijo in ast.walk(nodo):
                    if isinstance(hijo, ast.Return) and hijo.value is not None:
                        con_control.update(_pares_de_cambio(hijo.value))
    # La página los guarda recorriendo EVENTOS; lo prueba test_preferencias_eventos.
    con_control.update(("eventos", clave)
                       for clave, _fabrica in avisos_tiktok.EVENTOS)
    return con_control | _pares_de_atenuacion()


class PruebaConfiguracion(unittest.TestCase):
    def _pares_fabrica(self):
        return {(sec, clave)
                for sec, claves in fabrica.datos().items()
                for clave in claves
                if sec not in _SECCIONES_CON_REGLA_PROPIA}

    def test_todo_par_se_lee(self):
        faltan = sorted(set(self._pares_fabrica()) - _pares_leidos_en_config()
                        - set(LEIDAS_FUERA))
        self.assertEqual(
            faltan, [],
            "Pares de fábrica que no se leen en guyrapu/core/config.py: "
            f"{faltan}")

    def test_todo_par_tiene_control(self):
        faltan = sorted(set(self._pares_fabrica())
                        - _pares_con_control() - set(INTERNAS) - set(MIGRACION))
        self.assertEqual(
            faltan, [],
            "Pares de fábrica sin control en Preferencias "
            "(guyrapu/ui/gui_preferencias.py, guyrapu/ui/preferencias_general.py, "
            "guyrapu/ui/preferencias_musica.py, "
            "guyrapu/ui/preferencias_lectura.py, "
            "guyrapu/ui/preferencias_eventos.py, guyrapu/ui/preferencias_ia.py, "
            "guyrapu/ui/preferencias_voz.py, "
            "guyrapu/ui/preferencias_voz_eleven.py, "
            "guyrapu/ui/preferencias_voz_secundaria.py, "
            "guyrapu/ui/preferencias_transmision.py, "
            "guyrapu/ui/preferencias_camara.py, "
            "guyrapu/ui/preferencias_interfaz.py, "
            "guyrapu/ui/preferencias_cola.py, "
            "guyrapu/ui/preferencias_conexion.py, "
            "guyrapu/ui/preferencias_reproductor.py, "
            "guyrapu/ui/preferencias_estado.py, "
            "guyrapu/ui/preferencias_filtros.py): "
            f"{faltan}")

    def test_excepciones_existen_en_fabrica(self):
        sobran = sorted((set(INTERNAS) | set(MIGRACION) | set(LEIDAS_FUERA))
                        - set(self._pares_fabrica()))
        self.assertEqual(
            sobran, [],
            "Excepciones que sobran (ya no están en la fábrica): "
            f"{sobran}")


# ── Regla 4: atajos ─────────────────────────────────────────────────────────

def _atajos_en_manual():
    """Textos de atajo citados en `MANUAL.md` entre comillas simples.
    Normalización: una fila como "`Ctrl+Alt+Flecha derecha` / `izquierda`"
    trae el segundo tramo abreviado, así que si un tramo no trae `+` hereda
    el prefijo del tramo anterior de la misma línea (todo hasta su última
    palabra: "`Ctrl+Flecha izquierda` / `derecha`" vale por
    "`Ctrl+Flecha derecha`"). Lo mismo vale para "`Ctrl+Flecha arriba` /
    `abajo`" y "`Ctrl+Alt+Flecha derecha` / `izquierda`."""
    vistos = set()
    for linea in (RAIZ / "docs" / "es" / "MANUAL.md").read_text(encoding="utf-8").splitlines():
        anterior = ""
        for tramo in re.findall(r"`([^`]+)`", linea):
            tramo = tramo.strip()
            if "+" not in tramo and "+" in anterior:
                tramo = re.sub(r"[^+ ]+$", "", anterior) + tramo
            vistos.add(tramo)
            anterior = tramo
    return vistos


class PruebaAtajos(unittest.TestCase):
    def test_toda_clave_tiene_nombre(self):
        claves = set(fabrica.seccion("atajos"))
        faltan = sorted(claves - set(atajos_captura.ETIQUETAS))
        self.assertEqual(
            faltan, [],
            "Claves de [atajos] sin nombre en la tabla de "
            f"guyrapu/ui/atajos_captura.py: {faltan}")

    def test_todo_atajo_figura_en_manual(self):
        manual = _atajos_en_manual()
        faltan = []
        for clave in sorted(fabrica.seccion("atajos")):
            legible = atajos_captura.atajo_legible(fabrica.obtener("atajos", clave))
            if legible and legible not in manual:
                faltan.append(f"{clave} ({legible})")
        self.assertEqual(
            faltan, [],
            "Atajos de fábrica que no figuran en MANUAL.md: " + ", ".join(faltan))

    def test_los_atajos_del_filtro_figuran_en_el_manual(self):
        manual = _atajos_en_manual()
        with mock.patch.object(
                tecla_fisica, "texto_tecla",
                side_effect={0x0C: "'", 0x0D: "¿"}.get):
            for texto in ("ctrl+shift+sc0c", "ctrl+shift+sc0d"):
                legible = atajos_captura.atajo_legible(texto)
                with self.subTest(texto=texto):
                    self.assertIn(legible, manual)


# ── Regla 5: solo lectura con Tab ─────────────────────────────────────────


def _solo_lectura_sin_tab():
    """Llamadas a `wx.TextCtrl(...)` en `guyrapu/` y `main.py` cuyo `style=`
    nombra `TE_READONLY` sin `TE_MULTILINE`: wx en Windows deja esos campos
    de una línea fuera del orden de Tab. Devuelve "archivo:línea"."""
    problemas = []
    archivos = sorted((RAIZ / "guyrapu").rglob("*.py")) + [RAIZ / "main.py"]
    for ruta in archivos:
        arbol = ast.parse(ruta.read_text(encoding="utf-8"))
        relativo = str(ruta.relative_to(RAIZ))
        for nodo in ast.walk(arbol):
            if not isinstance(nodo, ast.Call):
                continue
            if _ruta_punteada(nodo.func).rsplit(".", 1)[-1] != "TextCtrl":
                continue
            for palabra in nodo.keywords:
                if palabra.arg != "style":
                    continue
                usados = {n.attr for n in ast.walk(palabra.value)
                          if isinstance(n, ast.Attribute)}
                if ("TE_READONLY" in usados
                        and "TE_MULTILINE" not in usados):
                    problemas.append(f"{relativo}:{nodo.lineno}")
    return sorted(problemas)


class PruebaSoloLecturaConTab(unittest.TestCase):
    def test_ningun_solo_lectura_fuera_del_tab(self):
        problemas = _solo_lectura_sin_tab()
        self.assertEqual(
            problemas, [],
            "TextCtrl de solo lectura de una línea (fuera del Tab en "
            "Windows, usar wx.TE_MULTILINE | wx.TE_READONLY): "
            + ", ".join(problemas))


if __name__ == "__main__":
    unittest.main()

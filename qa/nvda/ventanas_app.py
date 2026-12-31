# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Las ventanas de la aplicación que recorre el carril de NVDA.

Cada entrada dice cómo abrirla por el menú, el título que se espera y el
primer control que toma el foco. Las que llevan `pagina` se abren por la
ventana Interacción y hay que elegir esa página en su lista. Sumar otra
ventana es agregar una entrada.
"""

from __future__ import annotations

from guyrapu.ai import ventana_ia
from guyrapu.core.eventos_sonido import CATALOGO, FAMILIAS, NOMBRES
from guyrapu.core.idioma import _
from guyrapu.downloads.opciones_formato import (
    FORMATOS, etiquetas_de_calidad)
from qa.nvda import (
    dobles_aplicaciones_ia, dobles_cierre, dobles_voces, ventanas_avisos,
    ventanas_principal)
from qa.nvda.ventanas_cierre import VENTANAS as VENTANAS_CIERRE
from qa.nvda.ventanas_esperas import (PAGINAS as PAGINAS_PREFERENCIAS,
                                      VENTANAS as VENTANAS_ESPERA)
from qa.nvda.ventanas_principal import VENTANAS as VENTANAS_PRINCIPAL
from guyrapu.ui.busqueda_lista import buscar_prefijo

ventanas_principal.ESTADOS.update(dobles_aplicaciones_ia.ESTADOS)
ventanas_principal.ESTADOS.update(dobles_cierre.ESTADOS)
ventanas_principal.ESTADOS.update(dobles_voces.ESTADOS)
ventanas_principal.ESTADOS.update(ventanas_avisos.ESTADOS)

# Atajos que la app no deja cambiar, en el orden de Tab de su página. El
# botón lleva el sufijo «(fija)» de preferencias_atajos.
ATAJOS_FIJOS = (
    "Bajar velocidad de la voz: F9 (fija)",
    "Subir velocidad de la voz: F10 (fija)",
    "Bajar volumen de la voz: F11 (fija)",
    "Subir volumen de la voz: F12 (fija)",
    "Salir de la aplicación: Alt+F4 (fija)",
    "Región siguiente: F6 (fija)",
    "Región anterior: Mayús+F6 (fija)",
    "Leer el último mensaje del chat: Ctrl+Mayús+1 (fija)",
    *(
        f"Leer el mensaje {n} desde el final del chat: "
        f"Ctrl+Mayús+{tecla} (fija)"
        for n, tecla in zip(range(2, 11), "234567890")
    ),
)

# En una lista, el primero es el elemento seleccionado, no la lista. Los
# primeros de Atajos, Cola y Lectura salen de fábrica: el carril abre la
# app con datos aislados y vacíos. Los vacíos de historial y mensajes son
# copias de guyrapu/ui porque importarlos exigiría wx acá. Los vigila la prueba.
_VACIO_HISTORIAL = (
    "No hay entradas de YouTube. Aquí aparecen los directos y vídeos de "
    "YouTube que hayas visto. Conecta un directo o abre un vídeo para verlos "
    "aquí.")
_VACIO_PROGRAMADOS = (
    "No hay mensajes automáticos. Aquí aparecen los mensajes que se envían "
    "solos cada cierto tiempo, como tus redes. Pueden ir al chat, al vídeo "
    "o a los dos. Usa Agregar para crear uno.")
_VALORES_FORMATO = [valor for _etiqueta, valor in FORMATOS]
_FLECHAS_A_FLAC = (_VALORES_FORMATO.index("flac")
                   - _VALORES_FORMATO.index("mp4"))


def _menu_de_lista(fila, primera, opcion):
    """Abre el menú de una lista, baja a su primera opción y lo cierra."""
    return [
        {"control": fila, "gesto": "shift+f10", "espera": "Contexto"},
        {"control": "Contexto", "gesto": "downArrow", "espera": primera},
        {"control": opcion, "gesto": "escape", "espera": fila},
    ]


def _acciones_sonidos():
    """Las filas del catálogo en el orden visible y la secuencia pedida."""
    familias = dict(FAMILIAS)
    filas = [(_(NOMBRES[evento.clave]), _(familias[evento.familia]))
             for evento in CATALOGO]
    nombres = [nombre for nombre, _familia in filas]
    visibles = [f"{nombre}; Familia: {familia}"
                for nombre, familia in filas]
    primera = buscar_prefijo(nombres, 1, "n")
    fin_cola = buscar_prefijo(nombres, primera + 1, "f")
    return _menu_de_lista(
        visibles[0], "Reproducir sonido", "Reproducir sonido") + [
        {"control": visibles[0], "gesto": "n", "espera": nombres[primera]},
        {"control": visibles[primera], "gesto": "space",
         "espera": "sin marcar"},
        {"control": visibles[primera], "gesto": "f",
         "espera": nombres[fin_cola]},
    ]


# Entradas de las páginas de Preferencias que comparten menú, título,
# páginas y primero; `extra` agrega lo propio de cada una.
_PAGINAS_SIMPLES = {
    "preferencias_interfaz": ("Tamaño de letra del chat (8 a 24):", "Interfaz"),
    "preferencias_guy": ("Mostrar a Guy", "Guy"),
    "preferencias_voces": ("Motor de voz", "Voces"),
    "preferencias_lectura": ("Nombre y mensaje", "Lectura"),
    "preferencias_cola_de_lectura": (
        "Descartar los más antiguos si se acumulan", "Cola de lectura"),
    "preferencias_filtros": (
        "Palabras silenciadas (separadas por comas):", "Filtros"),
    "preferencias_estado_f2": ("Estado de conexión y tipo", "Estado (F2)"),
    "preferencias_conexion": ("Reconectar automáticamente", "Conexión"),
    "preferencias_tiktok": ("Iniciar sesión", "TikTok"),
    "preferencias_inteligencia_artificial": (
        "Proveedor", "Inteligencia artificial"),
    "preferencias_aplicaciones_ia": (
        "Permitir que una aplicación de IA de este equipo use Guyrapu",
        "Aplicaciones de IA"),
    "preferencias_obs": ("Avisar si OBS se sobrecarga", "OBS"),
    "preferencias_camara": (
        "Avisar si el rostro queda fuera del encuadre", "Cámara"),
    "preferencias_reproductor": (
        "Reproducir audio automáticamente al conectar", "Reproductor"),
    "preferencias_musica": ("Carpeta de música", "Música"),
    "preferencias_descargas": ("Carpeta de descargas", "Descargas"),
    "preferencias_youtube": ("Clave de API:", "YouTube"),
}


def _cuadro(nombre, pagina, titulo, primero):
    """El cuadro que abre Agregar en una página de Interacción."""
    return {**_cuadro_de("Interacción > Abrir Interacción…", "Interacción",
                         nombre, "Agregar", titulo, primero, "alt+c"),
            "pagina": pagina}


def _cuadro_de(menu, ventana, nombre, boton, titulo, primero, tecla):
    """Un cuadro que abre un botón de otra ventana.

    Se cierra con su tecla de acceso, y el foco vuelve a ese botón.
    """
    return {
        "nombre": nombre, "menu": menu, "titulo": titulo,
        "titulo_menu": ventana, "primero": primero, "pulsar": boton,
        "acciones": [{"gesto": tecla, "espera": boton, "cierra": True}],
    }


def _pagina(nombre, **extra):
    """La entrada de una página de Preferencias de las simples."""
    primero, pagina = _PAGINAS_SIMPLES[nombre]
    return {
        "nombre": nombre,
        "menu": "Herramientas > Preferencias",
        "titulo": "Preferencias",
        "primero": primero,
        "pagina": pagina,
        "paginas": PAGINAS_PREFERENCIAS,
        **extra,
    }


VENTANAS = (
    {
        "nombre": "preferencias",
        "menu": "Herramientas > Preferencias",
        "titulo": "Preferencias",
        "primero": "General",
    },
    {
        "nombre": "interaccion",
        "menu": "Interacción > Mensajes automáticos",
        "titulo": "Interacción",
        "primero": _VACIO_PROGRAMADOS,
        "acciones": _menu_de_lista(_VACIO_PROGRAMADOS, "Agregar", "Agregar"),
    },
    {
        "nombre": "comandos",
        "menu": "Interacción > Comandos del chat…",
        "titulo": "Interacción",
        "primero": "!commands, en el vídeo, todos",
    },
    {
        "nombre": "comando",
        "menu": "Interacción > Comandos del chat…",
        "titulo": "Agregar comando",
        "titulo_menu": "Interacción",
        "primero": "Palabra",
        "pulsar": "Agregar",
        "acciones": [
            {"control": "Aceptar", "espera": "El comando necesita un nombre"},
            {"gesto": "alt+c", "espera": "Agregar", "cierra": True},
        ],
    },
    {
        "nombre": "estilos",
        "menu": "Interacción > Estilos del vídeo…",
        "titulo": "Interacción",
        "primero": "Clásico (de fábrica)",
    },
    {
        "nombre": "historial",
        "menu": "Archivo > Historial de directos…",
        "titulo": "Historial de directos",
        "primero": _VACIO_HISTORIAL,
        "acciones": [
            {"control": "Conectar (el historial está vacío)",
             "espera": "el historial está vacío"},
            {"control": "Eliminar (el historial está vacío)",
             "espera": "el historial está vacío"},
            *_menu_de_lista(_VACIO_HISTORIAL, "Conectar", "Conectar\tIntro"),
        ],
    },
    {
        "nombre": "descargas",
        "menu": "Herramientas > Administrador de descargas…",
        "titulo": "Administrador de descargas",
        # El foco cae en la edición interna del combo y NVDA no le pone nombre.
        "primero": "",
        "acciones": (
            [{"control": "Formato", "gesto": "downArrow"}]
            * _FLECHAS_A_FLAC
            + [{"control": "Formato", "gesto": "tab",
                "espera": etiquetas_de_calidad("flac")[0]}]
        ),
    },
    {
        "nombre": "musica",
        "menu": "Música > Elegir música…",
        "titulo": _("Música"),
        "primero": "Buscar en la música",
        # Sin esto sale el modal de igualar volumen con la biblioteca llena.
        "ajustes": [
            {"seccion": "musica", "clave": "preguntar_igualar",
             "valor": "false"},
        ],
    },
    {
        "nombre": "ia",
        "menu": "Ver > Preguntar a la IA sobre la imagen…",
        "titulo": _("Preguntar a la IA"),
        "primero": "Mensaje",
        "acciones": _menu_de_lista(
            _(ventana_ia.FILA_GUIA), "Ver mensaje completo…",
            "Ver mensaje completo…\tIntro"),
    },
    {
        "nombre": "voces",
        "menu": "Voz > Administrar voces…",
        "titulo": "Administrar voces",
        "primero": "Motor de voz",
        "primero_lista": "Motor de voz",
        "preparar": [{"clase": "estado", "nombre": dobles_voces.ESTADO}],
        "deshacer": [{"clase": "estado", "nombre": dobles_voces.SOLTAR}],
    },
    {
        "nombre": "obs",
        "menu": "OBS > Panel de OBS…",
        "titulo": "Panel de OBS",
        "primero": "Estado",
        "primero_lista": "Estado",
        # El texto del estado depende de cómo esté OBS en cada PC.
        "valor_variable": ["Estado"],
    },
    {
        "nombre": "ensayo",
        "menu": "Interacción > Probar sin directo…",
        "titulo": "Prueba sin directo",
        "primero": "Mensaje",
        "contestar_cuadro": "Continuar sin OBS",
    },
    {
        "nombre": "palabras",
        "menu": "Interacción > Abrir Interacción…",
        "titulo": "Interacción",
        "primero": (
            "No hay palabras bloqueadas. Aquí aparecen las palabras que se "
            "tapan en lo que el público escribe y se muestra en el vídeo. "
            "Usa Agregar para escribir una."),
        "pagina": "Palabras bloqueadas",
    },
    {
        "nombre": "encuestas",
        "menu": "Interacción > Abrir Interacción…",
        "titulo": "Interacción",
        "primero": (
            "No hay encuestas. Aquí aparecen las encuestas listas para "
            "iniciar en el directo. El público vota con un número precedido "
            "de un signo de exclamación, como 1 o 2. Usa Agregar para crear "
            "una."),
        "pagina": "Encuestas",
    },
    {
        "nombre": "preguntas",
        "menu": "Interacción > Abrir Interacción…",
        "titulo": "Interacción",
        "primero": ("No hay preguntas. El público las hace con el comando "
                    "pregunta y el texto."),
        "pagina": "Preguntas",
    },
    {
        "nombre": "medios",
        "menu": "Interacción > Abrir Interacción…",
        "titulo": "Interacción",
        "primero": ("No hay medios. Aquí aparecen las imágenes, los GIF, los "
                    "vídeos y los sonidos de la carpeta Medios, junto a la "
                    "aplicación. Los comandos y las alertas los muestran o los "
                    "hacen sonar en el vídeo. Copia archivos en esa carpeta o "
                    "usa Agregar."),
        "pagina": "Medios",
    },
    _cuadro("disparador", "Alertas", "Agregar alerta", "Nombre"),
    _cuadro("mensaje", "Mensajes automáticos", "Agregar mensaje automático",
            "Nombre del mensaje"),
    _cuadro("encuesta", "Encuestas", "Agregar encuesta", "Pregunta"),
    _cuadro("meta", "Metas", "Agregar meta", "Nombre"),
    _cuadro("estilo", "Estilos", "Agregar estilo del vídeo", "Nombre"),
    _cuadro_de("Música > Elegir música…", _("Música"), "enlace",
               "Abrir enlace…", "Abrir enlace", "Enlace de YouTube", "alt+l"),
    _cuadro_de("Música > Elegir música…", _("Música"), "lista_musica",
               "Nueva lista…", "Nueva lista", "Nombre de la lista", "alt+l"),
    _pagina("preferencias_interfaz"),
    _pagina("preferencias_guy"),
    {
        "nombre": "preferencias_sonidos",
        "menu": "Herramientas > Preferencias",
        "titulo": "Preferencias",
        "primero": "Tema de sonido",
        "pagina": "Sonidos",
        "paginas": PAGINAS_PREFERENCIAS,
        "acciones": _acciones_sonidos(),
    },
    {
        "nombre": "preferencias_atajos",
        "menu": "Herramientas > Preferencias",
        "titulo": "Preferencias",
        "primero": "Reproducir o pausar: Ctrl+P",
        "pagina": "Atajos",
        "paginas": PAGINAS_PREFERENCIAS,
        "tope": 110,
        "acciones": [
            {"control": control, "espera": "Este atajo es fijo"}
            for control in ATAJOS_FIJOS
        ],
    },
    _pagina("preferencias_voces"),
    _pagina("preferencias_lectura"),
    _pagina("preferencias_cola_de_lectura"),
    {
        "nombre": "preferencias_eventos_del_directo",
        "menu": "Herramientas > Preferencias",
        "titulo": "Preferencias",
        "primero": "Eventos",
        "primero_lista": "Eventos",
        "pagina": "Eventos del directo",
        "paginas": PAGINAS_PREFERENCIAS,
    },
    _pagina("preferencias_filtros"),
    _pagina("preferencias_estado_f2"),
    _pagina("preferencias_conexion"),
    _pagina("preferencias_youtube", acciones=[
        {"control": "Cerrar sesión (no hay sesión iniciada)",
         "espera": "No hay sesión iniciada"},
    ]),
    _pagina("preferencias_tiktok", acciones=[
        {"control": "Cerrar sesión (no hay sesión iniciada)",
         "espera": "No hay sesión iniciada"},
    ]),
    _pagina("preferencias_inteligencia_artificial"),
    _pagina("preferencias_aplicaciones_ia", ajustes=[
        # Desmarcada, el carril no recorre «Solo mirar» ni la lista de avisos.
        {"seccion": "mcp", "clave": "activo", "valor": "true"},
    ], preparar=[
        {"clase": "estado", "nombre": dobles_aplicaciones_ia.ESTADO},
    ], deshacer=[
        {"clase": "estado", "nombre": dobles_aplicaciones_ia.SOLTAR},
    ]),
    _pagina("preferencias_obs"),
    _pagina("preferencias_camara"),
    _pagina("preferencias_reproductor"),
    _pagina("preferencias_musica"),
    _pagina("preferencias_descargas"),
    {
        "nombre": "informe_problema",
        "menu": "Ayuda > Informar de un problema…",
        "titulo": "Informar de un problema",
        "primero": "Descripción del problema:",
        # El informe trae la hora del momento y el entorno de la PC.
        "valor_variable": ["Informe de Guyrapu:"],
    },
    ventanas_avisos.VENTANA,
    {
        "nombre": "buscar", "menu": "Herramientas > Buscar en Guyrapu…",
        "titulo": "Buscar en Guyrapu", "primero": "Buscar en Guyrapu",
        "acciones": [
            *[{"gesto": letra} for letra in "grab"],
            {"gesto": "downArrow"}, {"gesto": "downArrow"},
            {"gesto": "escape", "espera": "Enlace del directo o vídeo",
             "cierra": True},
        ],
    },
    *VENTANAS_ESPERA,
    *VENTANAS_PRINCIPAL,
    *VENTANAS_CIERRE,
)

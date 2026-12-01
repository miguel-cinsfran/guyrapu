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
from guyrapu.core.idioma import _
from guyrapu.downloads.opciones_formato import (
    FORMATOS, etiquetas_de_calidad)

# Los nombres de las categorías de Preferencias, en el orden de la app.
PAGINAS_PREFERENCIAS = (
    _("General"),
    _("Interfaz"),
    _("Sonidos"),
    _("Atajos"),
    _("Voces"),
    _("Lectura"),
    _("Cola de lectura"),
    _("Eventos del directo"),
    _("Filtros"),
    _("Estado (F2)"),
    _("Conexión"),
    _("YouTube"),
    _("Reproductor"),
    _("Música"),
    _("Descargas"),
    _("Inteligencia artificial"),
    _("OBS"),
    _("Cámara"),
)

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
    "Leer el mensaje 2 desde el final del chat: Ctrl+Mayús+2 (fija)",
    "Leer el mensaje 3 desde el final del chat: Ctrl+Mayús+3 (fija)",
    "Leer el mensaje 4 desde el final del chat: Ctrl+Mayús+4 (fija)",
    "Leer el mensaje 5 desde el final del chat: Ctrl+Mayús+5 (fija)",
    "Leer el mensaje 6 desde el final del chat: Ctrl+Mayús+6 (fija)",
    "Leer el mensaje 7 desde el final del chat: Ctrl+Mayús+7 (fija)",
    "Leer el mensaje 8 desde el final del chat: Ctrl+Mayús+8 (fija)",
    "Leer el mensaje 9 desde el final del chat: Ctrl+Mayús+9 (fija)",
    "Leer el mensaje 10 desde el final del chat: Ctrl+Mayús+0 (fija)",
    "Filtro anterior del chat: Ctrl+Mayús+' (fija)",
    "Filtro siguiente del chat: Ctrl+Mayús+¡ (fija)",
)

# En una lista, el primero es el elemento seleccionado, no la lista. Los
# primeros de Atajos, Cola de lectura y Lectura salen de los valores de
# fábrica: el carril abre la app con una carpeta de datos aislada y vacía.
# Los textos de lista vacía de historial y mensajes automáticos son copias
# del VACIO de su módulo de guyrapu/ui: importarlos exigiría wx acá, donde
# no se usa. test_qa_nvda_app los vigila.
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
        "acciones": [
            {"control": _VACIO_PROGRAMADOS, "gesto": "shift+f10",
             "espera": "Agregar"},
        ],
    },
    {
        "nombre": "comandos",
        "menu": "Interacción > Comandos del chat…",
        "titulo": "Interacción",
        "primero": "!commands, en el vídeo, todos",
    },
    {
        "nombre": "estilos",
        "menu": "Interacción > Estilos del vídeo…",
        "titulo": "Interacción",
        "primero": ("Clásico (de fábrica), predeterminado de comandos, alertas, "
                    "mensajes automáticos, encuestas, metas y preguntas"),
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
            {"control": _VACIO_HISTORIAL, "gesto": "shift+f10",
             "espera": "Conectar"},
        ],
    },
    {
        "nombre": "descargas",
        "menu": "Herramientas > Administrador de descargas…",
        "titulo": "Administrador de descargas",
        # El foco cae en la edición interna del combo y NVDA no le pone nombre.
        "primero": "",
        "acciones": (
            [{"control": "Formato:", "gesto": "downArrow"}]
            * _FLECHAS_A_FLAC
            + [{"control": "Calidad:", "gesto": "space",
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
        "acciones": [
            {"control": _(ventana_ia.FILA_GUIA), "gesto": "shift+f10",
             "espera": "Ver mensaje completo"},
        ],
    },
    {
        "nombre": "voces",
        "menu": "Voz > Administrar voces…",
        "titulo": "Administrar voces",
        "primero": "Motor de voz",
        "primero_lista": "Motor de voz",
    },
    {
        "nombre": "obs",
        "menu": "OBS > Panel de OBS…",
        "titulo": "Panel de OBS",
        "primero": "Estado",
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
    {
        "nombre": "disparador",
        "menu": "Interacción > Abrir Interacción…",
        "titulo": "Agregar alerta",
        "titulo_menu": "Interacción",
        "primero": "Nombre",
        "pagina": "Alertas",
        "pulsar": "Agregar",
    },
    {
        "nombre": "preferencias_interfaz",
        "menu": "Herramientas > Preferencias",
        "titulo": "Preferencias",
        "primero": "Tamaño de letra del chat (8 a 24):",
        "pagina": "Interfaz",
        "paginas": PAGINAS_PREFERENCIAS,
    },
    {
        "nombre": "preferencias_sonidos",
        "menu": "Herramientas > Preferencias",
        "titulo": "Preferencias",
        "primero": "Tema de sonido:",
        "pagina": "Sonidos",
        "paginas": PAGINAS_PREFERENCIAS,
        "acciones": [
            {"control": "Acción completada; Familia: Completado",
             "gesto": "upArrow"},
            {"control": "Acción completada; Familia: Completado",
             "gesto": "space",
             "espera": "Acción completada; Familia: Completado"},
            {"control": "Acción completada; Familia: Completado",
             "gesto": "f", "espera": "Formatos no disponibles"},
            {"control": "Formatos no disponibles; Familia: Error",
             "gesto": "i"},
            {"control": "Fin del directo; Familia: Transmisión y directo",
             "gesto": "n"},
            {"control": "Fin del directo; Familia: Transmisión y directo",
             "gesto": "space"},
            {"control": "Fin del directo; Familia: Transmisión y directo",
             "gesto": "d"},
            {"control": "Fin del directo; Familia: Transmisión y directo",
             "gesto": "e"},
            {"control": "Fin del directo; Familia: Transmisión y directo",
             "gesto": "space", "espera": "Fin de la cola de música"},
            {"control": "Fin de la cola de música; Familia: Música",
             "gesto": "shift+f10", "espera": "Reproducir sonido"},
        ],
    },
    {
        "nombre": "preferencias_atajos",
        "menu": "Herramientas > Preferencias",
        "titulo": "Preferencias",
        "primero": "Reproducir o pausar: Ctrl+P",
        "pagina": "Atajos",
        "paginas": PAGINAS_PREFERENCIAS,
        "tope": 90,
        "acciones": [
            {"control": control, "espera": "Este atajo es fijo"}
            for control in ATAJOS_FIJOS
        ],
    },
    {
        "nombre": "preferencias_voces",
        "menu": "Herramientas > Preferencias",
        "titulo": "Preferencias",
        "primero": "Motor de voz:",
        "pagina": "Voces",
        "paginas": PAGINAS_PREFERENCIAS,
    },
    {
        "nombre": "preferencias_lectura",
        "menu": "Herramientas > Preferencias",
        "titulo": "Preferencias",
        "primero": "Nombre y mensaje",
        "pagina": "Lectura",
        "paginas": PAGINAS_PREFERENCIAS,
    },
    {
        "nombre": "preferencias_cola_de_lectura",
        "menu": "Herramientas > Preferencias",
        "titulo": "Preferencias",
        "primero": "Descartar los más antiguos si se acumulan",
        "pagina": "Cola de lectura",
        "paginas": PAGINAS_PREFERENCIAS,
    },
    {
        "nombre": "preferencias_eventos_del_directo",
        "menu": "Herramientas > Preferencias",
        "titulo": "Preferencias",
        "primero": "Super Chats y regalos:",
        "pagina": "Eventos del directo",
        "paginas": PAGINAS_PREFERENCIAS,
    },
    {
        "nombre": "preferencias_filtros",
        "menu": "Herramientas > Preferencias",
        "titulo": "Preferencias",
        "primero": "Palabras silenciadas (separadas por comas):",
        "pagina": "Filtros",
        "paginas": PAGINAS_PREFERENCIAS,
    },
    {
        "nombre": "preferencias_estado_f2",
        "menu": "Herramientas > Preferencias",
        "titulo": "Preferencias",
        "primero": "Estado de conexión y tipo",
        "pagina": "Estado (F2)",
        "paginas": PAGINAS_PREFERENCIAS,
    },
    {
        "nombre": "preferencias_conexion",
        "menu": "Herramientas > Preferencias",
        "titulo": "Preferencias",
        "primero": "Reconectar automáticamente",
        "pagina": "Conexión",
        "paginas": PAGINAS_PREFERENCIAS,
    },
    {
        "nombre": "preferencias_youtube",
        "menu": "Herramientas > Preferencias",
        "titulo": "Preferencias",
        "primero": "Clave de API:",
        "pagina": "YouTube",
        "paginas": PAGINAS_PREFERENCIAS,
        "acciones": [
            {"control": "Cerrar sesión (no hay sesión iniciada)",
             "espera": "No hay sesión iniciada"},
        ],
    },
    {
        "nombre": "preferencias_reproductor",
        "menu": "Herramientas > Preferencias",
        "titulo": "Preferencias",
        "primero": "Reproducir audio automáticamente al conectar",
        "pagina": "Reproductor",
        "paginas": PAGINAS_PREFERENCIAS,
    },
    {
        "nombre": "preferencias_musica",
        "menu": "Herramientas > Preferencias",
        "titulo": "Preferencias",
        "primero": "Carpeta de música",
        "pagina": "Música",
        "paginas": PAGINAS_PREFERENCIAS,
    },
    {
        "nombre": "preferencias_descargas",
        "menu": "Herramientas > Preferencias",
        "titulo": "Preferencias",
        "primero": "Carpeta de descargas",
        "pagina": "Descargas",
        "paginas": PAGINAS_PREFERENCIAS,
    },
    {
        "nombre": "preferencias_inteligencia_artificial",
        "menu": "Herramientas > Preferencias",
        "titulo": "Preferencias",
        "primero": "Proveedor:",
        "pagina": "Inteligencia artificial",
        "paginas": PAGINAS_PREFERENCIAS,
    },
    {
        "nombre": "preferencias_obs",
        "menu": "Herramientas > Preferencias",
        "titulo": "Preferencias",
        "primero": "Avisar si OBS se sobrecarga",
        "pagina": "OBS",
        "paginas": PAGINAS_PREFERENCIAS,
    },
    {
        "nombre": "preferencias_camara",
        "menu": "Herramientas > Preferencias",
        "titulo": "Preferencias",
        "primero": "Avisar si el rostro queda fuera del encuadre",
        "pagina": "Cámara",
        "paginas": PAGINAS_PREFERENCIAS,
    },
)

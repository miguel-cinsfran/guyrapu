# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué módulos de interfaz no llevan escena del banco y por qué."""

from __future__ import annotations

# Módulos que dibujan interfaz sin escena a propósito: cada uno lleva su
# motivo como valor y no cuenta como huérfano en `superficies_sin_escenario()`.
SIN_ESCENARIO: dict[str, str] = {
    "acomodo_principal.py": (
        "pieza de acomodo de la ventana principal; la recorren los escenarios "
        "que abren la ventana."),
    "reproductor_alternadores.py": (
        "arma y enlaza los botones que cambian lo que se ve en el reproductor; "
        "no abre ventana y lo recorren la principal y las pruebas del "
        "reproductor."),
    "boton_mando.py": (
        "botón redondo común de la banda de música y de la fila de voz de la "
        "columna; no abre ventana propia y lo recorren esas ventanas."),
    "boton_motivo.py": (
        "rotula un botón con su motivo; lo recorren las pruebas de los "
        "paneles que lo usan."),
    "botonera.py": (
        "pieza de armado de la fila de botones; la recorren los escenarios "
        "de las páginas que la usan."),
    "formulario.py": (
        "pieza de armado de los cuadros; no abre ventana y la recorren los "
        "escenarios de los cuadros que la usan."),
    "cuadro_edicion.py": (
        "pieza común de los cuadros que editan algo; no abre ventana y la "
        "recorren las pruebas y los escenarios de los cuadros que la usan."),
    "texto_partido.py": (
        "parte el texto de un rótulo al ancho; no abre ventana y lo recorren "
        "las ventanas que lo usan."),
    "explicacion.py": (
        "pieza que pone la explicación debajo de un control; no abre ventana "
        "y la recorren las páginas de Preferencias que la usan."),
    "texto_a_medida.py": (
        "mide los renglones de un cuadro de solo lectura; no abre ventana y "
        "lo recorren las ventanas y pruebas que lo usan."),
    "pedir_texto.py": (
        "cuadro común para pedir un texto; lo cubren sus pruebas con wx y la "
        "galería."),
    "elegir_de_lista.py": (
        "cuadro común para elegir de una lista; lo cubren sus pruebas con wx "
        "y la galería."),
    "gui_al_abrir.py": (
        "programa las revisiones de arranque; no abre ventana propia y lo "
        "cubren las pruebas de la apertura."),
    "preparar_ventana.py": (
        "la ventana de primeros pasos la cubren las pruebas con wx y la "
        "galería; el banco no la ve porque deja preparacion en hecha."),
    "preparar_paso.py": (
        "base de los pasos del Asistente de configuración inicial; no abre "
        "ventana propia y la recorren las pruebas con wx y la galería."),
    "preparar_cuentas.py": (
        "paso del Asistente de configuración inicial; lo cubren las pruebas "
        "con wx y la galería."),
    "preparar_voz.py": (
        "paso del Asistente de configuración inicial; lo cubren las pruebas "
        "con wx y la galería."),
    "preparar_voz_natural.py": (
        "oferta de la voz natural del paso Voz; no abre ventana propia y la "
        "cubren las pruebas con wx y la galería."),
    "preparar_lectura.py": (
        "paso del Asistente de configuración inicial; lo cubren las pruebas "
        "con wx y la galería."),
    "preparar_descripciones.py": (
        "paso del Asistente de configuración inicial; lo cubren las pruebas "
        "con wx y la galería."),
    "prueba_clave_ia.py": (
        "comprobación de la clave de IA compartida por Preferencias y el "
        "asistente; no abre ventana propia y la recorren sus pruebas."),
    "prueba_microfono_windows.py": (
        "prueba del micrófono del paso Cámara y micrófono; no abre ventana "
        "propia y la recorren las pruebas del asistente y la galería."),
    "preparar_aspecto.py": (
        "paso del Asistente de configuración inicial; lo cubren las pruebas "
        "con wx y la galería."),
    "preparar_chat_video.py": (
        "paso del Asistente de configuración inicial; lo cubren las pruebas "
        "con wx y la galería."),
    "preparar_obs.py": (
        "paso del Asistente de configuración inicial; lo cubren las pruebas "
        "con wx y la galería."),
    "preparar_equipo.py": (
        "paso del Asistente de configuración inicial; lo cubren las pruebas "
        "con wx y la galería."),
    "agregar_equipo.py": (
        "agrega a OBS el micrófono y la cámara al terminar el asistente; no "
        "abre ventana propia y lo cubren las pruebas del asistente."),
    "preparar_ia.py": (
        "paso del Asistente de configuración inicial; lo cubren las pruebas "
        "con wx y la galería."),
    "preparar_uso.py": (
        "paso del Asistente de configuración inicial; lo cubren las pruebas "
        "con wx y la galería."),
    "usos_de_perfiles.py": (
        "arma las casillas de usos de los perfiles de OBS; lo recorren las "
        "pruebas con wx y los cuadros que lo usan."),
    "preparar_final.py": (
        "paso del Asistente de configuración inicial; lo cubren las pruebas "
        "con wx y la galería."),
    "voces_filas.py": (
        "pieza de armado de las filas de Administrar voces; no abre ventana "
        "y la recorre el escenario de esa ventana."),
    "usar_voz.py": (
        "resuelve y usa la voz de una fila de Administrar voces; no abre "
        "ventana propia y lo cubren las pruebas de esa ventana."),
    "voces_naturales.py": (
        "recorrido de instalar y eliminar las voces naturales de Windows; no "
        "abre ventana propia y lo cubren las pruebas de Administrar voces."),
    "voces_cambiadas.py": (
        "avisa a la lectura que cambiaron las voces de Windows; no abre "
        "ventana propia y lo cubren las pruebas de Administrar voces."),
    "voces_acomodo.py": (
        "pieza de armado de las dos columnas de Administrar voces; no abre "
        "ventana y la recorre el escenario de esa ventana."),
    "fila_voces.py": (
        "arma la fila dibujada de motores y voces; no abre ventana propia y "
        "la recorren las pruebas con wx."),
    "pagina_de_lista.py": (
        "pieza de armado del rótulo, la lista y los botones; no abre ventana "
        "y la recorren los escenarios de las páginas que la usan."),
    "panel_de_lista.py": (
        "pieza de armado de una página con lista, botones y foco; no abre "
        "ventana y la recorren los escenarios de las páginas que la usan."),
    "panel_de_coleccion.py": (
        "pieza de las acciones comunes de una colección guardada; no abre "
        "ventana y la recorren los escenarios de las páginas que la usan."),
    "deslizador.py": (
        "pieza de armado de los deslizadores; no abre ventana y la recorren "
        "los escenarios de las ventanas que la usan."),
    "desplegable.py": (
        "pieza de armado de los desplegables; no abre ventana y la recorren "
        "las pruebas y los escenarios de las ventanas que los usan."),
    "seccion_contenido.py": (
        "pieza de armado de la sección Contenido; no abre ventana y la "
        "recorren los escenarios de los cuadros que la usan."),
    "ajuste_tono.py": "comando del menú Voz que ajusta el tono; no abre ventana.",
    "gui_vigilancia_obs.py": (
        "decide qué vigilancias de OBS corren según la configuración; lo usa "
        "la ventana principal y no abre una propia."),
    "fila_chat.py": (
        "arma la fila dibujada del chat; no abre ventana propia y la "
        "recorren las pruebas con wx."),
    "fila_grabacion.py": (
        "arma la fila dibujada de grabaciones y clips; no abre ventana "
        "propia y la recorren las pruebas con wx."),
    "fila_historial.py": (
        "arma la fila dibujada del historial; no abre ventana propia y la "
        "recorren las pruebas con wx."),
    "fila_interaccion.py": (
        "arma la fila dibujada de las listas de Interacción; no abre ventana "
        "propia y la recorren las pruebas con wx."),
    "fila_obs.py": (
        "arma la fila dibujada de las listas del Panel de OBS; no abre "
        "ventana propia y la recorren las pruebas con wx."),
    "fila_musica.py": (
        "arma la fila dibujada de canciones y cola; no abre ventana propia y "
        "la recorren las pruebas con wx."),
    "fila_restream.py": (
        "arma la fila dibujada de las listas de Restream; no abre ventana "
        "propia y la recorren las pruebas con wx."),
    "fila_del_mouse.py": (
        "decide qué fila está debajo del mouse y la elige; no abre ventana y "
        "lo recorren las listas y las pruebas con wx."),
    "lista_acciones.py": (
        "da teclas y menú a una lista; la recorren los escenarios de las "
        "ventanas que la usen."),
    "lista_ctrl.py": (
        "traduce a un wx.ListCtrl lo que pide la pieza de listas; la "
        "recorren los escenarios de las ventanas que la usen."),
    "columnas.py": (
        "reparte el ancho entre las columnas de una lista; no abre ventana y "
        "la recorren las pruebas y los escenarios de las ventanas que la usen."),
    "menu_lista.py": (
        "arma el menú contextual y los submenús de la pieza de listas; lo "
        "recorren los escenarios de las ventanas que la usen."),
    "probar_aviso.py": (
        "es el comando Probar de las páginas de estilos y mensajes "
        "automáticos; no abre ventana propia."),
    "operaciones_obs.py": "opera sobre OBS en un hilo para las ventanas; no abre una propia.",
    "orden_de_obs.py": (
        "ejecuta una orden contra OBS en un hilo para los comandos del menú; "
        "no abre una ventana propia."),
    "grupo_de_atajos.py": (
        "registra los atajos globales de un grupo; no abre una ventana "
        "propia."),
    "comandos_grabacion.py": "comandos del menú OBS que actúan sobre OBS; no abren ventana.",
    "comandos_clips.py": "comanda el búfer de clips del menú OBS; no abre ventana.",
    "diseno_atajo.py": (
        "comando del menú OBS que vuelve a aplicar el último diseño; no abre "
        "ventana propia."),
    "comandos_en_vivo.py": (
        "atiende los comandos del chat y no abre ventana propia."),
    "disparadores_en_vivo.py": (
        "atiende los disparadores del chat y no abre ventana propia."),
    "metas_en_vivo.py": (
        "atiende las metas del chat y no abre ventana propia."),
    "encuesta_en_vivo.py": (
        "atiende la encuesta abierta de la sesión y no abre ventana propia."),
    "preguntas_en_vivo.py": (
        "atiende las preguntas del público y no abre ventana propia."),
    "comando_cerrar_obs.py": (
        "comando del menú OBS y del panel que cierra OBS; no abre ventana."),
    "comando_directo.py": (
        "comando del botón y del panel que transmite y finaliza el directo; "
        "no abre ventana propia."),
    "cortina_captura.py": (
        "ofrece cambiar el método de captura antes de transmitir; el cuadro "
        "lo cubren las pruebas con wx y el carril de NVDA, y no abre una "
        "ventana propia."),
    "abrir_ventanas.py": (
        "comandos del menú que solo abren una ventana; la escena es la de "
        "cada una."),
    "comando_en_directo.py": (
        "comandos del menú Interacción que actúan sobre la cola del vídeo; "
        "no abren ventana propia."),
    "interaccion_atajos.py": (
        "registra los atajos globales de lo que sale en el vídeo; no abre "
        "ventana propia."),
    "botonera_atajos.py": (
        "registra los atajos globales de los disparadores; no abre ventana "
        "propia."),
    "restream_perfil.py": (
        "El banco no tiene cuenta ni canales; el diálogo lo cubren las pruebas "
        "con wx."),
    "restream_dialogos_destino.py": (
        "El banco no tiene cuenta ni canales; los cuadros los cubren las "
        "pruebas con wx."),
    "agregar_camara.py": (
        "El banco no tiene cámara de Windows; el flujo lo cubren las pruebas "
        "con wx y la prueba contra OBS real."),
    "confirmar.py": "Envuelve los cuadros nativos de Windows; no abre una ventana propia.",
    "cuadro_mensaje.py": (
        "es el cuadro de mensaje propio; lo cubren las pruebas con wx y la "
        "galería, y no abre una ventana propia en el banco."),
    "paquetes_ventana.py": (
        "pide el archivo de un paquete y avisa si no se pudo escribir o leer; "
        "no abre una ventana propia y la recorren las páginas que lo usan."),
    "tecla_escape.py": "Atiende teclas y no abre ventana propia.",
    "ventana_independiente.py": (
        "pieza común de las ventanas que viven aparte de la principal; no "
        "abre una ventana propia y la recorren sus pruebas y las ventanas que "
        "la usan."),
    "recordar_lugar.py": (
        "pieza común que devuelve cada ventana a su lugar y tamaño; no abre "
        "una ventana propia y la recorren sus pruebas y las ventanas que la "
        "usan."),
    "mensaje_automatico_cuadro.py": (
        "el cuadro lo cubren las pruebas con wx; el banco audita la "
        "ventana que lo abre."),
    "estilo_cuadro.py": (
        "el cuadro lo cubren las pruebas con wx; el banco audita la "
        "ventana que lo abre."),
    "estilo_tipos_cuadro.py": (
        "el cuadro lo cubren las pruebas con wx; el banco audita la "
        "ventana que lo abre."),
    "estilo_opciones.py": (
        "arma los desplegables de un estilo; los recorren las pruebas y el "
        "escenario de la ventana que los usa."),
    "comando_cuadro.py": (
        "el cuadro lo cubren las pruebas con wx; el banco audita la "
        "ventana que lo abre."),
    "encuesta_cuadro.py": (
        "el cuadro lo cubren las pruebas con wx; el banco audita la "
        "ventana que lo abre."),
    "disparador_cuadro.py": (
        "el cuadro lo cubren las pruebas con wx; el banco audita la "
        "ventana que lo abre."),
    "meta_cuadro.py": (
        "el cuadro lo cubren las pruebas con wx; el banco audita la "
        "ventana que lo abre."),
    "medio_cuadro.py": (
        "el cuadro lo cubren las pruebas con wx; el banco audita la "
        "ventana que lo abre."),
    "medio_descripcion_ia.py": (
        "lo cubren las pruebas con wx y usa la espera común; no abre una "
        "ventana propia."),
    "menu_habilitado.py": "Prende y apaga elementos de menú y no abre ventana propia.",
    "menu_iconos.py": (
        "pone el icono de un comando de la barra; lo recorren los escenarios "
        "de los menús."),
    "ayuda_manual.py": (
        "Atiende F1 y arma la página de redirección; no abre ventana propia."),
    "icono_app.py": (
        "pone el icono de la ventana principal; no abre una ventana propia."),
    "ia_avisos_espera.py": (
        "anuncia y suena la espera de la IA en la ventana que lo usa; no abre "
        "ventana propia."),
    "ia_guardar_conversacion.py": (
        "Guarda la conversación con el cuadro de guardar de Windows; no abre "
        "ventana propia."),
    "aviso_importante.py": "Envuelve los cuadros de aviso de Windows; no abre una ventana propia.",
    "espera_sonora.py": "Suena la espera de otra ventana y no abre ventana propia.",
    "temporizador.py": (
        "pieza de temporizadores de ventana que se frenan al destruirse; no "
        "abre ventana y la recorren sus pruebas con wx y las ventanas que la "
        "usan."),
    "rotulos_accesibles.py": (
        "anota el nombre accesible de los rótulos de campo; no abre ventana "
        "y la recorren las pruebas con wx y las ventanas que la usan."),
    "estado_relevo.py": "Guarda el estado del relevo en curso; no abre una ventana propia.",
    "fotograma_video.py": (
        "Captura el fotograma del reproductor para la IA; no abre ventana propia."),
    "ia_captura_video.py": (
        "Suma el fotograma del reproductor a las capturas de la IA; no abre "
        "ventana propia."),
    "sonda_foco_listas.py": (
        "es una sonda de diagnóstico del foco de las listas; abre su propia "
        "ventana de prueba y no tiene escena en el banco."),
    "preferencias_buscar.py": (
        "cuadro de búsqueda de opciones de Preferencias; lo cubren sus "
        "pruebas con wx y la galería."),
    "avisos_ventana.py": (
        "ventana de avisos recientes; la cubren sus pruebas con wx y la "
        "galería."),
    "buscar_ventana.py": (
        "panel de búsqueda general; lo cubren sus pruebas con wx y la "
        "galería."),
    "buscar_dibujo.py": (
        "dibujo del panel de búsqueda general; lo cubren sus pruebas con wx "
        "y la galería."),
    "buscar_medidas.py": (
        "colocación y medidas del panel de búsqueda general; lo cubren sus "
        "pruebas con wx y la galería."),
    "riel_secciones.py": (
        "tabla de secciones de la columna; la cubren las pruebas del riel."),
}

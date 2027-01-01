# Novedades de Guyrapu

## 3.0.0 beta 12, sin publicar

Guyrapu tiene un aspecto nuevo en todas sus ventanas y un asistente que deja todo listo la primera vez. También escribe en el chat de TikTok e instala OBS.

### Novedades

#### Primeros pasos

- El *Asistente de configuración inicial* se abre la primera vez y prepara la voz, la lectura, las cuentas y OBS. Cada paso se puede omitir, y está también en *Ayuda*.
- El camino *Recomendada* deja que Guyrapu elija casi todo, y *Paso a paso* pregunta cada cosa.
- El asistente instala con un botón la voz natural recomendada para el equipo, lee un mensaje de ejemplo y prueba el micrófono.
- *Instalar OBS…*, en el menú *OBS*, descarga OBS, lo instala y lo deja configurado para transmitir.
- El resumen final dice qué falta, con un botón que lleva a resolverlo, y las teclas para empezar.

#### Aspecto

- Todas las ventanas estrenan aspecto, con una letra pensada para baja visión. El modo claro u oscuro sigue al de Windows.
- Una columna en la ventana principal reúne los botones de las demás ventanas y los de la voz. Es una sola parada de `Tab` y se recorre con las flechas.
- Los avisos que solo decía el lector de pantalla se ven también unos segundos en la ventana. Se desactivan en *Preferencias*, categoría *General*.
- El vídeo del directo se muestra u oculta con un botón. En una instalación nueva viene a la vista si no hay un lector de pantalla abierto.
- Mientras espera la respuesta de un directo, la ventana principal dice «Conectando».
- Las ventanas recuerdan su tamaño y su lugar.

#### Guy

- Guy, un pájaro campana, vive en la columna y es también el icono de Guyrapu. Muestra cómo va el directo y reacciona a regalos, seguidores y metas.
- Nunca suena por su cuenta mientras se transmite o se graba. La categoría *Guy* de *Preferencias* decide si se ve, cómo se mueve y cómo suena.

#### Buscar y moverse

- *Buscar en Guyrapu*, con `Ctrl+Mayús+B`, encuentra cualquier comando u opción con unas pocas letras y dice su atajo.
- *Buscar una opción…*, con `Ctrl+F`, hace lo mismo dentro de *Preferencias*.
- *Avisos recientes*, con `Ctrl+Mayús+N`, guarda los últimos avisos para volver a leerlos o copiarlos.
- `F6` llega también a la columna y, en *Música*, pasa entre las colecciones, las canciones, la cola y los botones.
- *Música* y el *Panel de OBS* pueden quedar abiertos mientras se usa la ventana principal. Se cambia de una ventana a otra con `Alt+Tab`.

#### Chat

- El cuadro *Mensaje* también escribe en los directos de TikTok. La sesión se inicia una sola vez, en la categoría *TikTok* de *Preferencias*.
- Con YouTube y TikTok conectados, *Enviar a* elige una red o todas.
- *Responder a*, en el menú de cada mensaje, escribe la mención y elige la red de esa persona.
- La voz lee los pagos con el nombre de la moneda, como «20000 guaraníes».

#### Chat en el vídeo

- El público puede ver el chat con tres diseños: *Tarjetas*, *Subtítulos* y *Burbujas*. Cada uno trae una descripción de cómo se ve, y el cambio llega a OBS al momento.
- Los diseños propios se eligen en la misma lista de *Preferencias*, categoría *OBS*.
- En una instalación nueva, el estilo de los avisos combina con el diseño del chat.
- Las encuestas se ven con una opción por renglón, una barra con los votos de cada una y cómo se vota. Las metas llevan también su barra.

#### OBS

- El *Panel de OBS* empieza por decir si se transmite, a dónde y desde cuándo, con la escena, el micrófono y la grabación.
- La pestaña *Transmisión* explica para qué sirve cada botón.
- Un medidor muestra el sonido del micrófono, y un aviso escrito aparece si pasan cinco segundos en silencio.
- La lista *Estado* pone primero lo que pide atención, como el poco espacio para grabar.
- Si OBS no tiene micrófono, *Elegir micrófono…* ofrece agregar el de Windows.

#### Música

- La ventana *Música* muestra qué canción suena y por dónde va, con botones para pausar, cambiar de canción, repetir, mezclar y ajustar el volumen.

#### Voces

- Las voces naturales de Windows (Dalia, Jorge, Elvira y Álvaro) se instalan desde *Administrar voces*, en Windows 10 y 11.
- *Usar esta voz* deja la voz elegida como voz principal, también al terminar de instalarla.

#### Aplicaciones de IA

Una aplicación de IA del equipo puede hacer más cosas, y se conecta con un botón en Claude Code, Codex, opencode, Claude Desktop y Cursor:

- Saber qué pasa en la sesión y manejar la música.
- Crear, cambiar y eliminar comandos, alertas, mensajes automáticos, encuestas y metas.
- Iniciar y cerrar una encuesta, y leer los votos.
- Mirar, crear y probar diseños del chat en el vídeo, y describir cómo se ven.
- Desactivar sonidos y elegir qué dice `F2`.

### Cambios

- La barra de menús está escondida y aparece con `Alt`. La opción *Mostrar siempre la barra de menús*, en *Preferencias*, categoría *Interfaz*, la deja fija.
- El menú *Ver* se llama *Navegar* y solo lleva de una parte a otra de la ventana. Los atajos no cambian.
- Los anuncios pasaron al menú *Voz*, *Describir escena de OBS* al menú *OBS* y *Avisos recientes* a *Herramientas*. La inteligencia artificial tiene su propio menú.
- *Probar equipo…* y *Probar conexión…* están en la pestaña *Transmisión* del *Panel de OBS*.
- En el *Administrador de descargas*, *Agregar a la cola* se llama *Descargar*, con el formato y la calidad al lado.
- Cada página de *Interacción* muestra cinco botones como mucho. Los demás comandos están en *Más acciones* y en el menú de la tecla Aplicaciones.
- Los menús de las listas muestran solo lo que sirve para el elemento elegido, con *Eliminar* siempre al final.
- En *Música*, `Alt+S` lleva a *Colecciones*.
- Las categorías de *Preferencias* están agrupadas por tema, y la ventana no cambia de tamaño al pasar de una a otra.
- Guyrapu solo instala actualizaciones firmadas por su autor y nunca vuelve a una versión anterior.
- El manual trae un índice y también se lee en modo oscuro.
- La aplicación y sus ventanas se abren más rápido, y gasta menos procesador en reposo.

### Arreglos

- Si un mensaje no se puede enviar, el texto vuelve al cuadro. Si TikTok lo acepta pero no lo muestra, Guyrapu avisa.
- El chat de un directo de TikTok con restricción de edad, o recién empezado, se lee desde el primer momento.
- Con un directo conectado, el enlace está en el recorrido con `Tab` para leerlo o copiarlo.
- Con un tema de contraste de Windows se leen todos los textos y los botones.
- El menú que abre la tecla Aplicaciones aparece junto a la fila elegida.
- El botón *Guardar* de *Preferencias* guarda también las claves de YouTube y de inteligencia artificial recién escritas.
- Los mensajes que solo tienen emojis se ven en la lista del chat.
- Si Windows bloquea la cámara o el micrófono, Guyrapu lo dice y explica dónde permitirlo.
- Un nombre que no sirve se avisa sin cerrar el cuadro ni perder lo escrito.
- Un pedido a OBS no interrumpe otro que todavía no terminó.
- Al cambiar el nombre de un medio, los comandos, alertas y metas que lo usan lo conservan. Al eliminarlo, Guyrapu dice cuántos lo usan.
- Las canciones de una lista de YouTube pasan de una a otra sin silencio en el medio.
- Guyrapu avisa antes de descargar una voz de Phonon que el procesador no admite.
- Al abrir un cuadro, el lector de pantalla empieza por el primer campo, sin leer antes todos los rótulos.
- En *Restream*, `Mayús+F10` abre una sola vez el menú de un destino o de un evento.

## 3.0.0 beta 11, diciembre de 2026

Una aplicación de IA del equipo puede consultar y manejar Guyrapu. Los diseños de OBS admiten un fondo, se pueden agregar páginas web y capturar la ventana activa, y *Informar de un problema…* arma un informe para GitHub.

### Novedades

#### Aplicaciones de IA

Una aplicación de IA del equipo, como Claude Code, puede manejar Guyrapu desde la categoría *Aplicaciones de IA* de *Preferencias*. Estas son las acciones que ofrece:

- Leer el estado de la aplicación y el manual.
- Ver, describir y mirar en imagen las escenas de OBS, con descripción de la IA de Guyrapu si no puede ver imágenes.
- Crear, duplicar, cambiar de nombre y eliminar escenas, y agregar, retirar y transformar fuentes, además de cambiar lo que capturan.
- Aplicar diseños y disposiciones guardadas, con deshacer.
- Manejar el audio, el micrófono, la monitorización, la cámara y su fondo virtual.
- Cambiar los ajustes de un perfil de OBS y los de Guyrapu: voces, eventos, lectura, cola, música, directo, descargas, IA, cámara y clips.
- Armar un informe de un problema.
- Al preguntarle qué puede hacer con Guyrapu, la aplicación de IA contesta en pocas frases con lo que dice el manual.

Las fuentes nuevas en una escena al aire entran ocultas hasta comprobar qué muestran, y la casilla *Agregar fuentes y cambiar lo que capturan mientras transmites* decide si puede cambiar lo que capturan. La aplicación de IA nunca toca la clave de transmisión. El aviso de cada cambio nombra la aplicación que lo hizo, y se elige avisar con sonido y texto, solo con sonido o no avisar.

#### OBS

- *Página web…* figura en *Agregar fuente…*.
- El fondo de un diseño admite imagen, vídeo o una fuente que cubre el vídeo detrás de lo demás.
- La casilla *Captura de ventana que sigue la ventana activa* muestra la aplicación que se está usando o la pantalla completa.
- `Ctrl+Alt+Mayús+D` vuelve a aplicar el último diseño, y *Mantener diseño de la escena al aire* devuelve a su lugar lo que se mueve en la escena al aire.
- *Guardar disposición…* y *Fondo de la cámara* están en la pestaña *Escena*.
- El estado del directo dice qué parte de los fotogramas del último minuto tuvo retraso.

#### Ayuda

- *Informar de un problema…* arma un informe sin datos personales ni lo que escribe el público, y lo abre en GitHub, lo copia o lo guarda.

#### Interacción

- En *Probar sin directo…*, `Ctrl+Mayús+F2` y *Describir cómo se ve* describen cómo quedó en el vídeo lo último que se mandó.

### Cambios

- *Estado (F2)* y *Eventos del directo* de *Preferencias* son listas que se recorren con las flechas.
- Las voces de Phonon tienen una entonación más variada.
- *Dividida en dos* deja las dos partes juntas en vertical, y en *Imagen en imagen* la cámara va en la esquina del juego.
- Con la captura que sigue la ventana activa, las capturas quedan siempre en el mismo lugar.
- Cualquier fuente de navegador que muestre el panel de Guyrapu cuenta como chat en el vídeo.
- Si otra aplicación mueve las fuentes, Guyrapu deja de mantener el diseño y lo avisa.
- Un valor de `config.ini` fuera de lo permitido se corrige al más cercano.
- El manual y estas novedades están reescritos, más cortos y con las opciones en tablas.
- La letra de las ventanas es más grande, del tamaño que usa Windows 11.
- Guyrapu se cierra enseguida: ya no espera unos segundos antes de cerrar.

### Arreglos

- Las voces de Phonon no hacen un chasquido al empezar cada mensaje y leen «$ 5» como «5 dólares».
- En *Sonidos*, marcar con `Espacio` después de buscar por la letra funciona.
- Al mover una fuente con las flechas se oye dónde quedó.
- El chat en franja, su tamaño y deshacer funcionan aunque el chat del vídeo tenga otro nombre.
- Cambiar el tamaño de una fuente con marco funciona.
- Un error pasajero de YouTube al mandar un mensaje automático ya no los desactiva: se vuelve a intentar en un minuto, y solo se desactivan si falla tres veces seguidas.

## 3.0.0 beta 10, noviembre de 2026

Avisos y pedidos de música.

### Novedades

- *Avisar al momento la primera entrada* anuncia al primero en TikTok aunque las entradas estén agrupadas.
- *Probar sin directo…* sin OBS avisa y ofrece *Abrir OBS* o *Continuar sin OBS*.
- Comando `!music`, alias `!musica`: pide un tema por enlace o nombre y lo suma a la cola. Se activa en *Comandos*.
- *Pedidos del público*: cuándo suenan (al final, antes que el resto o al momento) y límite por persona y total.
- No se repiten y contestan en el chat si no se agregan.
- Filtro *Comandos* del menú *Chat* para mensajes que piden comando.

### Arreglos

- Tras una interrupción de OBS, las alertas de más de un minuto no aparecen juntas.

## 3.0.0 beta 9, noviembre de 2026

Correcciones en Preferencias y Phonon.

### Arreglos

- *Preferencias*, página *Lectura*, ya no da error en la aplicación empaquetada.
- Equipo sin voces de Phonon: aviso del motivo y voz de Windows sin cerrarla.

## 3.0.0 beta 8, noviembre de 2026

Avisos, volumen y atenuación de música.

### Novedades

- Encuestas a diez segundos y metas a mitad y cerca del objetivo.
- Casilla para callar avisos en encuestas, metas y alertas. Las alertas dicen qué se mostró.
- Metas de me gusta de TikTok con su número y los me gusta previos.
- Volumen por medio y *Escuchar* con la igualación y volumen del directo.
- *Crear comando*, en *Medios*, con medio y nombre sugerido. Queda en *Comandos*.
- La música baja sola con voz o un medio, con casillas en *Preferencias*.

### Cambios

- Deslizadores de voces, música y medios más anchos.

## 3.0.0 beta 7, noviembre de 2026

Páginas nuevas y comandos con opciones.

### Novedades

- Comandos con palabra en cualquier parte, alias, permiso, esperas, atajo `Ctrl+Alt+Mayús` del 1 al 9 y *Solo con el atajo*.
- Medios de Medios en comandos y mensajes automáticos. Las alertas escriben en el chat.
- *Resultados* de *Probar sin directo* con respuesta por envío y motivo si no hay.
- Carpeta Medios con *Abrir carpeta*, imágenes, GIF, vídeos y sonidos. Los anteriores se mudan solos.
- `F1` y *Ayuda* abren el manual en la sección de cada página.
- Listas vacías dicen qué aparece y cómo agregar el primero.

### Cambios

- Páginas (*Comandos*, *Alertas*, *Mensajes automáticos*) y luego *Encuestas*, *Preguntas*, *Metas*, *Medios*, *Estilos* y *Palabras bloqueadas*.
- *Disparadores* pasa a *Alertas*. Lo de comandos, palabras o atajos queda en *Comandos*.
- *Contenido* común en comandos, alertas y mensajes: *Texto*, *Mostrar en*, *Medio*, *Segundos en pantalla* y *Estilo*.
- Cuadros de comandos y alertas en dos columnas y a 768 píxeles.

## 3.0.0 beta 6, noviembre de 2026

Interacción reúne la automatización del directo y nuevos motores de voz.

### Novedades

#### Interacción

- Ventana *Interacción* (`Ctrl+Mayús+A`): mensajes automáticos, comandos, encuestas, preguntas, alertas, metas, medios, estilos y palabras bloqueadas.
- Mensajes automáticos: destino chat, vídeo o ambos, duplicar, ordenar, escuchar, exportar, importar, animación en OBS y `F2`.
- Comandos contestan en vídeo y YouTube. `F2` con cuántos y cuál último. Pausa con `Ctrl+Alt+Mayús+C`.
- Lista de comandos del público editable, con `!commands` y `!comandos`.
- Encuestas: pregunta, opciones, duración y destino. Votos `!1` y `!2`. Cierre con `Ctrl+Alt+Mayús+E` o al tiempo.
- Preguntas con `!pregunta` o `!q`. Cola en *Preguntas*. Lectura con `Ctrl+Alt+Mayús+R`.
- Alertas por comandos, eventos, regalos de TikTok, palabras o emojis. Medio o tarjeta y atajo `Ctrl+Alt+Mayús`.
- Metas de me gusta, seguidores, miembros, regalos o Super Chats. Sonido, tarjeta y avance fijo.
- Medios: imágenes, GIF, vídeos y sonidos, descripción, duración, escucha previa, *Describir imagen* con IA y volumen general.
- Estilos de vídeo: crear, duplicar, exportar, importar, predeterminados por tipo y *Probar* con fuente y contraste.
- Palabras bloqueadas en nombres y textos de comandos. Textos casi todo símbolos ocultos.
- *Probar sin directo*: ensayo de mensajes, Super Chats y regalos y vista en OBS de respuestas.
- Atajos `Ctrl+Alt+Mayús`: pausar, omitir, vaciar vídeo, silenciar medios, modo pánico, mensajes automáticos y estado.

#### Chat

- *Buscar en el chat* y *Participación en el chat*: mensajes, regalos, Super Chats y resumen.
- *Traducir chat* con el idioma original al final.
- Super Chats y stickers de YouTube según su monto, con tres sonidos de regalos de TikTok.
- Comandos y votos con lectura propia. De fábrica, sin leerse.
- TikTok: nombres decorativos como texto normal, seguidor anunciado una vez y sin comentarios repetidos al reconectar.
- Aviso de descartados con la lista y `F10` para acelerar la voz.

#### Voces y sonidos

- Phonon y Piper como motores en *Preferencias, Voces*. Voz secundaria con otro motor, *Probar voz* con todos, idioma local y falla releída con Windows.
- Salida de audio del chat con Phonon o Piper. Menú *Voz* sin submenú.
- «Canción terminada» a «Fin de la cola de música». Casilla «Canción cambiada», desactivados en instalaciones nuevas.
- Esperas con sonido mientras duran y éxito o error al terminar. Distintas de desconectado.
- Más voces de Piper (Daniela, Claude, Sharvard femenina) con licencia y *Licencias de las voces*.
- *Administrar voces* como *Música*: motor, *Buscar voz* y lista, instalación en lote cancelable, calidad y edad de voces.

#### Panel de OBS y transmisión

- *Transmitir en directo* y *Finalizar directo* desde el panel como los botones. *Pausar grabación* avisa si no hay grabación.
- OBS lento o sin respuesta: aviso y el directo sigue. En el aire, avisos sin cuadro.
- YouTube perdido: aviso al cerrarse y finalización al volver, aunque la aplicación esté cerrada. *Copiar enlace del directo* copia ambos.
- Cortina de NVDA que dejaría negra una captura: aviso y método de Windows 10.
- *Grabaciones y clips*: sonido al final, búsqueda al teclear y doble pulsación. Escenas también.

#### Música

- Varias canciones con `Mayús`, `Ctrl+Espacio` o `Ctrl+A` para agregar o eliminar juntas. *Todas las canciones* con *Agregar todas*.
- Teclas multimedia con cola y panel de medios de Windows. Se desactiva en *Preferencias*.
- `F2` cambia el nombre de la lista, repetir un tema de YouTube es instantáneo y un tema que no abre pide enlace antes de omitirse.

#### Inteligencia artificial

- *Agregar captura* del fotograma del reproductor con OBS abierto o cerrado, `Ctrl+Mayús+F2` sin OBS y aviso en solo audio.
- `Ctrl+S` o el menú guardan la conversación en texto. `Ctrl+C` copia el mensaje.
- Cita literal de la imagen y respuestas más parejas entre consultas con los modelos.

#### Accesibilidad y listas

- Botones y listas con carga o espera siguen con `Tab` y dicen su estado en las ventanas.
- Menú contextual con la tecla de cada acción, no disponibles explicadas y `Mayús+F10` en comentarios.
- Campo del enlace con chat conectado: se lee con `Tab` y se cambia al desconectar.
- Listas con sonido al final y búsqueda al teclear: *Sonidos*, *Grabaciones y clips*, *Recientes*, IA e Historial.
- `F1` abre el manual en la sección. Atajos fijos de *Preferencias* sin cambio.
- Pruebas y resumen del asistente de perfiles se cierran con `Esc`.

### Cambios

- Cuadros de comandos, alertas, metas y mensajes automáticos con *Tipo:* y *Mostrar en:*.
- «Llenar el vídeo» pasa a «Estirar al vídeo».
- *Crear versión vertical*, *Probar equipo*, *Probar conexión*, *Abrir directo*, *Abrir página* y *Silenciar música* más cortos.
- Cuadro de igualar volumen con *No volver a preguntar* en vez de casilla.
- Cuadros más amplios, botones en fila y deslizadores más anchos.
- Reproductor que reconecta solo si se cae el proceso de vídeo y audio.
- Foco en el primer control útil al abrir historial, OBS, Restream o ajustes.
- NVDA dice el nombre de resultados y descargas del Administrador de descargas.
- Descarga parada dos minutos: error y *Reintentar*. Sin conexión, sin código.
- *Mostrar más*, *Cargar más* y *Recargar comentarios* con `Tab` y aviso cuando no hay más.

## 3.0.0 beta 5, noviembre de 2026

Los sonidos cambiaron y hay que volver a aprenderlos, por familias y con archivos de un tema propio.

### Novedades

- Avisos de OBS entre desconexión y reconexión, en el idioma de la aplicación.
- Más avisos con sonido: error, advertencia y fin o corte. Activar, desactivar, cambiar título, agregar destino de Restream y preparar YouTube.
- Página *Sonidos* con cada sonido, su familia y nombres en inglés traducidos.
- Tema propio sin sonido para evento nuevo usa el de su familia o predeterminado.
- Fin de la igualación de volumen: sonido y número de canciones.
- Al describir una fuente: si se ve y cómo ajustarla al vídeo.
- YouTube y TikTok a la vez: *Anunciar estado* y `F2` con espectadores de ambas.

### Cambios

- Sonidos por familias: lo que funciona bien suena igual en la aplicación y errores, advertencias, curso, activar, desactivar, desconexión o reconexión.
- Pestaña *Escena*: posición con palabras del cuadro de tamaño y posición, sin «cerca de», y primero oculta, tapada o fuera del vídeo.

### Arreglos

- *Panel de OBS*: ya no dice que una fuente ajustada con diseño queda fuera al entrar completa.
- Sin congelación con `Tab` esperando a OBS. Siempre se puede cerrar.
- Editar un perfil no activo no cambia el perfil de OBS ni lo deja cargando.
- Cambiar de perfil desde Guyrapu no deja a OBS esperando reinicio por frecuencia de audio distinta.
- Chat de YouTube o TikTok interrumpido: sonido de desconexión y reconexión al volver.
- Error reintentado por la aplicación: ya no suena a error.
- Modelos de IA actualizados: aviso si el modelo no responde o es de pago.

## 3.0.0 beta 4, noviembre de 2026

Avisos antes de transmitir y abrir OBS.

### Novedades

- Antes de transmitir a TikTok con perfil de OBS sin clave, Guyrapu avisa y dice dónde escribirla en *Ajustes*, *Emisión*.

### Arreglos

- *Mostrar OBS* ya no deja colgado Guyrapu si OBS no responde: avisa y ofrece esperar o *Cerrar OBS*.
- Los cuadros de error y aviso muestran los botones en el idioma de la aplicación.

## 3.0.0 beta 3, noviembre de 2026

OBS vertical, perfiles y pruebas del equipo.

### Novedades

#### Transmisión

- Perfil de Restream con orientación *Horizontal y vertical a la vez*: Vertical Canvas envía horizontal a YouTube y vertical al resto.
- Prepara el complemento, reabre OBS si hace falta y copia escenas verticales al lienzo. Sigue la escena elegida.
- Vertical interrumpido: aviso, horizontal sigue, reintento cada 30 segundos y aviso al volver.

#### Perfiles

- Pestaña *Perfiles*: listar, cambiar, crear, duplicar y eliminar.
- *Editar ajustes…*: vídeo, transmisión, grabación, audio y monitorización.
- *Usar para…*: horizontal, vertical o grabación, también en *Preferencias, OBS*. Cambia al transmitir o grabar y vuelve.
- *Preparar perfiles…*: tres, comprobación de ajustes y asignación sin tocar existentes.
- Lista: `Supr`, `Intro` y Aplicaciones. Perfil nuevo abre ajustes. Lista vacía indica cómo crear uno.

#### Pruebas

- *Probar el equipo…*: graba segundos, avisa pérdida de fotogramas y ofrece ajustes livianos. Con Vertical Canvas graba el lienzo vertical.
- Grabaciones de prueba borradas al terminar.
- *Probar la conexión…*: directo privado en YouTube que se borra solo, tasa de bits y oferta de guardarla.
- Al terminar un directo: fotogramas perdidos, causa y qué cambiar en el perfil.
- Pruebas y *Preparar perfiles…*: sonido de espera y error escrito si fallan.

#### Escenas

- *Crear la versión vertical*: copia la escena con diseño para el directo vertical. Al terminar vuelve la anterior.
- *Aplicar diseño…* al lienzo vertical: *Dividida en dos* apila fuentes y pone el chat en franja al fondo. *Automático*: la cámara ocupa su lugar.
- Reparto nuevo a la medida de la primera fuente.

#### Chat

- Perfil con YouTube y TikTok: *Chat que lee Guyrapu* lee los dos en una lista, con plataforma por fila.
- Chat de TikTok no perdido si empieza antes o tarda: espera tres minutos y dice la causa al agotarse.
- *Sonido propio de cada plataforma* elige cuándo suenan los mensajes de TikTok. *Anunciar qué plataforma tiene cada mensaje* lo dice la voz.
- Cada evento: *Voz principal sin sonido* o *Voz secundaria sin sonido*.

#### Música

- Editor de listas: *Canciones de la lista* (reproducir, eliminar, ordenar). *Todas las canciones* con marca. Sin repetir.
- *Grabaciones y clips*: *Abrir carpeta* y, si OBS convierte a MP4, la lista abre el MP4.

#### Otros

- *Cerrar OBS* en *OBS* y *General* del panel: cierre sin forzar, sin modo seguro y aviso si transmite o graba.
- Claves y sesiones cifradas con Windows: copiar la aplicación a otro equipo pide iniciar sesión otra vez.
- Gemini acepta claves «AQ.». La ventana principal aparece antes.
- Listas de Fuentes y audio con qué falta. Destinos, perfiles y eventos de Restream suenan al borde y buscan al teclear.
- Lista de perfiles de Restream: un botón por acción.
- *Preferencias* más rápido: cada categoría se prepara una vez.
- TikTok con Restream hacia otros destinos activos: confirmación con sonido propio, foco en *Cancelar* y perfil sugerido.

### Arreglos

- `Intro` funciona en *Recientes*, *Grabaciones y clips*, historial, IA, perfiles y eventos de Restream y escenas.
- Casillas con nombre propio con estado. Lista de perfiles de Restream nombra YouTube aunque haya otros destinos.
- Panel abierto durante el inicio de OBS se carga al abrirse. Acción fallida reactiva botones.
- Ya no cierra OBS al cambiar de perfil ni congela *Preferencias* al probar voz. Clave de IA con otro formato avisa y permite usarla.
- *Fuentes* ya no dice que captura nueva o fuente fuera del aire no muestra imagen.
- *Probar la conexión…* reintenta tras error de OBS y dice si sesión de YouTube caducó.
- Ya no dice que OBS no responde si está cerrado.
- Duración real al terminar aunque OBS informe cero. OBS cerrado mal se abre sin preguntar el modo seguro.

## 3.0.0 beta 2, noviembre de 2026

Primera versión Guyrapu: OBS, transmisión, descargas y chat.

### Novedades

#### OBS

- *General*: transmisión, grabación, escena y micrófono. `F1` abre el manual.
- *Escena*: fuentes con posición, espacio y visibilidad. *Agregar fuente…* captura ventana, cámara, imagen o chat.
- *Audio*: fuentes y filtros con *Silenciar*, *Probar nivel*, *Filtros…* y *Escuchar*.
- *Aplicar diseño…* reparte la escena. `Ctrl+F3` encuadre, `Ctrl+Mayús+F3` avisos del rostro, `Alt+F3` oculta cámara.
- Dos pulsaciones de `Ctrl+F3` guían con pitidos.

#### Restream

- *Transmitir a* con *TikTok*, *YouTube* y perfiles de Restream. El perfil activa canales, título y clave.
- Perfil con *YouTube, el canal de tu sesión de Google* crea el directo y Restream lo reenvía.
- *Chat que lee Guyrapu* elige YouTube o TikTok.
- Restream (`Ctrl+Mayús+R`) con *Cuenta*, *Destinos*, *Perfiles* y *Eventos*. *Eventos* con próximos, directo e historial.
- Restream sin señal de OBS, recuperada, débil o destino desconectado: aviso propio.

#### Grabaciones

- *Grabación* sin transmitir. *Grabaciones y clips* con clips y menú para abrir archivo o carpeta, copiar ruta o eliminar.
- *Grabar también al transmitir* graba en directo. *Guardar clip* (`Alt+Mayús+R`) guarda 30 o 60 segundos.
- Con *Permitir !clip en el chat*, cualquiera guarda un clip con `!clip`.

#### Chat

- TikTok: entradas en una fila y me gusta por persona en otra con cantidad.
- Encuestas al abrir y cerrar, metas al cumplirse y batallas al iniciar y terminar. `F2` dice cómo van.
- Cada evento elige modo en *Eventos del directo*. El chat en vídeo omite avisos.

#### Descargas

- *Música* con *Colecciones*, *Buscar*, *Canciones* y cola. *Igualar volumen de las canciones* deja parejas.
- *Administrador de descargas*: *Buscar en YouTube* y *Descargas*. `Intro` descarga y `Espacio` lo pone en música.
- Resultados con título, canal, duración, vistas y fecha. *Elegir formato…* con resoluciones.
- *Preferencias, Descargas*: carpeta, nombre de archivos y canal de yt-dlp.

### Cambios

- «YTChat TTS» pasa a Guyrapu y la aplicación es `Guyrapu.exe`.
- La 2.5.1 no ofrece esta beta: ZIP en carpeta nueva y copia `data` anterior.
- Accesos directos a `Guyrapu.exe` con su tecla. Fuente del chat a *Chat en el vídeo*.
- Idioma en *Preferencias, General*, al reiniciar.
- Sin conexión, *Recientes* (`Alt+S`) con diez últimos directos y vídeos.
- *Canal de actualización*: *Estable* o *Beta*, con novedades intermedias.
- *Mostrar avisos importantes en un cuadro de mensaje* con resultado.
- `F2` con cuota diaria y, dos veces seguidas, *Estado de la sesión*.

### Arreglos

- Vídeos de YouTube esperan a estar disponibles antes de abrirse, sin «Fin del vídeo».
- TikTok limitando consultas: aviso y espera medio minuto, sin tomarlo por directo ausente.
- Chat de TikTok no se vacía al reconectar.
- En *Descargas*, una en espera se lee «en cola» y usa formato y carpeta al agregarla.
- Directo interrumpido se reconecta sin interrumpir el reproductor, hasta tres veces en diez minutos.
- `F2` con singular: «1 regalo» y «1 Super Chat».

## 2.5.1, octubre de 2026

Arreglos de música y TikTok, y filtros nuevos para las canciones.

### Novedades

- La lista de canciones se filtra y ordena por título,
  artista, duración o recientes, y el buscador filtra
  por el comienzo de cada palabra en cualquier orden.
- Escribir varias letras seguidas lleva al elemento que empieza así en el
  historial, la IA, los mensajes automáticos y la música.

### Cambios

- En las listas propias, `Intro` marca y desmarca canciones, *Nueva lista* y
  *Editar lista* muestran las de la carpeta y avisa cuál falta.
- La aplicación pasa a la licencia GPL-3.0.
  Las versiones hasta la 2.5.0 siguen con MIT.

### Arreglos

- La música y el reproductor tienen volúmenes separados, la igualación sube
  las canciones flojas y el fundido no deja la anterior sonando.
- Si un directo de TikTok no se puede abrir,
  la aplicación lo avisa con sonido de error.

## 2.5.0, octubre de 2026

Pregunta a la IA qué se ve en la transmisión y
suma transiciones entre canciones.

### Novedades

- `Ctrl+Mayús+I` abre una ventana para preguntar a
  la IA qué se ve en la transmisión o una fuente de
  OBS, y `Ctrl+Mayús+F2` hace la consulta rápida.
- *Preferencias*, *Inteligencia artificial* elige proveedor y modelo y
  guarda la clave en el Administrador de credenciales, y el primer envío
  pide confirmación. Una captura negra no se envía.
- El fundido entre canciones omite el silencio,
  dura 6 segundos y se ajusta de 0 a 12.
- `Ctrl+Mayús` y un número leen los diez mensajes más recientes con lector
  de pantalla o la voz elegida.
- El micrófono dice qué dispositivo usa con
  `Alt+Mayús+M` y avisa si no recibe sonido.
- *Preferencias*, *Sonidos* permite silenciar cada sonido y un tono avisa si
  otra aplicación usa un atajo global.

### Cambios

- La igualación corrige la diferencia entre
  canciones y se mide con un botón.

### Arreglos

- El panel vuelve a OBS tras reiniciar la aplicación y la ventana
  *Transmisión* explica qué captura el directo, sin sonido.
- En TikTok el usuario admite mayúsculas, el chat
  espera al directo y el directo no se pausa.
- `F2` separa en TikTok los espectadores actuales y totales.

## 2.4.1, octubre de 2026

Arreglo de la actualización automática.

### Arreglos

- La actualización automática detecta enseguida el cierre de la versión
  anterior y sigue sin esperar ni mostrar el error.

## 2.4.0, octubre de 2026

Música mientras se transmite, sin otra aplicación.

### Novedades

- Los atajos de música usan `Ctrl+Alt`: `Espacio` reproduce y pausa,
  `Flechas` cambian canción o volumen, `T` dice qué suena, `M` silencia, `D`
  detiene, `A` alterna aleatorio y `R` repite.
- `Ctrl+Alt+Mayús+Flechas` adelanta y retrocede 10 segundos.
- Al capturar un atajo se avisa si `AltGr` escribe carácter y los atajos de
  música pueden funcionar en cualquier aplicación.
- La música usa la carpeta Música de Windows, con orden, repetición, volumen
  y salida en *Preferencias*, *Música*, y anuncia título, artista o nada.
- `Ctrl+Mayús+M` abre *Música* para buscar sin tildes, reproducir o encolar
  resultados y ir a una con `Intro`. Admite listas propias, .m3u8, enlaces
  de YouTube y reordenar con `Alt+Flechas`.
- La igualación mide cada canción y corrige el volumen
  al empezarla, con avance en *Música* y `F2`. Al
  abrir y pulsar *Reproducir* sigue la última cola.

### Cambios

- Conectar y desconectar pasan a `Alt+Mayús+C` y `Alt+Mayús+D`, la lista de
  mensajes a `Alt+Mayús+L` y el micrófono de OBS a `Alt+Mayús+M`.
- Marcar una incidencia pasa a `Alt+Mayús+I`, copiar el enlace a
  `Alt+Mayús+E` y el *Administrador de descargas* a `Ctrl+Mayús+D`. Las
  teclas se nombran en español y se conservan los atajos personalizados.

### Arreglos

- Una pérdida de conexión no cierra el directo: avisa,
  reintenta a los 1, 2, 5 y 10 segundos y, al volver,
  dice «Chat reconectado» sin repetir mensajes leídos.
- La ventana *Directo de YouTube* cabe en pantallas
  bajas, los campos de solo lectura se alcanzan con
  `Tab` y *Preferencias* muestra nombres enteros.

## 2.3.4, octubre de 2026

Arreglos de transmisión y chat con la red inestable.

### Arreglos

- Un aviso dice cuando OBS no da abasto y se desactiva con `Ctrl+Mayús+A`.
  Los avisos de red y reconexión siguen siempre.
- `Ctrl+Mayús+E` copia el enlace de un directo
  privado o para niños creado por la aplicación.
- El chat deja de reintentar un directo terminado y avisa
  una sola vez «El directo terminó. Chat desconectado».
  Si sigue en directo, agota los veinte intentos.

## 2.3.3, octubre de 2026

Arreglo del botón de detener el directo mientras OBS confirma.

### Arreglos

- Mientras *Detener* espera la confirmación de OBS, el botón dice
  *Deteniendo el directo*. Pulsarlo avisa que se espera a OBS y no inicia
  otra transmisión en ambas ventanas.

## 2.3.2, octubre de 2026

Arreglos para transmitir con la red inestable y una opción para que el
reproductor gaste menos recursos.

### Novedades

- La casilla *Reproducir solo el audio, sin imagen* de *Preferencias*,
  *Reproductor* evita decodificar imagen en YouTube y TikTok y libera la
  tarjeta de vídeo para OBS.

### Arreglos

- El botón *Detener* dice «Transmisión detenida» cuando
  OBS confirma. Si tarda más de tres segundos avisa que
  espera y a los noventa sugiere detener en OBS.
- Si YouTube no confirma el fin del directo, se reintenta cada quince
  segundos diez minutos y avisa al lograrlo o lo vuelve a intentar al abrir.
- La aplicación avisa cuando OBS pierde y recupera la conexión.
- Avisa cuando el equipo no da abasto con el porcentaje de fotogramas y
  sugiere cerrar aplicaciones.
- Cada tipo de aviso se repite como mucho una vez por minuto.

## 2.3.1, octubre de 2026

Arreglos del actualizador y una página *General* nueva en *Preferencias*.

### Novedades

- *Preferencias*, *General* es la primera página y reúne
  actualizaciones al iniciar, preguntar al salir, recordar
  el último enlace, sonido de inicio y carpeta de datos.
- *General* permite exportar e importar
  preferencias sin las claves de cuentas.
- *General* permite restablecerlas de fábrica y guarda copia previa.

### Arreglos

- La segunda actualización ya no falla. Para pasar de la 2.3.0 a la 2.3.1
  hay que borrar la carpeta `data\actualizacion\nueva`, y las siguientes no.
- La ventana de actualización se ve entera, crece con su contenido, pone los
  botones en una fila y se puede agrandar.

## 2.3.0, octubre de 2026

Más voces para leer el chat y más opciones al
crear un directo de YouTube desde la aplicación.

### Novedades

- *Preferencias*, *Voces* elige motor, voz, velocidad,
  volumen y tono, con *Probar voz* y aplicación inmediata
  al guardar. Hay voces de Windows, OneCore y ElevenLabs.
- Si ElevenLabs falla, la voz de Windows lee el mensaje y
  avisa una vez. Admite un límite por sesión y
  *Comprobar clave* informa voces y caracteres usados.
- Si hay una versión nueva, al iniciar se abre su ventana con novedades y
  botones *Descargar e instalar* y *Más tarde*.
- La ventana *Directo de YouTube* recuerda latencia, opción para niños,
  rebobinado, categoría, etiquetas, miniatura y lista de reproducción.

### Cambios

- La voz se guarda por nombre y la velocidad va de 0 a 100 con `F9` y `F10`.
- Guardar las preferencias es instantáneo, suena al pulsar *Guardar* y luego
  dice «Preferencias guardadas».
- Al terminar una actualización se abre el resultado cuando no hay directo
  ni ventana abierta y cada aviso tiene su propio sonido.

### Arreglos

- Si YouTube rechaza la miniatura, la categoría, las etiquetas o la lista,
  el directo se transmite igual y la aplicación dice por qué.

## 2.2.1, octubre de 2026

Arreglos para actualizar sin problemas y un
paquete de instalación más liviano.

### Cambios

- El paquete de instalación es más liviano y deja de incluir documentos de
  Google y una biblioteca sin uso.

### Arreglos

- OBS no bloquea las actualizaciones: usa sus propios archivos y el aviso de
  archivo en uso indica cerrar OBS antes de reintentar.
- Para pasar de la 2.2.0 a esta versión hay
  que cerrar OBS si se abrió desde la 2.2.0.

## 2.2.0, octubre de 2026

Iniciar y terminar un directo de YouTube o TikTok desde la aplicación, sin
OBS ni Restream, actualización propia, inicio de sesión con Google sin
credenciales y sonidos nuevos según quién escribe.

### Novedades

- El botón *Transmitir en directo* elige YouTube o TikTok, abre OBS sin
  mover el foco, lee una revisión y pasa a *Finalizar directo*.
- YouTube pide título, descripción y privacidad en una ventana, crea el
  directo y conecta el chat. TikTok transmite con el perfil TikTok de OBS.
- La ventana *Transmisión*, con `Ctrl+Mayús+T`, elige la ventana capturada y
  muestra lo que describe `Ctrl+F2`. `F2` dice el estado y cuánto va por
  detrás, con `Ctrl+Fin` para volver.
- Si otra fuente tapa el panel, se pone delante y dice cuál tapaba, y
  `Ctrl+Mayús+E` copia el enlace del directo.
- Todos los sonidos son grabaciones nuevas, distintas según quién escribe.
  En TikTok suenan según entra, sigue, comparte o envía cofre, los regalos
  por tamaño y los corazones cada tres segundos.
- `F3` dice el autor del último mensaje leído.

### Cambios

- Iniciar sesión con Google no exige credenciales propias: basta pulsar
  *Iniciar sesión* en *Preferencias*, *API y sesión* y pasar el aviso de
  aplicación no verificada.
- La aplicación se actualiza sola desde *Ayuda*, *Buscar actualizaciones* y
  vuelve a la anterior si la nueva no abre, conservando datos. Actualizar
  yt-dlp tiene ventana con progreso.

### Arreglos

- Un corte de internet no termina el directo de YouTube: OBS reconecta y
  avisa, y al finalizarlo se cierra en YouTube.
- La aplicación no se cierra sola al finalizar un directo y los mensajes
  automáticos solo van al directo propio.

## 2.1.0, octubre de 2026

Incluye panel de chat, escritura en el chat, composición de la
escena de OBS sin ver la pantalla, mejor reproductor,
descargas ordenadas y datos en carpeta propia.

### Novedades

- En *Transmisión* se compone la escena moviendo, cambiando tamaño,
  ocultando o bloqueando fuentes y oyendo qué la tapa, y el panel de chat va
  al directo en una página transparente.
- Desde *Transmisión* se transmiten y graban el directo y se pone la escena
  al aire, y `Ctrl+Mayús+M` silencia el micrófono.
- Se escribe en el chat y en los comentarios con su
  cuadro, botón *Enviar* y ventana propia, y `Intro`
  copia el mensaje y `Alt+Intro` abre la escritura.
- Los vídeos y directos con pistas separadas se reproducen y admiten avanzar
  y retroceder, y `Ctrl+Fin` vuelve al directo.
- La lectura puede decir primero el mensaje y luego
  el autor, y los nombres difíciles admiten alias.
- El historial de descargas tiene pestaña propia y el fin avisa con la
  ventana abierta o cerrada.

### Cambios

- En *Preferencias*, los atajos se capturan con botón de restablecer y se
  suman `Ctrl+Mayús+P`, `Ctrl+Mayús+H` y `Ctrl+Mayús+I`.
- La configuración, credenciales, historial, alias y
  mensajes automáticos se mudan a la carpeta data.

### Arreglos

- El reproductor responde al instante y no se congela en directos.
- El deslizador y `F2` dicen cuánto va por detrás
  del directo y retroceder no vuelve dos horas.
- `F2` dice espectadores y duración del directo.
- TikTok vuelve a conectar y un corte ya no agota los
  intentos de reconexión, y al reconectar a otro
  directo no llega nada del chat ni del vídeo anterior.
- Conectar es rápido y desconectar durante «Conectando» funciona.
- Las descargas corren de dos en dos con cola en orden y cancelar cierra las
  aplicaciones que descargan.

## 2.0.1, agosto de 2026

Versión de arreglos y mejoras pequeñas: las
funciones existentes molestan menos y avisan mejor.

### Novedades

- yt-dlp se actualiza desde *Herramientas*, *Actualizar yt-dlp*, verificando
  el archivo, y las descargas usan esa misma copia.

### Arreglos

- Los controles y atajos del reproductor funcionan siempre y, sin vídeo,
  dicen si no hay ninguno cargado o el reproductor no está disponible. Al
  reproducir avisa «Cargando vídeo».
- Si la red no responde, el vídeo no está disponible o se hicieron
  demasiadas consultas, la aplicación lo dice.
- En *Preferencias*, los atajos se agrupan y el
  lector anuncia a qué grupo pertenece cada botón.
- Los avisos también se leen por línea braille y se eliminó una entrada de
  menú que no llevaba a ninguna parte.
- Reconectar a otro directo sin desconectar ya
  no deja el chat leyéndose dos veces.

## 2.0.0, julio de 2026

Directos de TikTok fiables, historial de directos, búsqueda por letras,
segunda voz para eventos, `F2` configurable y mejor reproductor.

### Novedades

- Los directos de TikTok leen los comentarios con su autor, reproducen el
  vídeo y muestran espectadores en `F2`.
- El *Historial de directos*, en *Archivo*, guarda lo
  visto en pestañas de YouTube y TikTok y permite volver
  con `Intro` a un directo sin recordar el enlace.
- Escribir letras seguidas en el chat o los comentarios lleva al mensaje que
  empieza así, da la vuelta a la lista y avisa si no hay coincidencias.
- Los eventos pueden leerse con una segunda voz y `F2` se configura para
  elegir qué datos del directo anuncia.
- En *Preferencias*, *Atajos* se capturan pulsando botón y teclas y la
  aplicación comprueba que la combinación valga.

### Arreglos

- El chat es más fluido con el lector y YouTube se reconecta solo.

## 1.0.0, julio de 2026

Primera versión: lee el chat de YouTube Live y los comentarios, responde y
publica, reproduce vídeo, modera, envía al chat con la API oficial y lee
directos de TikTok con teclado, voz y braille.

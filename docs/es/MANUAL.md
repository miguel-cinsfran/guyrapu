# Guyrapu, manual de uso

Guyrapu lee en voz alta el chat de los directos de YouTube y TikTok, y
maneja OBS Studio y Restream desde el teclado. Está pensado para personas
ciegas o con baja visión que transmiten, y se prueba con NVDA.

Versión 3.0.0 beta 11 · Windows 10 y 11 · [Novedades](CHANGELOG.md)

## Instalación

Guyrapu se abre desde una carpeta, sin instalar nada ni pedir permisos de
administrador. Sirve para leer el chat de los directos y manejar OBS Studio y
Restream desde el teclado.

1. Descomprime el ZIP en la carpeta que quieras.
2. Abre `Guyrapu.exe`.

Se necesita Windows 10 u 11, conexión a internet y al menos una voz de
Windows, que se agrega en *Configuración, Hora e idioma, Voz*. ElevenLabs es
opcional y requiere una cuenta propia.

## La ventana principal

La ventana principal reúne la conexión, el contenido y el reproductor del
directo.

1. Escribe el enlace de un directo o de un vídeo en *Enlace o ID*.
2. Pulsa *Conectar*.

Al abrir Guyrapu, el foco queda en *Enlace o ID*. La lista *Recientes* muestra
los directos que ya abriste.

| Tecla | Acción |
|---|---|
| `Intro` | Abrir el directo. |
| `Supr` | Eliminarlo del historial. |

La ventana tiene tres regiones: *Conexión*, *Contenido* y *Reproductor*. En
*Contenido* están las pestañas *Chat del directo*, *Comentarios* e
*Información*. Cada cambio de región o de pestaña se anuncia.

Con un chat conectado, el campo *Enlace o ID* se puede leer y sigue en el
recorrido con `Tab`; para cambiarlo hay que desconectar.

### Buscar en Guyrapu

*Buscar en Guyrapu…*, en el menú *Herramientas*, o el botón *Buscar* de la
columna, o `Ctrl+Mayús+B`, abre un panel para buscar comandos y opciones.
Escribe unas letras y elige con las flechas; `Re Pág` y `Av Pág` recorren
siete filas. `Intro` ejecuta el elegido o abre la opción en *Preferencias*.
`Esc` cierra. Con el campo vacío muestra lo usado hace poco o los comandos
iniciales; `Supr` elimina de lo usado el elegido. Un comando no disponible lo
dice y no cierra el panel.

## Avisos recientes

*Avisos recientes* muestra los últimos avisos de Guyrapu desde que se abrió
la aplicación, con su hora y el más nuevo primero. Se abre desde el menú
*Herramientas* o con `Ctrl+Mayús+N`.

1. Elige un aviso en la lista para ver su texto completo.
2. Pulsa *Copiar* o `Ctrl+C` para copiar el texto.

Copiar anuncia *Aviso copiado* y no agrega ese aviso a la lista. Guyrapu
recuerda hasta cincuenta avisos, aunque *Mostrar los avisos en pantalla* esté
desmarcada. No se guardan en el disco y se pierden al cerrar la aplicación.

## Conceptos básicos

Todas las listas, cuadros y avisos de Guyrapu funcionan igual. Lo que sigue
vale en cualquier ventana.

### Listas

En las listas, las flechas recorren los elementos y al llegar al principio o
al final suena un aviso. Al teclear, el foco va al primer elemento que empieza
con esas letras. En las listas de selección múltiple, `Mayús` con las flechas
amplía la selección, `Ctrl+Espacio` agrega o elimina la fila actual y `Ctrl+A`
elige todas.

El menú contextual se abre con `Mayús+F10` o la tecla Aplicaciones. El menú
muestra la tecla de cada acción, y una acción que no se puede usar sigue en
el menú y dice por qué. Una lista vacía dice qué aparece en ella y cómo
agregar lo primero.

### Cuadros

`Esc` cierra el cuadro o la ventana abierta. Al abrir una ventana, el foco
queda en el primer control útil, y `F1` abre el manual en la sección de la
ventana abierta.

### Lo que carga o espera

Los controles que cargan o esperan siguen en el recorrido con `Tab` y dicen su
estado, y mientras duran suena una espera. Al terminar suenan listo o error.
Las acciones de OBS sin conexión siguen en el recorrido, dicen «sin conexión
con OBS» y avisan al pulsarlas.

### Sonidos

Los sonidos suenan por familias: espera, listo, error, activado y desactivado,
desconexión y reconexión, y aviso. Se callan uno por uno en *Preferencias*,
categoría *Sonidos*, y el detalle está en «Voces y sonidos».

## <a id="chat"></a>El chat

El chat lee con la voz elegida los mensajes y permite moderar, traducir y
escribir. Cada mensaje suena por autor (propietario, moderador, verificada o
miembro) y tipo (Super Chat, membresía, regalo de TikTok).

Super Chats y stickers de YouTube suenan por monto como los regalos de TikTok:
chico, mediano, grande. Si se interrumpe solo suena como desconexión y al volver
como reconexión; conectarlo o desconectarlo a mano es distinto.

| Opción | Qué hace | De fábrica |
|---|---|---|
| *Traducir chat* | En *Chat* o en *Preferencias*, *Lectura*, traduce y muestra el original al final. | Desmarcada |

El menú contextual copia, silencia al autor en la sesión y asigna alias. Con
sesión de Google, lo suspende u oculta del canal.

*Buscar en el chat…* (menú *Chat*) busca un texto y lleva al mensaje.
*Participación en el chat…* cuenta mensajes por persona, suma regalos y Super
Chats, ordena por regalos y guarda un resumen de texto.

| Tecla | Acción |
|---|---|
| `Alt+B` | Buscar texto. |
| `Alt+P` | Ver participación. |

En TikTok solo lee: no hay forma oficial de comentar ni moderar. Los nombres
decorativos se leen normal; cada seguidor se anuncia una vez por directo y al
reconectar no se repiten.

Con un perfil de Restream de YouTube y TikTok, ambos chats comparten lista y
cada fila dice su plataforma. Al empezar, espera hasta 3 minutos al chat de
TikTok y avisa una vez si todavía no deja leerlo.

### Eventos del directo

Eventos de TikTok (entradas, me gusta, seguidores, regalos, encuestas,
metas, batallas) están en *Preferencias*, *Eventos del directo*. La lista
*Eventos* oye con las flechas cada evento y su aviso; el cuadro *Aviso* lo
cambia.

| Opción | Qué hace | De fábrica |
|---|---|---|
| *Aviso* | *Voz principal y sonido* y *Voz secundaria y sonido* suenan y leen con esa voz; *Voz principal sin sonido* y *Voz secundaria sin sonido* leen; *Solo sonido* suena; *Solo en la lista* ni suena ni lee; *Desactivado* no aparece. |  |
| *Agrupar entradas* y *Agrupar me gusta* | Agrupan en una fila lo que llega seguido. | Marcadas |
| *Avisar al momento la primera entrada* | Anuncia la primera; agrupa las de la espera. | Marcada |
| *Sonido propio de cada plataforma:* | *Siempre*, *Solo con varios chats* o *Nunca*. | *Solo con varios chats* |
| *Anunciar qué plataforma tiene cada mensaje cuando hay varios chats* | La voz lo dice. | Desmarcada |
| *Comandos del chat* | Comandos y votos. | *Solo en la lista* |

### Formato de lectura

| Opción | Qué hace | De fábrica |
|---|---|---|
| *Formato de lectura* | En *Preferencias*, *Lectura*, decide qué se lee: *Nombre y mensaje*, *Mensaje y después el nombre*, *Solo el mensaje* o *Solo el nombre*. | *Nombre y mensaje* |

### Filtros

| Opción | Qué hace | De fábrica |
|---|---|---|
| *Filtro de mensajes* | En el menú *Chat*, *Todos*, *Solo texto*, *Super Chats*, *Membresías*, *Avisos* o *Comandos*. Con *Comandos* solo quien pide comando, al llegar y al cambiar. | *Todos* |

Palabras y usuarios no leídos van en *Preferencias*, *Filtros*.

### Cola de lectura

En *Preferencias*:

| Opción | Qué hace | De fábrica |
|---|---|---|
| *Estrategia de la cola* | *Leer todos los mensajes* o *Descartar los más antiguos si se acumulan*. | *Descartar los más antiguos si se acumulan* |
| *Tamaño máximo de la cola:* | Máximo en espera. | 15 |
| *Leer solo el nombre desde esta cantidad de mensajes en cola:* | 0 la desactiva. | 0 |

Con el chat lleno, el aviso dice que los descartados están en la lista; `F10`
sube la velocidad de la voz para seguir el ritmo.

### Alias

Cambia cómo se lee un nombre.

1. En el menú contextual, elige *Asignar alias a <autor>…*.
2. Escribe el alias o déjalo vacío para eliminarlo.

Vale para mensajes anteriores; la moderación sigue sobre la cuenta real.

### Escribir en el chat

El cuadro *Mensaje* sigue a la lista; requiere sesión de Google y directo de
YouTube con chat abierto. Si falta algo, *Enviar* lo dice en su nombre. Hasta
200 caracteres.

| Tecla | Acción |
|---|---|
| `Intro` | Enviar mensaje. |
| `Mayús+Intro` | Insertar salto de línea. |

En un vídeo publicado, *Comentarios* lee los comentarios y, con sesión de
Google, permite comentar y responder. *Cargar más* y *Recargar comentarios* se
alcanzan siempre con `Tab` y dicen por qué no pueden. Sin sesión, *Responder…*
aparece siempre y dice por qué no se puede.

## <a id="voces"></a>Voces y sonidos

Guyrapu lee con SAPI 5 y OneCore, de Windows, y con ElevenLabs, que necesita una cuenta. El motor y la voz se eligen en *Preferencias*, categoría *Voces*, donde se ajustan velocidad, volumen y tono. *Probar voz* reproduce una muestra con cualquier motor. Las voces locales dicen su idioma; la voz secundaria puede usar otro motor.

Las voces de Phonon y Piper se instalan desde *Administrar voces*, en el menú *Voz* o con el botón *Administrar voces…* de *Preferencias*, categoría *Voces*, y aparecen ahí. Con Phonon o Piper se elige también la salida de audio de la voz del chat, por ejemplo auriculares, para que no entre al directo.

Si falla una voz local, o ElevenLabs por la red o falta de saldo, Guyrapu lee con la *Voz de Windows de respaldo* y lo avisa una vez. *Licencias de las voces*, en el menú *Ayuda*, abre en el navegador la licencia de cada paquete descargable.

### Administrar voces

*Administrar voces…*, en el menú *Voz* o en el botón del mismo nombre de *Preferencias*, categoría *Voces*, abre esa ventana.

| Tecla | Acción |
|---|---|
| `Tab` | Recorrer *Idioma*, *Motor de voz*, *Buscar voz*, *Voces*, *Detalles*, *Instalar*, *Actualizar*, *Eliminar*, *Vista previa de voz* y *Cerrar* |
| `Flecha abajo` | En *Buscar voz*, bajar a *Voces* sin cerrar el cuadro |
| `Intro` | En *Voces*, reproducir la vista previa |
| `Supr` | En *Voces*, eliminar los paquetes elegidos |

1. Elige una o varias voces y pulsa *Instalar*.
2. Espera la descarga: se instalan juntas, con una sola espera cancelable.
3. Para paquetes instalados, usa *Actualizar* o *Eliminar*. *Eliminar* pide confirmación.

Con Phonon, el paquete es el idioma entero y se instalan todas sus voces juntas.

Cada fila de *Voces* dice el nombre, el género, el idioma, la calidad o la edad que publica el motor, su estado y un aviso si la licencia limita el uso. *Detalles* muestra el paquete, el motor, la calidad de cada voz de Piper, la edad de cada voz de Phonon, el idioma, la cantidad de voces, el tamaño, el estado, la licencia y el uso.

La calidad de Piper es muy baja, baja, media o alta; la edad de Phonon, joven, adulto joven, adulto, mediana edad o adulto mayor.

El uso aparece en la fila como aviso y en *Detalles* con una frase: «Uso: libre, también comercial.», «Uso: solo no comercial. Un directo con ingresos es uso comercial.», «Uso: solo investigación. La voz parte de datos con licencia de investigación.» o «Uso: sin confirmar. La ficha de la voz no indica su licencia o de qué datos parte.». La licencia está en *Detalles*, con enlace, y en *Licencias de las voces*.

*Vista previa de voz* reproduce la muestra elegida, igual que `Intro` en la lista. En Phonon usa la más larga de cada voz.

### Las familias de sonidos

Cada mensaje, evento y aviso tiene un sonido. En *Preferencias*, categoría *Sonidos*, se elige el tema, *Predeterminado* o *Suave*, y cada sonido se calla por separado. *Sonidos* tiene menú contextual con *Reproducir sonido*.

| Familia | Cuándo suena |
|---|---|
| *Completado* | Lo que pediste se completó bien. |
| *Error* | Lo que pediste no se pudo hacer. |
| *En curso* | Algo está en marcha o en espera. |
| *Activado* | Algo se activa o vuelve. |
| *Desactivado* | Algo se desactiva o se detiene. |
| *Advertencia* | Conviene mirar algo. |
| *Desconexión* | Algo en directo se interrumpe o deja de responder. |
| *Reconexión* | Eso mismo vuelve. |
| *Transmisión y directo* | El estado de la transmisión y del directo. |
| *Chat* | Los mensajes y los eventos del chat. |
| *Descargas* | El avance y el resultado de las descargas. |
| *Inteligencia artificial* | Las consultas y las respuestas de la IA. |
| *Música* | Lo que pasa con las canciones. |
| *Indicadores* | Los avisos de las listas, el encuadre y el micrófono. |
| *Aplicación* | El inicio de Guyrapu y las actualizaciones. |

### Un tema propio

1. Copia la carpeta `sounds/themes/default` con otro nombre.
2. Cambia o agrega archivos: cada archivo con el nombre de un sonido suena para ese sonido, por ejemplo `superchat.wav` para *Super Chat*.
3. Si falta el archivo de un sonido, suena el de su familia en el tema o, si tampoco está, el del tema predeterminado.

| Archivo | Cuándo suena |
|---|---|
| **Completado** | |
| `copiar.wav` | *Texto copiado*, *Acción completada*, *Voz cambiada*, *Mensaje enviado*, *Comentario publicado*, *Acción de moderación*, *Cola de lectura vaciada*, *Clip guardado*, *Captura agregada*, *Búsqueda con resultados*, *Búsqueda sin resultados*, *Descarga agregada a la cola* y *Actualización lista para instalar*. |
| **Error** | |
| `error.wav` | *Error*, *Error de la IA*, *Búsqueda fallida*, *Formatos no disponibles* y *Captura negra detectada*. |
| **En curso** | |
| `espera.wav` | *Espera*, *Conexión en curso*, *Reproductor ocupado*, *Consulta enviada a la IA*, *Búsqueda en curso*, *Carga de formatos*, *TikTok limita las consultas* y *Preparación de la transmisión*. |
| **Activado** | |
| `reanudar.wav` | *Lectura reanudada*, *Conexión establecida*, *Grabación iniciada* y *Grabación reanudada*. |
| **Desactivado** | |
| `pausa.wav` | *Lectura en pausa*, *Desconexión del chat*, *Grabación detenida*, *Grabación en pausa*, *Consulta a la IA cancelada* y *Descarga cancelada*. |
| **Advertencia** | |
| `aviso.wav` | *Aviso general*, *Problema de la grabación*, *Otros destinos de Restream*, *Atajos globales ocupados* y *Señal débil en Restream*. |
| **Desconexión** | |
| `transmision_problema.wav` | *Problema de la transmisión*, *Reconexión del directo*, *Directo con cortes seguidos*, *Destino de Restream desconectado*, *Restream sin señal*, *Chat desconectado*, *OBS no responde* y *Reproducción interrumpida*. |
| **Reconexión** | |
| `transmision_recuperada.wav` | *Transmisión recuperada*, *Destino de Restream de vuelta*, *Señal de Restream recuperada*, *Chat reconectado* y *OBS vuelve a responder*. |
| **Transmisión y directo** | |
| `al_aire.wav` | *Directo en curso*. |
| `transmision_detenida.wav` | *Transmisión detenida*. |
| `fin_directo.wav` | *Fin del directo*, *Cierre confirmado del directo* y *Reproducción finalizada*. |
| `directo_pausado.wav` | *Directo de TikTok en pausa*. |
| `directo_reanudado.wav` | *Directo de TikTok continúa*. |
| **Chat** | |
| `mensaje_nuevo.wav` | *Mensaje nuevo del chat*. |
| `mensaje_tiktok.wav` | *Mensaje de TikTok*. |
| `mensaje_propietario.wav` | *Mensaje del propietario del canal*. |
| `mensaje_moderador.wav` | *Mensaje del moderador*. |
| `mensaje_verificado.wav` | *Mensaje de una cuenta verificada*. |
| `mensaje_miembro.wav` | *Mensaje de un miembro del canal*. |
| `superchat.wav` | *Super Chat*. |
| `nuevo_miembro.wav` | *Nuevo miembro del canal*. |
| `seguir.wav` | *Nuevo seguidor del directo*. |
| `compartir.wav` | *Alguien compartió el directo*. |
| `cofre.wav` | *Cofre de regalos recibido*. |
| `me_gusta.wav` | *Me gusta del directo*. |
| `regalo_chico.wav` | *Regalo o Super Chat chico*. |
| `regalo_mediano.wav` | *Regalo o Super Chat mediano*. |
| `regalo_grande.wav` | *Regalo o Super Chat grande*. |
| `entrada.wav` | *Alguien entró al directo*. |
| `encuesta.wav` | *Encuesta abierta*. |
| `encuesta_fin.wav` | *Encuesta terminada*. |
| `meta.wav` | *Meta cumplida*. |
| `batalla.wav` | *Batalla iniciada*. |
| `batalla_fin.wav` | *Batalla terminada*. |
| **Descargas** | |
| `descarga_avance.wav` | *Avance de descarga*, *Descarga iniciada* y *Procesamiento de descarga*. |
| `descarga_quieta.wav` | *Descarga quieta*. |
| `descarga_completada.wav` | *Descarga completada*. |
| `descarga_fallida.wav` | *Descarga fallida* y *Descarga parcial*. |
| `cola_descargas_terminada.wav` | *Cola de descargas terminada*. |
| **Inteligencia artificial** | |
| `ia_analizando.wav` | *La IA está analizando*. |
| `ia_respuesta.wav` | *Respuesta de la IA*. |
| **Música** | |
| `musica_tema.wav` | *Canción cambiada*. |
| `musica_fin.wav` | *Fin de la cola de música*. |
| `musica_fallo.wav` | *Error al reproducir la canción*. |
| `musica_igualando.wav` | *Igualación del volumen*. |
| `musica_igualada.wav` | *Igualación del volumen completada*. |
| **Indicadores** | |
| `orilla.wav` | *Principio o final de una lista*. |
| `encuadre_fuera.wav` | *Rostro fuera del encuadre*. |
| `encuadre_dentro.wav` | *Rostro de vuelta en el encuadre*. |
| `microfono_bien.wav` | *Micrófono con buen nivel*. |
| `microfono_revisar.wav` | *Nivel del micrófono para revisar*. |
| `microfono_sin_senal.wav` | *Micrófono sin señal*. |
| **Aplicación** | |
| `app_inicio.wav` | *Inicio de la aplicación*. |
| `actualizacion_disponible.wav` | *Actualización disponible*. |

## Reproductor

Guyrapu reproduce el vídeo del directo dentro de la aplicación, con los comandos del menú *Reproductor*. Cada salto dice la distancia al directo, por ejemplo «40 segundos por detrás del directo». En YouTube se retrocede hasta una hora. Si la conexión falla, Guyrapu reconecta en el mismo punto. Si el vídeo y el audio se quedan en silencio por un error, Guyrapu reabre la reproducción automáticamente.

Con el foco en el vídeo, los dígitos del `0` al `9` llevan el deslizador de posición al 0, 10, 20 % y así hasta el 90 % del vídeo, como en YouTube. Guyrapu anuncia la posición a la que se movió.

Se elige en *Preferencias*, categoría *Reproductor*:

| Opción | Qué hace | De fábrica |
|---|---|---|
| *Reproducir solo el audio, sin imagen* | Sin imagen, saltos casi inmediatos. | Marcada |

## <a id="musica"></a>Música

Guyrapu reproduce música mientras transmites. Los comandos están en el menú *Música*; *Elegir música…* abre su ventana.

### La ventana Música

*Colecciones*: *Biblioteca* (tu carpeta) y listas. *Buscar* filtra al escribir, sin tildes. *Canciones*: *Reproducir ahora*, *Reproducir a continuación*, *Reproducir todo desde aquí*, *Agregar a la cola* o *Agregar a una lista*. *Mostrar cola*: lo que sonará. *Abrir enlace…*: agrega vídeos o listas de YouTube a la cola.

En *Canciones*, la cola y los resultados del buscador se eligen varias canciones con `Mayús` y las flechas o `Ctrl+Espacio`. *Reproducir*, *Agregar a la cola*, *Agregar a la lista* y *Eliminar* actúan sobre todas con un solo anuncio. Un tema ya escuchado empieza al instante; si falla el enlace guardado, lo pide antes del siguiente.

| Tecla | Acción |
|---|---|
| `F2` | Cambiar nombre de lista en *Colecciones* |
| `Ctrl+Alt+M` | Silenciar o activar la música; *Silenciar música* |
| `Supr` | Eliminar la canción en *Canciones de la lista* |
| `Alt+Flecha arriba` / `Alt+Flecha abajo` | Moverla en la lista |
| Tecla Aplicaciones | Menú de *Todas las canciones*: *Agregar todas a la lista* suma las de la búsqueda |
| `Ctrl+A` / `Ctrl+Espacio` | Elegir canciones |
| `Intro` | Reproducir en ambas listas |

### Listas

Al crear o editar listas se abre un cuadro. *Todas las canciones* muestra una casilla por canción, marcada si está; al cambiarla, se agrega o elimina.

### Preferencias, categoría *Música*

| Opción | Qué hace | De fábrica |
|---|---|---|
| *Carpeta de música* | Carpeta de la biblioteca. | Música, junto a la aplicación |
| *Volumen de la música* | Ajusta el volumen. | 50 |
| *Bajar música mientras habla la voz* | Baja al hablar. | Desmarcada |
| *Bajar música mientras suena un medio* | Baja al sonar. | Marcada |
| *Volumen de la música al bajarla* | Volumen al bajarla. | 30 |
| *Igualar volumen de las canciones* | Volumen parecido. | Marcada |
| *Fundido entre canciones, en segundos* | Duración. | 6 segundos |
| *Usar teclas multimedia del teclado* | Manejan la música en cola; el panel de medios muestra qué suena. | Marcada |
| *Usar atajos de música en cualquier aplicación* | Atajos en OBS o juegos, sin llegar a otras aplicaciones. En una tabla, como el Explorador de archivos, NVDA usa `Ctrl+Alt` con flechas; pulsa `NVDA+F2` antes. | Desmarcada |

*Igualar volumen*, en *Música*, iguala las canciones sin modificar los archivos. Suena al terminar y dice cuántas quedaron igualadas. El cuadro inicial tiene *No volver a preguntar*.

### Pedidos del público

1. Activa el comando de música en *Comandos*.
2. Ajusta en *Preferencias*, categoría *Música*, grupo *Pedidos del público*.

| Opción | Qué hace | De fábrica |
|---|---|---|
| *Reproducir pedidos* | Elige dónde suenan. | *Antes que el resto de la cola* |
| *Duración máxima de un pedido, en minutos* | 1-60. | 10 minutos |
| *Pedidos pendientes por persona* | 1-10. | 2 |
| *Pedidos pendientes en total* | 1-50. | 10 |
| *Responder en el chat cuando un pedido no se agrega* | Contesta en YouTube con nombre y motivo; en TikTok no. Aviso al streamer siempre. | Marcada |

*Antes que el resto de la cola*: tras el tema actual y los anteriores, en orden de llegada, también con aleatorio. *Al final de la cola*: al final. *Al momento, cortando el tema actual*: apenas se resuelve. Sin nada sonando, empieza en los tres. No se agregan repetidos ni títulos bloqueados. Un pedido sigue pendiente hasta sonar o quedar fuera.

## Transmitir en directo

Guyrapu inicia y finaliza el directo con OBS Studio, hacia YouTube o varias
plataformas con Restream.

### Prepararse para transmitir

1. Activa el servidor WebSocket de OBS en *Preferencias*, categoría *OBS*.
2. Para YouTube, inicia la sesión de Google y activa los directos en el canal.
3. Para Restream, conecta la cuenta y crea un perfil: [Restream](#restream).
4. En *Perfiles*, asigna un perfil distinto para horizontal, vertical o grabar:
   [Perfiles de OBS](#perfiles-de-obs).

Si OBS está cerrado, lo abre en el área de notificación. Si la cortina de NVDA
dejaría negra una captura, lo avisa, dice cómo arreglarlo y ofrece cambiar el
método de captura a Windows 10.

### <a id="transmitir"></a>Iniciar el directo

1. Pulsa *Transmitir en directo*, junto a *Conectar*; *Transmitir a* abre con el
   destino anterior.
2. Elige *YouTube* o un perfil de Restream y pulsa *Continuar*.
3. Guyrapu revisa la escena: vacía, imagen en negro o micrófono silenciado. Con
   *TikTok* sin clave en OBS, dice dónde escribirla.
4. Si hay un problema, *Cancelar* queda elegido. Al transmitir a TikTok, si
   Restream también envía a destinos activos, lo confirma antes, con sonido
   propio y foco en *Cancelar*, y sugiere otro perfil. Un error al iniciar
   aparece en un cuadro.
5. Para YouTube, escribe título, descripción y privacidad; el resto es opcional y
   se recuerda. Para pruebas, usa *No listado*.
6. Al iniciar, conecta el chat y lo anuncia.

Si se pierde la conexión, YouTube espera sin finalizar el directo. Cerrar Guyrapu
no lo interrumpe y, al abrirlo, lo reconoce. Si se cerró sin conexión con un
directo de YouTube abierto, lo avisa y lo finaliza al volver la conexión, aunque
la aplicación siga cerrada. Con YouTube y TikTok, *Copiar enlace del directo* da
ambos enlaces, uno debajo del otro.

*Finalizar directo* pide confirmación, con *Seguir transmitiendo* elegido. Al
terminar, dice los fotogramas perdidos, si fue por conexión, equipo o escena, y
qué cambiar. OBS vuelve al perfil anterior, también si se cancela antes de
empezar.

### <a id="microfono"></a>Micrófono

*Silenciar micrófono de OBS*, en el menú *OBS*, silencia o activa el micrófono.
Al activarlo, dice qué dispositivo usa y avisa si no entra sonido. Se fija con
*Elegir micrófono…*, en *Audio* del *Panel de OBS*.

### Grabar y guardar clips

Con *Grabar también al transmitir*, en *Transmisión*, OBS graba el directo. Si
no se puede iniciar, el directo sigue y suena un aviso. Para grabar
sin transmitir, usa *OBS* o *Grabación* del *Panel de OBS*.

*Guardar clip* guarda los últimos 30 o 60 segundos, según *Clips* en
*Preferencias*, categoría *OBS*. Con *Permitir !clip en el chat*, cualquiera
guarda un clip con `!clip` y una espera elegida allí. Al detener o guardar un
clip, dice el nombre del archivo.

### Chat en el vídeo

El chat en el vídeo muestra mensajes y regalos sobre la imagen, con un color por
persona. Se agrega con *Agregar fuente…*, *Chat en el vídeo…*, en *Escena* del
*Panel de OBS*. Guyrapu reconoce como chat cualquier fuente de navegador de OBS
que muestre su panel, aunque tenga otro nombre. En otra aplicación, como
Streamlabs, usa este enlace:

    http://127.0.0.1:8730/chat

## <a id="panel-obs"></a>Panel de OBS

El *Panel de OBS* reúne en pestañas lo que se hace con OBS y se abre desde el
menú *OBS*; si está cerrado, el panel lo abre. Todo se puede seguir haciendo en
OBS, y el complemento de OBS para NVDA sirve igual.

### General

*Estado* resume la transmisión, la grabación, la escena, el micrófono y el uso
del equipo. *Mostrar OBS* trae al frente la ventana desde el área de notificación.

Si OBS tarda o deja de responder, avisa y cuida el directo, con sonidos de
desconexión y reconexión. El panel sigue respondiendo y se puede cerrar. Con el
directo en el aire, los avisos no abren un cuadro sobre el juego. Al volver, se
descartan tarjetas de comandos, alertas y metas con más de un minuto de espera;
mensajes automáticos y encuesta no vencen.

*Cerrar OBS*, en el menú *OBS*, cierra sin forzar, así no pregunta por el modo
seguro. Si transmite o graba, avisa y no lo cierra.

*Probar equipo…* graba segundos con el perfil en uso para ver si pierde
fotogramas. Si los pierde, prueba ajustes livianos y ofrece guardarlos. Con el
complemento Vertical Canvas de Aitum, incluye el lienzo vertical (el área de vídeo
de OBS) para las dos orientaciones. Las grabaciones se borran.

*Probar conexión…* hace un directo privado en YouTube, que nadie ve y se borra,
para saber qué tasa de bits admite, y ofrece guardarla. Necesita la sesión de
Google.

Las pruebas muestran el avance en una ventana con sonido de espera y dejan el
error escrito si fallan; se cierran con `Esc`. Si un intento falla por OBS, lo
reintenta y sigue. Si la sesión caducó, lo dice y explica cómo reiniciarla.

### Preferencias de OBS

En *Preferencias*, categoría *OBS*, estas opciones cuidan el directo y la escena.

| Opción | Qué hace | De fábrica |
|---|---|---|
| *Mantener diseño de la escena al aire* | Devuelve a su lugar lo que se mueve. Si otra aplicación mueve fuentes, lo avisa y deja de mantener el diseño. | Desmarcada |
| *Captura de ventana que sigue la ventana activa* | Muestra la aplicación en uso, o la pantalla completa, sin barra de tareas y sin tocar OBS. Capturas de ventana y pantalla quedan en el mismo lugar del vídeo, también en un diseño. | Desmarcada |
| *Clips* | Duración del vídeo que guarda OBS. | 30 segundos |
| *Permitir !clip en el chat* | Guardar un clip con `!clip` en el chat. | Marcada |
| *Espera entre clips del chat* | Minutos entre clips del chat. | 1 minuto |

### Escena

La lista *Escenas* dice cuál está al aire y cuántas fuentes tiene. *Cambiar
escena* la pone al aire y *Agregar escena…* crea otra; la doble pulsación del
ratón cambia de escena. Recorrerla no cambia lo que se transmite.

*Crear versión vertical*, en el menú contextual, copia la escena con «vertical»
en el nombre, las mismas fuentes y un diseño vertical. Al transmitir en vertical
se emite la copia y al terminar vuelve la anterior.

*Fuentes* muestra las de la escena elegida. Cada fila dice si está oculta, tapada
o fuera del vídeo, dónde y qué parte ocupa, con las palabras del cuadro de tamaño
y posición. Si no entra, sugiere *Aplicar diseño…*. *Tamaño y posición…* la pone en
una de nueve posiciones, de un quinto a todo el ancho; *Mover con flechas* la mueve
en pasos. Sin fuentes, dice cómo agregar una.

*Agregar fuente…* agrega cámara, captura de ventana, de juego o de pantalla,
imagen, archivo multimedia, texto, chat en el vídeo y fuente de otra escena.
Ofrece también *Página web…*, para una página de internet o un archivo HTML del
equipo, como un fondo animado.

*Aplicar diseño…* reparte la escena en *Pantalla completa*, *Imagen en imagen* o
*Dividida en dos*, y elige fuente, esquina, reparto y chat. Cada diseño admite un
fondo, imagen, vídeo o cualquier fuente, que cubre el vídeo detrás de lo demás y
evita bandas negras en vertical. *Dividida en dos* deja las dos partes juntas y
lo sobrante va al borde, donde se ve el fondo; en *Imagen en imagen*, la cámara va
en la esquina del juego.

Si la proporción no coincide, elige ajuste: *Ajustar* muestra la fuente entera,
*Cubrir* recorta y *Automático* cubre con la cámara. *Guardar como…* guarda un
diseño propio. *Ajustar al vídeo* agranda la fuente para cubrir el vídeo, como en
OBS. En vertical, *Dividida en dos* apila las fuentes y el chat en franja queda
debajo.

*Guardar disposición…* guarda posición, tamaño, recorte, orden y visibilidad de
cada fuente; *Aplicar diseño…* la recupera. Guyrapu recuerda el último diseño de
cada escena y lo aplica al aire con `Ctrl+Alt+Mayús+D` o *Volver a aplicar el
diseño* en *OBS*. *Deshacer todos los cambios* devuelve la escena al abrir el
panel.

| Tecla en la lista Escenas | Acción |
|---|---|
| `Intro` | Cambiar a esa escena |
| `F2` | Cambiar nombre |
| `Ctrl+D` | Duplicar |
| `Supr` | Eliminar |

| Tecla en la lista Fuentes | Acción |
|---|---|
| `Espacio` | Mostrar u ocultar |
| `Alt+Intro` | Propiedades |
| `F2` | Cambiar nombre |
| `Ctrl+D` | Duplicar |
| `Supr` | Eliminar |
| `Ctrl+Inicio` / `Ctrl+Fin` | Traer al frente o enviar al fondo |
| `Ctrl+Flecha arriba` / `abajo` | Traer adelante o enviar atrás |
| `Ctrl+Z` | Deshacer |

| Tecla en Mover con flechas | Acción |
|---|---|
| Flechas | Mover 10 píxeles |
| `Ctrl` y flechas | Mover 50 píxeles |
| `Mayús` y flechas | Mover 1 píxel |
| `Intro` | Confirmar |
| `Esc` | Deshacer el movimiento |

### Perfiles de OBS

La lista *Perfiles de OBS* muestra cada perfil, su orientación y para qué se usa:
horizontal, vertical o grabar.

- *Usar este perfil* pasa OBS a ese perfil.
- *Usar para…* elige para qué se usa; también en *Preferencias*, categoría *OBS*,
  donde *El perfil que tenga OBS* deja OBS como está.
- *Nuevo…*, *Duplicar…* y *Eliminar perfil* crean, copian y eliminan perfiles.
- *Editar ajustes…* cambia el lienzo, la salida, los fotogramas por segundo, el
  codificador, la transmisión, la grabación, el búfer de clips y el audio,
  incluido el dispositivo de escucha de la monitorización. El codificador prepara
  imagen y sonido.
- *Preparar perfiles…* crea un perfil horizontal, otro vertical y otro para
  grabar, comprueba qué ajustes funcionan, los asigna y dice qué hizo. Los
  perfiles existentes no cambian. Muestra el avance en una ventana, con
  sonido de espera, y deja el error escrito si falla; se cierra con `Esc`.

Al transmitir o grabar sin directo, pasa OBS al perfil asignado y al terminar
vuelve al que tenía. Editar los ajustes de un perfil en desuso no cambia el
perfil de OBS. Al cambiar de perfil, iguala antes el audio del destino con el del
perfil en uso, para que OBS no pida reiniciar.

Sin perfiles, dice cómo crear uno. *Nuevo…* crea el perfil y abre sus
ajustes. En la lista, `Supr` elimina, `Intro` abre los ajustes y la tecla
Aplicaciones abre un menú con las mismas acciones que los botones.

### Transmisión

*Transmitir en directo* abre *Transmitir a*, igual que el botón de la ventana
principal, y *Restream…* abre la ventana de Restream. Durante el directo,
*Finalizar directo* lo finaliza igual, incluso el directo de YouTube.

### Audio

La lista *Fuentes de audio* muestra cada fuente con su estado y sus filtros, y
lo dice si no hay. Los botones actúan sobre la fuente elegida:

- *Silenciar* la silencia o la activa.
- *Probar nivel* dice cada cinco segundos si el nivel es correcto, bajo o alto,
  o si se satura, hasta pulsar *Detener prueba*.
- *Filtros…* activa la eliminación de ruido, la puerta anti-ruidos y la
  ganancia. Si OBS ya tenía uno, se usa ese.
- *Escuchar* deja oír la fuente con sus filtros por el dispositivo de
  monitorización de OBS. Usa auriculares para evitar el acople.
- *Elegir micrófono…* fija el micrófono.

### Grabación

*Iniciar grabación* y *Detener grabación* graban sin transmitir. *Pausar
grabación* pausa la grabación o avisa como el comando del menú. La lista
*Grabaciones y clips* reúne lo grabado y los clips, del más reciente al primero.
La doble pulsación abre la grabación. El menú contextual abre el archivo o su
carpeta, copia la ruta o lo elimina de la lista sin borrarlo. Si OBS convierte la
grabación a MP4, la lista muestra el MP4.

## <a id="restream"></a>Restream

Restream envía una transmisión a varias plataformas. Su ventana,
*Restream…* en *Transmisión*, tiene cuatro pestañas.

### Cuenta

Muestra la cuenta conectada y sus destinos; permite conectarla, autorizarla o
desconectarla.

### Destinos

Lista los canales con su plataforma; los desactivados lo dicen al final.
*Agregar destino…* abre Restream en el navegador o agrega uno manual
con servidor y clave. El menú contextual lo activa o desactiva, copia su enlace
o lo abre, le cambia el título o el nombre y lo elimina. Sin cuenta o sin
destinos, dice cómo conectarla o agregar uno.

### Perfiles

Un perfil guarda destinos y orientación, y aparece en *Transmitir a*. Botones:
*Nuevo perfil…*, *Editar…*, *Cambiar nombre…*, *Duplicar* y *Eliminar*. Sin
perfiles, dice cómo crear uno. En el perfil:

- *Orientación* es *Horizontal*, *Vertical* u *Horizontal y vertical a la vez*.
- *YouTube, el canal de tu sesión de Google* lo suma con el directo que crea con
  los datos escritos.
- *Chat que lee Guyrapu* elige qué chat se lee con YouTube y TikTok;
  *YouTube y TikTok*, en perfiles nuevos, lee los dos.

### Horizontal y vertical a la vez

Con *Horizontal y vertical a la vez*, el horizontal va a YouTube y el vertical a
los demás destinos, como TikTok. El perfil debe incluir YouTube, cuyos canales se
desactivan durante el directo.

Hace falta el complemento Vertical Canvas de Aitum, que se descarga de
github.com/Aitum/obs-vertical-canvas/releases y se instala con OBS cerrado. La
primera vez le agrega la salida «Guyrapu»; si OBS está abierto, lo dice, lo
cierra y lo abre.

Antes de transmitir, Guyrapu copia al lienzo vertical las versiones verticales de
las escenas. Durante el directo, al cambiar de escena, el vertical pasa a la
versión vertical de esa escena o, si no la hay, lo dice una vez. Si se interrumpe,
suena un aviso, el horizontal sigue y lo reintenta cada 30 segundos y avisa al
volver. *Finalizar directo* detiene los dos.

### Eventos

*Mostrar* elige eventos próximos, en directo o el historial. *Detalle del evento*
muestra estado, horarios, destinos y descripción. El menú contextual copia
enlaces o información, ofrece *Abrir directo* y agrega las estadísticas al
detalle. Si no hay eventos, lo dice.

### Avisos durante el directo

Con un perfil de Restream, avisa con un sonido propio cuando deja de recibir la
señal de OBS o la recupera, es débil o un destino se desconecta o vuelve.

## Encuadre de cámara

Si la escena actual tiene una cámara, Guyrapu dice cuántos rostros hay y si la
persona está centrada, lejos, de lado o fuera del borde. También si falta luz o
hay contraluz y si la imagen se congeló. La izquierda y la derecha se dicen como
el movimiento que hay que hacer: «Muévete a tu izquierda.». La imagen se analiza
en el equipo y no se envía a ningún sitio.

Los comandos están en el menú *OBS*:

- *Anunciar encuadre de cámara* dice el encuadre. Dos veces seguidas, inicia la
  guía con pitidos, que suenan del lado hacia el que hay que moverse, más agudos
  para subir y más graves para bajar. En el centro suena una confirmación.
- *Avisar si el rostro queda fuera del encuadre* avisa con un sonido cuando el
  rostro deja de verse y con otro cuando vuelve a verse.
- *Mostrar u ocultar la cámara* oculta la cámara de la escena sin desactivar el
  dispositivo.

En la pestaña *Escena*, el menú contextual de la cámara ofrece *Fondo de la
cámara…*. Elimina, desenfoca o cambia el fondo detrás de la persona por una imagen
o un vídeo, de la galería de Guyrapu o uno propio, y dice cómo quedó.

En *Preferencias*, categoría *Cámara*, se elige la cámara de OBS, el sonido de la
guía y si se invierten izquierda y derecha.

## Interacción

La ventana *Interacción* muestra lo que el público ve y oye en el directo. Se abre con *Abrir Interacción…*, en el menú *Interacción*, o `Ctrl+Mayús+A`, y recuerda la última página. `F1` o *Ayuda* abre la ayuda de esta.

*Comandos* reúne lo que escribe el público, *Alertas* lo que pasa en el directo y *Mensajes automáticos* lo que aparece solo cada tanto. Siguen *Encuestas*, *Preguntas*, *Metas*, *Medios*, *Estilos* y *Palabras bloqueadas*.

### <a id="contenido"></a>Contenido

Campos comunes a *Comandos*, *Alertas* y *Mensajes automáticos*:

| Campo | Qué hace | De fábrica |
|---|---|---|
| *Texto* | Lo que aparece. |  |
| *Mostrar en* | *Vídeo*, *Chat*, *Chat y vídeo*. |  |
| *Medio* | Archivo de *Medios* o *Ninguno*. |  |
| *Segundos en pantalla* | Duración en el vídeo. |  |
| *Estilo* | Aspecto. |  |

Hace falta texto o medio; al chat, hasta 200 caracteres.

| Variable | Se reemplaza por |
|---|---|
| `{usuario}` | Autor. |
| `{contador}` | Veces que respondió. |
| `{texto}` | Lo escrito después. |
| `{cantidad}` | Cantidad del Super Chat o regalo. |
| `{regalo}` | Nombre del regalo. |

### <a id="comandos"></a>Comandos

Los comandos responden a lo que escribe el público con una tarjeta en el vídeo y un texto en el chat que lee la voz. Para crear uno:

1. En *Comandos*, pulsa *Agregar*.
2. Escribe la *Palabra* y el *Texto*.
3. Elige *Mostrar en* y pulsa *Aceptar*.

Guyrapu anuncia «Comando agregado». `F2` dice cuántos respondió y cuál fue el último. Campos comunes: [Contenido](#contenido).

| Campo | Qué hace | De fábrica |
|---|---|---|
| *Palabra* | Palabra clave. |  |
| *Ubicación* | *Al principio del mensaje*, *En cualquier parte del mensaje*. |  |
| *Alias* | Otras palabras, con comas. |  |
| *Permiso* | *Todos*, *Solo moderadores*, *Una lista de nombres*, *Solo con el atajo*. |  |
| *Espera entre usos (segundos):* | Tiempo entre respuestas. |  |
| *Espera por persona (segundos):* | Tiempo por persona. |  |
| *Atajo* | *Ninguno* o `Ctrl+Alt+Mayús` y 1 a 9. | *Ninguno* |

Con un *Atajo*, responde desde cualquier aplicación; con *Solo con el atajo*, no responde al chat y solo a esa tecla. Sin texto y con *Medio*, suena sin tarjeta; copia el archivo en *Medios* antes.

*Pausar comandos*, en el menú *Interacción*, o `Ctrl+Alt+Mayús+C`, detiene todos. La lista del público se edita como un comando más, que elige si aparece.

| Comando | Qué hace | De fábrica |
|---|---|---|
| Lista | Muestra los comandos. | `!commands`; `!comandos` en español y portugués |
| Música | Permite pedir temas. | `!music`, `!musica` y `!cancion` en español y portugués; desactivado |

El de música acepta un enlace o un nombre, busca el vídeo, lo agrega a la cola y responde con el título. En *Preferencias*, *Música*, *Pedidos del público* se limita a vídeos de hasta 10 minutos, sin directos, programados ni listas, uno por persona cada 120 segundos, con su espera y permiso.

El streamer lo elimina desde *Música*. Si no se agrega, Guyrapu avisa con el motivo y, si la casilla de responder está marcada, contesta en el chat de YouTube.

### <a id="alertas"></a>Alertas

Las alertas muestran imagen y tarjeta en el vídeo y texto en el chat, que Guyrapu escribe y la voz lee, ante un Super Chat, membresía, seguidor o regalo de TikTok. Para crear una:

1. En *Alertas*, pulsa *Agregar*.
2. Escribe el *Nombre*, elige el *Evento* y escribe la *Cantidad mínima*.
3. Escribe el *Texto*, elige una imagen en *Medio* y *Chat y vídeo* en *Mostrar en*.
4. Pulsa *Aceptar*.

*Resultados* dice «Respondió la alerta Gracias por el Super Chat». Campos y variables: [Contenido](#contenido).

| Campo | Qué hace | De fábrica |
|---|---|---|
| *Nombre* | Su nombre. |  |
| *Evento* | *Super Chats y regalos* u otro. |  |
| *Cantidad mínima* | Cantidad para activarla. |  |
| *Permiso y espera* | Permiso y frecuencia. |  |

| Opción | Qué hace | De fábrica |
|---|---|---|
| *Avisar cuando se muestra en el vídeo* | La voz dice «Alerta Gracias por el Super Chat en el vídeo, de Ana.». | Desmarcada |

### <a id="mensajes-automaticos"></a>Mensajes automáticos

Los mensajes automáticos aparecen solos cada cierto tiempo. Con la sesión de Google iniciada y un directo de YouTube conectado, el público ve la imagen y el texto en el vídeo. El texto aparece en el chat y la voz lee el mensaje. Para crear uno:

1. En *Mensajes automáticos*, pulsa *Agregar*.
2. Escribe el *Nombre* y el *Texto*.
3. Elige una imagen en *Medio* y *Chat y vídeo* en *Mostrar en*.
4. Escribe el *Intervalo mínimo, en minutos* y pulsa *Aceptar*.

`F2` dice qué hay en el vídeo. Campos comunes: [Contenido](#contenido).

| Campo | Qué hace | De fábrica |
|---|---|---|
| *Nombre* | Su nombre. |  |
| *Intervalo mínimo, en minutos* | Tiempo entre mensajes. |  |

También puedes duplicarlos, ordenarlos, escucharlos, exportarlos e importarlos. Los de vídeo entran animados en OBS, quedan sus segundos, aparecen uno por vez y respetan *Mensajes del chat entre uno y otro*.

YouTube bloquea los enlaces: escribe el nombre de usuario. Si devuelve un error, los mensajes se detienen y Guyrapu avisa una vez. `Supr` elimina el mensaje elegido.

### <a id="encuestas"></a>Encuestas

Las encuestas recogen votos: escribes pregunta, opciones y duración, eliges *Vídeo* e inicias la encuesta desde *Interacción*. El público la ve con los votos y el tiempo, y vota con `!1` o `!2` desde cualquier chat. `Ctrl+Alt+Mayús+I` lee la encuesta y `Ctrl+Alt+Mayús+E` la cierra antes de tiempo. La voz dice «Quedan 10 segundos de la encuesta» y «Va ganando Uno, con 3 votos» al cambiar quien gana.

| Opción | Qué hace | De fábrica |
|---|---|---|
| *Avisar cuando quedan 10 segundos y cuando cambia quién gana* | Calla estos avisos. | Marcada |

### <a id="preguntas"></a>Preguntas

El público deja preguntas con `!pregunta` o `!q`, una por persona. *Preguntas* muestra la cola al día. Selecciónala y pulsa *Mostrar en el vídeo*: aparece en la tarjeta. `Ctrl+Alt+Mayús+R` lee la primera de la cola. Puedes marcarla como respondida, eliminarla o vaciar la cola. Cada pregunta tiene su estilo.

### <a id="metas"></a>Metas

Las metas siguen el avance del directo: cuentan me gusta, seguidores, miembros, regalos o Super Chats, con tu objetivo, estilo y festejo. Al cumplirse, suena un aviso y el público ve la tarjeta; el avance fijo, «Seguidores: 12 de 50», se actualiza solo.

La voz dice «Meta Seguidores: a la mitad, 25 de 50» y, al 90 por ciento, «Meta Seguidores: cerca del objetivo, 45 de 50». Las de me gusta de TikTok siguen su número, con los llegados antes de conectar el chat.

| Opción | Qué hace | De fábrica |
|---|---|---|
| *Avisar a la mitad y cerca del objetivo* | Calla estos avisos. | Marcada |

### <a id="medios"></a>Medios

La carpeta *Medios* está junto a la aplicación; *Abrir carpeta* la abre en el Explorador. Copia ahí una imagen (`.png`, `.jpg`, `.jpeg`, `.bmp`, `.gif`), un vídeo (`.mp4`, `.webm`, `.mov`, `.mkv`) o un sonido (`.wav`, `.mp3`, `.ogg`, `.m4a`) y aparece al volver a la página. *Escuchar* reproduce el medio y dice su nombre y descripción; otra vez o `Esc` lo detiene. El público lo oye o lo ve si un comando o una alerta lo muestra en el vídeo.

*Describir imagen* pide a la inteligencia artificial una frase sobre la imagen o el GIF, para que `F2` y la lista digan qué ve el público. Sonidos y vídeos se igualan de volumen al agregarlos. *Volumen de los medios en el vídeo* los equilibra con la voz y el juego. El *Volumen* de sonidos y vídeos, en *Agregar medio* o *Editar medio*, va de 0 a 200 y se suma a la igualación y al volumen general; *Escuchar* lo usa.

*Crear comando* abre el cuadro con ese medio y un nombre sugerido; al aceptar, Guyrapu dice «Comando agregado» y queda en *Comandos*. Puedes agregar, editar, duplicar, exportar e importar medios; *Eliminar* borra también el archivo.

### <a id="estilos"></a>Estilos

Los estilos definen fuente, colores por nombre, fondo, zona y animación de los mensajes del vídeo. En *Estilos* puedes crearlos, duplicarlos, exportarlos e importarlos. Pulsa *Establecer como predeterminado…* en un estilo para usarlo en los comandos. Cada estilo puede ser predeterminado de mensajes automáticos, comandos, alertas, encuestas o metas, y cada elemento usa el de su tipo. *Probar*, aquí y en *Mensajes automáticos*, arma la tarjeta fuera del aire y dice dónde aparece, cuánto ocupa y si tiene problemas de fuente o contraste.

### <a id="palabras-bloqueadas"></a>Palabras bloqueadas

Las palabras bloqueadas se tapan en el nombre y el texto del público que muestran las respuestas de los comandos. Por ejemplo, `spam` pasa a `***`. Un texto casi todo de símbolos no se muestra.

### <a id="probar-sin-directo"></a>Probar sin directo

*Probar sin directo…*, en el menú *Interacción*, y el botón *Probar sin directo* ensayan sin salir al aire. No se puede abrir con un directo conectado. Con OBS cerrado, un cuadro avisa de que lo que va al vídeo no se verá y ofrece *Abrir OBS*, *Continuar sin OBS* o *Cancelar*.

En *Plataforma* eliges YouTube o TikTok. *Tipo*: en YouTube, *Mensaje*, *Super Chat*, *Membresía*; en TikTok, *Mensaje*, *Regalo*, *Seguidor nuevo*, *Me gusta*, *Directo compartido*. YouTube muestra también *Rol*: *Público*, *Moderador*, *Propietario del canal*. Escribes el autor y lo que pida el tipo, y pulsas *Enviar*.

`Ctrl+Mayús+F2` o *Describir cómo se ve* piden a la inteligencia artificial que describa cómo quedó en el vídeo lo último enviado, aunque no esté en pantalla.

*Resultados* guarda por envío la hora, lo enviado y la respuesta. Por ejemplo: «Respondió el comando !hola.», «Respondió la alerta Gracias por el Super Chat.», «Voto contado en la encuesta», «Pregunta agregada a la página Preguntas.» o «La meta avanzó a 12 de 50.». Si nada responde:

- «ningún comando ni alerta usa ese mensaje» o «ninguna alerta usa ese evento», sin coincidencia.
- «el comando … está en espera, faltan … segundos», o lo mismo para una alerta.
- «el comando … es solo para …», si el permiso excluye al autor; «el comando … está en pausa» o «los comandos están en pausa», si están detenidos.

Lo que va al vídeo se ve en OBS como en un directo, sin publicar en los chats ni leerlo la voz. Al cerrar, termina el ensayo y se descarta lo dejado.

### Atajos globales

Los atajos globales `Ctrl+Alt+Mayús` de la interacción funcionan aunque el foco esté en otra aplicación. Pausan, omiten y vacían lo que aparece en el vídeo.
 Silencian los medios y activan el modo pánico. Activan o desactivan los mensajes automáticos y pausan los comandos. Cierran la encuesta, leen la siguiente pregunta y dicen el estado de la interacción. Están en la tabla [Atajos de teclado](#atajos-de-teclado), en la familia *Interacción en directo*.

## <a id="descargas"></a>Descargas e historial

El *Administrador de descargas* guarda vídeos, audio o listas de YouTube en
MP4, WebM, MP3 o M4A, dos a la vez. Queda en la carpeta Descargas, junto a la
aplicación. El *Historial de directos* guarda lo que viste por plataforma.

### Descargar

1. Abre *Administrador de descargas* con `Ctrl+Mayús+D`.
2. Busca en *Buscar en YouTube* y pulsa `Espacio` sobre un resultado para
   reproducirlo en la música sin descargarlo.
3. Pulsa *Mostrar más*: se alcanza siempre con `Tab` y dice cuándo no hay más.

NVDA nombra las listas de resultados y descargas. Si una descarga no avanza en
dos minutos, Guyrapu la interrumpe y avisa con un error; *Reintentar* la retoma.
Si se perdió la conexión, el error lo dice sin código. Si fallan, usa
*Actualizar yt-dlp…*, en el menú *Herramientas*.

### Ver el historial

Tiene una pestaña para YouTube y otra para TikTok. Cada lista tiene menú
contextual. Una pestaña vacía dice que no hay entradas de esa plataforma.

## Estado por voz

*Anunciar estado*, en el menú *Voz*, resume conexión, directo, espectadores,
mensajes leídos y donaciones con frases cortas y uniformes. Con YouTube y
TikTok, los espectadores
son de las dos plataformas. Se elige en *Preferencias*, categoría *Estado (F2)*.
Dos veces, abre *Estado de la sesión*, con un dato por línea.

En *Preferencias*, *Lo que dice F2* es una sola lista con casillas.

| Tecla | Acción |
|---|---|
| `Flecha arriba` / `Flecha abajo` | Recorrer la lista |
| `Espacio` | Marcar o desmarcar la fila |

Con `F2`, dice qué parte de los fotogramas del último minuto se vio con
retraso, lo que se ve a tirones, aunque no haya avisos de sobrecarga.
`Ctrl+Alt+Mayús+I` dice la interacción: encuesta con votos, batalla, meta, lo
que se ve en el vídeo y cuántas preguntas esperan. Si no hay nada, lo dice.

## <a id="ia"></a>Preguntar a la IA

Una inteligencia artificial mira una captura de OBS y describe lo que ve,
como una fuente en negro. Necesita OBS abierto y clave de un proveedor.

### Preparar la consulta

1. Elige en *Preferencias*, categoría *Inteligencia artificial*, el proveedor
   (Google Gemini, OpenAI, Anthropic u OpenRouter), la clave y el modelo.
2. Al actualizar los modelos, prueba el elegido con tu clave y avisa si no
   responde o es de pago.

La clave queda en el Administrador de credenciales de Windows. Si el formato
no es el esperado, avisa y ofrece usarla de todos modos.

### Consultar

1. Abre *Preguntar a la IA sobre la imagen…*, en el menú *Inteligencia artificial*.
2. Con *Agregar captura*, elige una escena, una fuente o el fotograma del
   reproductor, con OBS abierto o cerrado.
3. Escribe la pregunta en *Mensaje*.

| Tecla | Acción |
|---|---|
| `Ctrl+F2` | Describir la escena con frases cortas |
| `Ctrl+Mayús+F2` | Consulta rápida: envía la escena y lee la respuesta |
| `Ctrl+C` | Copiar el mensaje elegido |
| `Ctrl+S` | Guardar la conversación |

*Consulta rápida a la IA* envía la escena y lee la respuesta sin abrir
ventanas; con OBS cerrado describe el fotograma del reproductor y en modo
solo audio dice que no hay imagen. Si se cancela, avisa.

La conversación tiene menú contextual. *Guardar conversación…*, en el menú de
*Conversación*, guarda todo en un archivo de texto. La IA cita el
texto de carteles, alertas y del chat del vídeo tal como está escrito. Con
modelos que lo permiten, las respuestas son más parejas.

La captura y lo que escribas van al proveedor; el primer envío pide
confirmación. Una captura en negro, como la de la cortina de pantalla de NVDA,
no se envía: cambia en OBS el método de captura a Windows 10.

## <a id="aplicaciones-ia"></a>Aplicaciones de IA

Una aplicación de IA de este equipo, como Claude Code, consulta y maneja
Guyrapu como lo haría quien lo usa, y Guyrapu dice cada cambio. A diferencia
de «Preguntar a la IA», esta aplicación lee el estado y el manual y puede
actuar sobre OBS y los ajustes.

1. Abre *Preferencias*, categoría *Aplicaciones de IA*.
2. Activa *Permitir que una aplicación de IA de este equipo use Guyrapu*.
3. Elige la aplicación en *Aplicación de IA:* y pulsa *Copiar configuración*
   para pegarla en esa aplicación.
4. Pulsa *Abrir registro de pedidos* para ver lo que pidió.

| Opción | Qué hace | De fábrica |
|---|---|---|
| *Permitir que una aplicación de IA de este equipo use Guyrapu* | Abre el canal para que la aplicación use Guyrapu. | Desmarcada |
| *Solo mirar: la aplicación de IA no puede cambiar nada* | La aplicación solo puede leer. | Desmarcada |
| *Agregar fuentes y cambiar lo que capturan mientras transmites* | Permite esos cambios en la escena al aire. | Marcada |
| *Avisar los cambios de la aplicación de IA* | Elige *Con sonido y texto*, *Solo con sonido* o *No avisar*. | Con sonido y texto |

| Área | Qué puede hacer |
|---|---|
| Estado y manual | Leer el estado de Guyrapu y el manual instalado. |
| Escenas | Listarlas, describirlas, crearlas, renombrarlas, duplicarlas, eliminarlas y cambiar de escena, también al aire. |
| Fuentes | Agregar capturas de ventana, juego y pantalla, imágenes, multimedia, páginas web y texto; eliminarlas, renombrarlas, cambiar lo que capturan y transformarlas. |
| Diseños y disposiciones | Aplicar diseños de fábrica o guardados y deshacerlo; guardar con un nombre la disposición de una escena y aplicarla después. |
| Audio | Ver fuentes de audio, silenciarlas, cambiar el volumen, aplicar filtros del micrófono, elegir micrófono y monitorización y decir si hay señal. |
| Cámara | Agregar cámara, decir si se ve negra, ver y cambiar el fondo virtual y decir cómo quedó. |
| Ver la escena | Mirar escenas en imagen; si no ve imágenes, pedir su descripción en texto a la IA de *Preferencias*, con gasto de su cuota; leer el perfil de OBS sin la clave de transmisión. |
| Perfiles de OBS | Leer y cambiar resolución, fotogramas, codificador, tasa de bits, audio y grabación según la ventana de perfiles, sin cambiar la clave ni nada al aire. |
| Ajustes de Guyrapu | Leer y cambiar ajustes como en *Preferencias*: voces, avisos del directo, formato de lectura, cola, pedidos de música, creación de directos de YouTube, numeración de descargas, IA y su proveedor y modelo, cámara y clips de OBS. |
| Informes de problemas | Armar un informe sin datos personales ni texto del público y publicarlo en GitHub solo con aprobación. |

La clave de transmisión nunca se da a conocer. Con *Solo mirar: la aplicación
de IA no puede cambiar nada* activada, la aplicación no cambia nada. Solo puede
agregar fuentes y cambiar lo que capturan al aire si esa opción está activada; una fuente
agregada a la escena al aire entra oculta hasta que comprueba qué muestra. Cada
aviso dice qué aplicación lo hizo.

Para saber qué puede hacer, pregúntale a la aplicación de IA, por ejemplo
«¿Qué puedes hacer con Guyrapu?». Contesta con esta sección.

## Sesión de Google

La sesión de Google permite moderar, escribir en el chat, comentar vídeos y
crear el directo de YouTube. Sin ella, todo lo demás funciona.

1. Abre *Preferencias*, categoría *YouTube*.
2. Pulsa *Iniciar sesión* y autoriza en el navegador.

Las sesiones de YouTube y Restream se guardan cifradas con tu cuenta de
Windows: al copiar la carpeta de la aplicación a otro equipo, vuelve a
iniciarlas. La cuota diaria de YouTube es compartida. La cuota estimada se
actualiza una vez por semana con los costos que publica Google. Para tener una
propia, consulta la [guía de configuración de la API](../CONFIGURACION_API.md).

## <a id="preferencias"></a>Preferencias

*Preferencias…*, en el menú *Herramientas*, reúne la configuración por
categorías. Los cambios se aplican al pulsar *Guardar*. Cada categoría se
prepara la primera vez que la eliges, para que la ventana abra más rápido. Las
preferencias se guardan en `config.ini` y `sounds.ini`, en la carpeta `data`
junto a la aplicación.

| Opción | Qué hace | De fábrica |
|---|---|---|
| *Idioma* | Idioma de la interfaz, se aplica al reiniciar. | Según Windows |
| *Canal de actualización* | Ofrece solo versiones estables o también beta. | Estable |
| *Mostrar avisos importantes también en un cuadro de mensaje* | Muestra en un cuadro el resultado de lo que haces. | Desmarcada |

En *General* también se exportan, se importan y se restablecen las
preferencias.

### Cambiar un atajo

En la categoría *Atajos*, cada acción tiene un botón con su atajo. Pulsa el
botón y después la combinación nueva. Si ya está en uso o no es de esa familia,
Guyrapu dice por qué y sigue esperando. Los atajos fijos se alcanzan con `Tab`:
se oye su combinación y que no se pueden cambiar. *Restablecer atajos de
fábrica* devuelve los atajos originales.

| Tecla | Acción |
|---|---|
| `Intro` | Dejar la acción sin atajo |
| `Esc` | Cancelar |

## Atajos de teclado

Cada familia de atajos usa sus propias teclas modificadoras para actuar sin
abrir menús.

### Fijos

| Atajo | Acción |
|---|---|
| `F1` | Abrir el manual en la sección de la ventana |
| `F6` / `Mayús+F6` | Región siguiente o anterior |
| `Ctrl+Tab` | Cambiar de pestaña |
| `Alt+F4` | Salir |

### Reproductor (Ctrl)

| Atajo | Acción |
|---|---|
| `Ctrl+P` | Reproducir o pausar |
| `Ctrl+Flecha izquierda` / `derecha` | Retroceder o avanzar 1 minuto |
| `Ctrl+Flecha arriba` / `abajo` | Subir o bajar el volumen del reproductor |
| `Ctrl+Fin` | Ir al directo |
| `Ctrl+D` | Detener la reproducción |
| `Ctrl+M` | Silenciar o activar el audio |
| `Ctrl+F` | Pantalla completa |

### Chat (Alt)

| Atajo | Acción |
|---|---|
| `Alt+Intro` | Ir al cuadro de escritura |
| `Alt+B` | Buscar en el chat |
| `Alt+P` | Participación en el chat |

### Ventanas (Ctrl+Mayús)

| Atajo | Acción |
|---|---|
| `Ctrl+Mayús+B` | Buscar en Guyrapu |
| `Ctrl+Mayús+N` | Avisos recientes |
| `Ctrl+Mayús+P` | Preferencias |
| `Ctrl+Mayús+A` | Mensajes automáticos |
| `Ctrl+Mayús+H` | Historial de directos |
| `Ctrl+Mayús+R` | Restream |
| `Ctrl+Mayús+D` | Administrador de descargas |
| `Ctrl+Mayús+M` | Música |
| `Ctrl+Mayús+I` | Preguntar a la IA sobre la imagen |
| `Ctrl+Mayús+O` | Panel de OBS |

### Directo y OBS (Alt+Mayús)

| Atajo | Acción |
|---|---|
| `Alt+Mayús+C` | Conectar |
| `Alt+Mayús+D` | Desconectar |
| `Alt+Mayús+L` | Ir a la lista del panel actual |
| `Alt+Mayús+E` | Copiar el enlace del directo |
| `Alt+Mayús+I` | Marcar incidencia |
| `Alt+Mayús+M` | Silenciar el micrófono de OBS |
| `Alt+Mayús+G` | Iniciar o detener la grabación |
| `Alt+Mayús+P` | Pausar o reanudar la grabación |
| `Alt+Mayús+R` | Guardar un clip |
| `Alt+Mayús+A` | Avisar si OBS se sobrecarga |
| `Alt+Mayús+O` | Mostrar OBS |

### Voz y lectura (teclas F)

| Atajo | Acción |
|---|---|
| `F2` | Anunciar el estado. Dos veces, abrir la lista |
| `F3` | Anunciar el autor del último mensaje |
| `F4` | Silenciar la lectura |
| `F5` | Pausar o reanudar la lectura |
| `F7` | Silenciar los sonidos |
| `F8` | Detener la voz actual |
| `F9` / `F10` | Bajar o subir la velocidad de la voz |
| `F11` / `F12` | Bajar o subir el volumen de la voz |
| `Ctrl+F9` / `Ctrl+F10` | Bajar o subir el tono de la voz |
| `Ctrl+F2` | Describir la escena de OBS |
| `Ctrl+Mayús+F2` | Consulta rápida a la IA |
| `Ctrl+F3` | Anunciar el encuadre de cámara. Dos veces, guía con pitidos |
| `Ctrl+Mayús+F3` | Avisar si el rostro queda fuera del encuadre |
| `Alt+F3` | Mostrar u ocultar la cámara |

### Interacción en directo (Ctrl+Alt+Mayús)

| Atajo | Acción |
|---|---|
| `Ctrl+Alt+Mayús+P` | Pausar o reanudar la cola del vídeo |
| `Ctrl+Alt+Mayús+S` | Omitir el mensaje del vídeo |
| `Ctrl+Alt+Mayús+V` | Vaciar la cola del vídeo |
| `Ctrl+Alt+Mayús+M` | Silenciar o activar los medios |
| `Ctrl+Alt+Mayús+Q` | Activar o desactivar el modo pánico |
| `Ctrl+Alt+Mayús+A` | Activar o desactivar los mensajes automáticos |
| `Ctrl+Alt+Mayús+C` | Pausar o reanudar todos los comandos del chat |
| `Ctrl+Alt+Mayús+E` | Cerrar la encuesta |
| `Ctrl+Alt+Mayús+R` | Leer la siguiente pregunta |
| `Ctrl+Alt+Mayús+I` | Estado de la interacción |
| `Ctrl+Alt+Mayús+D` | Volver a aplicar el último diseño de la escena al aire |

El ensayo *Probar sin directo…* y los atajos globales se explican en
[Interacción](#interacción).

### Música (Ctrl+Alt)

| Atajo | Acción |
|---|---|
| `Ctrl+Alt+Espacio` | Reproducir o pausar |
| `Ctrl+Alt+Flecha derecha` / `izquierda` | Canción siguiente o anterior |
| `Ctrl+Alt+Flecha arriba` / `abajo` | Subir o bajar el volumen |
| `Ctrl+Alt+Mayús+Flecha derecha` / `izquierda` | Avanzar o retroceder 10 segundos |
| `Ctrl+Alt+T` | Anunciar la canción actual |
| `Ctrl+Alt+M` | Silenciar o activar |
| `Ctrl+Alt+D` | Detener |
| `Ctrl+Alt+A` | Orden aleatorio |
| `Ctrl+Alt+R` | Cambiar la repetición |

### Filtro y mensajes recientes del chat (Ctrl+Mayús)

| Atajo | Acción |
|---|---|
| `Ctrl+Mayús+'` | Filtro anterior del chat |
| `Ctrl+Mayús+¿` | Filtro siguiente del chat |
| `Ctrl+Mayús+1` | Leer el último mensaje |
| `Ctrl+Mayús+2` a `Ctrl+Mayús+9` | Leer del segundo al noveno desde el final |
| `Ctrl+Mayús+0` | Leer el décimo desde el final |

Los dos atajos del filtro usan las teclas a la derecha del cero y recorren
la lista del chat en el orden del menú, con vuelta en los extremos. En el
teclado de España son `Ctrl+Mayús+'` y `Ctrl+Mayús+¡`; en el de Estados
Unidos, `Ctrl+Mayús+-` y `Ctrl+Mayús+=`.

| Opción | Qué hace | De fábrica |
|---|---|---|
| *Usar atajos del chat en cualquier aplicación* | Los atajos funcionan con otra aplicación en primer plano. | Desmarcada |

Si otra aplicación ya usa una de estas combinaciones, suena un tono y Guyrapu
dice cuál.

## Actualizar

El cuadro de actualización busca una versión nueva, muestra sus novedades y
la instala. Se abre con *Buscar actualizaciones…*, en el menú *Ayuda*.

1. Lee las novedades y confirma la instalación.
2. Pulsa *Abrir página* para verlas en la web.

Guyrapu se cierra y vuelve a abrirse en alrededor de un minuto, y conserva la
carpeta `data`, las descargas y los sonidos propios. Si la versión nueva no
abre, recupera sola la anterior. *Canal de actualización*, en *Preferencias*,
categoría *General*, elige entre versiones estables y beta.

## Problemas frecuentes

Los problemas habituales y qué hacer en cada caso.

### No hay voces

Agrega una voz en *Configuración, Hora e idioma, Voz*, o elige el motor
OneCore en *Preferencias*, categoría *Voces*. Las voces neurales de Windows
11 no aparecen en SAPI 5.

### «Windows protegió tu PC»

El aviso aparece porque el ejecutable no está firmado. Elige *Más
información* y después *Ejecutar de todos modos*.

### El antivirus avisa

Es un falso positivo frecuente en las aplicaciones que se distribuyen sin
instalador. Agrega la carpeta de Guyrapu a las exclusiones del antivirus.

### El chat no se ve en el vídeo

*Anunciar estado* dice si el chat en el vídeo está activo y si OBS lo
muestra. Si OBS no lo muestra, revisa la fuente en la pestaña *Escena* del
*Panel de OBS*.

### Informar de un error

*Informar de un problema…*, en el menú *Ayuda*, arma un informe para avisar de
un error. No incluye datos personales ni lo que escribe el público. Lo abre en
GitHub con el formulario ya cargado, o lo copia o lo guarda en un archivo.

*Abrir carpeta de registros*, en el menú *Ayuda*, abre la carpeta `data`.
Reproduce el problema y envía los archivos `guyrapu.log`,
`guyrapu-debug.log` y, si Guyrapu se cerró solo, `guyrapu-fallos.log`.

## Licencia

Guyrapu se distribuye con la licencia GPL-3.0. Consulta el archivo
[LICENSE](../../LICENSE).

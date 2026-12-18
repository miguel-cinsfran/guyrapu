# Guyrapu, manual de uso

Guyrapu lee en voz alta el chat de los directos de YouTube y TikTok, y
maneja OBS Studio y Restream desde el teclado. Está pensado para personas
ciegas o con baja visión que transmiten, y se prueba con NVDA.

Versión 3.0.0 beta 10 · Windows 10 y 11 · [Novedades](CHANGELOG.md)

## Instalación

Descomprime el ZIP en cualquier carpeta y abre `Guyrapu.exe`. No hace falta
instalar nada ni tener permisos de administrador.

Se necesita Windows 10 u 11, conexión a internet y al menos una voz de
Windows, que se agrega en *Configuración, Hora e idioma, Voz*. ElevenLabs es
opcional y requiere una cuenta propia.

## La ventana principal

Al abrir Guyrapu, el foco está en el campo *Enlace o ID*. Pega el enlace de
un directo o de un vídeo y pulsa *Conectar*. La lista *Recientes* ofrece los
directos que ya abriste.

La ventana tiene tres regiones: *Conexión*, *Contenido* y *Reproductor*. En
*Contenido* están las pestañas *Chat del directo*, *Comentarios* e
*Información*. Cada cambio de región o de pestaña se anuncia.

Los comandos del menú que abren un cuadro terminan en puntos suspensivos.
*Ir al chat del directo*, *Ir a comentarios* e *Ir al reproductor* se escriben en
minúscula después de «Ir a». Los cuadros de prueba tienen el botón *Iniciar*,
y en música el comando es *Cambiar nombre de la lista*. Los botones *Cancelar*
y *Cerrar* tienen letra de acceso, como el resto de los comandos.

`F1` abre el manual en la sección de la ventana abierta. Cuando abres el
historial, OBS, Restream o los ajustes de perfil, el foco queda en el primer
control útil.

Los botones y las listas que están cargando o esperando siguen en el recorrido
con `Tab` y dicen qué pasa: *Cargar listas* dice que está cargando, *Capturar*
dice si carga las fuentes o está capturando, *Enviar* dice que espera,
*Comprobar clave* dice que se está comprobando, y *Calidad* dice
cuando el formato no tiene calidad. *Aceptar* dice por qué no hay nada para
elegir en los cuadros de fuentes, y una lista vacía dice por qué. Las acciones
de OBS sin conexión siguen en el recorrido, dicen «sin conexión con OBS» y al
pulsarlas avisan que OBS no está conectado. Con un chat conectado, el campo
del enlace sigue en el recorrido con `Tab` y se puede leer; para cambiarlo hay
que desconectar. Las esperas suenan mientras duran y suenan listo o error al
terminar.

| Tecla en la lista Recientes | Acción |
|---|---|
| `Intro` | Abrir el directo |
| `Supr` | Eliminarlo del historial |

## <a id="chat"></a>El chat

Cada mensaje se lee con la voz elegida y lleva un sonido según quién
escribe (propietario del canal, moderador, cuenta verificada o miembro) y
según lo que es (Super Chat, membresía o regalo de TikTok). Los Super Chats y
los stickers de YouTube suenan según su monto, con los mismos tres sonidos de
los regalos de TikTok: chico, mediano y grande.

Con *Traducir chat*, en el menú *Chat* y en *Preferencias*, categoría
*Lectura*, los mensajes en otro idioma se leen y se muestran traducidos, con
el idioma original al final. Viene desactivada.

Si el chat se interrumpe solo en pleno directo, suena como una desconexión, y
al volver, como una reconexión. Es distinto de conectarlo o desconectarlo a
mano.

En la lista del chat, las flechas pasan de un mensaje a otro, y al escribir
unas letras el foco salta al primer autor que empieza así. El menú
contextual copia el mensaje, silencia al autor durante la sesión y le asigna
un alias. Con la sesión de Google iniciada, también suspende al autor o lo
oculta del canal. Al llegar al principio o al final suena un aviso. El menú
muestra la tecla de cada acción y `Mayús+F10` también lo abre.

Los mensajes que son un comando, como `!discord`, o un voto, como `!1`, tienen
su propio modo de lectura en *Preferencias*, categoría *Eventos del directo*.
De fábrica se ven en la lista sin leerse.

En el menú *Chat*, *Filtro de mensajes* elige qué aparece en la lista: *Todos*,
*Solo texto*, *Super Chats*, *Membresías*, *Avisos* y *Comandos*. Con *Comandos*
solo se ven los mensajes que piden un comando, como `!risa`, tanto al llegar
como al cambiar de filtro.

Cuando el chat va lleno, el aviso de mensajes descartados dice que los
mensajes están en la lista del chat y que `F10` sube la velocidad de la voz
para seguir el ritmo. No recomienda leer solo el nombre.

*Buscar en el chat…*, en el menú *Chat* o con `Alt+B`, encuentra un texto en
los mensajes del directo y lleva al mensaje. *Participación en el chat…*, en
el mismo menú o con `Alt+P`, muestra cuántos mensajes escribió cada persona,
suma sus regalos y Super Chats y permite ordenar por regalos y guardar el
resumen como texto, para agradecer al terminar el directo.

En TikTok, Guyrapu solo lee: TikTok no ofrece una forma oficial de comentar
ni de moderar. Los nombres con letras decorativas se leen como texto normal,
cada persona que sigue se anuncia una sola vez por directo y al reconectar no
se repiten comentarios.

Con un perfil de Restream que lee el chat de YouTube y el de TikTok, los dos
llegan a la misma lista y cada fila dice de qué plataforma es. Al empezar el
directo, el chat de TikTok puede tardar en conectarse: Guyrapu espera hasta
3 minutos y avisa una vez que TikTok todavía no deja leer el chat. En
*Preferencias*, categoría *Eventos del directo*, *Sonido propio de cada
plataforma* elige si los mensajes de TikTok tienen su sonido siempre, solo
con varios chats o nunca, y *Anunciar qué plataforma tiene cada mensaje
cuando hay varios chats* hace que la voz también lo diga.

### Eventos del directo

Las entradas, los me gusta, los seguidores, los regalos, las encuestas, las
metas y las batallas de TikTok se configuran en *Preferencias*, categoría
*Eventos del directo*. Cada evento tiene una lista con estos modos:

- *Voz principal y sonido* y *Voz secundaria y sonido*: aparece en la
  lista, suena y se lee con esa voz.
- *Voz principal sin sonido* y *Voz secundaria sin sonido*: aparece y se
  lee con esa voz, sin su sonido.
- *Solo sonido*: aparece y suena, sin leerse.
- *Solo en la lista*: aparece sin sonido y sin leerse.
- *Desactivado*: no aparece.

*Agrupar entradas* y *Agrupar me gusta* juntan en una fila lo que llega en
pocos segundos, como «Ana, Beto y Caro entraron». Con *Avisar al momento la
primera entrada*, marcada de fábrica, la primera persona que entra se anuncia
enseguida y solo se agrupan las que llegan durante la espera.

### Formato de lectura

El formato decide qué parte del mensaje se lee. Se elige en *Preferencias*,
categoría *Lectura*.

| Formato | Ejemplo |
|---|---|
| Nombre y mensaje | «Lucía: hola a todos» |
| Mensaje y después el nombre | «hola a todos, de Lucía» |
| Solo el mensaje | «hola a todos» |
| Solo el nombre | «Lucía» |

Las palabras y los usuarios que no se leen se escriben en la categoría
*Filtros*.

### Alias

Un alias cambia cómo se lee el nombre de un autor, por ejemplo uno hecho de
letras y números. En el menú contextual de un mensaje, elige *Asignar alias
a <autor>…*. El alias vale también para los mensajes anteriores, y la
moderación sigue actuando sobre la cuenta real. Para eliminarlo, deja el
campo vacío.

### Escribir en el chat

El cuadro *Mensaje* está después de la lista del chat. Para escribir hace
falta la sesión de Google y un directo de YouTube con el chat abierto. Si
falta algo, el botón *Enviar* lo dice en su nombre. Cada mensaje admite
hasta 200 caracteres.

| Tecla en el cuadro Mensaje | Acción |
|---|---|
| `Intro` | Enviar el mensaje |
| `Mayús+Intro` | Insertar un salto de línea |

En un vídeo publicado, la pestaña *Comentarios* lee los comentarios, y con
la sesión de Google permite comentar y responder. *Cargar más* y *Recargar
comentarios* se alcanzan siempre con `Tab` y dicen por qué no pueden hacer
nada. En la
lista, *Responder…* aparece siempre: sin sesión de Google dice por qué no se
puede usar, y `Mayús+F10` abre el menú con la tecla de cada acción.

## <a id="voces"></a>Voces y sonidos

Guyrapu lee con SAPI 5 y OneCore, que vienen con Windows, y con ElevenLabs,
que requiere una cuenta. Las voces de Phonon y de Piper se instalan desde
*Administrar voces*, en el menú *Voz* o desde el botón del mismo nombre en
*Preferencias*, categoría *Voces*, y aparecen en esa categoría una vez
instaladas. El motor y la voz se eligen ahí. La velocidad, el volumen y el
tono se ajustan con deslizadores anchos, como el
deslizador del volumen de la música y el de los medios. *Probar voz* reproduce
una muestra con cualquier motor. Las voces locales dicen su idioma. La voz secundaria puede
usar otro motor. Si una voz local falla o ElevenLabs falla por la red o por
falta de saldo, Guyrapu lee con la *Voz de Windows de respaldo* y lo avisa una
vez. Con Phonon o Piper se elige
también la salida de audio de la voz del chat, por ejemplo los auriculares,
para que no entre al directo. La voz se elige en *Preferencias*, categoría
*Voces*: el menú *Voz* no tiene submenú para elegir voz.

Cada tipo de mensaje, evento y aviso tiene su sonido. En la categoría
*Sonidos* se elige el tema, *Predeterminado* o *Suave*, y se desactiva cada
sonido por separado. La página muestra los sonidos agrupados por familia y
dice la familia de cada uno. Tiene menú contextual con *Reproducir sonido*,
suena al llegar al borde con las flechas y busca al teclear, como las demás
listas. En inglés, los nombres salen traducidos. Las esperas suenan mientras
duran y suenan listo o error al terminar: cargar las listas del directo de
YouTube, agregar una captura a la IA, pedir el micrófono a OBS, conectar
Restream, iniciar sesión en YouTube, comprobar claves en *Preferencias*,
cargar la carpeta de música y buscar actualizaciones. El sonido de espera suena
al conectar y en las demás esperas, y no se parece al de desconectado.

*Licencias de las voces*, en el menú *Ayuda*, abre en el navegador la licencia
de cada paquete de voces que se puede descargar.

### Administrar voces

*Administrar voces…*, en el menú *Voz*, abre la ventana del mismo nombre.
También se abre desde el botón *Administrar voces…* de *Preferencias*,
categoría *Voces*. Con `Tab` se recorren los controles en este orden:
*Idioma*, *Motor de voz*, *Buscar voz*, *Voces*, *Detalles*, *Instalar*,
*Actualizar*, *Eliminar*, *Vista previa de voz* y *Cerrar*. En *Buscar voz*,
la flecha abajo baja a la lista de voces sin salir del cuadro. En *Voces* la
selección es múltiple: `Intro` oye la vista previa y `Supr` elimina los
paquetes elegidos.

Para instalar una o varias voces, selecciónalas en *Voces* y pulsa *Instalar*.
Las voces elegidas se descargan e instalan juntas, con una sola espera que
se puede cancelar. Con Phonon se instalan todas las voces del idioma juntas,
porque el paquete es el idioma entero. *Actualizar* y *Eliminar* actúan sobre
los paquetes ya instalados, y *Eliminar* pide confirmación.

Cada fila de *Voces* dice el nombre de la voz, su género, su idioma, la
calidad o la edad que publica el motor, el estado del paquete y un aviso
cuando la licencia limita el uso. *Detalles* muestra el nombre del paquete,
el motor, la calidad de cada voz de Piper, la edad de cada voz de Phonon, el
idioma, la cantidad de voces, el tamaño, el estado, la licencia y el uso.
La calidad de Piper puede ser muy baja, baja, media o alta. La edad de
Phonon puede ser joven, adulto joven, adulto, mediana edad o adulto mayor.

El uso de cada paquete aparece en la fila como aviso y en *Detalles* con una
frase: «Uso: libre, también comercial.», «Uso: solo no comercial. Un directo
con ingresos es uso comercial.», «Uso: solo investigación. La voz parte de
datos con licencia de investigación.» o «Uso: sin confirmar. La ficha de la
voz no indica su licencia o de qué datos parte.». La licencia de cada
paquete está en *Detalles*, con su enlace, y en *Licencias de las voces*, del
menú *Ayuda*.

*Vista previa de voz* reproduce la muestra de la voz elegida, igual que
`Intro` en la lista. En Phonon, la vista previa usa la muestra más larga de
cada voz.

### Las familias de sonidos

Las familias aparecen en este orden, y cada una dice qué clase de aviso
suena con ella:

- *Completado*: lo que pediste salió bien. *Texto copiado* suena con
  `copiar.wav`, y el resto de la familia usa el mismo archivo: *Acción
  completada*, *Voz cambiada*, *Mensaje enviado*, *Comentario publicado*,
  *Acción de moderación*, *Cola de lectura vaciada*, *Clip guardado*,
  *Captura agregada*, *Búsqueda con resultados*, *Búsqueda sin resultados*,
  *Descarga agregada a la cola* y *Actualización lista para instalar*.
- *Error*: lo que pediste no se pudo hacer. *Error* suena con `error.wav`, y
  el resto de la familia usa el mismo archivo: *Error de la IA*, *Búsqueda
  fallida*, *Formatos no disponibles* y *Captura negra detectada*.
- *En curso*: algo está en marcha o en espera. *Espera* suena con
  `espera.wav`, y el resto de la familia usa el mismo archivo: *Conexión en
  curso*, *Reproductor ocupado*, *Consulta enviada a la IA*, *Búsqueda en
  curso*, *Carga de formatos*, *TikTok limita las consultas* y *Preparación
  de la transmisión*.
- *Activado*: algo se activa o vuelve. *Lectura reanudada* suena con
  `reanudar.wav`, y *Conexión establecida*, *Grabación iniciada* y
  *Grabación reanudada* usan el mismo archivo.
- *Desactivado*: algo se desactiva o se detiene. *Lectura en pausa* suena con
  `pausa.wav`, y el resto de la familia usa el mismo archivo: *Desconexión
  del chat*, *Grabación detenida*, *Grabación en pausa*, *Consulta a la IA
  cancelada* y *Descarga cancelada*.
- *Advertencia*: conviene mirar algo. *Aviso general* suena con `aviso.wav`,
  y el resto de la familia usa el mismo archivo: *Problema de la grabación*,
  *Otros destinos de Restream*, *Atajos globales ocupados* y *Señal débil en
  Restream*.
- *Desconexión*: algo en directo se interrumpe o deja de responder. *Problema de la
  transmisión* suena con `transmision_problema.wav`, y el resto de la familia
  usa el mismo archivo: *Reconexión del directo*, *Directo con cortes
  seguidos*, *Destino de Restream desconectado*, *Restream sin señal*, *Chat
  desconectado*, *OBS no responde* y *Reproducción interrumpida*.
- *Reconexión*: eso mismo vuelve. *Transmisión recuperada* suena con
  `transmision_recuperada.wav`, y el resto de la familia usa el mismo
  archivo: *Destino de Restream de vuelta*, *Señal de Restream recuperada*,
  *Chat reconectado* y *OBS vuelve a responder*.
- *Transmisión y directo*: el estado de la transmisión y del directo. *Directo
  en curso* suena con `al_aire.wav`, *Transmisión detenida* con
  `transmision_detenida.wav`, *Fin del directo* con `fin_directo.wav`, *Directo
  de TikTok en pausa* con `directo_pausado.wav` y *Directo de TikTok
  continúa* con `directo_reanudado.wav`. *Cierre confirmado del directo* y
  *Reproducción finalizada* usan el de su familia, `fin_directo.wav`.
- *Chat*: los mensajes y los eventos del chat. *Mensaje nuevo del chat* suena
  con `mensaje_nuevo.wav`, *Mensaje de TikTok* con `mensaje_tiktok.wav`,
  *Mensaje del propietario del canal* con `mensaje_propietario.wav`,
  *Mensaje del moderador* con `mensaje_moderador.wav`, *Mensaje de una cuenta
  verificada* con `mensaje_verificado.wav`, *Mensaje de un miembro del canal*
  con `mensaje_miembro.wav`, *Super Chat* con `superchat.wav`, *Nuevo miembro
  del canal* con `nuevo_miembro.wav`, *Nuevo seguidor del directo* con
  `seguir.wav`, *Alguien compartió el directo* con `compartir.wav`, *Cofre de
  regalos recibido* con `cofre.wav`, *Me gusta del directo* con `me_gusta.wav`,
  *Regalo o Super Chat chico* con `regalo_chico.wav`, *Regalo o Super Chat
  mediano* con `regalo_mediano.wav`, *Regalo o Super Chat grande* con
  `regalo_grande.wav`,
  *Alguien entró al directo* con `entrada.wav`, *Encuesta abierta* con
  `encuesta.wav`, *Encuesta terminada* con `encuesta_fin.wav`, *Meta cumplida*
  con `meta.wav`, *Batalla iniciada* con `batalla.wav` y *Batalla terminada*
  con `batalla_fin.wav`.
- *Descargas*: el avance y el resultado de las descargas. *Avance de
  descarga* suena con `descarga_avance.wav`, y *Descarga iniciada* y
  *Procesamiento de descarga* usan el mismo archivo. *Descarga quieta* suena
  con `descarga_quieta.wav`, *Descarga completada* con
  `descarga_completada.wav`, *Descarga fallida* con `descarga_fallida.wav`,
  *Descarga parcial* usa `descarga_fallida.wav` y *Cola de descargas
  terminada* suena con `cola_descargas_terminada.wav`.
- *Inteligencia artificial*: las consultas y las respuestas de la IA. *La IA
  está analizando* suena con `ia_analizando.wav` y *Respuesta de la IA* con
  `ia_respuesta.wav`.
- *Música*: lo que pasa con las canciones. *Canción cambiada* suena con
  `musica_tema.wav`, *Fin de la cola de música* con `musica_fin.wav`, *Error
  al reproducir la canción* con `musica_fallo.wav`, *Igualación del volumen*
  con `musica_igualando.wav` y *Igualación del volumen completada* con
  `musica_igualada.wav`. *Canción cambiada* se ajusta en *Preferencias*,
  categoría *Sonidos*, y no en *Música*. Quien la tenía marcada sigue oyéndola;
  en las instalaciones nuevas, ese sonido y el del fin de la cola de música
  vienen desactivados.
- *Indicadores*: los avisos de las listas, el encuadre y el micrófono.
  *Principio o final de una lista* suena con `orilla.wav`, *Rostro fuera del
  encuadre* con `encuadre_fuera.wav`, *Rostro de vuelta en el encuadre* con
  `encuadre_dentro.wav`, *Micrófono con buen nivel* con `microfono_bien.wav`,
  *Nivel del micrófono para revisar* con `microfono_revisar.wav` y *Micrófono
  sin señal* con `microfono_sin_senal.wav`.
- *Aplicación*: el inicio de Guyrapu y las actualizaciones. *Inicio de la
  aplicación* suena con `app_inicio.wav` y *Actualización disponible* con
  `actualizacion_disponible.wav`.

### Un tema propio

Para armar un tema propio, copia la carpeta `sounds/themes/default` con otro
nombre. Un archivo con el nombre de un evento suena para ese evento, por
ejemplo `superchat.wav`. Si el tema no trae ese archivo, suena el de su
familia dentro del mismo tema y, si tampoco está, el del tema predeterminado.
Así puedes cambiar solo los sonidos que quieras.

## Reproductor

El vídeo del directo se reproduce dentro de Guyrapu, con los comandos del
menú *Reproductor*. En un directo, cada salto dice la distancia al directo,
por ejemplo «40 segundos por detrás del directo», y en YouTube se puede
retroceder hasta una hora. Si la conexión falla, Guyrapu reconecta en el
mismo punto. Si el proceso que une el vídeo y el audio se cae, lo vuelve a
abrir solo y sigue reproduciendo en vez de quedarse en silencio.

Con el foco en el vídeo, las teclas del `0` al `9` llevan la posición al 0,
10, 20 y así hasta el 90 % del vídeo, como en YouTube. Guyrapu anuncia la
posición a la que se movió.

*Reproducir solo el audio, sin imagen*, en *Preferencias*, categoría
*Reproductor*, viene marcada: sin imagen, los saltos son casi inmediatos.

## <a id="musica"></a>Música

Guyrapu reproduce música mientras transmites. Usa la carpeta Música que
está junto a la aplicación, o la que elijas en *Preferencias*, categoría
*Música*. Los comandos están en el menú *Música*, y *Elegir música…* abre
la ventana *Música*:

- *Colecciones* muestra la *Biblioteca*, que es tu carpeta, y tus listas.
- *Buscar* filtra mientras escribes, también sin tildes.
- *Canciones* tiene un menú contextual para reproducir ahora, a
  continuación o hasta el final, y para agregar a la cola o a una lista.
- *Mostrar cola* muestra lo que va a sonar.
- *Abrir enlace…* agrega a la cola un vídeo o una lista de YouTube.

En *Canciones*, en la cola y en los resultados del buscador se pueden elegir
varias canciones con `Mayús` y las flechas, `Ctrl+Espacio` o `Ctrl+A`.
*Reproducir*, *Agregar a la cola*, *Agregar a la lista* y *Eliminar* actúan
sobre todas con un solo anuncio. Las acciones que piden una sola fila siguen
en el menú y dicen por qué no se pueden usar. `F2` cambia el nombre de la
lista elegida en *Colecciones*. Volver a escuchar un tema de YouTube empieza
al instante. Si un tema no abre con la dirección guardada, Guyrapu la vuelve
a pedir antes de saltarlo.

*Silenciar música*, en el menú *Música*, hace lo mismo que `Ctrl+Alt+M`. Con
*Usar teclas multimedia del teclado*, las teclas de reproducir, pausar y
canción siguiente o anterior manejan la música mientras haya temas en la
cola, y el panel de medios de Windows muestra qué suena. Se desactiva en
*Preferencias*, categoría *Música*.

Al crear o editar una lista se abre un cuadro con dos listas. En
*Canciones de la lista*, `Supr` quita la canción y `Alt+Flecha arriba` y
`Alt+Flecha abajo` la mueven. *Todas las canciones* muestra la carpeta con
una casilla por canción, marcada en las que ya están en la lista: al
marcarla o desmarcarla, la canción se agrega o se quita. Su menú tiene la
tecla Aplicaciones y *Agregar todas a la lista*, que suma de una vez las
canciones que muestra la búsqueda, y `Ctrl+A` selecciona todas. En las dos
listas, `Intro` reproduce la canción.

El volumen de la música se ajusta con un deslizador en *Preferencias*,
categoría *Música*, igual que el volumen del reproductor. En esa misma
categoría, *Bajar música mientras habla la voz* y *Bajar música mientras
suena un medio* bajan la música sola mientras pasa una de esas cosas, y
*Volumen de la música al bajarla* fija el volumen al que baja. De fábrica baja
con los medios y no con la voz.

*Igualar volumen de las canciones* hace que todas suenen con un volumen
parecido. Cada archivo se mide una vez, con el botón *Igualar volumen* de
la ventana *Música*, y no se modifica. Al terminar, suena un sonido y dice
cuántas canciones quedaron igualadas. Al abrir Música, el cuadro que propone
igualar tiene el botón *No volver a preguntar*. Entre una canción y la
siguiente hay un fundido, que se ajusta en *Fundido entre canciones, en
segundos*.

El grupo *Pedidos del público* decide dónde suenan los temas que pide el
público. De fábrica están *Antes que el resto de la cola*: suenan después del
tema actual y de los pedidos anteriores, en orden de llegada, también con
aleatorio. *Al final de la cola* los suma al final, y *Al momento, cortando
el tema actual* los reproduce apenas se resuelven. Si no suena nada, el
pedido empieza a sonar en los tres casos. El grupo también fija la duración
máxima de un pedido, de 1 a 60 minutos (10 de fábrica), y los cupos de
pedidos pendientes por persona, de 1 a 10 (2), y en total, de 1 a 50 (10).
Un pedido está pendiente desde que se acepta hasta que empieza a sonar o
sale de la cola. No se agregan temas repetidos ni títulos con palabras
bloqueadas. Con *Responder en el chat cuando un pedido no se agrega*, marcada
de fábrica, el rechazo se contesta en el chat de YouTube con el nombre de
quien pidió y el motivo; en TikTok no se contesta. El aviso al streamer se
mantiene siempre.

Con *Usar atajos de música en cualquier aplicación*, los atajos de música
funcionan también en OBS o en un juego, y esas teclas dejan de llegar a las
demás aplicaciones.

Donde NVDA detecta una tabla, como en el Explorador de archivos, se queda
con Ctrl+Alt y las flechas. En ese caso, pulsa NVDA+F2 antes del atajo.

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

*Ajuste* decide si la proporción no coincide: *Ajustar* muestra la fuente entera,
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

*Anunciar estado*, en el menú *Ver*, resume conexión, directo, espectadores,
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

Una inteligencia artificial mira una captura de OBS y describe lo que se ve,
como una fuente en negro. Necesita OBS abierto y clave de un proveedor.

### Preparar la consulta

1. Elige en *Preferencias*, categoría *Inteligencia artificial*, el proveedor
   (Google Gemini, OpenAI, Anthropic u OpenRouter), la clave y el modelo.
2. Al actualizar los modelos, prueba el elegido con tu clave y avisa si no
   responde o es de pago.

La clave queda en el Administrador de credenciales de Windows. Si el formato
no es el esperado, avisa y ofrece usarla de todos modos.

### Consultar

1. Abre *Preguntar a la IA sobre la imagen…*, en el menú *Ver*.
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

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

Para transmitir hace falta OBS Studio. Si no está en el equipo, Guyrapu lo
instala: [Instalar OBS](#instalar-obs).

## Asistente de configuración inicial

El *Asistente de configuración inicial* prepara lo básico para leer el chat o
transmitir. Se abre solo la primera vez, y después desde *Asistente de
configuración inicial…*, en el menú *Ayuda*.

El primer paso ofrece dos caminos. En *Recomendada: Guyrapu elige por ti*, el
asistente pregunta lo mínimo. En *Paso a paso*, pregunta cada cosa. Cualquier
paso se puede omitir con *Omitir*, y si cierras el asistente, al volver sigue
donde quedó.

| Paso | Qué se decide |
|---|---|
| *Uso* | Si solo lees el chat o también transmites, y qué camino seguir. |
| *Cuentas* | Si inicias sesión en YouTube y en TikTok, que permite escribir en el chat y, en YouTube, moderar. |
| *Voz* | La voz que lee el chat, su velocidad y la voz natural recomendada, que se instala con un botón. |
| *Lectura* | Si se lee el nombre y si se omiten emojis y enlaces, con un mensaje de ejemplo para escuchar. |
| *Descripciones con IA* | El proveedor, el modelo y la clave. *Obtener clave* abre la página donde se consigue y *Comprobar clave* la prueba. |
| *Sonidos y aspecto* | El tema de sonido, el sonido de inicio, Guy, si suena por su cuenta y el tamaño de letra del chat. |
| *Chat en el vídeo* | El aspecto del chat para el público y su descripción. |
| *OBS y perfiles* | Para qué usas OBS: transmitir en horizontal, en vertical o grabar. Los perfiles se pueden probar en el equipo. |
| *Cámara y micrófono* | Si usas cámara y micrófono, que se agregan a OBS. *Probar micrófono* dice si recibe sonido. |
| *Aplicación de IA* | Si permites que una aplicación de IA del equipo use Guyrapu. |
| *Resumen* | Lo elegido, lo que falta y las teclas para empezar. |

Al terminar, Guyrapu instala OBS si falta y prepara los perfiles, el micrófono y
la cámara elegidos, sin volver a preguntar. Si quedó algo pendiente, como la voz
o una cuenta, el *Resumen* tiene un botón *Ir a …* que lleva a resolverlo.

## La ventana principal

La ventana principal reúne la conexión, el contenido y el reproductor.

1. Escribe el enlace de un directo o de un vídeo en *Enlace o ID*.
2. Pulsa *Conectar*.


Al abrir Guyrapu, el foco queda en *Enlace o ID*. La lista *Recientes* muestra
los directos que ya abriste.

| Tecla | Acción |
|---|---|
| `Intro` | Abrir el directo. |
| `Supr` | Eliminarlo del historial. |

Con un directo conectado, la ventana empieza por su título, con *Desconectar*
al lado. *Enlace o ID* sigue en el recorrido con `Tab` para leerlo o copiarlo, y
para cambiarlo hay que desconectar.

La ventana tiene cuatro regiones: *Conexión*, *Contenido*, *Reproductor* y
*Secciones*, que es la columna de la izquierda. `F6` y `Mayús+F6` pasan de una a
otra y anuncian su nombre. Sin conexión solo están *Conexión* y *Secciones*. En
*Contenido* están las pestañas *Chat del directo*, *Comentarios* e *Información*.

*Música* y el *Panel de OBS* pueden quedar abiertos mientras usas la ventana
principal: `Alt+Tab` cambia de una a otra. Todas las ventanas recuerdan su tamaño
y su lugar.

El aspecto claro u oscuro es el que tenga Windows. Si lo cambias, Guyrapu lo
toma al abrirse de nuevo. Con un tema de contraste, usa los colores de ese tema.

### La columna

La columna de la izquierda muestra a Guy, el estado del directo y la voz en uso.
Debajo tiene los botones *Buscar*, *Música*, *OBS*, *Interacción*, *Descargas*,
*Inteligencia artificial*, *Preferencias* y *Menú*, que abre todos los menús de
la aplicación.

Otra fila de botones maneja la voz: silenciar la lectura, pausarla, y bajar o
subir el volumen. Hacen lo mismo que `F4`, `F5`, `F11` y `F12`.

Toda la columna es una sola parada de `Tab`. Dentro, las flechas pasan de un
botón a otro e `Intro` lo activa.

### La barra de menús

La barra de menús está escondida. Aparece al pulsar `Alt` o `F10`, y se vuelve a
esconder al salir de ella. Para dejarla a la vista, usa esta opción de
*Preferencias*, categoría *Interfaz*:

| Opción | Qué hace | De fábrica |
|---|---|---|
| *Mostrar siempre la barra de menús* | Deja la barra a la vista. El botón *Menú* desaparece de la columna. | Desmarcada |

### Guy


Guy es el pájaro campana de Guyrapu y vive en la columna. Con su postura muestra
si el directo está desconectado, leyendo el chat, en pausa o al aire. También
reacciona a los regalos, los seguidores y las metas cumplidas.

Canta y se mueve por su cuenta cuando no molesta, y nunca suena solo mientras
transmites o grabas. Sus opciones están en *Preferencias*, categoría *Guy*:

| Opción | Qué hace | De fábrica |
|---|---|---|
| *Mostrar a Guy* | Muestra a Guy en la columna. | Marcada |
| *Movimientos:* | *Por su cuenta y al activarlo*, *Solo al activarlo* o *Ninguno*. | *Por su cuenta y al activarlo* |
| *Sonidos:* | *Por su cuenta y al activarlo*, *Solo al activarlo* o *Ninguno*. | *Por su cuenta y al activarlo* |
| *Anunciar lo que hace por su cuenta* | El lector de pantalla dice qué hace. | Desmarcada |
| *Sonido ambiente del monte* | Suena un fondo de monte con pájaros. | Desmarcada |
| *Volumen del ambiente:* | Volumen de ese fondo, de 0 a 100. | 50 |

### Buscar en Guyrapu

*Buscar en Guyrapu…* encuentra cualquier comando u opción por su nombre. Está en
el menú *Herramientas*, en el botón *Buscar* de la columna y en `Ctrl+Mayús+B`.

1. Escribe unas letras del comando o de la opción.
2. Elige un resultado con las flechas, o con `Re Pág` y `Av Pág`.
3. Pulsa `Intro`: ejecuta el comando o abre la opción en *Preferencias*.

Con el campo vacío, la lista muestra lo usado hace poco, y `Supr` elimina de ella
el elemento elegido. Si un comando no está disponible, el panel lo dice y sigue
abierto.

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

El menú contextual se abre con `Mayús+F10`, con la tecla Aplicaciones o con el
botón derecho del mouse sobre un elemento. Muestra solo lo que sirve para el
elemento elegido, con la tecla de cada acción, y deja la de eliminar al final. Si
hay varios elegidos, las acciones para uno solo dicen *Elige uno*.

Algunas ventanas tienen el botón *Más acciones*, que abre las mismas acciones del
menú contextual que no tienen su propio botón. Una lista vacía dice qué aparece
en ella y cómo agregar lo primero.

### Cuadros

`Esc` cierra el cuadro o la ventana abierta. Al abrir una ventana, el foco
queda en el primer control útil, y `F1` abre el manual en la sección de la
ventana abierta.

### Letras de acceso

Muchos botones y campos tienen una letra de acceso: `Alt` con esa letra lleva
hasta ellos. Las letras se subrayan al pulsar `Alt`.

### Lo que carga o espera

Los controles que cargan o esperan siguen en el recorrido con `Tab` y dicen su
estado, y mientras duran suena una espera. Al terminar suenan listo o error.
Las acciones de OBS sin conexión siguen en el recorrido, dicen «sin conexión
con OBS» y avisan al pulsarlas.

### Avisos

Lo que dice el lector de pantalla al terminar una acción se ve también unos
segundos en la ventana, sin mover el foco. Con el mouse encima, el aviso se queda,
y una pulsación lo cierra. Se decide en *Preferencias*, categoría *General*:

| Opción | Qué hace | De fábrica |
|---|---|---|
| *Mostrar los avisos en pantalla* | Muestra los avisos en la ventana unos segundos. | Marcada |

### Sonidos

Los sonidos suenan por familias: espera, listo, error, activado y desactivado,
desconexión y reconexión, y aviso. Se callan uno por uno en *Preferencias*,
categoría *Sonidos*, y el detalle está en «Voces y sonidos».

## <a id="chat"></a>El chat

El chat lee con la voz elegida los mensajes y permite moderar, traducir y
escribir. Cada mensaje suena por autor (propietario, moderador, verificada o
miembro) y tipo (Super Chat, membresía, regalo de TikTok). La voz lee los pagos
con el nombre de la moneda: «20000 guaraníes».

Los Super Chats y stickers de YouTube suenan según su monto, igual que los regalos
de TikTok: chico, mediano o grande. Si el chat se interrumpe solo, suena la
desconexión, y al volver, la reconexión.

| Opción | Qué hace | De fábrica |
|---|---|---|
| *Traducir chat* | En *Chat* o en *Preferencias*, *Lectura*, traduce y muestra el original al final. | Desmarcada |

El menú contextual de un mensaje permite copiarlo, silenciar a su autor durante la
sesión y asignarle un alias. Con sesión de Google, también suspenderlo u ocultarlo
del canal. Con el mouse, al pasar por un mensaje aparece un botón con ese menú, y
el texto largo se ve entero.

*Buscar en el chat…* (menú *Chat*) busca un texto y lleva al mensaje.
*Participación en el chat…* cuenta mensajes por persona, suma regalos y Super
Chats, ordena por regalos y guarda un resumen de texto.

| Tecla | Acción |
|---|---|
| `Alt+B` | Buscar texto. |
| `Alt+P` | Ver participación. |

En TikTok no se puede moderar desde Guyrapu. Los nombres escritos con letras
decorativas se leen como texto normal, y cada seguidor se anuncia una sola vez por
directo, aunque el chat se reconecte.

Con un perfil de Restream que envía a YouTube y TikTok, los dos chats comparten la
lista y cada fila dice su plataforma. Al empezar, Guyrapu espera hasta 3 minutos
el chat de TikTok y avisa una vez si todavía no se puede leer.

### Eventos del directo

Los eventos de TikTok son las entradas, los me gusta, los seguidores, los regalos,
las encuestas, las metas y las batallas. En *Preferencias*, categoría *Eventos del
directo*, la lista *Eventos* dice cómo se avisa cada uno, y *Aviso* lo cambia.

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

El cuadro *Mensaje* está después de la lista del chat. Para escribir en YouTube hace
falta la [sesión de Google](#sesion-google), y para escribir en TikTok, la
[sesión de TikTok](#sesion-tiktok). Si falta algo, el botón *Enviar* dice qué es.
Un mensaje admite hasta 200 caracteres en YouTube y 150 en TikTok.

Con YouTube y TikTok conectados, *Enviar a* elige *Todas las redes* o una sola. En
el menú contextual de un mensaje, *Responder a <autor>…* escribe la mención en el
cuadro y elige la red de esa persona.

Si un mensaje no se puede enviar, el texto vuelve al cuadro para intentarlo otra
vez. Si TikTok lo acepta pero no lo muestra en el chat del directo, Guyrapu avisa
de que los demás pueden no verlo.

| Tecla | Acción |
|---|---|
| `Intro` | Enviar mensaje. |
| `Mayús+Intro` | Insertar salto de línea. |

En un vídeo publicado, *Comentarios* lee los comentarios y, con sesión de
Google, permite comentar y responder. *Cargar más* y *Recargar comentarios* se
alcanzan siempre con `Tab` y dicen por qué no pueden. Sin sesión, *Responder…*
aparece siempre y dice por qué no se puede.

## <a id="voces"></a>Voces y sonidos

Guyrapu puede leer con las voces de Windows (SAPI 5 y OneCore), con Phonon, con
Piper y con ElevenLabs, que requiere una cuenta. El motor y la voz se eligen en
*Preferencias*, categoría *Voces*, junto con la velocidad, el volumen y el tono.
*Probar voz* reproduce una muestra, y la voz secundaria puede usar otro motor. Si
el motor elegido no funciona en el equipo, la misma página lo avisa.

Las voces de Phonon y Piper se instalan desde *Administrar voces*, en el menú
*Voz* o con su botón en *Preferencias*, categoría *Voces*, y aparecen ahí. Con
Phonon o Piper se elige también la salida de audio de la voz del chat, por
ejemplo auriculares, para que no entre al directo.

Si falla una voz local, o ElevenLabs por la red o por el saldo, Guyrapu lee
con la *Voz de Windows de respaldo* y avisa una vez. *Licencias de las
voces*, en el menú *Ayuda*, abre en el navegador la licencia de cada paquete
descargable.

### Administrar voces

La ventana *Administrar voces* instala, prueba y elimina voces. Se abre desde el
menú *Voz* o desde *Preferencias*, categoría *Voces*. Al elegir *Idioma* y *Motor
de voz*, la lista *Voces* muestra las de ese motor.

| Tecla | Acción |
|---|---|
| `Tab` | Recorrer *Idioma*, *Motor de voz*, *Buscar voz*, *Voces*, *Detalles*, *Usar esta voz*, *Instalar*, *Actualizar*, *Vista previa de voz*, *Eliminar* y *Cerrar* |
| `Flecha abajo` | En *Buscar voz*, bajar a *Voces* sin cerrar el cuadro |
| `Intro` | En *Voces*, reproducir la vista previa |
| `Supr` | En *Voces*, eliminar los paquetes elegidos |

1. Elige una o varias voces y pulsa *Instalar*.
2. Espera la descarga: se instalan juntas, con una sola espera cancelable.
3. Para paquetes instalados, usa *Actualizar* o *Eliminar*. *Eliminar* pide confirmación.

Con Phonon, el paquete es el idioma entero y se instalan todas sus voces juntas.
Si el procesador no admite las voces de Phonon, Guyrapu lo avisa antes de
descargarlas. Las voces naturales de Windows son Dalia, Jorge, Elvira y Álvaro, y
después de instalarlas se usan con el motor *Windows SAPI 5*. Si la lista de
paquetes no carga, pulsa *Reintentar*.

*Usar esta voz* deja la voz elegida como voz principal. El mismo botón aparece al
terminar de instalar un paquete.

Cada fila de *Voces* dice nombre, género, idioma, calidad, estado y aviso si la
licencia limita el uso. *Detalles* muestra tamaño, estado, calidad o edad,
licencia y uso; en las naturales, origen y motor.

La calidad de Piper es muy baja, baja, media o alta; la edad de Phonon, joven,
adulto joven, adulto, mediana edad o adulto mayor.

El uso aparece en la fila y en *Detalles* con una frase: «Uso: libre,
también comercial.», «Uso: solo no comercial. Un directo con ingresos es uso
comercial.», «Uso: solo investigación. La voz parte de datos con licencia de
investigación.» o «Uso: sin confirmar. La ficha de la voz no indica su licencia
o de qué datos parte.». La licencia está en *Detalles*, con enlace, y en
*Licencias de las voces*.

*Vista previa de voz* reproduce la muestra elegida, igual que `Intro` en la
lista. En Phonon usa la más larga de cada voz.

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

El botón *Mostrar vídeo*, que también está en el menú *Reproductor*, muestra u oculta la imagen. Con qué empieza se elige en *Preferencias*, categoría *Reproductor*:

| Opción | Qué hace | De fábrica |
|---|---|---|
| *Reproducir solo el audio, sin imagen* | Oculta la imagen, y los saltos son casi inmediatos. | Marcada, salvo en una instalación nueva sin lector de pantalla abierto |

## <a id="musica"></a>Música

Guyrapu reproduce música mientras transmites. Los comandos están en el menú *Música*; *Elegir música…* abre su ventana.

### La ventana Música

*Colecciones* tiene la *Biblioteca*, que es tu carpeta de música, y tus listas. Al elegir una, *Canciones* muestra lo que contiene, y *Buscar* filtra al escribir, con o sin tildes. Cada canción se puede reproducir en el momento o a continuación, y agregar a la cola o a una lista. *Mostrar cola* enseña lo que va a sonar, y *Abrir enlace…* agrega vídeos o listas de YouTube.

Al final de la ventana está la canción que suena y por dónde va, con botones para pausar, cambiar de canción, mezclar y repetir, y el deslizador *Volumen de la música*.

Con varias canciones elegidas, *Reproducir*, *Agregar a la cola*, *Agregar a la lista* y *Eliminar* actúan sobre todas con un solo anuncio.

| Tecla | Acción |
|---|---|
| `F6` / `Mayús+F6` | Pasar a la zona siguiente o anterior: *Colecciones*, *Canciones*, *Cola* y los botones de reproducción |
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

### <a id="pedidos-del-publico"></a>Pedidos del público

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

### <a id="instalar-obs"></a>Instalar OBS

Si OBS no está en el equipo, Guyrapu lo descarga de su sitio oficial, lo instala y
prepara sus perfiles. Se hace desde el *Asistente de configuración inicial* o con
estos pasos:

1. Elige *Instalar OBS…*, en el menú *OBS*.
2. Acepta el permiso de administrador que pide Windows.
3. Si el Firewall de Windows pregunta por las redes, elige *Cancelar*: Guyrapu no
   lo necesita.

### Prepararse para transmitir

1. Activa el servidor WebSocket de OBS en *Preferencias*, categoría *OBS*.
2. Para YouTube, inicia la sesión de Google y activa los directos en el canal.
3. Para Restream, conecta la cuenta y crea un perfil: [Restream](#restream).
4. En *Perfiles*, asigna un perfil distinto para horizontal, vertical o grabar:
   [Perfiles de OBS](#perfiles-de-obs).

Si OBS está cerrado, lo abre en el área de notificación. Si la cortina de NVDA
dejaría negra una captura, lo avisa, dice cómo arreglarlo y ofrece cambiar a
captura de Windows 10.

### <a id="transmitir"></a>Iniciar el directo

1. Pulsa *Transmitir en directo*, junto a *Conectar*; *Transmitir a* abre con el
   destino anterior.
2. Elige *YouTube* o un perfil de Restream y pulsa *Continuar*.
3. Guyrapu revisa la escena: vacía, imagen en negro o micrófono silenciado. Con
   *TikTok* sin clave en OBS, dice dónde escribirla.
4. Si hay un problema, *Cancelar* queda elegido. Al transmitir a TikTok, si
   Restream envía a destinos activos, lo confirma antes, con sonido propio y foco
   en *Cancelar*, y sugiere otro perfil. Un error al iniciar aparece en un
   cuadro.
5. Para YouTube, escribe título, descripción y privacidad; el resto es opcional y
   se recuerda. Para pruebas, usa *No listado*.
6. Al iniciar, conecta el chat y lo anuncia.

Si se pierde la conexión, YouTube espera sin finalizar el directo. Cerrar Guyrapu
no lo interrumpe y, al abrirlo, lo reconoce. Si se cerró sin conexión con un
directo de YouTube abierto, lo avisa y lo finaliza al volver la conexión, aunque
la aplicación siga cerrada. Con YouTube y TikTok, *Copiar enlace del directo* da
los dos, uno debajo del otro.

*Finalizar directo* pide confirmación, con *Seguir transmitiendo* elegido. Al
terminar, dice los fotogramas perdidos, si fue por conexión, equipo o escena, y
qué cambiar. OBS vuelve al perfil anterior, también al cancelar antes de
empezar.

### <a id="microfono"></a>Micrófono

*Silenciar micrófono de OBS*, en el menú *OBS*, silencia o activa el micrófono.
Al activarlo, Guyrapu dice el dispositivo y avisa si no entra sonido.

*Elegir micrófono…*, en la pestaña *Audio* del *Panel de OBS*, decide cuál se usa.
Si OBS no tiene ninguno, ofrece agregar el predeterminado de Windows, que suena en
todas las escenas. Si Windows tiene bloqueado el micrófono, Guyrapu explica dónde
permitirlo.

### Grabar y guardar clips

Con *Grabar también al transmitir*, en el menú *Transmisión*, OBS graba el directo.
Si la grabación no empieza, suena un aviso y el directo sigue. Para grabar sin
transmitir, usa el menú *OBS* o la pestaña *Grabación* del *Panel de OBS*.

*Guardar clip* guarda los últimos 30 o 60 segundos, según *Clips* en
*Preferencias*, categoría *OBS*. Con *Permitir !clip en el chat*, cualquiera
guarda un clip con `!clip` y una espera elegida allí. Al detener o guardar un
clip, dice el nombre del archivo.

### Chat en el vídeo

El chat en el vídeo muestra mensajes y regalos sobre la imagen, con color por
persona. Se agrega con *Agregar fuente…*, *Chat en el vídeo…*, en *Escena* del
*Panel de OBS*. Guyrapu reconoce como chat cualquier fuente de navegador de OBS
que muestre su panel, aunque tenga otro nombre. En otra aplicación, como
Streamlabs, usa este enlace:

    http://127.0.0.1:8730/chat

*Diseño del chat en el vídeo*, en *Preferencias*, categoría *OBS*, decide cómo lo ve
el público. El cambio llega a OBS al momento, y *Aspecto para el público* describe
el diseño elegido:

- *Tarjetas*: cada mensaje va en una tarjeta oscura que deja ver algo del vídeo, con
  la inicial de la persona en color.
- *Subtítulos*: letra blanca con contorno oscuro y sin cajas. Es el que menos tapa.
- *Burbujas*: globos blancos redondeados con letra grande y oscura. Es el más
  llamativo.

Los diseños propios están en la misma lista. Una aplicación de IA puede crearlos, y
ahí mismo se les cambia el nombre o se eliminan.

Los avisos a los que no les elegiste un estilo combinan con el chat: *Banda* con
*Tarjetas*, *Clásico* con *Subtítulos* y *Tarjeta* con *Burbujas*. Si usabas Guyrapu
desde antes de la versión 3.0.0 beta 12, siguen en *Clásico*.

## <a id="panel-obs"></a>Panel de OBS

El *Panel de OBS* reúne en pestañas lo que se hace con OBS y se abre desde el
menú *OBS*; si está cerrado, el panel lo abre. Todo se puede seguir haciendo en
OBS, y el complemento de OBS para NVDA sirve igual.

El panel empieza por decir si transmites, a dónde y desde hace cuánto, con la
escena, el micrófono y la grabación. El micrófono tiene un medidor, y si pasan cinco
segundos sin sonido, aparece un aviso escrito. Sin conexión con OBS, cada lista lo
dice, y *Conectar*, en la pestaña *General*, lo abre y se conecta.

### General

La lista *Estado* reúne la transmisión, la escena, el micrófono, la grabación, el
perfil, el uso del equipo y el espacio para grabar. Lo que pide atención va primero.
*Mostrar OBS* trae al frente la ventana de OBS desde el área de notificación.

Si OBS tarda o deja de responder, avisa y cuida el directo, con sonidos de
desconexión y reconexión. El panel sigue respondiendo y se puede cerrar. Con el
directo en el aire, los avisos no abren un cuadro sobre el juego. Al volver, se
descartan tarjetas de comandos, alertas y metas con más de un minuto de espera;
mensajes automáticos y encuesta no vencen.

*Cerrar OBS*, en el menú *OBS*, cierra sin forzar, así no pregunta por el modo
seguro. Si transmite o graba, avisa y no lo cierra.

Si pides grabar o aplicar un diseño mientras OBS todavía cumple el pedido anterior,
Guyrapu lo dice y no empieza el segundo.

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

La lista *Escenas* marca con *Escena actual* la que está al aire y dice cuántas
fuentes tiene. *Cambiar escena* la pone al aire y *Agregar escena…* crea otra; la
doble pulsación del mouse cambia de escena. Recorrerla no cambia lo que se
transmite.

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
horizontal, vertical o grabar. Marca con *En uso* el que OBS tiene.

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

*Probar equipo…* graba unos segundos con el perfil en uso para saber si el equipo
pierde fotogramas. Si los pierde, prueba ajustes más livianos y ofrece guardarlos. Con el
complemento Vertical Canvas de Aitum, incluye el lienzo vertical (el área de vídeo
de OBS) para las dos orientaciones. Las grabaciones se borran.

*Probar conexión…* hace un directo privado en YouTube, que nadie ve y se borra,
para saber qué tasa de bits admite, y ofrece guardarla. Necesita la sesión de
Google.

Las pruebas muestran el avance en una ventana con sonido de espera y dejan el
error escrito si fallan; se cierran con `Esc`. Si un intento falla por OBS, lo
reintenta y sigue. Si la sesión caducó, lo dice y explica cómo reiniciarla.

### Audio

La lista *Fuentes de audio* muestra cada fuente con su estado, con *Silenciada*
si lo está, y sus filtros, y lo dice si no hay. Los botones actúan sobre la
fuente elegida:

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

Restream envía una sola transmisión a varias plataformas a la vez. Su ventana se abre
con *Restream…*, en el menú *Transmisión*, y tiene cuatro pestañas.

### Cuenta

Aquí se conecta la cuenta de Restream, que se crea en su sitio web, y se ve a qué
destinos envía.

### Destinos

Los destinos son los canales a los que llega la transmisión, cada uno con su
plataforma. *Agregar destino…* abre Restream en el navegador para sumar un canal, o
agrega uno manual con servidor y clave. El menú contextual permite activarlo o
desactivarlo, cambiarle el título y abrir o copiar su enlace.

### Perfiles

Un perfil guarda a qué destinos se transmite y en qué orientación. Los perfiles
aparecen en *Transmitir a* al iniciar un directo. Cada uno tiene:

- *Orientación*: *Horizontal*, *Vertical* u *Horizontal y vertical a la vez*.
- *YouTube, el canal de tu sesión de Google*: suma ese canal, y Guyrapu crea ahí el
  directo con los datos que escribas.
- *Chat que lee Guyrapu*: el de YouTube, el de TikTok o los dos.

### Horizontal y vertical a la vez

Con *Horizontal y vertical a la vez*, el horizontal va a YouTube y el vertical a
los demás destinos, como TikTok. El perfil debe incluir YouTube, cuyos canales se
desactivan durante el directo.

Hace falta el complemento Vertical Canvas de Aitum, que se descarga de
github.com/Aitum/obs-vertical-canvas/releases y se instala con OBS cerrado. La
primera vez, Guyrapu lo prepara, y si OBS está abierto, lo cierra y lo vuelve a
abrir.

Cada escena necesita su versión vertical, que se hace con *Crear versión vertical* en
el [Panel de OBS](#panel-obs). Al cambiar de escena durante el directo, el vídeo
vertical cambia también. Si se interrumpe, el horizontal sigue, suena un aviso y
Guyrapu lo reintenta cada 30 segundos. *Finalizar directo* detiene los dos.

### Eventos

Aquí están los directos de Restream: los próximos, los que están en marcha y los
anteriores, según lo que se elija en *Mostrar*. *Detalle del evento* dice el estado,
los horarios, los destinos y la descripción. El menú contextual abre el directo, copia
sus enlaces y suma las estadísticas.

### Avisos durante el directo

Con un perfil de Restream, Guyrapu avisa con un sonido si Restream deja de recibir la
señal de OBS, si la señal es débil o si un destino se desconecta, y también cuando
vuelve.

## Encuadre de cámara

Si la escena actual tiene una cámara, Guyrapu dice cuántos rostros hay y si la
persona está centrada, lejos, de lado o fuera del borde. También si falta luz o
hay contraluz y si la imagen se congeló. La izquierda y la derecha se dicen como
el movimiento que hay que hacer: «Muévete a tu izquierda.». La imagen se analiza
en el equipo y no se envía a ningún sitio. Si Windows tiene bloqueada la cámara,
Guyrapu explica dónde permitirla.

Los comandos están en el menú *OBS*:

- *Anunciar encuadre de cámara* dice el encuadre. Dos veces seguidas, inicia la
  guía con pitidos, que suenan del lado hacia el que hay que moverse, más agudos
  para subir y más graves para bajar. En el centro suena una confirmación.
- *Avisar si el rostro queda fuera del encuadre* avisa con un sonido cuando el
  rostro deja de verse y con otro cuando vuelve a verse.
- *Mostrar u ocultar la cámara* oculta la cámara de la escena sin desactivar el
  dispositivo.

*Fondo de la cámara…* elimina o desenfoca lo que hay detrás de la persona, o lo cambia
por una imagen o un vídeo, y dice cómo quedó. Está en el menú contextual de la cámara,
en la pestaña *Escena* del *Panel de OBS*.

En *Preferencias*, categoría *Cámara*, se elige la cámara de OBS, el sonido de la
guía y si se invierten izquierda y derecha.

## Interacción

La ventana *Interacción* prepara lo que el público ve y oye en el directo. Se abre con *Abrir Interacción…*, en el menú *Interacción*, o con `Ctrl+Mayús+A`, y vuelve a la última página que usaste. `F1` abre la ayuda de la página.

*Comandos* responde a lo que escribe el público, *Alertas* a lo que pasa en el directo, y *Mensajes automáticos* es lo que aparece solo cada tanto. Siguen *Encuestas*, *Preguntas*, *Metas*, *Medios*, *Estilos* y *Palabras bloqueadas*. En cada página, los botones son las acciones principales, y el resto está en *Más acciones*.

### <a id="contenido"></a>Contenido

Campos comunes a *Comandos*, *Alertas* y *Mensajes automáticos*:

| Campo | Qué hace | De fábrica |
|---|---|---|
| *Texto* | Lo que aparece en el vídeo o en el chat. |  |
| *Mostrar en* | El lugar donde aparece: *Vídeo*, *Chat* o *Chat y vídeo*. |  |
| *Medio* | Una imagen, un vídeo o un sonido de la página *Medios*, o *Ninguno*. |  |
| *Segundos en pantalla* | Lo que dura en el vídeo. |  |
| *Estilo* | El aspecto que tiene en el vídeo. |  |

Hace falta un texto o un medio. Lo que va al chat admite hasta 200 caracteres. En el texto se pueden usar estas variables:

| Variable | Se reemplaza por |
|---|---|
| `{usuario}` | El nombre de la persona. |
| `{contador}` | El número de veces que respondió el comando. |
| `{texto}` | Lo que la persona escribió después del comando. |
| `{cantidad}` | La cantidad del Super Chat o del regalo. |
| `{regalo}` | El nombre del regalo. |

### <a id="comandos"></a>Comandos

Los comandos responden a lo que escribe el público con una tarjeta en el vídeo y un texto en el chat que lee la voz. Para crear uno:

1. En *Comandos*, pulsa *Agregar*.
2. Escribe la *Palabra* y el *Texto*.
3. Elige *Mostrar en* y pulsa *Aceptar*.

`F2` dice cuántos comandos se respondieron y cuál fue el último. Además de los campos de [Contenido](#contenido), un comando tiene estos:

| Campo | Qué hace | De fábrica |
|---|---|---|
| *Palabra* | Lo que escribe el público para activarlo. |  |
| *Ubicación* | El lugar de la palabra: *Al principio del mensaje* o *En cualquier parte del mensaje*. |  |
| *Alias* | Otras palabras que también lo activan, separadas por comas. |  |
| *Permiso* | Las personas que lo activan: *Todos*, *Solo moderadores*, *Una lista de nombres* o *Solo con el atajo*. |  |
| *Espera entre usos (segundos):* | El tiempo mínimo entre una respuesta y otra. |  |
| *Espera por persona (segundos):* | El tiempo que espera la misma persona para volver a usarlo. |  |
| *Atajo* | Lo activas tú desde cualquier aplicación, con `Ctrl+Alt+Mayús` y un número del 1 al 9. | *Ninguno* |

*Pausar comandos*, en el menú *Interacción* o con `Ctrl+Alt+Mayús+C`, los detiene todos. Guyrapu trae dos comandos propios, que se editan como los demás:

| Comando | Qué hace | De fábrica |
|---|---|---|
| Lista | Dice qué comandos hay. | `!commands`; `!comandos` en español y portugués |
| Música | Permite pedir canciones. | `!music`, `!musica` y `!cancion` en español y portugués; desactivado |

El de música acepta un enlace o un nombre, agrega la canción a la cola y responde con el título. Sus límites están en [Pedidos del público](#pedidos-del-publico).

### <a id="alertas"></a>Alertas

Una alerta aparece cuando llega un Super Chat, una membresía, un seguidor o un regalo de TikTok. Puede mostrar una tarjeta con imagen en el vídeo y escribir en el chat. Para crear una:

1. En *Alertas*, pulsa *Agregar*.
2. Escribe el *Nombre*, elige el *Evento* y escribe la *Cantidad mínima*.
3. Escribe el *Texto*, elige una imagen en *Medio* y *Chat y vídeo* en *Mostrar en*.
4. Pulsa *Aceptar*.

Además de los campos de [Contenido](#contenido), una alerta tiene estos:

| Campo | Qué hace | De fábrica |
|---|---|---|
| *Nombre* | El que aparece en la lista. |  |
| *Evento* | Lo que la activa, por ejemplo *Super Chats y regalos*. |  |
| *Cantidad mínima* | Desde qué cantidad aparece. |  |
| *Permiso y espera* | Las personas que la activan y el tiempo entre una y otra. |  |

| Opción | Qué hace | De fábrica |
|---|---|---|
| *Avisar cuando se muestra en el vídeo* | La voz dice «Alerta Gracias por el Super Chat en el vídeo, de Ana.». | Desmarcada |

### <a id="mensajes-automaticos"></a>Mensajes automáticos

Un mensaje automático aparece solo cada cierto tiempo, en el vídeo, en el chat o en los dos. Para escribir en el chat hace falta la [sesión de Google](#sesion-google) y un directo de YouTube conectado. Para crear uno:

1. En *Mensajes automáticos*, pulsa *Agregar*.
2. Escribe el *Nombre* y el *Texto*.
3. Elige una imagen en *Medio* y *Chat y vídeo* en *Mostrar en*.
4. Escribe el *Intervalo mínimo, en minutos* y pulsa *Aceptar*.

Los demás campos son los de [Contenido](#contenido). Aparecen de a uno, y *Mensajes del chat entre uno y otro* evita que salgan seguidos cuando nadie escribe.

YouTube bloquea los enlaces en el chat, así que conviene escribir el nombre de usuario. Si YouTube rechaza un mensaje, los automáticos se detienen y Guyrapu avisa una vez.

### <a id="encuestas"></a>Encuestas

En una encuesta, el público vota desde el chat con `!1`, `!2` y los números que sigan. Tiene una pregunta, sus respuestas y una duración, y se inicia desde la página *Encuestas* con un directo conectado o en un ensayo. En el vídeo se ven cada opción con sus votos y una barra, cómo se vota y el tiempo que queda.

`Ctrl+Alt+Mayús+I` lee cómo va y `Ctrl+Alt+Mayús+E` la cierra antes de tiempo. La voz avisa cuando quedan 10 segundos y cuando cambia quién gana.

| Opción | Qué hace | De fábrica |
|---|---|---|
| *Avisar cuando quedan 10 segundos y cuando cambia quién gana* | Da esos dos avisos. | Marcada |

### <a id="preguntas"></a>Preguntas

El público deja preguntas con `!pregunta` o `!q`, una por persona, y la página *Preguntas* las muestra en orden de llegada. *Mostrar en el vídeo* pone la elegida a la vista del público. Después puedes marcarla como respondida o eliminarla. `Ctrl+Alt+Mayús+R` lee la primera de la cola.

### <a id="metas"></a>Metas

Una meta cuenta me gusta, seguidores, miembros, regalos o Super Chats hasta el objetivo que le pongas. El público puede ver el avance en el vídeo, como «Seguidores: 12 de 50», con una barra, y una tarjeta cuando se cumple. La voz avisa a la mitad, cerca del objetivo y al cumplirla.

Las de me gusta de TikTok cuentan también los que llegaron antes de conectar el chat.

| Opción | Qué hace | De fábrica |
|---|---|---|
| *Avisar a la mitad y cerca del objetivo* | Da esos dos avisos. | Marcada |

### <a id="medios"></a>Medios

Los medios son las imágenes, los vídeos y los sonidos que usan los comandos, las alertas, los mensajes automáticos y las metas. Se agregan con *Agregar*, o copiándolos en la carpeta que abre *Abrir carpeta*:

- Imágenes: `.png`, `.jpg`, `.jpeg`, `.bmp` y `.gif`.
- Vídeos: `.mp4`, `.webm`, `.mov` y `.mkv`.
- Sonidos: `.wav`, `.mp3`, `.ogg` y `.m4a`.

*Escuchar* reproduce el medio y dice su descripción. `Esc` lo detiene. *Describir imagen* pide a la inteligencia artificial una frase sobre la imagen, para saber qué ve el público. *Crear comando* prepara un comando con ese medio.

Guyrapu iguala el volumen de los sonidos y vídeos al agregarlos. Cada uno tiene además su *Volumen*, de 0 a 200, y *Volumen de los medios en el vídeo* los equilibra a todos con la voz y el juego.

*Eliminar* borra también el archivo, y antes dice cuántos elementos de *Interacción* lo usan.

### <a id="estilos"></a>Estilos

Un estilo define la letra, los colores, el fondo, la zona y la animación de lo que aparece en el vídeo. *Establecer como predeterminado…* lo deja para todos los elementos de un tipo, por ejemplo las alertas.

*Probar* arma la tarjeta fuera del aire y dice dónde aparece, cuánto ocupa y si tiene problemas de letra o de contraste. Así puedes saber cómo queda sin verla.

### <a id="palabras-bloqueadas"></a>Palabras bloqueadas

Las palabras de esta página se tapan en lo que el vídeo muestra del público, en el nombre y en el texto. Por ejemplo, `spam` pasa a `***`. Un texto hecho casi todo de símbolos no se muestra.

### <a id="probar-sin-directo"></a>Probar sin directo

*Probar sin directo…*, en el menú *Interacción*, ensaya lo que preparaste sin salir al aire ni escribir en ningún chat. No se abre con un directo conectado.

1. Elige la *Plataforma* y el *Tipo*, por ejemplo un mensaje, un Super Chat o un regalo.
2. Escribe el autor y lo que pida el tipo.
3. Pulsa *Enviar*.

*Resultados* dice qué respondió, como «Respondió el comando !hola.» o «La meta avanzó a 12 de 50.». Si no respondió nada, dice por qué: no hay un comando para ese mensaje, está en espera o en pausa, o el permiso no alcanza a esa persona.

Lo que va al vídeo se ve en OBS. *Describir cómo se ve* pide a la inteligencia artificial que cuente cómo quedó lo último enviado. Al cerrar la ventana, el ensayo termina y no queda nada de lo enviado.

### Atajos globales

Los atajos de la interacción empiezan por `Ctrl+Alt+Mayús` y funcionan desde cualquier aplicación, también desde un juego. Permiten pausar, omitir o vaciar lo que aparece en el vídeo, silenciar los medios, pausar los comandos y cerrar la encuesta. El modo pánico vacía el vídeo de una vez y no deja entrar nada más hasta que lo desactives. Están en la tabla [Atajos de teclado](#atajos-de-teclado), en la familia *Interacción en directo*.

## <a id="descargas"></a>Descargas e historial

El *Administrador de descargas* guarda vídeos, audio o listas de YouTube en MP4,
WebM, MP3 o M4A. Lo descargado queda en la carpeta Descargas, junto a la
aplicación. El *Historial de directos* recuerda los directos que abriste.

### Descargar

1. Abre *Administrador de descargas* con `Ctrl+Mayús+D`.
2. En *Buscar en YouTube*, escribe en *Buscar o pegar enlace* y pulsa *Buscar*.
3. Pulsa `Espacio` sobre un resultado para reproducirlo en la música sin
   descargarlo.
4. Elige *Formato* y *Calidad*, que están junto a *Descargar*, y pulsa
   *Descargar*.

Para ver más resultados, pulsa *Mostrar más*. Las descargas van de a dos, y el resto
espera en la cola.

Si una descarga no avanza en dos minutos, Guyrapu la interrumpe y avisa.
*Reintentar* la retoma donde quedó. Si fallan todas, usa *Actualizar yt-dlp…*, en el
menú *Herramientas*.

### Ver el historial

El *Historial de directos* tiene una pestaña para YouTube y otra para TikTok. `Intro`
abre de nuevo el directo elegido.

## Estado por voz

`F2` dice en pocas frases cómo va todo: la conexión, el directo, los espectadores,
los mensajes leídos y las donaciones. Está también en el menú *Voz*, como *Anunciar
estado*. Dos veces seguidas, abre *Estado de la sesión*, con un dato por línea.

Mientras transmites, dice además qué parte de los fotogramas del último minuto se vio
con retraso, que es lo que el público ve a tirones.

Los datos se eligen en *Preferencias*, categoría *Estado (F2)*, en la lista *Lo que
dice F2*. `Espacio` marca o desmarca cada uno.

`Ctrl+Alt+Mayús+I` hace lo mismo con la interacción: la encuesta, la batalla, la meta, lo
que se ve en el vídeo y cuántas preguntas esperan.

## <a id="ia"></a>Preguntar a la IA

Una inteligencia artificial mira una captura de OBS y describe lo que ve, por ejemplo
si la cámara está tapada o si una fuente se ve en negro. Hace falta OBS abierto, o un
vídeo en el reproductor, y la clave de un proveedor.

### Preparar la consulta

1. Elige en *Preferencias*, categoría *Inteligencia artificial*, el proveedor
   (Google Gemini, OpenAI, Anthropic, OpenRouter, OpenCode Go, Command Code u
   otro compatible con OpenAI), la clave y el modelo. *Obtener clave* abre la
   página del proveedor para obtenerla.
2. Al actualizar los modelos, prueba el elegido con tu clave y avisa si no
   responde o es de pago.

La clave queda en el Administrador de credenciales de Windows. Si el formato
no es el esperado, avisa y ofrece usarla de todos modos.

### Consultar

1. Abre *Preguntar a la IA sobre la imagen…*, en el menú *Inteligencia artificial*.
2. Con *Agregar captura*, elige una escena, una fuente o la imagen del
   reproductor.
3. Escribe la pregunta en *Mensaje* y envíala.

| Tecla | Acción |
|---|---|
| `Ctrl+F2` | Describir la escena con frases cortas |
| `Ctrl+Mayús+F2` | Consulta rápida: envía la escena y lee la respuesta |
| `Ctrl+C` | Copiar el mensaje elegido |
| `Ctrl+S` | Guardar la conversación |

La consulta rápida sirve para saber cómo se ve la escena sin abrir ninguna ventana.
Con OBS cerrado, describe la imagen del reproductor.

La captura y lo que escribas se envían al proveedor, y Guyrapu pide confirmación la
primera vez. Una captura en negro no se envía. Si la causa es la cortina de pantalla
de NVDA, cambia en OBS el método de captura a Windows 10.

## <a id="aplicaciones-ia"></a>Aplicaciones de IA

Una aplicación de IA instalada en el equipo, como Claude Code, puede manejar Guyrapu
por ti. Le pides en palabras que arme una escena, cambie un ajuste o cree un comando,
y Guyrapu dice cada cambio.

1. Abre *Preferencias*, categoría *Aplicaciones de IA*.
2. Activa *Permitir que una aplicación de IA de este equipo use Guyrapu*.
3. Elige la aplicación en *Aplicación de IA:*: Claude Code, Codex, opencode,
   Claude Desktop, Cursor u Otra aplicación.
4. Si está instalada, *Agregar Guyrapu* la conecta; *Eliminar Guyrapu* la
   desconecta. *Copiar configuración* copia el texto para pegarlo a mano.
5. Pulsa *Abrir registro de pedidos* para ver lo que pidió.

| Opción | Qué hace | De fábrica |
|---|---|---|
| *Permitir que una aplicación de IA de este equipo use Guyrapu* | Abre el canal para que la aplicación use Guyrapu. | Desmarcada |
| *Solo mirar: la aplicación de IA no puede cambiar nada* | La aplicación solo puede leer. | Desmarcada |
| *Agregar fuentes y cambiar lo que capturan mientras transmites* | Permite esos cambios en la escena al aire. | Marcada |
| *Avisar los cambios de la aplicación de IA* | Elige *Con sonido y texto*, *Solo con sonido* o *No avisar*. | Con sonido y texto |

| Área | Qué puede hacer |
|---|---|
| Estado y sesión | Leer el estado de Guyrapu, lo que pasa en la sesión y el manual instalado. |
| Escenas | Listarlas, describirlas, crearlas, renombrarlas, duplicarlas, eliminarlas y cambiar de escena, también al aire. |
| Fuentes | Agregar capturas de ventana, juego y pantalla, imágenes, multimedia, páginas web y texto; eliminarlas, renombrarlas, cambiar lo que capturan y transformarlas. |
| Diseños y disposiciones | Aplicar diseños de fábrica o guardados y deshacerlo; guardar con un nombre la disposición de una escena y aplicarla después. |
| Audio | Ver fuentes de audio, silenciarlas, cambiar el volumen, aplicar filtros del micrófono, elegir micrófono y monitorización y decir si hay señal. |
| Cámara | Agregar cámara, decir si se ve negra, ver y cambiar el fondo virtual y decir cómo quedó. |
| Ver la escena | Mirar escenas en imagen; si no ve imágenes, pedir su descripción en texto a la IA de *Preferencias*, con gasto de su cuota; leer el perfil de OBS sin la clave de transmisión. |
| Perfiles de OBS | Leer y cambiar resolución, fotogramas, codificador, tasa de bits, audio y grabación según la ventana de perfiles, sin cambiar la clave ni nada al aire. |
| Ajustes de Guyrapu | Leer y cambiar ajustes como en *Preferencias*: voces, avisos del directo, formato de lectura, cola, pedidos de música, creación de directos de YouTube, numeración de descargas, IA y su proveedor y modelo, cámara y clips de OBS. |
| Música | Leer qué suena, la cola, el volumen y la repetición; reproducir, pausar, cambiar de canción, detener y ajustar el volumen. |
| Interacción | Leer, crear, cambiar y eliminar comandos, alertas, mensajes automáticos, encuestas y metas. |
| Encuestas | Leer la encuesta abierta y sus votos; iniciar una guardada o cerrarla. Iniciar necesita un directo o un ensayo; si no los hay, lo dice. |
| Sonidos y F2 | Callar o activar sonidos y elegir qué partes de F2 se dicen. |
| Diseños del chat en el vídeo | Mirar cómo queda cada diseño sobre una escena de OBS antes de elegirlo; crear, cambiar, renombrar y eliminar diseños propios, probarlos en OBS antes de guardarlos y describir cómo se ven. |
| Informes de problemas | Armar un informe sin datos personales ni texto del público y publicarlo en GitHub solo con aprobación. |

La aplicación nunca conoce la clave de transmisión. Una fuente que agrega a la escena
al aire entra oculta hasta que comprueba qué muestra. También puedes preguntarle a ella
«¿Qué puedes hacer con Guyrapu?».

## <a id="sesion-google"></a>Sesión de Google

La sesión de Google permite moderar, escribir en el chat, comentar vídeos y
crear el directo de YouTube. Sin ella, todo lo demás funciona.

1. Abre *Preferencias*, categoría *YouTube*.
2. Pulsa *Iniciar sesión* y autoriza en el navegador.

Las sesiones de YouTube y Restream se guardan cifradas con tu cuenta de
Windows: al copiar la carpeta de la aplicación a otro equipo, vuelve a
iniciarlas.

YouTube limita cuánto se puede pedir por día, y ese límite se reparte entre todos los
que usan Guyrapu. Para tener uno propio, consulta la
[guía de configuración de la API](../CONFIGURACION_API.md).

## <a id="sesion-tiktok"></a>Sesión de TikTok

La sesión de TikTok permite escribir en el chat de los directos de TikTok.
Sin ella, todo lo demás funciona.

1. Abre *Preferencias*, categoría *TikTok*.
2. Pulsa *Iniciar sesión*: se abre una ventana de Microsoft Edge que usa solo
   Guyrapu.
3. Inicia sesión en TikTok y cierra la ventana de Edge.

La página muestra la cuenta con la sesión iniciada. Para cerrarla, pulsa
*Cerrar sesión* y confirma.

## <a id="preferencias"></a>Preferencias

*Preferencias…*, en el menú *Herramientas*, reúne la configuración por
categorías. Los cambios se aplican al pulsar *Guardar*, y quedan en la carpeta `data`,
junto a la aplicación.

Las categorías están en una lista, agrupadas por tema: primero las de la aplicación,
y después las de la lectura, el directo, las cuentas, la transmisión y los medios.

Para llegar a una opción sin recordar su categoría, pulsa *Buscar una opción…* o
`Ctrl+F` y escribe parte de su nombre.

| Opción | Qué hace | De fábrica |
|---|---|---|
| *Idioma* | Idioma de la interfaz, se aplica al reiniciar. | Según Windows |
| *Canal de actualización* | Ofrece solo versiones estables o también beta. | Estable |
| *Mostrar avisos importantes también en un cuadro de mensaje* | Muestra los avisos importantes además en un cuadro, que espera a que lo cierres. | Desmarcada |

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
| `Ctrl+Mayús+A` | Abrir la ventana Interacción |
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
| `Ctrl+Mayús+2` | Leer el mensaje 2 desde el final |
| `Ctrl+Mayús+3` | Leer el mensaje 3 desde el final |
| `Ctrl+Mayús+4` | Leer el mensaje 4 desde el final |
| `Ctrl+Mayús+5` | Leer el mensaje 5 desde el final |
| `Ctrl+Mayús+6` | Leer el mensaje 6 desde el final |
| `Ctrl+Mayús+7` | Leer el mensaje 7 desde el final |
| `Ctrl+Mayús+8` | Leer el mensaje 8 desde el final |
| `Ctrl+Mayús+9` | Leer el mensaje 9 desde el final |
| `Ctrl+Mayús+0` | Leer el mensaje 10 desde el final |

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
la instala. Solo instala versiones firmadas por su autor y nunca una que no
sea más nueva que la instalada. Se abre con *Buscar actualizaciones…*, en el
menú *Ayuda*.

1. Lee las novedades y confirma la instalación.
2. Pulsa *Abrir página* para verlas en la web.

Guyrapu se cierra y vuelve a abrirse en alrededor de un minuto, y conserva la
carpeta `data`, las descargas y los sonidos propios. Si la versión nueva no
abre, recupera sola la anterior. *Canal de actualización*, en *Preferencias*,
categoría *General*, elige entre versiones estables y beta.

## Problemas frecuentes

### No hay voces

Agrega una voz en *Configuración, Hora e idioma, Voz*, o elige el motor
OneCore en *Preferencias*, categoría *Voces*. Las voces neurales de Windows
11 no aparecen en SAPI 5. Si el motor elegido no funciona en el equipo, esa
página lo avisa y sugiere una voz natural de Windows o de Piper.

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

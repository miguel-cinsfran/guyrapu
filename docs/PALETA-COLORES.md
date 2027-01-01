# Paleta de colores: Guyrapu

Referencia de los colores que usa la aplicación y para qué sirve cada uno. Hay
tres superficies distintas, cada una con su paleta: la **ventana** (wxPython,
la que usa quien retransmite), el **panel de chat para la emisión**
(`web/chat.html`, lo que ven los espectadores dentro de OBS) y la
**documentación HTML** (`docs/`). La fuente de verdad es el código; este
documento explica el criterio para que quien toque un color sepa qué está
tocando. La paleta se llama **pájaro campana**.

## Criterio general

- **La accesibilidad manda.** La app está pensada para personas ciegas o con
  baja visión. Todo par texto/fondo real da **4,5:1 o más** (WCAG AA) y se
  comprueba con la fórmula de contraste, no a ojo. Los tonos de marca que no
  llegan se oscurecen lo justo para el texto y se dejan tal cual solo en
  formas sólidas (botones, barras), que no son texto.
- **Contraste alto de Windows tiene prioridad.** Si el sistema tiene activado
  un tema de contraste alto, la ventana no aplica ninguno de estos colores y
  deja mandar al tema (`ALTO_CONTRASTE`, detectado al arrancar con
  `SPI_GETHIGHCONTRAST`). Todo color se aplica a través de `_pintar` o
  `_tc`, que son los que respetan ese interruptor; no llamar a
  `SetBackgroundColour`/`SetForegroundColour` con colores de paleta por fuera.
  `_T`, `_pintar`, `_tc` y `ALTO_CONTRASTE` viven en `guyrapu/ui/tema.py`, no
  en `gui`.
- **Pocos colores con papel fijo.** Cada tono significa siempre lo mismo. Nada
  decorativo.
- **Neutros fríos.** Los grises se tiñen hacia el turquesa del ave en lugar de
  hacia el beige, porque la calidez acercaba la interfaz al cliché de una
  pantalla generada con crema y un acento cálido.
- **El color nunca informa solo.** El error y cualquier aviso nunca se
  distinguen únicamente por el color, porque para la deuteranopía un rojo y un
  ámbar de la misma luminosidad son casi iguales; llevan siempre su palabra y
  su sonido.

## Origen

El pájaro campana (*Procnias nudicollis*) es el ave nacional de Paraguay y da
nombre a la app. El macho es blanco con la piel de la cara y la garganta
turquesa verdosa: de ahí el blanco frío y el acento turquesa. Los neutros van
teñidos hacia ese mismo tono, por eso son fríos.

## Ventana (wxPython): `_T` en `guyrapu/ui/tema.py`

Clara y oscura con los mismos papeles. Windows elige: al arrancar, la app
pide a wx la apariencia del sistema y usa la paleta oscura si Windows está en
modo oscuro, y la clara si está en claro. El modo se cambia en Windows, en
Configuración, Personalización y Colores, y se aplica al volver a abrir
Guyrapu; el cambio no se escucha en caliente. Con contraste alto se apaga la
paleta entera, ver arriba.

Una prueba compara esta tabla con el código, así que un color cambiado en
`tema.py` y no acá se nota enseguida.

| Nombre en código | Clara | Oscura | Papel |
|---|---|---|---|
| `bg` | `#F1F5F5` | `#121A1B` | Fondo de la ventana y de los diálogos. |
| `surface` | `#F1F5F5` | `#121A1B` | Páginas y grupos. Hoy es igual al fondo: se agrupa con espacio, no con cajas. |
| `field` | `#FFFFFF` | `#1B2526` | Campos, listas y superficies de opciones: lo que se recorta del fondo. |
| `text` | `#16211F` | `#E8F0EF` | Texto principal y etiquetas. |
| `dim` | `#51625F` | `#A5B6B4` | Texto secundario: notas, estados y subtítulos. |
| `accent` | `#0B6E63` | `#5CCFC0` | El color de la marca: títulos de grupo, foco y elemento elegido. |
| `red` | `#B42318` | `#FF8F85` | Errores, eliminar y finalizar el directo. |
| `btn` | `#FFFFFF` | `#1B2526` | Relleno base de un botón. |
| `btn_t` | `#16211F` | `#E8F0EF` | Texto de un botón. |
| `primary` | `#0B6E63` | `#5CCFC0` | Relleno del botón principal. Uno solo por ventana. |
| `primary_t` | `#FFFFFF` | `#06211D` | Texto del botón principal. |
| `edge` | `#CBD8D8` | `#2E3C3E` | Línea de adorno entre partes. Nunca es la única señal de algo. |
| `edge_control` | `#74888B` | `#6F8587` | Borde de un campo o de una casilla, y barra de la fila elegida sin foco. |
| `soft` | `#DDEFEC` | `#1F3B39` | La fila bajo el mouse. |
| `off` | `#8A9896` | `#74888B` | Control apagado. |
| `chosen` | `#CBE6E1` | `#224743` | Fila elegida de la lista con foco, con una barra de `accent` al costado. |
| `chosen_idle` | `#E3EAE9` | `#2A3536` | Fila elegida de una lista sin foco, con una barra de `edge_control` al costado. |
| `tonal` | `#D6E9E6` | `#233B3A` | Botones que no son el principal. |
| `tonal_on` | `#C2DFDA` | `#2C4B49` | Los mismos, bajo el mouse. |
| `red_soft` | `#FBE7E4` | `#3E2524` | Botón de eliminar, con el texto en `red`. |
| `money` | `#FFF1CF` | `#3A2F14` | Fila del chat con dinero o un regalo. |
| `money_t` | `#6B4700` | `#FFD98A` | Nota de esa fila. |
| `money_mark` | `#E0A21B` | `#E0A21B` | Barra de esa fila. |
| `member` | `#FBE9F1` | `#3A2230` | Fila del chat de un miembro o una suscripción. |
| `member_t` | `#A02A63` | `#F2A0C6` | Nota de esa fila. |
| `member_mark` | `#B0306F` | `#D9679D` | Barra de esa fila. |
| `rail` | `#0A3634` | `#0B2423` | Columna de la izquierda, oscura en las dos paletas. Es el fondo de Guy. |
| `rail_t` | `#EAF5F3` | `#EAF5F3` | Texto de la columna. |
| `rail_dim` | `#9CC5BF` | `#9CC5BF` | Texto secundario de la columna. |
| `rail_on` | `#155450` | `#17413E` | Opción elegida de la columna o bajo el mouse. |

Contraste medido de los pares más ajustados. El texto pide 4,5 y un borde que
es la única señal de un control, 3:

| Par | Clara | Oscura |
|---|---|---|
| `text` sobre `bg` | 15,04 | 15,25 |
| `text` sobre `field` | 16,52 | 13,55 |
| `text` sobre `chosen` | 12,54 | 8,85 |
| `text` sobre `chosen_idle` | 13,54 | 10,92 |
| `text` sobre `tonal_on` | 11,69 | 8,21 |
| `dim` sobre `bg` | 5,86 | 8,37 |
| `dim` sobre `field` | 6,44 | 7,43 |
| `dim` sobre `chosen` | 4,89 | 4,85 |
| `dim` sobre `chosen_idle` | 5,28 | 5,99 |
| `accent` sobre `bg` | 5,58 | 9,37 |
| `accent` sobre `field` | 6,13 | 8,32 |
| `red` sobre `bg` | 5,99 | 8,00 |
| `red` sobre `red_soft` | 5,53 | 6,37 |
| `primary_t` sobre `primary` | 6,13 | 8,96 |
| `money_t` sobre `money` | 7,42 | 9,74 |
| `member_t` sobre `member` | 6,00 | 7,32 |
| `rail_t` sobre `rail_on` | 7,80 | 10,12 |
| `rail_dim` sobre `rail` | 7,01 | 8,64 |
| `edge_control` sobre `bg` | 3,39 | 4,52 |
| `edge_control` sobre `field` | 3,73 | 4,02 |

**Un solo camino de color.** Toda ventana llama a `paleta.pintar_ventana` al
final de su construcción. Pinta cada control según su tipo y respeta el que ya
tenga un papel propio, como una nota en `dim` o un error en `red`. El botón
principal es el que se activa con Intro. Una ventana sin botón por defecto
marca el suyo con `tema.boton_principal`.

**Los controles siguen siendo los de Windows.** Se dibujan encima, con los
módulos de `guyrapu/ui/skin/`, y su clase, su nombre y su estado no cambian:
un lector de pantalla los lee igual que antes.

**El dorado y el rosa están reservados.** El dorado es dinero y regalos, y el
rosa, miembros y suscripciones. Ningún otro elemento de la ventana los usa.

## Panel de chat para la emisión: `web/chat.html` y `overlay_datos.py`

Lo ven los espectadores dentro de OBS sobre el vídeo, así que es oscuro y con
fondo casi opaco para que el texto aguante cualquier imagen debajo. No es
parte de la interfaz accesible (no recibe foco), pero el texto cumple igual
4,5:1 sobre su tarjeta.

| Nombre en CSS / Python | Hex | Papel |
|---|---|---|
| `--tinta` / `COLOR_CUERPO` | `#EEF3F3` | Texto del mensaje (11,98 sobre el peor fondo). |
| `--caja-alta` | `rgba(26,32,34,.93)` | Carbón frío. Primera parada del degradado de la tarjeta. |
| `--caja-baja` | `rgba(20,25,27,.93)` | Carbón frío. Segunda parada del degradado. |
| `FONDO_PEOR` | `#2A3031` | La caja alta al 93 % sobre blanco puro, para medir el peor caso. |
| `--yt` | `#E8745C` | Fondo del círculo con la inicial cuando el mensaje no trae color de autor. |
| `COLOR_PLATAFORMA` | `#A9B8B8` | El nombre de la plataforma, en Tarjetas, sin recuadro (6,54 sobre el peor fondo, 6,48 sobre la caja del Super Chat). |
| `--oro` / `COLOR_DORADO` | `#E0AE4E` | Super Chat y miembros nuevos (6,60). |
| `--dona-fondo` / `FONDO_SUPERCHAT_TARJETA` | `#3A2E12` | Caja opaca del Super Chat en Tarjetas: el nombre y el importe se leen igual sobre un vídeo claro (6,54 el dorado, 11,87 el texto). |

La plataforma va en gris porque es un dato secundario: el color queda para
quien escribe y para el dinero. `--borde` conserva su blanco translúcido.

La letra es la de la aplicación, Atkinson Hyperlegible Next, que la página
pide al mismo servidor que sirve el chat, con Segoe UI de respaldo. El mensaje
mide 19 px en Tarjetas, 20 en Burbujas y 26 en Subtítulos, que lleva un
contorno negro suave para leerse sobre cualquier vídeo.

Colores de autor (`PALETA_NOMBRES` en `overlay_datos.py` y `PALETA` en el
HTML): doce tonos claros que se asignan a cada nombre de usuario por un hash
del nombre, de modo que la misma persona tiene siempre el mismo color. El hash
recorre puntos de código (no unidades UTF-16), y Python y JavaScript deben dar
el mismo resultado; hay un test de paridad en `tests/test_overlay_datos.py`.
Si se cambia la lista, cambiarla en los dos sitios. Todos superan 4,5:1 sobre
`FONDO_PEOR`: van de 5,04 a 8,20. Ninguno es dorado, que es del dinero.

```
#ED8068  #5FBFA8  #7FD69A  #8FB8E8  #C79BE0  #9CC97E
#F0908A  #6FD0C4  #BFD46A  #B0A8F0  #E3A277  #7FC8E8
```

## Documentación HTML: `scripts/generar_docs.py`

Los HTML de `docs/` (Léeme, Novedades, guía de la API) llevan su propio par
claro/oscuro, elegido por `prefers-color-scheme` del navegador.

| Token | Claro | Oscuro | Papel |
|---|---|---|---|
| `--fondo` | `#FFFFFF` | `#14191B` | Fondo de la página |
| `--texto` | `#1C2629` | `#E4EBEB` | Texto |
| `--tenue` | `#56656A` | `#9AA8AC` | Texto secundario |
| `--acento` | `#0B6E63` | `#45C9B6` | Enlaces y títulos |
| `--borde` | `#E2E8E8` | `#2F393C` | Bordes y separadores |
| `--codigo-fondo` | `#F3F6F6` | `#1C2427` | Fondo de bloques de código |

Contraste medido de cada par real de la documentación:

| Par | Claro | Oscuro |
|---|---|---|
| `texto` sobre `fondo` | 15,46 | 14,67 |
| `tenue` sobre `fondo` | 6,06 | 7,24 |
| `acento` sobre `fondo` | 6,13 | 8,68 |
| `texto` sobre `codigo-fondo` | 14,22 | 13,06 |
| `tenue` sobre `codigo-fondo` | 5,58 | 6,44 |
| `acento` sobre `codigo-fondo` | 5,64 | 7,73 |

## Cómo cambiar un color sin romper nada

1. Cambiarlo en el sitio que manda: `_T` para la paleta clara y `_OSCURA`
   para la oscura, las dos en `guyrapu/ui/tema.py` para la ventana; `:root`
   de `web/chat.html` más `overlay_datos.py` para el panel, y
   `scripts/generar_docs.py` para la documentación.
2. Recalcular el contraste del par afectado (fórmula WCAG; cualquier
   calculadora en línea sirve) y no bajar de 4,5:1 en texto.
3. Si el color es de texto y no llega, alejarlo del fondo en la paleta que
   toca (más oscuro en la clara, más claro en la oscura) o aclararlo
   (panel), en vez de buscar otro tono: así la familia se mantiene.
4. Regenerar los HTML con `uv run python scripts/generar_docs.py` y actualizar
   este documento.

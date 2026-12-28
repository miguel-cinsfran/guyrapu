# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los textos de los gestos nuevos y las frases con datos del directo, en el
registro de `textos.py`."""
from guyrapu.core.idioma import N_

TEXTOS = {
    "mudarse": (
        N_("Guy levanta vuelo, cruza el monte y se posa en otro lapacho."),
        N_("Guy cambia de lapacho. Desde ahí también se ve todo."),
    ),
    "arpa": (
        N_("Guy trae su arpa paraguaya y la toca con el pico, de la cuerda grave a la aguda."),
        N_("Guy toca el arpa con los ojos cerrados. El monte se calla para oírlo."),
    ),
    "terere": (
        N_("Guy trae su guampa y su termo, toma tereré hasta el fondo y se le escapa un hipo."),
        N_("Guy se toma un tereré. Un guardián también descansa."),
    ),
    "trueno": (
        N_("Las nubes tapan el sol y truena a lo lejos. Guy se encoge de un "
           "salto y después saca pecho."),
        N_("Cae un rayo detrás del monte. Guy no se asustó. Estaba agachado."),
    ),
    "gota": (
        N_("A Guy le cae una gota en la cabeza. Mira hacia arriba y le cae otra."),
        N_("Dos gotas eligen la cabeza de Guy. Él se sacude, ofendido."),
    ),
    "semilla": (
        N_("Guy devuelve una semilla. Pega en la rama, cae entre las hojas y "
           "abajo asoma un arbolito."),
        N_("Guy planta un árbol a su manera: traga la fruta y suelta la semilla."),
    ),
    "luciernaga": (
        N_("Una luciérnaga da vueltas alrededor de Guy y se le posa en el pico."),
        N_("Guy se queda muy quieto: tiene una luz en la punta del pico."),
    ),
    "estornudo": (
        N_("Una mariposa azul se posa en el pico de Guy. Él aguanta, aguanta y estornuda."),
        N_("Guy estornuda como una campana. La mariposa se va volando."),
    ),
    "afinar": (
        N_("Guy afina la voz: baja, media y alta. Después saluda."),
        N_("Guy prueba tres notas, cada vez más altas. "
           + "Lis" + "to para el concierto."),
    ),
    "coro": (
        N_("Guy canta y tres campanas le contestan. Él dirige el coro con las alas."),
        N_("El monte entero responde a Guy, campana por campana."),
    ),
    "pluma_suelta": (
        N_("A Guy se le cae una pluma. La levanta y se la vuelve a poner."),
        N_("Guy recupera una pluma antes de que alguien lo note."),
    ),
    "esconderse": (
        N_("Guy se esconde detrás de una hoja. Se asoma, y se vuelve a esconder."),
        N_("Una hoja enorme, dos ojos y ningún pájaro campana a la vista."),
    ),
    "capa": (
        N_("Un ventarrón le abre las alas a Guy como la capa de un héroe. El "
           "viento para, y él las sigue moviendo solo."),
        N_("Sopla fuerte y Guy posa como un héroe con capa. Ya no hay viento, y él sigue posando."),
    ),
    "crujido": (
        N_("La rama cruje. Guy no respira."),
        N_("Cruje la rama. Guy da un pasito al costado y promete comer menos fruta."),
    ),
    "roncar": (
        N_("Guy ronca y una burbuja le crece en el pico. Se rompe, y él sigue durmiendo."),
        N_("Guy ronca muy bajito, como un campeón cansado."),
    ),
}

DE_NOCHE = {
    "trueno": {
        0: N_("Las nubes tapan la luna y truena a lo lejos. Guy se encoge de un "
              "salto y después saca pecho."),
    },
}

# Con datos del directo. Cada una sale solo si su dato existe y llega al mínimo.
# (clave, dato que pide, mínimo, singular, plural)
FRASES_CON_DATOS = (
    ("mensajes", "mensajes", 1,
     N_("Hoy llegó {n} mensaje al chat. Guy lo escuchó."),
     N_("Hoy llegaron {n} mensajes al chat. Guy los escuchó todos.")),
    ("personas", "personas", 2,
     N_("Ya escribió {n} persona. Guy la saluda desde la rama."),
     N_("Ya escribieron {n} personas distintas. Guy las saluda desde la rama.")),
    ("regalos", "regalos", 1,
     N_("Llegó {n} regalo. Guy infla el pecho."),
     N_("Llegaron {n} regalos. A Guy ya no le entra más orgullo en el pecho.")),
    ("minutos", "minutos", 10,
     N_("El directo lleva {n} minuto. Guy no se ha movido de su puesto."),
     N_("El directo lleva {n} minutos. Guy no se ha movido de su puesto.")),
)
FRASE_CHAT_CALLADO = N_("El chat está en silencio. Guy estira el cuello, por si acaso.")
MINUTOS_DE_SILENCIO = 5

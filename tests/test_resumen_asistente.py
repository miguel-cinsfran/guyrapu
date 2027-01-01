# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del resumen del último paso del Asistente de configuración inicial.

No abren ventanas: el resumen recibe los datos ya leídos y devuelve el
título y las líneas en orden.
"""

from __future__ import annotations

import unittest

from guyrapu.core import resumen_asistente as resumen

TECLAS = {
    "pausa": "F5",
    "silenciar_lectura": "F4",
    "anunciar_estado": "F2",
}


def _datos(**cambios):
    base = {
        "omitidos": (),
        "omitidos_ids": (),
        "voz": "Voz de prueba",
        "velocidad": 50,
        "dice_nombre": True,
        "limpiar_emojis": True,
        "eliminar_urls": True,
        "tema": "Predeterminado",
        "guy_todo": True,
        "con_ia": False,
        "mcp_activo": False,
        "transmitir": False,
        "diseno_chat": "",
        "obs_omitido": False,
        "equipo_omitido": False,
        "obs_instalado": False,
        "prepara_perfiles": True,
        "microfono": False,
        "camara": False,
        "hay_youtube": False,
        "hay_tiktok": False,
        "teclas": dict(TECLAS),
    }
    base.update(cambios)
    return resumen.Datos(**base)


class TestResumenAsistente(unittest.TestCase):

    def test_p1_titulo_y_grupos_en_orden_con_renglon_en_blanco(self):
        sin_faltas = resumen.armar(_datos())
        self.assertEqual(sin_faltas.titulo, "Todo listo")
        self.assertEqual(sin_faltas.faltas, ())
        self.assertNotIn("Falta:", sin_faltas.lineas)
        self.assertNotIn("Para empezar:", sin_faltas.lineas)
        posiciones = [sin_faltas.lineas.index(nombre)
                      for nombre in ("Teclas:", "Elegido:")]
        self.assertEqual(posiciones, sorted(posiciones))
        self.assertEqual(posiciones[0], 0)
        self.assertEqual(sin_faltas.lineas[posiciones[1]], "Elegido:")
        self.assertEqual(sin_faltas.lineas[posiciones[1] - 1], "")
        self.assertEqual(
            sin_faltas.lineas[-2],
            "Se cambia en Preferencias, Voces, Lectura y Guy.")

        con_falta = resumen.armar(_datos(voz=""))
        self.assertEqual(con_falta.titulo, "Falta poco")
        self.assertEqual(con_falta.faltas,
                         (("Sin voz", "voz", "Voz"),))
        self.assertNotIn("Falta:", con_falta.lineas)
        posiciones = [con_falta.lineas.index(nombre)
                      for nombre in ("Teclas:", "Elegido:")]
        self.assertEqual(posiciones, sorted(posiciones))
        self.assertEqual(con_falta.lineas[posiciones[1] - 1], "")
        self.assertEqual(
            con_falta.lineas[-2],
            "Se cambia en Preferencias, Voces, Lectura y Guy.")

    def test_p1_sin_faltas_no_sale_el_grupo_vacio_de_al_terminar(self):
        resultado = resumen.armar(_datos())
        self.assertNotIn("Al terminar:", resultado.lineas)

    def test_p2_paso_omitido_y_voz_dicen_donde_se_resuelven(self):
        omitido = resumen.armar(_datos(
            omitidos=("Voz", "Lectura"),
            omitidos_ids=("voz", "lectura")))
        self.assertEqual(omitido.titulo, "Falta poco")
        self.assertEqual(
            omitido.faltas,
            (("Sin configurar: Voz, Lectura", "voz", "Voz"),))
        self.assertNotIn("Sin configurar: Voz, Lectura", omitido.lineas)
        self.assertNotIn(
            "Se resuelve en Ayuda, Asistente de configuración inicial.",
            omitido.lineas)
        sin_voz = resumen.armar(_datos(voz=""))
        self.assertEqual(sin_voz.faltas, (("Sin voz", "voz", "Voz"),))
        self.assertNotIn(
            "No hay ninguna voz. Se resuelve en Preferencias, Voces.",
            sin_voz.lineas)

    def test_p2_sesion_solo_falta_al_transmitir_sin_youtube_ni_tiktok(self):
        transmite = resumen.armar(_datos(transmitir=True))
        self.assertEqual(transmite.titulo, "Falta poco")
        self.assertEqual(
            transmite.faltas,
            (("Sin sesión iniciada", "cuentas", "Cuentas"),))
        self.assertNotIn(
            "Sin sesión iniciada en YouTube ni en TikTok. Se resuelve en "
            "Preferencias, YouTube y TikTok.", transmite.lineas)
        no_transmite = resumen.armar(_datos(transmitir=False))
        self.assertEqual(no_transmite.titulo, "Todo listo")
        self.assertEqual(no_transmite.faltas, ())
        self.assertNotIn("Falta:", no_transmite.lineas)
        una_sesion = resumen.armar(_datos(
            transmitir=True, hay_youtube=True))
        self.assertEqual(una_sesion.titulo, "Todo listo")
        self.assertEqual(una_sesion.faltas, ())
        self.assertNotIn("Falta:", una_sesion.lineas)

    def test_faltas_en_orden_sin_repetir_pasos_y_sin_fila_vacia(self):
        resultado = resumen.armar(_datos(
            voz="", transmitir=True,
            omitidos=("Voz", "Cuentas", "Lectura"),
            omitidos_ids=("voz", "cuentas", "lectura")))
        self.assertEqual(resultado.faltas, (
            ("Sin voz", "voz", "Voz"),
            ("Sin sesión iniciada", "cuentas", "Cuentas"),
            ("Sin configurar: Lectura", "lectura", "Lectura"),
        ))
        solo_voz = resumen.armar(_datos(
            voz="", omitidos=("Voz",), omitidos_ids=("voz",)))
        self.assertEqual(solo_voz.faltas, (("Sin voz", "voz", "Voz"),))
        sin_omitir = resumen.armar(_datos(
            omitidos=("Voz",), omitidos_ids=("voz",), transmitir=True))
        self.assertEqual(sin_omitir.faltas, (
            ("Sin sesión iniciada", "cuentas", "Cuentas"),
            ("Sin configurar: Voz", "voz", "Voz"),
        ))
        con_voz = resumen.armar(_datos(
            omitidos=("Voz", "Lectura"),
            omitidos_ids=("voz", "lectura")))
        self.assertEqual(con_voz.faltas, (
            ("Sin configurar: Voz, Lectura", "voz", "Voz"),
        ))

    def test_p3_una_tecla_por_renglon_con_las_fijas(self):
        resultado = resumen.armar(_datos())
        for linea in (
                "F5: pausar o reanudar la lectura",
                "F4: silenciar la lectura",
                "F2: anunciar el estado",
                "F6: pasar entre las partes de la ventana",
                "F1: abrir el manual"):
            with self.subTest(linea=linea):
                self.assertIn(linea, resultado.lineas)

    def test_p3_tecla_cambiada_por_el_usuario_se_nombra_la_nueva(self):
        resultado = resumen.armar(_datos(teclas={
            "pausa": "Ctrl+F5",
            "silenciar_lectura": "F4",
            "anunciar_estado": "F2",
        }))
        self.assertIn("Ctrl+F5: pausar o reanudar la lectura",
                      resultado.lineas)
        self.assertNotIn("F5: pausar o reanudar la lectura",
                         resultado.lineas)

    def test_p3_una_accion_sin_tecla_no_se_nombra(self):
        resultado = resumen.armar(_datos(teclas={
            "silenciar_lectura": "F4",
            "anunciar_estado": "F2",
        }))
        self.assertFalse(
            [linea for linea in resultado.lineas
             if "pausar o reanudar la lectura" in linea])
        self.assertIn("F6: pasar entre las partes de la ventana",
                      resultado.lineas)
        self.assertIn("F1: abrir el manual", resultado.lineas)

    def test_p4_dice_que_en_la_principal_estan_musica_descargas_y_comentarios(self):
        resultado = resumen.armar(_datos())
        self.assertIn(
            "En la ventana principal están también Música, Descargas y los "
            "comentarios de los vídeos.", resultado.lineas)
        linea = resultado.lineas.index(
            "En la ventana principal están también Música, Descargas y los "
            "comentarios de los vídeos.")
        self.assertEqual(resultado.lineas[linea - 1],
                         "Se cambia en Preferencias, Voces, Lectura y Guy.")
        self.assertEqual(linea, len(resultado.lineas) - 1)

    def test_p7_teclas_en_lugar_de_para_empezar_y_sin_repetir_la_principal(
            self):
        resultado = resumen.armar(_datos())
        self.assertIn("Teclas:", resultado.lineas)
        self.assertNotIn("Para empezar:", resultado.lineas)
        indice = resultado.lineas.index("Teclas:")
        self.assertEqual(resultado.lineas[indice + 1],
                         "F5: pausar o reanudar la lectura")
        self.assertNotIn(
            "En la ventana principal están también Música, Descargas y los "
            "comentarios de los vídeos.",
            resultado.lineas[:resultado.lineas.index("Elegido:")])

    def test_p5_grupo_al_terminar_con_su_nombre_sin_repetirlo_en_las_lineas(self):
        resultado = resumen.armar(_datos(
            transmitir=True, hay_youtube=True, obs_instalado=True,
            prepara_perfiles=True, microfono=True))
        self.assertIn("Al terminar:", resultado.lineas)
        self.assertIn("Se preparan los perfiles.", resultado.lineas)
        self.assertIn("Se agrega a OBS: micrófono.", resultado.lineas)
        self.assertFalse(
            [linea for linea in resultado.lineas
             if linea.startswith("Al terminar: ")])

    def test_p1_al_terminar_va_antes_de_teclas_y_elegido(self):
        resultado = resumen.armar(_datos(
            transmitir=True, hay_youtube=True, obs_instalado=True,
            prepara_perfiles=True))
        posiciones = [resultado.lineas.index(nombre)
                      for nombre in ("Al terminar:", "Teclas:", "Elegido:")]
        self.assertEqual(posiciones, sorted(posiciones))
        self.assertEqual(posiciones[0] + 1,
                         resultado.lineas.index("Se preparan los perfiles."))
        self.assertEqual(resultado.lineas[posiciones[1] - 1], "")

    def test_p2_elegido_en_frases_y_en_orden(self):
        resultado = resumen.armar(_datos(
            con_ia=True, mcp_activo=True, transmitir=True,
            diseno_chat="Burbujas", hay_youtube=True))
        lineas = resultado.lineas
        inicio = lineas.index("Elegido:") + 1
        fin = lineas.index("", inicio)
        self.assertEqual(lineas[inicio:fin], (
            "Voz: Voz de prueba, velocidad 50.",
            "Se lee el nombre de quien escribe.",
            "Se omiten los emojis y los enlaces.",
            "Tema de sonido: Predeterminado.",
            "Guy suena por su cuenta de vez en cuando.",
            "Una aplicación de IA puede usar Guyrapu.",
            "Diseño del chat en el vídeo: Burbujas.",
            "Sesión iniciada: YouTube.",
        ))
        self.assertFalse(
            [linea for linea in lineas
             if "Transmitir desde este equipo" in linea])

    def test_p2_variantes_de_cada_frase(self):
        casos = (
            ({"voz": ""}, "Sin voz elegida."),
            ({"dice_nombre": False},
             "No se lee el nombre de quien escribe."),
            ({"limpiar_emojis": True, "eliminar_urls": False},
             "Se omiten los emojis."),
            ({"limpiar_emojis": False, "eliminar_urls": True},
             "Se omiten los enlaces."),
            ({"limpiar_emojis": False, "eliminar_urls": False},
             "Se leen los emojis y los enlaces."),
            ({"guy_todo": False}, "Guy no suena por su cuenta."),
            ({"con_ia": True, "mcp_activo": False},
             "Ninguna aplicación de IA puede usar Guyrapu."),
        )
        for cambios, esperada in casos:
            with self.subTest(cambios=cambios):
                resultado = resumen.armar(_datos(**cambios))
                self.assertIn(esperada, resultado.lineas)
        sin_voz = resumen.armar(_datos(voz=""))
        self.assertFalse(
            [linea for linea in sin_voz.lineas if linea.startswith("Voz:")])
        sin_ia = resumen.armar(_datos(con_ia=False))
        self.assertFalse(
            [linea for linea in sin_ia.lineas
             if "aplicación de IA" in linea])
        sin_transmitir = resumen.armar(_datos(transmitir=False))
        self.assertFalse(
            [linea for linea in sin_transmitir.lineas
             if linea.startswith("Diseño del chat en el vídeo:")])
        self.assertIn("Sin sesión iniciada en YouTube ni en TikTok.",
                      sin_transmitir.lineas)


if __name__ == "__main__":
    unittest.main()

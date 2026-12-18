# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
import json
import unittest
from pathlib import Path
import tempfile

from guyrapu.capture import programados
from guyrapu.capture import redaccion
from tests.pseudo_prueba import con_pseudo


class TestConstantes(unittest.TestCase):
    def test_limite_de_chat_es_un_alias_de_redaccion(self):
        self.assertIs(programados.MAX_CARACTERES, redaccion.MAXIMO_CHAT)


class TestValidarMensaje(unittest.TestCase):
    def test_acepta_mensaje_valido(self):
        self.assertEqual(
            programados.validar_mensaje("Sígueme", "", "chat", 10, 15), ("", ""))

    def test_rechaza_texto_vacio(self):
        self.assertEqual(
            programados.validar_mensaje("  ", "", "chat", 10, 10)[0],
            "El mensaje automático necesita un texto o un medio.")

    def test_rechaza_texto_largo(self):
        error, _ = programados.validar_mensaje("x" * 201, "", "chat", 10, 10)
        self.assertEqual(error, "El mensaje tiene 201 caracteres y el máximo es 200.")

    def test_rechaza_minimo_bajo(self):
        error, _ = programados.validar_mensaje("Hola", "", "chat", 4, 10)
        self.assertEqual(error, "El intervalo mínimo son 5 minutos.")

    def test_rechaza_maximo_menor(self):
        error, _ = programados.validar_mensaje("Hola", "", "chat", 10, 9)
        self.assertEqual(error, "El intervalo máximo no puede ser menor que el mínimo.")

    def test_p5_un_medio_solo_no_basta_si_el_destino_es_el_chat(self):
        error, _ = programados.validar_mensaje("", "fuegos", "chat", 10, 10)
        self.assertEqual(error, "Para mostrarlo en el chat, escribe un texto.")
        self.assertEqual(
            programados.validar_mensaje("", "fuegos", "video", 10, 10)[0], "")

    def test_avisa_url_sin_rechazar(self):
        aviso_esperado = ("YouTube suele bloquear los enlaces en el chat del directo. "
                          "Escribe el nombre de usuario en vez del enlace completo.")
        for prefijo in ("http://", "https://", "www."):
            with self.subTest(prefijo=prefijo):
                error, aviso = programados.validar_mensaje(
                    f"Visita {prefijo}ejemplo.com", "", "chat", 10, 10)
                self.assertEqual(error, "")
                self.assertEqual(aviso, aviso_esperado)


class TestCalcularProximo(unittest.TestCase):
    def test_intervalo_fijo_no_llama_al_azar(self):
        llamadas = []
        aleatorio = lambda a, b: llamadas.append((a, b)) or 0
        self.assertEqual(programados.calcular_proximo(10, 10, 1000, aleatorio), 1600)
        self.assertEqual(llamadas, [])

    def test_intervalo_aleatorio_inyectado(self):
        self.assertEqual(programados.calcular_proximo(10, 15, 1000,
                                                       lambda a, b: 720), 1720)


class TestIniciarReloj(unittest.TestCase):
    def test_da_cuerda_a_activos_y_no_toca_pausados(self):
        activos = [{"activo": True, "minutos_min": 5, "minutos_max": 10,
                    "proximo": 0.0}]
        pausados = {"activo": False, "minutos_min": 5, "minutos_max": 5,
                    "proximo": 17.0}
        mensajes = activos + [pausados]
        programados.iniciar_reloj(mensajes, 1000.0, lambda minimo, maximo: 420)
        self.assertEqual(activos[0]["proximo"], 1420.0)
        self.assertEqual(pausados["proximo"], 17.0)


class TestElegirEnvio(unittest.TestCase):
    def setUp(self):
        self.mensajes = [
            {"texto": "nuevo", "activo": True, "proximo": 90},
            {"texto": "viejo", "activo": True, "proximo": 80},
        ]

    def test_ignora_inactivos(self):
        self.mensajes[1]["activo"] = False
        self.assertIs(self._elegir(100), self.mensajes[0])

    def test_elige_el_vencido_mas_antiguo(self):
        self.assertIs(self._elegir(100), self.mensajes[1])

    def test_reserva_un_minuto_entre_envios(self):
        self.assertIsNone(self._elegir(100, ultimo_envio=50))

    def test_no_devuelve_si_no_hay_vencidos(self):
        self.assertIsNone(self._elegir(70))

    def test_considera_vencido_el_mensaje_que_vence_exactamente_ahora(self):
        self.mensajes[1]["activo"] = False
        self.assertIs(self._elegir(90), self.mensajes[0])

    def _elegir(self, ahora, ultimo_envio=None):
        return programados.elegir_envio(self.mensajes, ahora, ultimo_envio)


class TestPuedeEnviar(unittest.TestCase):
    def test_todo_en_verdadero_permite_enviar(self):
        self.assertTrue(programados.puede_enviar(
            True, True, False, "chat", True, True))

    def test_cada_condicion_en_falso_lo_impide(self):
        base = {"activo": True, "conectado": True, "es_tiktok": False,
                "live_chat_id": "chat", "propio": True, "sesion": True}
        for campo, apagado in (("activo", False), ("conectado", False),
                               ("es_tiktok", True), ("live_chat_id", ""),
                               ("propio", False), ("sesion", False)):
            with self.subTest(campo=campo):
                caso = dict(base)
                caso[campo] = apagado
                self.assertFalse(programados.puede_enviar(**caso))


class TestDescribirProximo(unittest.TestCase):
    def test_sin_mensajes_activos(self):
        self.assertEqual(programados.describir_proximo([], 0), "")

    def test_menos_de_un_minuto(self):
        mensajes = [{"activo": True, "proximo": 30}]
        self.assertEqual(programados.describir_proximo(mensajes, 0),
                         "Próximo mensaje automático: en menos de un minuto")

    def test_singular(self):
        mensajes = [{"activo": True, "proximo": 60}]
        self.assertEqual(programados.describir_proximo(mensajes, 0),
                         "Próximo mensaje automático: en 1 minuto")

    def test_elige_el_mas_cercano_y_redondea(self):
        mensajes = [{"activo": True, "proximo": 301},
                    {"activo": True, "proximo": 500}]
        self.assertEqual(programados.describir_proximo(mensajes, 0),
                         "Próximo mensaje automático: en 6 minutos")

    def test_recien_cargado_sin_cuerda_no_dice_menos_de_un_minuto(self):
        mensajes = [{"activo": True, "proximo": 0.0}]
        self.assertEqual(programados.describir_proximo(mensajes, 1000.0),
                         "Próximo mensaje automático: pendiente de programar")

    def test_ignora_los_sin_cuerda_si_otro_ya_tiene_hora(self):
        mensajes = [{"activo": True, "proximo": 0.0},
                    {"activo": True, "proximo": 120.0}]
        self.assertEqual(programados.describir_proximo(mensajes, 0),
                         "Próximo mensaje automático: en 2 minutos")


class TestNombreDelMensaje(unittest.TestCase):
    def setUp(self):
        self.temporal = tempfile.TemporaryDirectory()
        self.ruta = Path(self.temporal.name) / "mensajes_programados.json"
        self.addCleanup(self.temporal.cleanup)

    def test_sin_nombre_toma_el_comienzo_del_texto(self):
        self.ruta.write_text('[{"texto": "Sígueme en Instagram"}]',
                             encoding="utf-8")
        self.assertEqual(programados.cargar(self.ruta)[0]["nombre"],
                         "Sígueme en Instagram")

    def test_el_nombre_largo_se_corta_en_el_ultimo_espacio(self):
        texto = "Uno dos tres cuatro cinco seis siete ocho nueve"
        self.ruta.write_text(json.dumps([{"texto": texto}]), encoding="utf-8")
        self.assertEqual(programados.cargar(self.ruta)[0]["nombre"],
                         "Uno dos tres cuatro cinco seis siete")

    def test_el_nombre_largo_sin_espacios_se_corta_a_cuarenta(self):
        self.ruta.write_text(json.dumps([{"texto": "x" * 60}]),
                             encoding="utf-8")
        self.assertEqual(programados.cargar(self.ruta)[0]["nombre"], "x" * 40)

    def test_un_nombre_guardado_se_respeta(self):
        self.ruta.write_text('[{"texto": "Hola", "nombre": "Redes"}]',
                             encoding="utf-8")
        self.assertEqual(programados.cargar(self.ruta)[0]["nombre"], "Redes")


class TestValidarNombre(unittest.TestCase):
    def test_exige_un_nombre(self):
        self.assertEqual(programados.validar_nombre("   ", []),
                         "El mensaje necesita un nombre.")

    def test_rechaza_un_nombre_repetido(self):
        otros = [{"nombre": "Redes"}, {"nombre": "Horario"}]
        self.assertEqual(programados.validar_nombre("Redes", otros),
                         "Ya hay un mensaje llamado Redes.")

    def test_compara_sin_mayusculas_ni_espacios_en_los_extremos(self):
        otros = [{"nombre": "Redes"}]
        self.assertEqual(programados.validar_nombre("  redes ", otros),
                         "Ya hay un mensaje llamado redes.")

    def test_acepta_un_nombre_libre(self):
        self.assertEqual(programados.validar_nombre("Saludo", [{"nombre": "Redes"}]),
                         "")


class TestDescribirMensaje(unittest.TestCase):
    def test_intervalo_fijo_y_estado(self):
        self.assertEqual(programados.describir_mensaje({
            "activo": True, "minutos_min": 10, "minutos_max": 10,
            "nombre": "Instagram", "destino": "chat",
            "texto": "Seguime en Instagram, arroba loquesea",
        }), "Instagram: Activo, chat, cada 10 minutos")

    def test_intervalo_variable_y_singular(self):
        self.assertEqual(programados.describir_mensaje({
            "activo": False, "minutos_min": 8, "minutos_max": 10,
            "nombre": "Juego", "destino": "video", "texto": "Hoy jugamos",
        }), "Juego: Pausado, vídeo, entre 8 y 10 minutos")
        self.assertEqual(programados.describir_mensaje({
            "activo": False, "minutos_min": 1, "minutos_max": 1,
            "nombre": "Ahora", "destino": "ambos", "texto": "Ahora",
        }), "Ahora: Pausado, chat y vídeo, cada 1 minuto")

    def test_p6_la_fila_nombra_el_medio_con_las_palabras_de_la_alerta(self):
        self.assertEqual(programados.describir_mensaje({
            "activo": True, "minutos_min": 10, "minutos_max": 10,
            "nombre": "Música", "destino": "video", "texto": "Hola",
            "medio": "fuegos.mp3",
        }), "Música: Activo, vídeo, cada 10 minutos, muestra el medio fuegos.mp3")

    def test_sin_nombre_usa_el_comienzo_del_texto(self):
        self.assertEqual(programados.describir_mensaje({
            "minutos_min": 10, "minutos_max": 10, "texto": "x" * 61,
        }), "x" * 40 + ": Pausado, chat, cada 10 minutos")


class TestAlmacenamiento(unittest.TestCase):
    def setUp(self):
        self.temporal = tempfile.TemporaryDirectory()
        self.ruta = Path(self.temporal.name) / "mensajes_programados.json"
        self.addCleanup(self.temporal.cleanup)

    def test_cargar_archivo_inexistente(self):
        self.assertEqual(programados.cargar(self.ruta), [])

    def test_cargar_archivo_vacio(self):
        self.ruta.write_text("", encoding="utf-8")
        self.assertEqual(programados.cargar(self.ruta), [])

    def test_cargar_json_invalido(self):
        self.ruta.write_text("{ roto", encoding="utf-8")
        self.assertEqual(programados.cargar(self.ruta), [])

    def test_cargar_json_que_no_es_lista(self):
        self.ruta.write_text("{}", encoding="utf-8")
        self.assertEqual(programados.cargar(self.ruta), [])

    def test_cargar_filtra_y_completa_elementos(self):
        self.ruta.write_text('[{"texto": "Hola"}, "basura"]', encoding="utf-8")
        self.assertEqual(programados.cargar(self.ruta), [{
            "nombre": "Hola", "texto": "Hola", "medio": "", "minutos_min": 10,
            "minutos_max": 10, "activo": False, "proximo": 0.0,
            "destino": "chat", "estilo": "clasico", "segundos_pantalla": 10,
            "mensajes_entre": 0,
        }])

    def test_cargar_fuerza_los_tipos_de_un_json_editado_a_mano(self):
        # "10" o "true" en el JSON hacían TypeError en el temporizador de la GUI.
        self.ruta.write_text(
            '[{"texto": 5, "minutos_min": "10", "minutos_max": "15.0",'
            ' "activo": "true", "proximo": "0"}]', encoding="utf-8")
        self.assertEqual(programados.cargar(self.ruta), [{
            "nombre": "5", "texto": "5", "medio": "", "minutos_min": 10,
            "minutos_max": 15, "activo": True, "proximo": 0.0,
            "destino": "chat", "estilo": "clasico", "segundos_pantalla": 10,
            "mensajes_entre": 0,
        }])

    def test_cargar_repone_el_valor_por_defecto_si_no_se_puede_convertir(self):
        self.ruta.write_text(
            '[{"texto": null, "minutos_min": "muchos", "activo": null, "proximo": []}]',
            encoding="utf-8")
        self.assertEqual(programados.cargar(self.ruta), [{
            "nombre": "", "texto": "", "medio": "", "minutos_min": 10,
            "minutos_max": 10, "activo": False, "proximo": 0.0,
            "destino": "chat", "estilo": "clasico", "segundos_pantalla": 10,
            "mensajes_entre": 0,
        }])

    def test_guardar_y_cargar_conserva_los_mensajes(self):
        mensajes = [{"nombre": "Redes", "texto": "Redes", "medio": "",
                     "minutos_min": 10, "minutos_max": 12,
                     "activo": True, "proximo": 600.0, "destino": "chat",
                     "estilo": "clasico", "segundos_pantalla": 10,
                     "mensajes_entre": 0}]
        programados.guardar(self.ruta, mensajes)
        self.assertEqual(programados.cargar(self.ruta), mensajes)

    def test_guardar_reemplaza_de_forma_atomica(self):
        self.ruta.write_text("mensaje anterior", encoding="utf-8")
        programados.guardar(self.ruta, [])
        self.assertEqual(programados.cargar(self.ruta), [])
        self.assertEqual(list(self.ruta.parent.glob("*.tmp")), [])


class TestProgramadorMensajes(unittest.TestCase):
    def test_estado_inicial(self):
        mensajes = [{"texto": "Hola"}]
        programador = programados.ProgramadorMensajes(mensajes)
        self.assertIs(programador.mensajes, mensajes)
        self.assertFalse(programador.reloj_iniciado)
        self.assertIsNone(programador.ultimo_envio)
        self.assertFalse(programador.en_curso)

    def test_recargar_cambia_la_lista_y_detiene_el_reloj(self):
        programador = programados.ProgramadorMensajes([{"texto": "Viejo"}])
        programador.reloj_iniciado = True
        nuevos = [{"texto": "Nuevo"}]
        programador.recargar(nuevos)
        self.assertIs(programador.mensajes, nuevos)
        self.assertFalse(programador.reloj_iniciado)

    def test_iniciar_reloj_si_falta_no_reinicia_un_reloj_que_corre(self):
        llamadas = []
        programador = programados.ProgramadorMensajes(
            [{"texto": "Hola", "activo": True, "minutos_min": 10,
              "minutos_max": 10, "proximo": 900.0}])
        programador.reloj_iniciado = True
        programador.iniciar_reloj_si_falta(
            1000.0, lambda minimo, maximo: llamadas.append((minimo, maximo)))
        self.assertEqual(llamadas, [])
        self.assertEqual(programador.mensajes[0]["proximo"], 900.0)
        self.assertTrue(programador.reloj_iniciado)

    def test_siguiente_da_none_con_un_envio_en_vuelo(self):
        programador = programados.ProgramadorMensajes(
            [{"texto": "Hola", "activo": True, "proximo": 80.0}])
        programador.en_curso = True
        self.assertIsNone(programador.siguiente(100.0))

    def test_envio_hecho_fija_proximo_y_ultimo_envio_y_libera(self):
        mensaje = {"texto": "Hola", "minutos_min": 10, "minutos_max": 10}
        programador = programados.ProgramadorMensajes([mensaje])
        programador.en_curso = True
        programador.envio_hecho(mensaje, 1000.0, lambda minimo, maximo: 0)
        self.assertEqual(mensaje["proximo"], 1600.0)
        self.assertEqual(programador.ultimo_envio, 1000.0)
        self.assertFalse(programador.en_curso)

    def test_envio_fallido_libera_el_envio_en_curso(self):
        programador = programados.ProgramadorMensajes([{"texto": "Hola"}])
        programador.en_curso = True
        programador.envio_fallido()
        self.assertFalse(programador.en_curso)

    def test_fallo_pasajero_libera_corrige_proximo_y_suma(self):
        mensaje = {"texto": "Hola", "proximo": 900.0}
        programador = programados.ProgramadorMensajes([mensaje])
        programador.en_curso = True
        self.assertTrue(
            programador.envio_fallido_pasajero(mensaje, 1000.0))
        self.assertFalse(programador.en_curso)
        self.assertEqual(mensaje["proximo"], 1060.0)
        self.assertEqual(programador.fallos_pasajeros, 1)

    def test_tercer_fallo_pasajero_llega_al_tope(self):
        mensaje = {"texto": "Hola", "proximo": 900.0}
        programador = programados.ProgramadorMensajes([mensaje])
        self.assertTrue(
            programador.envio_fallido_pasajero(mensaje, 1000.0))
        self.assertTrue(
            programador.envio_fallido_pasajero(mensaje, 1060.0))
        self.assertFalse(
            programador.envio_fallido_pasajero(mensaje, 1120.0))
        self.assertEqual(programador.fallos_pasajeros, 3)

    def test_envio_hecho_vuelve_la_cuenta_a_cero(self):
        mensaje = {"texto": "Hola", "minutos_min": 10, "minutos_max": 10,
                   "proximo": 900.0}
        programador = programados.ProgramadorMensajes([mensaje])
        programador.envio_fallido_pasajero(mensaje, 1000.0)
        programador.envio_fallido_pasajero(mensaje, 1060.0)
        programador.en_curso = True
        programador.envio_hecho(mensaje, 1120.0, lambda minimo, maximo: 0)
        self.assertEqual(programador.fallos_pasajeros, 0)


class TestDestinoYEstilo(unittest.TestCase):
    def setUp(self):
        self.temporal = tempfile.TemporaryDirectory()
        self.ruta = Path(self.temporal.name) / "mensajes_programados.json"
        self.addCleanup(self.temporal.cleanup)

    def test_un_archivo_viejo_se_lee_con_los_valores_nuevos(self):
        self.ruta.write_text(
            '[{"texto": "Hola", "minutos_min": 10, "minutos_max": 10,'
            ' "activo": true, "proximo": 0.0}]', encoding="utf-8")
        mensaje = programados.cargar(self.ruta)[0]
        self.assertEqual(
            (mensaje["nombre"], mensaje["destino"], mensaje["estilo"],
             mensaje["segundos_pantalla"], mensaje["mensajes_entre"]),
            ("Hola", "chat", "clasico", 10, 0))
        self.assertEqual(mensaje["medio"], "")

    def test_un_mensaje_guardado_sin_medio_se_abre_sin_medio(self):
        self.ruta.write_text('[{"texto": "Hola"}]', encoding="utf-8")
        self.assertEqual(programados.cargar(self.ruta)[0]["medio"], "")

    def test_guardar_y_cargar_conserva_las_claves_nuevas(self):
        mensaje = {
            "nombre": "Hola", "texto": "Hola", "medio": "fuegos",
            "minutos_min": 10, "minutos_max": 10, "activo": True,
            "proximo": 600.0, "destino": "ambos", "estilo": "banda",
            "segundos_pantalla": 25, "mensajes_entre": 7,
        }
        programados.guardar(self.ruta, [mensaje])
        self.assertEqual(programados.cargar(self.ruta), [mensaje])

    def test_el_estilo_vacio_se_conserva_y_el_que_falta_es_clasico(self):
        self.ruta.write_text(
            '[{"texto": "Vacio", "estilo": ""}, {"texto": "Viejo"}]',
            encoding="utf-8")
        vacio, viejo = programados.cargar(self.ruta)
        self.assertEqual(vacio["estilo"], "")
        self.assertEqual(viejo["estilo"], "clasico")

    def test_un_destino_desconocido_pasa_a_chat(self):
        self.ruta.write_text('[{"texto": "Hola", "destino": "tele"}]',
                             encoding="utf-8")
        self.assertEqual(programados.cargar(self.ruta)[0]["destino"], "chat")

    def test_acota_los_segundos_y_los_mensajes_entre(self):
        self.ruta.write_text(
            '[{"texto": "Corto", "segundos_pantalla": 1, "mensajes_entre": -5},'
            ' {"texto": "Largo", "segundos_pantalla": 999, "mensajes_entre": 500}]',
            encoding="utf-8")
        corto, largo = programados.cargar(self.ruta)
        self.assertEqual((corto["segundos_pantalla"], corto["mensajes_entre"]),
                         (3, 0))
        self.assertEqual((largo["segundos_pantalla"], largo["mensajes_entre"]),
                         (60, 100))


class TestDestinoDelEnvio(unittest.TestCase):
    def setUp(self):
        self.mensajes = [
            {"texto": "solo video", "activo": True, "proximo": 10,
             "destino": "video"},
            {"texto": "solo chat", "activo": True, "proximo": 20,
             "destino": "chat"},
            {"texto": "ambos", "activo": True, "proximo": 30,
             "destino": "ambos"},
        ]

    def test_el_chat_no_elige_uno_solo_video(self):
        elegido = programados.elegir_envio(self.mensajes, 100, None)
        self.assertEqual(elegido["texto"], "solo chat")

    def test_el_video_no_elige_uno_solo_chat(self):
        elegido = programados.elegir_envio(self.mensajes, 100, None,
                                           {"video"})
        self.assertEqual(elegido["texto"], "solo video")

    def test_con_los_dos_destinos_disponibles_entra_el_mas_antiguo(self):
        elegido = programados.elegir_envio(self.mensajes, 100, None,
                                           {"chat", "video"})
        self.assertEqual(elegido["texto"], "solo video")

    def test_ambos_entra_con_cualquiera_de_los_dos_solo(self):
        ambos = self.mensajes[2]
        self.assertIs(programados.elegir_envio(
            [ambos], 100, None, {"chat"}), ambos)
        self.assertIs(programados.elegir_envio(
            [ambos], 100, None, {"video"}), ambos)

    def test_ambos_sale_para_los_dos_destinos(self):
        ambos = [self.mensajes[2]]
        self.assertIs(programados.elegir_envio(ambos, 100, None), ambos[0])
        self.assertIs(programados.elegir_envio(ambos, 100, None,
                                               {"video"}), ambos[0])

    def test_un_mensaje_solo_video_no_sale_para_el_chat(self):
        self.assertIsNone(
            programados.elegir_envio([self.mensajes[0]], 100, None))


class TestMensajesEntre(unittest.TestCase):
    def _programador(self):
        mensaje = {
            "texto": "Hola", "activo": True, "proximo": 0.0,
            "minutos_min": 10, "minutos_max": 10, "mensajes_entre": 3,
        }
        return programados.ProgramadorMensajes([mensaje]), mensaje

    def test_espera_los_mensajes_del_chat_pedidos_despues_de_un_envio(self):
        programador, mensaje = self._programador()
        programador.envio_hecho(mensaje, 0.0, lambda minimo, maximo: 600)
        mensaje["proximo"] = 0.0
        programador.fijar_mensajes_chat(2)
        self.assertIsNone(programador.siguiente(1000.0))
        programador.fijar_mensajes_chat(3)
        self.assertIs(programador.siguiente(1000.0), mensaje)

    def test_siguiente_recibe_los_destinos_disponibles(self):
        video = {"texto": "Video", "activo": True, "proximo": 0.0,
                 "minutos_min": 10, "minutos_max": 10, "destino": "video"}
        programador = programados.ProgramadorMensajes([video])
        self.assertIs(programador.siguiente(1000.0, {"video"}), video)
        self.assertIsNone(programador.siguiente(1000.0))

    def test_un_mensaje_nunca_enviado_cuenta_desde_el_arranque(self):
        mensaje = {
            "texto": "Hola", "activo": True, "proximo": 0.0,
            "minutos_min": 10, "minutos_max": 10, "mensajes_entre": 1,
        }
        programador = programados.ProgramadorMensajes([mensaje])
        programador.iniciar_reloj_si_falta(0.0, lambda minimo, maximo: 0)
        mensaje["proximo"] = 0.0
        self.assertIsNone(programador.siguiente(1000.0))
        programador.fijar_mensajes_chat(1)
        self.assertIs(programador.siguiente(1000.0), mensaje)

    def test_recuerda_la_cuenta_del_chat_al_ultimo_envio(self):
        mensaje = {
            "texto": "Hola", "activo": True, "proximo": 0.0,
            "minutos_min": 10, "minutos_max": 10, "mensajes_entre": 3,
        }
        programador = programados.ProgramadorMensajes([mensaje])
        programador.fijar_mensajes_chat(5)
        programador.envio_hecho(mensaje, 0.0, lambda minimo, maximo: 600)
        mensaje["proximo"] = 0.0
        programador.fijar_mensajes_chat(7)
        self.assertIsNone(programador.siguiente(1000.0))
        programador.fijar_mensajes_chat(8)
        self.assertIs(programador.siguiente(1000.0), mensaje)


class TestValidacionPseudo(unittest.TestCase):
    """Los cuatro mensajes de validación pasan por gettext."""

    def test_cuatro_errores_marcados(self):
        casos = [
            ("  ", 10, 10),
            ("x" * 201, 10, 10),
            ("Hola", 4, 10),
            ("Hola", 10, 9),
        ]
        for texto, minimo, maximo in casos:
            with self.subTest(texto=texto[:5], minimo=minimo, maximo=maximo):
                with con_pseudo():
                    error, _aviso = programados.validar_mensaje(
                        texto, "", "chat", minimo, maximo)
                self.assertTrue(error)
                self.assertIn("[¡", error)


if __name__ == "__main__":
    unittest.main()

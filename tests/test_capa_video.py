# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La capa que ejecuta en OBS lo que la cola ordena, y su cableado."""

import tempfile
import types
import unittest
from unittest import mock

from guyrapu.capture import programados
from guyrapu.core import paths
from guyrapu.interaction import ajustes_interaccion
from guyrapu.obs import estilos_aviso, obs_cliente
from guyrapu.obs.escena_guyrapu import Tarjeta
from guyrapu.ui import capa_video, gui_envio_chat
from tests.rutas_temporales import redirigir_rutas


class _TimerFalso:
    def __init__(self, *argumentos):
        self.ms = None

    def Start(self, ms):
        self.ms = ms

    def Stop(self):
        pass


class _ClienteFalso:
    def __init__(self):
        self.conectado = False
        self.conexiones = 0
        self.ancho = 1000
        self.alto = 1000
        self.llamadas = []
        self.falla_conexion = None

    def conectar(self, parada=None):
        if self.falla_conexion is not None:
            raise self.falla_conexion
        self.conectado = True
        self.conexiones += 1

    def cerrar(self):
        self.conectado = False

    def pedir(self, tipo, datos=None, parada=None):
        self.llamadas.append(tipo)
        if tipo == "GetSceneItemId":
            return {"responseData": {"sceneItemId": 7}}
        if tipo == "GetVideoSettings":
            return {"responseData": {"baseWidth": self.ancho,
                                     "baseHeight": self.alto}}
        raise AssertionError("pedido inesperado: " + tipo)

    def pedidos(self, tipo):
        return [llamado for llamado in self.llamadas if llamado == tipo]


class _EscenaFalsa:
    def __init__(self, eventos):
        self.eventos = eventos
        self.estilos = []
        self.textos = []
        self.partes = []
        self.preparaciones = 0
        self.ocultaciones = 0
        self.en_programa = False
        self.tarjeta = Tarjeta(0, 0, 100, 50, "", "")

    def preparar(self):
        self.preparaciones += 1
        self.eventos.append("preparar")

    def armar(self, partes, estilo):
        self.eventos.append("armar")
        self._guardar(partes, estilo)
        return self.tarjeta

    def en_el_programa(self):
        return self.en_programa

    def mostrar(self, partes, estilo):
        self.eventos.append("mostrar")
        self._guardar(partes, estilo)
        return Tarjeta(0, 0, 100, 50, "Juego", "")

    def _guardar(self, partes, estilo):
        self.partes.append(partes)
        self.estilos.append(estilo)
        self.textos.append("\n".join(
            "".join(tramo.texto for tramo in renglon.tramos)
            for renglon in partes))

    def mostrar_sin_tarjeta(self):
        self.eventos.append("mostrar_sin_tarjeta")

    def ocultar(self):
        self.ocultaciones += 1
        self.eventos.append("ocultar")


class _AnimadorFalso:
    def __init__(self, eventos, cliente=None):
        self.eventos = eventos
        self.ordenes = []
        self.fallas = 0
        self.cliente = cliente

    def animar(self, orden, tope):
        self.eventos.append("animar")
        self.ordenes.append((orden, tope))
        if self.fallas:
            self.fallas -= 1
            return False
        if self.cliente is not None and not self.cliente.conectado:
            return False
        return True

    def cerrar(self):
        pass


class _MedioFalso:
    def __init__(self, eventos):
        self.eventos = eventos
        self.armados = []
        self.soltados = 0

    def armar(self, ruta, tipo, ganancia_db=None):
        self.eventos.append("armar_medio")
        self.armados.append((ruta, tipo, ganancia_db))

    def soltar(self):
        self.eventos.append("soltar_medio")
        self.soltados += 1


class Base(unittest.TestCase):
    def setUp(self):
        self.parche_timer = mock.patch.object(capa_video.wx, "Timer",
                                              _TimerFalso)
        self.parche_timer.start()
        self.addCleanup(self.parche_timer.stop)
        self.parche_call = mock.patch.object(
            capa_video.wx, "CallAfter", side_effect=lambda f, *a: f(*a))
        self.parche_call.start()
        self.addCleanup(self.parche_call.stop)
        self.anuncios = []
        self.parche_anuncio = mock.patch.object(
            capa_video, "anunciar_con_sonido",
            side_effect=lambda frase, sonido: self.anuncios.append(
                (frase, sonido)))
        self.parche_anuncio.start()
        self.addCleanup(self.parche_anuncio.stop)
        self.anuncios_simples = []
        self.parche_anunciar = mock.patch.object(
            capa_video, "anunciar", side_effect=self.anuncios_simples.append)
        self.parche_anunciar.start()
        self.addCleanup(self.parche_anunciar.stop)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        parche_rutas = redirigir_rutas(self.tmp.name)
        parche_rutas.__enter__()
        self.addCleanup(parche_rutas.__exit__, None, None, None)
        self.ahora = 100.0
        self.eventos = []
        self.cliente = _ClienteFalso()
        self.escena = _EscenaFalsa(self.eventos)
        self.animador = _AnimadorFalso(self.eventos, self.cliente)
        self.medio = _MedioFalso(self.eventos)
        self.capa = self._capa()

    def _capa(self):
        marco = types.SimpleNamespace(Bind=mock.Mock())
        return capa_video.CapaVideo(
            marco, cliente=self.cliente, escena=self.escena,
            animador=self.animador, medio=self.medio, reloj=lambda: self.ahora)

    def _mensaje(self, texto="Hola", nombre="Saludo", destino="video",
                 estilo="tarjeta", segundos=10, medio=""):
        return {"texto": texto, "nombre": nombre, "destino": destino,
                "estilo": estilo, "segundos_pantalla": segundos,
                "medio": medio, "activo": True, "proximo": 0.0,
                "minutos_min": 10, "minutos_max": 10, "mensajes_entre": 0}

    def _esperar(self):
        import time
        limite = time.monotonic() + 5
        while self.capa._ocupado and time.monotonic() < limite:
            time.sleep(0.005)
        self.assertFalse(self.capa._ocupado, "el hilo no terminó")

    def _atender(self):
        self.capa._atender(None)
        self._esperar()

    def _anuncios_de(self, sonido):
        return [frase for frase, usado in self.anuncios if usado == sonido]


class TestAgregar(Base):

    def test_arma_la_pieza_con_el_texto_los_segundos_y_su_estilo(self):
        self.assertTrue(self.capa.agregar(self._mensaje(texto="Hola",
                                                        segundos=7)))
        pieza = self.capa.cola.ordenes(0)[0].pieza
        self.assertEqual((pieza.tipo, pieza.texto, pieza.segundos),
                         ("mensaje", "Hola", 7))
        self.assertEqual(pieza.datos, {"estilo": "tarjeta",
                                       "nombre": "Saludo"})

    def test_p4_un_mensaje_con_medio_lleva_el_medio_en_la_misma_pieza(self):
        medio = {"ruta": "fuegos.mp4", "tipo": "video", "duracion": 12,
                 "ganancia_db": None}
        with mock.patch.object(capa_video.medio_en_video, "resolver",
                               return_value=medio) as resolver:
            self.assertTrue(self.capa.agregar(
                self._mensaje(segundos=5, medio="fuegos")))
        resolver.assert_called_once_with("fuegos")
        pieza = self.capa.cola.ordenes(0)[0].pieza
        self.assertEqual(pieza.segundos, 12)
        self.assertEqual(pieza.datos["medio"], medio)


class TestMostrarYOcultar(Base):

    def test_oculta_antes_poner_al_frente_y_recien_entra(self):
        self.capa.agregar(self._mensaje())
        self._atender()
        self.assertEqual(self.eventos,
                         ["preparar", "animar", "mostrar", "animar"])
        ocultar, entrada = (orden for orden, _tope in self.animador.ordenes)
        self.assertEqual(ocultar["cuadros"], [[0, 10000, 0.0, 0.0]])
        self.assertEqual(entrada["cuadros"][-1], [350, 0.0, 0.0, 1.0])

    def test_el_estilo_sale_de_los_estilos_del_usuario(self):
        self.capa.agregar(self._mensaje(estilo="banda"))
        self._atender()
        self.assertEqual(self.escena.estilos[0]["clave"], "banda")

    def test_al_verse_describe_y_anuncia_con_el_nombre(self):
        self.capa.agregar(self._mensaje(nombre="Saludo"))
        self._atender()
        self.assertEqual(self.capa.describir(), "En el vídeo: Hola.")
        self.assertEqual(self.anuncios,
                         [("En el vídeo: Saludo.", "aviso")])

    def test_avisa_a_quien_se_suscriba_el_texto_confirmado(self):
        avisos = []
        self.capa.avisar_confirmadas(avisos.append)
        self.capa.agregar(self._mensaje(texto="Hola"))
        self._atender()
        self.assertEqual(avisos, ["Hola"])

    def test_al_dejar_de_avisar_no_llega_ningun_texto(self):
        avisos = []
        self.capa.avisar_confirmadas(avisos.append)
        self.capa.avisar_confirmadas(None)
        self.capa.agregar(self._mensaje(texto="Hola"))
        self._atender()
        self.assertEqual(avisos, [])

    def test_la_salida_va_antes_de_ocultar(self):
        self.capa.agregar(self._mensaje(estilo="tarjeta"))
        self._atender()
        self.ahora += 10.0
        self._atender()
        self.assertEqual(self.eventos[-2:], ["animar", "ocultar"])
        salida = self.animador.ordenes[-1][0]
        self.assertEqual(salida["cuadros"][0], [0, 0.0, 0.0, 1.0])
        self.assertEqual(salida["cuadros"][-1], [250, 0.0, 0.0, 0.0])
        self.assertEqual(self.capa.describir(), "No hay nada en el vídeo.")

    def test_una_falla_en_la_salida_y_el_reintento_quita_la_escena(self):
        self.capa.agregar(self._mensaje())
        self._atender()
        self.cliente.conectado = False
        self.ahora += 10.0
        self._atender()
        self.assertTrue(self.cliente.conectado)
        self.assertEqual(self.escena.ocultaciones, 1)
        self.assertNotIn("En el vídeo:", self.capa.describir())

    def test_con_el_sonido_silenciado_anuncia_sin_sonido(self):
        self.capa.cola.silenciar(True)
        self.capa.agregar(self._mensaje(nombre="Saludo"))
        self._atender()
        self.assertEqual(self.anuncios, [])
        self.assertEqual(self.anuncios_simples, ["En el vídeo: Saludo."])

    def test_la_primera_orden_espera_mas_porque_arranca_el_proceso(self):
        self.capa.agregar(self._mensaje())
        self._atender()
        _, primera = self.animador.ordenes[0]
        _, segunda = self.animador.ordenes[1]
        self.assertAlmostEqual(primera, 13.0)
        self.assertAlmostEqual(segunda, 3.35)


class TestEstiloDelDisenoDelChat(Base):

    def _config(self, diseno):
        paths.config_ini().write_text(
            f"[overlay]\nactivo = false\ndiseno_chat = {diseno}\n"
            "[sesion]\navisos_siguen_chat = true\n",
            encoding="utf-8")

    def _pieza(self, tipo="comando", estilo=""):
        from guyrapu.interaction.cola_pantalla import Pieza
        return Pieza(tipo=tipo, texto="Hola", segundos=10,
                     datos={"estilo": estilo, "nombre": "Saludo"})

    def test_p2_mostrar_sigue_al_diseno_guardado_con_el_chat_apagado(self):
        self._config("tarjetas")
        self.capa._mostrar(self._pieza())
        self.assertEqual(self.escena.estilos[-1]["clave"], "guyrapu")
        self._config("burbujas")
        self.capa._mostrar(self._pieza())
        self.assertEqual(self.escena.estilos[-1]["clave"], "tarjeta")

    def test_p2_actualizar_sigue_al_diseno_guardado(self):
        self._config("tarjetas")
        self.capa._actualizar(self._pieza())
        self.assertEqual(self.escena.estilos[-1]["clave"], "guyrapu")
        self._config("burbujas")
        self.capa._actualizar(self._pieza())
        self.assertEqual(self.escena.estilos[-1]["clave"], "tarjeta")

    def test_p2_ocultar_sigue_al_diseno_guardado(self):
        self._config("tarjetas")
        self.capa._mostrar(self._pieza())
        vistos = []
        original = capa_video.ordenes_animador.salida

        def salida(elemento, estilo, ancho, alto):
            vistos.append(estilo["clave"])
            return original(elemento, estilo, ancho, alto)

        self._config("burbujas")
        with mock.patch.object(capa_video.ordenes_animador, "salida",
                               side_effect=salida):
            self.capa._ocultar(self._pieza())
        self.assertEqual(vistos, ["tarjeta"])

    def test_p3_un_tipo_con_estilo_elegido_no_cambia(self):
        self._config("burbujas")
        for tipo in ("comando", "disparador", "mensaje", "encuesta",
                     "meta"):
            with self.subTest(tipo=tipo):
                self.capa._mostrar(self._pieza(tipo, "banda"))
                self.assertEqual(self.escena.estilos[-1]["clave"], "banda")

    def test_p4_las_metas_fijas_usan_el_predeterminado_de_metas(self):
        paths.estilos_avisos().write_text(
            '{"estilos": [], "por_tipo": {"meta": "banda"}}',
            encoding="utf-8")
        self.capa._mostrar(self._pieza("metas", ""))
        self.assertEqual(self.escena.estilos[-1]["clave"], "banda")


class TestRespuestaDeComando(Base):

    def _respuesta(self, estilo="banda", segundos=5):
        return types.SimpleNamespace(
            texto="Nuestro Discord: Ana", estilo=estilo,
            segundos=segundos, nombre="discord", al_video=True)

    def test_agrega_una_pieza_de_comando_con_su_estilo_y_segundos(self):
        self.assertTrue(self.capa.agregar_comando(self._respuesta()))
        pieza = self.capa.cola.ordenes(0)[0].pieza
        self.assertEqual((pieza.tipo, pieza.texto, pieza.segundos),
                         ("comando", "Nuestro Discord: Ana", 5))
        self.assertEqual(pieza.datos,
                         {"estilo": "banda", "nombre": "discord"})

    def test_el_medio_va_en_la_misma_pieza_y_dura_lo_que_el_archivo(self):
        medio = {"ruta": "fuegos.mp4", "tipo": "video", "duracion": 12,
                 "ganancia_db": None}
        self.capa.agregar_comando(self._respuesta(segundos=5), medio)
        pieza = self.capa.cola.ordenes(0)[0].pieza
        self.assertEqual(pieza.segundos, 12)
        self.assertEqual(pieza.datos["medio"], medio)

    def test_una_pieza_con_estilo_vacio_usa_el_predeterminado_de_comandos(self):
        with tempfile.TemporaryDirectory() as carpeta, \
                redirigir_rutas(carpeta):
            estilos_aviso.guardar_por_tipo(
                paths.estilos_avisos(), {"comando": "banda"})
            self.capa.agregar_comando(self._respuesta(estilo=""))
            self._atender()
        self.assertEqual(self.escena.estilos[0]["clave"], "banda")

    def test_no_anuncia_la_respuesta_de_un_comando(self):
        self.capa.agregar_comando(self._respuesta(estilo="clasico"))
        self._atender()
        self.assertEqual(self.capa.describir(),
                         "En el vídeo: Nuestro Discord: Ana.")
        self.assertEqual(self.anuncios, [])
        self.assertEqual(self.anuncios_simples, [])


class TestTarjetaDeDisparador(Base):

    def _pieza(self):
        from guyrapu.interaction.cola_pantalla import Pieza
        return Pieza(tipo="disparador", texto="Ríe Ana", segundos=8,
                     datos={"estilo": "clasico", "nombre": "risa"})

    def test_no_anuncia_la_tarjeta_de_un_disparador(self):
        self.assertTrue(self.capa.agregar_pieza(self._pieza()))
        self._atender()
        self.assertEqual(self.capa.describir(), "En el vídeo: Ríe Ana.")
        self.assertEqual(self.anuncios, [])
        self.assertEqual(self.anuncios_simples, [])


class TestTarjetaDeMeta(Base):

    def _pieza(self, estilo="clasico"):
        from guyrapu.interaction.cola_pantalla import Pieza
        return Pieza(tipo="meta", texto="Risa: meta cumplida", segundos=10,
                     datos={"estilo": estilo, "nombre": "Risa"})

    def test_no_anuncia_la_tarjeta_de_una_meta(self):
        self.assertTrue(self.capa.agregar_pieza(self._pieza()))
        self._atender()
        self.assertEqual(self.capa.describir(),
                         "En el vídeo: Risa: meta cumplida.")
        self.assertEqual(self.anuncios, [])
        self.assertEqual(self.anuncios_simples, [])

    def test_una_meta_con_estilo_vacio_usa_el_predeterminado_de_metas(self):
        with tempfile.TemporaryDirectory() as carpeta, \
                redirigir_rutas(carpeta):
            estilos_aviso.guardar_por_tipo(
                paths.estilos_avisos(), {"meta": "banda"})
            self.capa.agregar_pieza(self._pieza(estilo=""))
            self._atender()
        self.assertEqual(self.escena.estilos[0]["clave"], "banda")


class TestDisparadorConMedio(Base):

    def _pieza(self, texto="Ríe Ana", medio=None):
        from guyrapu.interaction.cola_pantalla import Pieza
        datos = {"estilo": "clasico", "nombre": "risa"}
        if medio is not None:
            datos["medio"] = medio
        return Pieza(tipo="disparador", texto=texto, segundos=8, datos=datos)

    def _medio(self, tipo="sonido", ganancia_db=None):
        return {"ruta": "C:/medios/tono.wav", "tipo": tipo, "duracion": 4,
                "ganancia_db": ganancia_db}

    def _con_volumen(self, volumen):
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        parche = redirigir_rutas(temporal.name)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)
        ajustes_interaccion.guardar_volumen(paths.interaccion(), volumen)

    def test_p2_arma_el_medio_con_la_ganancia_de_la_pieza(self):
        self.assertTrue(self.capa.agregar_pieza(
            self._pieza(medio=self._medio(ganancia_db=-6.0))))
        self._atender()
        self.assertEqual(self.medio.armados,
                         [("C:/medios/tono.wav", "sonido", -6.0)])

    def test_p3_con_tarjeta_arma_el_medio_y_despues_la_muestra(self):
        self.assertTrue(self.capa.agregar_pieza(
            self._pieza(medio=self._medio())))
        self._atender()
        self.assertEqual(self.medio.armados,
                         [("C:/medios/tono.wav", "sonido", 0.0)])
        self.assertEqual(self.eventos,
                         ["preparar", "armar_medio", "animar", "mostrar",
                          "animar"])

    def test_p3_sin_tarjeta_pone_la_escena_sin_animar_la_tarjeta(self):
        self.assertTrue(self.capa.agregar_pieza(
            self._pieza(texto="", medio=self._medio("imagen"))))
        self._atender()
        self.assertEqual(self.medio.armados,
                         [("C:/medios/tono.wav", "imagen", 0.0)])
        self.assertEqual(self.eventos,
                         ["preparar", "armar_medio", "mostrar_sin_tarjeta"])

    def test_p3_con_el_volumen_en_cincuenta_resta_seis_db(self):
        self._con_volumen(50)
        self.capa.agregar_pieza(self._pieza(
            medio=self._medio(ganancia_db=-6.0)))
        self._atender()
        self.assertAlmostEqual(self.medio.armados[0][2], -12.0206, places=4)

    def test_p3_un_medio_con_volumen_propio_baja_la_ganancia_en_obs(self):
        medio = self._medio(ganancia_db=-6.0)
        medio["volumen"] = 50
        self.capa.agregar_pieza(self._pieza(medio=medio))
        self._atender()
        self.assertAlmostEqual(self.medio.armados[0][2], -12.0206, places=4)

    def test_p3_con_el_volumen_en_cero_pasa_menos_cien(self):
        self._con_volumen(0)
        self.capa.agregar_pieza(self._pieza(
            medio=self._medio(ganancia_db=-6.0)))
        self._atender()
        self.assertEqual(self.medio.armados[0][2], -100.0)

    def test_p3_lee_el_volumen_al_armar_cada_medio(self):
        self._con_volumen(100)
        self.capa.agregar_pieza(self._pieza(
            medio=self._medio(ganancia_db=-6.0)))
        self._atender()
        self.ahora += 10.0
        self._atender()
        ajustes_interaccion.guardar_volumen(paths.interaccion(), 50)
        self.capa.agregar_pieza(self._pieza(
            medio=self._medio(ganancia_db=-6.0)))
        self.ahora += 1.0
        self._atender()
        self.assertAlmostEqual(self.medio.armados[0][2], -6.0)
        self.assertAlmostEqual(self.medio.armados[1][2], -12.0206, places=4)

    def test_p4_al_ocultar_saca_la_tarjeta_y_despues_suelta_el_medio(self):
        self.capa.agregar_pieza(self._pieza(medio=self._medio()))
        self._atender()
        self.ahora += 10.0
        self._atender()
        self.assertEqual(self.eventos[-3:],
                         ["animar", "ocultar", "soltar_medio"])
        self.assertEqual(self.medio.soltados, 1)

    def test_p4_al_saltar_suelta_el_medio(self):
        self.capa.agregar_pieza(self._pieza(medio=self._medio()))
        self._atender()
        self.assertTrue(self.capa.saltar())
        self._atender()
        self.assertEqual(self.medio.soltados, 1)

    def test_p5_una_pieza_sin_medio_no_toca_las_entradas(self):
        self.capa.agregar_pieza(self._pieza())
        self._atender()
        self.ahora += 10.0
        self._atender()
        self.assertEqual(self.medio.armados, [])
        self.assertEqual(self.medio.soltados, 0)


class TestProbar(Base):

    def setUp(self):
        super().setUp()
        self.revisiones = []

    def _probar(self, texto="Hola"):
        self.capa.probar(texto, dict(estilos_aviso.FABRICA[0]),
                         lambda frase, error: self.revisiones.append(
                             (frase, error)))
        self._esperar()

    def test_p1_arma_la_tarjeta_sin_poner_la_escena_al_frente(self):
        self._probar("Así se ve un mensaje con este estilo.")
        self.assertEqual(self.eventos, ["preparar", "armar"])
        self.assertEqual(self.escena.textos,
                         ["Así se ve un mensaje con este estilo."])
        for tipo in ("CreateSceneItem", "SetSceneItemIndex",
                     "GetCurrentProgramScene"):
            self.assertEqual(self.cliente.pedidos(tipo), [])
        self.assertEqual(len(self.revisiones), 1)
        self.assertIn("Zona:", self.revisiones[0][0])
        self.assertFalse(self.revisiones[0][1])

    def test_p3_con_una_tarjeta_visible_se_niega_sin_tocar_obs(self):
        self.capa.agregar(self._mensaje())
        self._atender()
        antes = (list(self.eventos), list(self.cliente.llamadas))
        self._probar()
        self.assertEqual(self.revisiones, [
            ("Hay algo en el vídeo. Prueba cuando termine.", True)])
        self.assertEqual(self.eventos, antes[0])
        self.assertEqual(self.cliente.llamadas, antes[1])

    def test_p3_con_la_escena_en_el_programa_se_niega_sin_tocar_obs(self):
        self.escena.en_programa = True
        self._probar()
        self.assertEqual(self.revisiones, [
            ("La escena de Guyrapu está dentro de la escena actual. "
             "Elimínala de esa escena en OBS y vuelve a intentarlo.", True)])
        self.assertEqual(self.eventos, [])
        self.assertEqual(self.cliente.llamadas, [])

    def test_p3_con_la_cola_trabajando_se_niega_sin_tocar_obs(self):
        self.capa._ocupado = True
        try:
            self.capa.probar("Hola", dict(estilos_aviso.FABRICA[0]),
                             lambda frase, error: self.revisiones.append(
                                 (frase, error)))
        finally:
            self.capa._ocupado = False
        self.assertEqual(self.revisiones, [
            ("La cola del vídeo está ocupada. Prueba en unos segundos.",
             True)])
        self.assertEqual(self.eventos, [])
        self.assertEqual(self.cliente.llamadas, [])

    def test_p3_sin_conexion_usa_el_mensaje_de_fallo_de_obs(self):
        fallo = obs_cliente.ObsError("falla técnica")
        self.cliente.falla_conexion = fallo
        with mock.patch.object(
                obs_cliente, "mensaje_de_fallo_obs",
                return_value="Sin conexión con OBS.") as traducir:
            self._probar()
        traducir.assert_called_once_with(fallo)
        self.assertEqual(self.revisiones,
                         [("Sin conexión con OBS.", True)])
        self.assertEqual(self.eventos, [])
        self.assertEqual(self.cliente.llamadas, [])

    def test_p3_sin_conexion_traduce_el_error_que_no_es_de_obs(self):
        fallo = OSError("falla técnica")
        self.cliente.falla_conexion = fallo
        with mock.patch.object(
                obs_cliente, "mensaje_de_fallo_obs",
                return_value="Sin conexión con OBS.") as traducir:
            self._probar()
        traducir.assert_called_once_with(fallo)
        self.assertEqual(self.revisiones,
                         [("Sin conexión con OBS.", True)])
        self.assertEqual(self.eventos, [])
        self.assertEqual(self.cliente.llamadas, [])


class TestEncuestaFija(Base):

    def _pieza(self, texto):
        from guyrapu.interaction.cola_pantalla import Pieza
        return Pieza(tipo="encuesta", texto=texto, segundos=0,
                     datos={"estilo": "clasico"})

    def test_fijar_y_poner_al_dia_cambia_el_texto_sin_ocultar(self):
        encuesta = self._pieza("¿Sí o no?")
        self.capa.fijar_encuesta(encuesta)
        self._atender()
        self.assertEqual(self.capa.describir(),
                         "Encuesta en el vídeo: ¿Sí o no?.")
        nueva = self._pieza("¿Sí o no? 2 votos")
        self.assertTrue(self.capa.poner_al_dia_encuesta(nueva))
        self._atender()
        self.assertEqual(self.capa.describir(),
                         "Encuesta en el vídeo: ¿Sí o no? 2 votos.")
        self.assertEqual(self.escena.ocultaciones, 0)
        self.assertEqual(self.anuncios, [])
        self.assertEqual(self.anuncios_simples, [])

    def test_agrega_la_encuesta_terminada_como_una_pieza(self):
        from guyrapu.interaction.cola_pantalla import Pieza
        pieza = Pieza(tipo="encuesta", texto="Resultado", segundos=10,
                      datos={"estilo": "clasico"})
        self.assertTrue(self.capa.agregar_pieza(pieza))
        self._atender()
        self.assertEqual(self.capa.describir(), "En el vídeo: Resultado.")

    def test_quitar_la_encuesta_la_oculta(self):
        encuesta = self._pieza("¿Sí o no?")
        self.capa.fijar_encuesta(encuesta)
        self._atender()
        self.capa.quitar_encuesta()
        self._atender()
        self.assertEqual(self.escena.ocultaciones, 1)
        self.assertEqual(self.capa.describir(), "No hay nada en el vídeo.")

    def test_p3_pasa_las_partes_al_mostrar_y_al_poner_al_dia(self):
        from guyrapu.interaction.cola_pantalla import Pieza
        from guyrapu.interaction.partes_tarjeta import Renglon, Tramo
        primeras = (Renglon((Tramo("Uno", "normal"),)),)
        segundas = (Renglon((Tramo("Dos", "normal"),)),)
        self.capa.fijar_encuesta(Pieza(
            tipo="encuesta", texto="Uno", segundos=0,
            datos={"estilo": "clasico", "partes": primeras}))
        self._atender()
        self.assertEqual(self.escena.partes[-1], primeras)
        self.assertTrue(self.capa.poner_al_dia_encuesta(Pieza(
            tipo="encuesta", texto="Dos", segundos=0,
            datos={"estilo": "clasico", "partes": segundas})))
        self._atender()
        self.assertEqual(self.escena.partes[-1], segundas)


class TestMetasFijas(Base):

    def _metas(self, texto="Risa: 1 de 3"):
        from guyrapu.interaction.cola_pantalla import Pieza
        return Pieza(tipo="metas", texto=texto, segundos=0,
                     datos={"estilo": "clasico"})

    def test_p4_la_encuesta_tapa_las_metas_y_al_quitarla_vuelven(self):
        metas = self._metas()
        self.capa.fijar_metas(metas)
        self._atender()
        self.assertEqual(self.capa.describir(),
                         "Metas en el vídeo: Risa: 1 de 3.")
        self.capa.fijar_encuesta(self._pieza("¿Sí o no?"))
        self._atender()
        self._atender()
        self.assertEqual(self.capa.describir(),
                         "Encuesta en el vídeo: ¿Sí o no?.")
        self.capa.quitar_encuesta()
        self._atender()
        self._atender()
        self.assertEqual(self.capa.describir(),
                         "Metas en el vídeo: Risa: 1 de 3.")
        self.assertEqual(self.escena.ocultaciones, 2)

    def test_p4_la_encuesta_fija_primero_y_las_metas_no_la_reemplazan(self):
        self.capa.fijar_encuesta(self._pieza("¿Sí o no?"))
        self._atender()
        self.capa.fijar_metas(self._metas("Risa: 1 de 3"))
        self._atender()
        self.assertEqual(self.capa.describir(),
                         "Encuesta en el vídeo: ¿Sí o no?.")
        self.assertFalse(self.capa.poner_al_dia_metas(
            self._metas("Risa: 2 de 3")))
        self._atender()
        self.assertEqual(self.capa.describir(),
                         "Encuesta en el vídeo: ¿Sí o no?.")
        self.capa.quitar_encuesta()
        self._atender()
        self._atender()
        self.assertEqual(self.capa.describir(),
                         "Metas en el vídeo: Risa: 2 de 3.")

    def test_p4_las_metas_se_ponen_al_dia_detras_de_la_encuesta(self):
        self.capa.fijar_metas(self._metas("Risa: 1 de 3"))
        self._atender()
        self.capa.fijar_encuesta(self._pieza("¿Sí o no?"))
        self._atender()
        self._atender()
        self.assertFalse(self.capa.poner_al_dia_metas(
            self._metas("Risa: 2 de 3")))
        self.capa.quitar_encuesta()
        self._atender()
        self._atender()
        self.assertEqual(self.capa.describir(),
                         "Metas en el vídeo: Risa: 2 de 3.")

    def _pieza(self, texto):
        from guyrapu.interaction.cola_pantalla import Pieza
        return Pieza(tipo="encuesta", texto=texto, segundos=0,
                     datos={"estilo": "clasico"})


class TestFallas(Base):

    def test_una_falla_llega_a_la_cola_y_se_anuncia_una_vez(self):
        self.animador.fallas = 2
        self.capa.agregar(self._mensaje())
        self._atender()
        self.assertIn("1 en cola.", self.capa.describir())
        self.ahora += 5.0
        self._atender()
        self.assertEqual(self._anuncios_de("espera"), [
            "No se pudo mostrar en el vídeo. Se vuelve a intentar en unos "
            "segundos."])

    def test_tras_una_falla_se_vuelve_a_preparar(self):
        self.animador.fallas = 1
        self.capa.agregar(self._mensaje())
        self._atender()
        self.assertEqual(self.escena.preparaciones, 1)
        self.assertFalse(self.capa._preparado)
        self.ahora += 5.0
        self._atender()
        self.assertEqual(self.cliente.conexiones, 2)
        self.assertEqual(self.escena.preparaciones, 2)
        self.assertTrue(self.capa._preparado)
        self.assertEqual(self.capa.describir(), "En el vídeo: Hola.")

    def test_una_pieza_mostrada_corta_la_racha_de_avisos(self):
        self.animador.fallas = 1
        self.capa.agregar(self._mensaje())
        self._atender()
        self.ahora += 5.0
        self._atender()
        self.ahora += 10.0
        self._atender()
        self.animador.fallas = 1
        self.capa.agregar(self._mensaje(texto="Otra"))
        self.ahora += 1.0
        self._atender()
        self.assertEqual(len(self._anuncios_de("espera")), 2)


class TestEstadoParaAcciones(Base):

    def test_pausar_y_reanudar_se_reflejan_en_el_estado_y_en_f2(self):
        self.capa.pausar()
        self.assertTrue(self.capa.estado()["pausado"])
        self.assertIn("La cola está en pausa.", self.capa.describir())
        self.capa.reanudar()
        self.assertFalse(self.capa.estado()["pausado"])
        self.assertNotIn("La cola está en pausa.", self.capa.describir())

    def test_silenciar_se_refleja_en_el_estado_y_en_f2(self):
        self.capa.silenciar(True)
        self.assertTrue(self.capa.estado()["silenciado"])
        self.assertIn("Sonido de los medios silenciado.", self.capa.describir())
        self.capa.silenciar(False)
        self.assertFalse(self.capa.estado()["silenciado"])

    def test_el_panico_vacia_y_al_apagarlo_la_cola_sigue(self):
        self.capa.agregar(self._mensaje())
        self.capa.panico(True)
        self.assertTrue(self.capa.estado()["panico"])
        self.assertIn("Pánico activado", self.capa.describir())
        self.assertFalse(self.capa.vaciar())
        self.capa.panico(False)
        self.assertFalse(self.capa.estado()["panico"])
        self.assertTrue(self.capa.agregar(self._mensaje()))

    def test_saltar_dice_si_habia_algo_en_el_video(self):
        self.assertFalse(self.capa.saltar())
        self.capa.agregar(self._mensaje())
        self._atender()
        self.assertTrue(self.capa.saltar())
        self._atender()
        self.assertNotIn("En el vídeo:", self.capa.describir())

    def test_vaciar_dice_si_habia_algo_en_la_cola(self):
        self.assertFalse(self.capa.vaciar())
        self.capa.agregar(self._mensaje())
        self.assertTrue(self.capa.vaciar())
        self.assertEqual(self.capa.describir(), "No hay nada en el vídeo.")


class _SesionFalsa:
    def __init__(self, es_tiktok, live_chat_id, propio):
        self.es_tiktok = es_tiktok
        self.live_chat_id = live_chat_id
        self.chat_propio = propio
        self.conexion_propia = False


class _MarcoFalso:
    def __init__(self, mensaje, es_tiktok=False, live_chat_id="chat",
                 propio=True, sesion_api=True, conectado=True):
        self._config = {"programados_activo": True}
        self._conectado = conectado
        self.sesion = _SesionFalsa(es_tiktok, live_chat_id, propio)
        self.programador = programados.ProgramadorMensajes([mensaje])
        self.programador.reloj_iniciado = True
        self._capa_video = mock.Mock()
        self._enviar_programado = mock.Mock()
        self._programado_enviado = mock.Mock()
        self._iniciar_programados_si_corresponde = mock.Mock()
        self.chat_vivo = types.SimpleNamespace(recibidos=0)
        self._sesion_api = sesion_api

    def _sesion_api_disponible(self):
        return self._sesion_api


class TestCableadoProgramado(unittest.TestCase):

    def _mensaje(self, destino):
        return {"texto": "Hola", "nombre": "Saludo", "destino": destino,
                "estilo": "clasico", "segundos_pantalla": 10,
                "activo": True, "proximo": 0.0, "minutos_min": 10,
                "minutos_max": 10, "mensajes_entre": 0}

    def test_uno_solo_de_video_llega_a_la_capa_sin_chat_de_youtube(self):
        mensaje = self._mensaje("video")
        marco = _MarcoFalso(mensaje, es_tiktok=True, live_chat_id="",
                            propio=False, sesion_api=False)
        gui_envio_chat.procesar_programado(marco)
        marco._capa_video.agregar.assert_called_once_with(mensaje)
        marco._programado_enviado.assert_called_once_with(mensaje)
        marco._enviar_programado.assert_not_called()

    def test_uno_de_chat_y_video_sale_en_los_dos(self):
        mensaje = self._mensaje("ambos")
        marco = _MarcoFalso(mensaje)
        gui_envio_chat.procesar_programado(marco)
        marco._capa_video.agregar.assert_called_once_with(mensaje)
        marco._enviar_programado.assert_called_once()
        self.assertIs(marco._enviar_programado.call_args.args[0], mensaje)
        marco._programado_enviado.assert_not_called()

    def test_uno_solo_de_chat_sigue_como_hoy(self):
        mensaje = self._mensaje("chat")
        marco = _MarcoFalso(mensaje)
        gui_envio_chat.procesar_programado(marco)
        marco._capa_video.agregar.assert_not_called()
        marco._enviar_programado.assert_called_once()
        marco._programado_enviado.assert_not_called()

    def test_pasa_la_cuenta_del_chat_al_programador(self):
        marco = _MarcoFalso(self._mensaje("chat"))
        marco.chat_vivo.recibidos = 7
        marco.programador = mock.Mock()
        marco.programador.siguiente.return_value = None
        gui_envio_chat.procesar_programado(marco)
        marco.programador.fijar_mensajes_chat.assert_called_once_with(7)


class TestAtenuacionDeLaMusica(Base):
    """Solo el sonido y el vídeo sostienen un pedido de `medio` en OBS."""

    def _pieza(self, medio):
        from guyrapu.interaction.cola_pantalla import Pieza
        return Pieza(tipo="disparador", texto="Ríe Ana",
                     segundos=max(1, medio["duracion"]),
                     datos={"estilo": "clasico", "nombre": "risa",
                            "medio": medio})

    def _medio(self, tipo):
        return {"ruta": "C:/medios/tono.wav", "tipo": tipo, "duracion": 4,
                "ganancia_db": None}

    def test_un_sonido_pide_al_armarse_y_suelta_al_ocultarse(self):
        with mock.patch.object(capa_video.atenuacion, "pedir") as pedir, \
                mock.patch.object(capa_video.atenuacion, "soltar") as soltar:
            self.capa.agregar_pieza(self._pieza(self._medio("sonido")))
            self._atender()
            pedir.assert_called_once_with("medio", 6)
            soltar.assert_not_called()
            self.ahora += 10.0
            self._atender()
            soltar.assert_called_once_with("medio")

    def test_un_video_tambien_pide_y_suelta(self):
        with mock.patch.object(capa_video.atenuacion, "pedir") as pedir, \
                mock.patch.object(capa_video.atenuacion, "soltar") as soltar:
            self.capa.agregar_pieza(self._pieza(self._medio("video")))
            self._atender()
            pedir.assert_called_once_with("medio", 6)
            self.ahora += 10.0
            self._atender()
            soltar.assert_called_once_with("medio")

    def test_una_imagen_no_pide_ni_suelta(self):
        with mock.patch.object(capa_video.atenuacion, "pedir") as pedir, \
                mock.patch.object(capa_video.atenuacion, "soltar") as soltar:
            self.capa.agregar_pieza(self._pieza(self._medio("imagen")))
            self._atender()
            self.ahora += 10.0
            self._atender()
            pedir.assert_not_called()
            soltar.assert_not_called()

    def test_si_obs_falla_al_armar_no_queda_pedido(self):
        self.medio.armar = mock.Mock(side_effect=RuntimeError("OBS cayó"))
        with mock.patch.object(capa_video.atenuacion, "pedir") as pedir, \
                mock.patch.object(capa_video.atenuacion, "soltar") as soltar:
            self.capa.agregar_pieza(self._pieza(self._medio("sonido")))
            self._atender()
            pedir.assert_not_called()
            soltar.assert_not_called()


class TestRastroEnElRegistro(Base):
    """Cada pieza y cada estado de la capa quedan en el registro."""

    _REGISTRO = "guyrapu.rastro_en_vivo"

    def test_una_pieza_sumada_y_mostrada_deja_sus_lineas(self):
        with self.assertLogs(self._REGISTRO, level="DEBUG") as registro:
            self.capa.agregar(self._mensaje(nombre="Saludo"))
            self._atender()
        self.assertIn('VIDEO_COLA tipo=mensaje nombre="Saludo" '
                      'aceptada=si pendientes=1', registro.output[0])
        self.assertIn('VIDEO_MOSTRADA tipo=mensaje nombre="Saludo"',
                      registro.output[1])

    def test_un_fallo_deja_el_tipo_el_nombre_y_el_error(self):
        self.animador.fallas = 1
        self.capa.agregar(self._mensaje(nombre="Saludo"))
        with self.assertLogs(self._REGISTRO, level="DEBUG") as registro:
            self._atender()
        fallos = [linea for linea in registro.output
                  if "VIDEO_FALLO" in linea]
        self.assertTrue(fallos)
        self.assertIn('VIDEO_FALLO tipo=mensaje nombre="Saludo"', fallos[0])
        self.assertIn("error=", fallos[0])

    def test_pausar_deja_el_estado_nuevo(self):
        with self.assertLogs(self._REGISTRO, level="DEBUG") as registro:
            self.capa.pausar()
        self.assertIn("VIDEO_ESTADO pausado=True silenciado=False panico=False",
                      registro.output[0])

    def test_el_registro_no_lleva_el_texto_del_mensaje(self):
        with self.assertLogs(self._REGISTRO, level="DEBUG") as registro:
            self.capa.agregar(self._mensaje(texto="mensaje privado de Ana"))
        self.assertNotIn("Ana", "".join(registro.output))
        self.assertNotIn("privado", "".join(registro.output))


if __name__ == "__main__":
    unittest.main()

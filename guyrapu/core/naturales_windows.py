# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Instala, elimina y lista las voces naturales de Windows por SAPI 5.

Baja el adaptador y cada voz, comprueba tamaño y suma SHA-256, pide un solo
permiso de administrador y deja la configuración del adaptador al final.
"""
from __future__ import annotations

import hashlib
import logging
import os
import shutil
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import NamedTuple
from guyrapu.core import actualizacion
from guyrapu.core import ejecutar_elevado
from guyrapu.core import naturales_catalogo
from guyrapu.core import naturales_registro
from guyrapu.core import red
from guyrapu.core import rutas_actualizacion
from guyrapu.core.idioma import _

logger = logging.getLogger(f"guyrapu.{__name__}")
_ESPERA = 15 * 60
_ESPACIO_MINIMO = 1024 ** 3
_CARACTERES_PROHIBIDOS = set('&|<>^%"')
INSTALADO = "instalado"
YA_ESTABA = "ya_estaba"
ELIMINADO = "eliminado"
EN_USO = "en_uso"
NO_ESTABA = "no_estaba"
CANCELADO = "cancelado"
SIN_CONEXION = "sin_conexion"
SIN_ESPACIO = "sin_espacio"
NO_COINCIDE = "no_coincide"
SIN_PERMISO = "sin_permiso"
ADAPTADOR_AJENO = "adaptador_ajeno"
FALLO = "fallo"


class Resultado(NamedTuple):
    correcta: bool
    frase: str
    motivo: str

def _fallo(frase: str, motivo: str) -> Resultado:
    return Resultado(False, frase, motivo)

def _bien(frase: str, motivo: str) -> Resultado:
    return Resultado(True, frase, motivo)

def _borrar_si_existe(ruta: Path) -> None:
    try:
        if ruta.is_dir():
            shutil.rmtree(ruta, ignore_errors=True)
        else:
            ruta.unlink(missing_ok=True)
    except OSError as error:
        logger.debug("no se pudo borrar %s: %s", ruta, error)

def _comprobar_archivo(archivo, paquete) -> Resultado | None:
    if os.fstat(archivo.fileno()).st_size != paquete.bytes:
        return _fallo(_("El tamaño del instalador de las voces naturales no "
                        "coincide. Vuelve a intentarlo."), NO_COINCIDE)
    archivo.seek(0)
    suma = hashlib.file_digest(archivo, "sha256").hexdigest().lower()
    if suma != paquete.sha256.lower():
        return _fallo(_("La suma del instalador de las voces naturales no "
                        "coincide. Vuelve a intentarlo."), NO_COINCIDE)
    return None

def _comprobar_ruta(ruta: Path, paquete) -> Resultado | None:
    try:
        with ruta.open("rb") as archivo:
            return _comprobar_archivo(archivo, paquete)
    except OSError:
        return _fallo(_("No se pudo leer el instalador de las voces naturales. "
                        "Vuelve a intentarlo."), FALLO)

def _hay_espacio() -> bool:
    rutas = (rutas_actualizacion.carpeta_voces_naturales(),
             rutas_actualizacion.carpeta_programa_voces_naturales())
    return all(
        shutil.disk_usage(str(Path(r).anchor or r)).free >= _ESPACIO_MINIMO
        for r in rutas)

def _es_nuestro(adaptador: Path | None) -> bool:
    if adaptador is None:
        return False
    programa = os.path.normcase(os.path.abspath(
        str(rutas_actualizacion.carpeta_programa_voces_naturales())))
    ruta = os.path.normcase(os.path.abspath(str(adaptador)))
    return ruta.startswith(programa + os.sep)

def _normalizar(voces):
    if isinstance(voces, (str, naturales_catalogo.Voz)):
        voces = (voces,)
    resultado = []
    for item in voces:
        if isinstance(item, naturales_catalogo.Voz):
            voz = item
        else:
            texto = str(item).strip().casefold()
            voz = next((c for c in naturales_catalogo.VOCES
                        if texto in (c.carpeta.casefold(),
                                     c.nombre.casefold())), None)
        if voz not in naturales_catalogo.VOCES:
            return []
        if voz not in resultado:
            resultado.append(voz)
    return resultado

def listar():
    """Las voces naturales instaladas, sin red ni permisos."""
    raiz = rutas_actualizacion.carpeta_voces_naturales()
    if not raiz.is_dir():
        return []
    return [v for v in naturales_catalogo.VOCES
            if (raiz / v.carpeta).is_dir()]


@contextmanager
def _paso_temporal():
    raiz = rutas_actualizacion.carpeta_voces_naturales()
    creadas = []
    paso = None
    try:
        for carpeta in (raiz.parent, raiz):
            if not carpeta.exists():
                carpeta.mkdir()
                creadas.append(carpeta)
        paso = Path(tempfile.mkdtemp(prefix=".paso-", dir=raiz.parent))
        yield paso
    finally:
        if paso is not None:
            _borrar_si_existe(paso)
        for carpeta in reversed(creadas):
            try:
                carpeta.rmdir()
            except OSError:
                pass

def _descargar(url: str, destino: Path, aviso, cancelar) -> Resultado | None:
    try:
        red.descargar_archivo(url, destino, aviso=aviso, cancelar=cancelar)
    except red.DescargaCancelada:
        return _fallo(_("Instalación cancelada."), CANCELADO)
    except OSError:
        return _fallo(_("Sin conexión. Comprueba la conexión e inténtalo de "
                        "nuevo."), SIN_CONEXION)
    return None

def _preparar_voces(paso: Path, faltan, aviso, cancelar):
    origenes = {}
    for voz in faltan:
        zip_ruta = paso / f"{voz.carpeta}.msix"
        fallo = _descargar(voz.url, zip_ruta, aviso, cancelar)
        if fallo is None:
            fallo = _comprobar_ruta(zip_ruta, voz)
        if fallo is not None:
            return None, fallo
        destino = paso / f"{voz.carpeta}.contenido"
        try:
            origenes[voz] = actualizacion.extraer_paquete(zip_ruta, destino)
        except (OSError, ValueError, actualizacion.PaqueteInvalido) as error:
            logger.warning("no se pudo descomprimir %s: %s", voz.carpeta, error)
            return None, _fallo(
                _("No se pudo descomprimir la voz natural. Vuelve a intentarlo."),
                FALLO)
    return origenes, None

def _orden(carpeta: Path, zip_adaptador: Path | None = None):
    raiz = Path(os.environ.get("SystemRoot")
                or os.environ.get("WINDIR") or r"C:\Windows")
    cmd = raiz / "System32" / "cmd.exe"
    tar = raiz / "System32" / "tar.exe"
    reg64 = raiz / "System32" / "regsvr32.exe"
    reg32 = raiz / "SysWOW64" / "regsvr32.exe"
    rutas = (carpeta, cmd, reg64, reg32)
    if zip_adaptador is not None:
        rutas += (zip_adaptador, tar)
    if any(set(str(r)) & _CARACTERES_PROHIBIDOS for r in rutas):
        return None
    dll64 = str(carpeta / "x64" / "NaturalVoiceSAPIAdapter.dll")
    dll32 = str(carpeta / "x86" / "NaturalVoiceSAPIAdapter.dll")
    if zip_adaptador is not None:
        p, z = str(carpeta), str(zip_adaptador)
        orden = (f'mkdir "{p}" & "{tar}" -xf "{z}" -C "{p}" && '
                 f'"{reg64}" /s "{dll64}" && "{reg32}" /s "{dll32}" || '
                 f'("{reg64}" /s /u "{dll64}" & '
                 f'"{reg32}" /s /u "{dll32}" & '
                 f'rmdir /s /q "{p}" & exit 1)')
    else:
        orden = (f'"{reg64}" /s /u "{dll64}" & '
                 f'"{reg32}" /s /u "{dll32}" & rmdir /s /q "{carpeta}"')
    return str(cmd), f'/d /s /c "{orden}"'

def _ejecutar_orden(ejecutable, argumentos, textos):
    permiso, tiempo, inicio = textos
    try:
        return ejecutar_elevado.ejecutar(ejecutable, argumentos, _ESPERA), None
    except ejecutar_elevado.PermisoRechazado:
        return None, _fallo(permiso, SIN_PERMISO)
    except ejecutar_elevado.TiempoAgotado:
        return None, _fallo(tiempo, FALLO)
    except OSError:
        return None, _fallo(inicio, FALLO)

def _instalar_adaptador(zip_adaptador: Path, al_pedir_permiso) -> Resultado | None:
    carpeta = rutas_actualizacion.carpeta_programa_voces_naturales()
    existia = carpeta.exists()
    orden = _orden(carpeta, zip_adaptador)
    if orden is None:
        return _fallo(
            _("La ruta de las voces naturales tiene un carácter no permitido."),
            FALLO)
    ejecutable, argumentos = orden
    textos = (
        _("Las voces naturales no se instalaron porque no se concedieron "
          "permisos de administrador. Vuelve a intentarlo y acepta el aviso "
          "de permisos."),
        _("La instalación de las voces naturales tardó demasiado. Comprueba "
          "si terminó y vuelve a intentarlo."),
        _("No se pudo iniciar el instalador de las voces naturales. Vuelve a "
          "intentarlo."),
    )
    try:
        with ejecutar_elevado.retenido(zip_adaptador) as archivo:
            fallo = _comprobar_archivo(archivo, naturales_catalogo.ADAPTADOR)
            if fallo is not None:
                return fallo
            if al_pedir_permiso is not None:
                al_pedir_permiso()
            codigo, fallo = _ejecutar_orden(ejecutable, argumentos, textos)
            if fallo is not None:
                return fallo
    except OSError:
        return _fallo(_("No se pudo leer el instalador de las voces naturales. "
                        "Vuelve a intentarlo."), FALLO)
    logger.info("el instalador de las voces naturales terminó con código %s",
                codigo)
    if codigo != 0:
        if existia:
            return _fallo(
                _("El adaptador de las voces naturales está en uso. Reinicia "
                  "el equipo y vuelve a intentarlo."), EN_USO)
        return _fallo(_("El instalador de las voces naturales terminó con un "
                        "error. Vuelve a intentarlo."), FALLO)
    return None

def _terminar_instalacion(origenes, faltan) -> Resultado:
    raiz = rutas_actualizacion.carpeta_voces_naturales()
    movidas = []
    try:
        for voz in faltan:
            destino = raiz / voz.carpeta
            os.replace(origenes[voz], destino)
            movidas.append(destino)
        naturales_registro.escribir(raiz)
    except OSError:
        for destino in reversed(movidas):
            _borrar_si_existe(destino)
        return _fallo(_("No se pudieron instalar las voces naturales. Vuelve "
                        "a intentarlo."), FALLO)
    return _bien(
        _("Las voces naturales se instalaron y su configuración quedó lista."),
        INSTALADO)

def _instalar_en_paso(paso, faltan, necesita_adaptador,
                      aviso, cancelar, al_pedir_permiso) -> Resultado:
    zip_adaptador = None
    if necesita_adaptador:
        zip_adaptador = paso / "NaturalVoiceSAPIAdapter.zip"
        fallo = _descargar(
            naturales_catalogo.ADAPTADOR.url, zip_adaptador, aviso, cancelar)
        if fallo is not None:
            return fallo
    origenes, fallo = _preparar_voces(paso, faltan, aviso, cancelar)
    if fallo is not None:
        return fallo
    if necesita_adaptador:
        fallo = _instalar_adaptador(zip_adaptador, al_pedir_permiso)
        if fallo is not None:
            return fallo
    return _terminar_instalacion(origenes, faltan)

def instalar(voces=None, aviso=None, cancelar=None,
             al_pedir_permiso=None) -> Resultado:
    """Instala una o varias voces naturales; una sola vez pide permisos."""
    lista = (list(naturales_catalogo.VOCES) if voces is None
             else _normalizar(voces))
    if not lista:
        return _fallo(
            _("No se indicó ninguna voz natural para instalar."), FALLO)
    adaptador = naturales_registro.adaptador_registrado()
    if adaptador is not None and not _es_nuestro(adaptador):
        return _fallo(_("Ya hay un adaptador de voces naturales instalado por "
                        "otra vía. No se reemplazó ni se cambió su "
                        "configuración."), ADAPTADOR_AJENO)
    raiz = rutas_actualizacion.carpeta_voces_naturales()
    faltan = [voz for voz in lista if not (raiz / voz.carpeta).is_dir()]
    necesita_adaptador = adaptador is None
    if not faltan and not necesita_adaptador:
        return _bien(
            _("Las voces naturales ya estaban instaladas."), YA_ESTABA)
    if not _hay_espacio():
        return _fallo(_("No hay suficiente espacio libre para instalar las "
                        "voces naturales. Libera espacio en el disco e "
                        "inténtalo de nuevo."), SIN_ESPACIO)
    try:
        with _paso_temporal() as paso:
            return _instalar_en_paso(
                paso, faltan, necesita_adaptador,
                aviso, cancelar, al_pedir_permiso)
    except OSError:
        return _fallo(_("No se pudo preparar la carpeta de descarga de las "
                        "voces naturales. Vuelve a intentarlo."), FALLO)

def _quitar_adaptador(al_pedir_permiso):
    carpeta = rutas_actualizacion.carpeta_programa_voces_naturales()
    orden = _orden(carpeta)
    if orden is None:
        return _fallo(
            _("La ruta de las voces naturales tiene un carácter no permitido."),
            FALLO), False
    ejecutable, argumentos = orden
    textos = (
        _("El adaptador de las voces naturales no se eliminó porque no se "
          "concedieron permisos de administrador. Vuelve a intentarlo y "
          "acepta el aviso de permisos."),
        _("La eliminación de las voces naturales tardó demasiado. Comprueba "
          "si terminó y vuelve a intentarlo."),
        _("No se pudo iniciar la eliminación del adaptador de las voces "
          "naturales. Vuelve a intentarlo."),
    )
    if al_pedir_permiso is not None:
        al_pedir_permiso()
    codigo, fallo = _ejecutar_orden(ejecutable, argumentos, textos)
    if fallo is not None:
        return fallo, False
    logger.info("la eliminación del adaptador terminó con código %s", codigo)
    return None, carpeta.exists()

def _resultado_quitar(ajeno, queda_carpeta) -> Resultado:
    if ajeno:
        frase = _("Las voces naturales se eliminaron. El adaptador instalado "
                  "por otra vía no se tocó.")
    elif queda_carpeta:
        frase = _("Las voces naturales se eliminaron. Una parte del adaptador "
                  "está en uso y sigue en la carpeta de la aplicación, "
                  "«Guyrapu voces naturales».")
    else:
        frase = _("Las voces naturales se eliminaron.")
    return _bien(frase, ELIMINADO)

def quitar(voces, al_pedir_permiso=None) -> Resultado:
    """Elimina las voces indicadas y el adaptador propio si era la última."""
    lista = _normalizar(voces)
    if not lista:
        return _fallo(
            _("No se indicó ninguna voz natural para eliminar."), FALLO)
    raiz = rutas_actualizacion.carpeta_voces_naturales()
    presentes = [voz for voz in lista if (raiz / voz.carpeta).is_dir()]
    if not presentes:
        return _bien(
            _("Las voces naturales indicadas no estaban instaladas."),
            NO_ESTABA)
    restantes = [voz for voz in naturales_catalogo.VOCES
                 if voz not in presentes and (raiz / voz.carpeta).is_dir()]
    adaptador = naturales_registro.adaptador_registrado()
    ajeno = adaptador is not None and not _es_nuestro(adaptador)
    propio = _es_nuestro(adaptador) or (
        not ajeno and rutas_actualizacion
        .carpeta_programa_voces_naturales().is_dir())
    queda_carpeta = False
    if not restantes and propio:
        fallo, queda_carpeta = _quitar_adaptador(al_pedir_permiso)
        if fallo is not None:
            return fallo
    try:
        for voz in presentes:
            carpeta = raiz / voz.carpeta
            if carpeta.exists():
                shutil.rmtree(carpeta)
        if not restantes and not ajeno:
            naturales_registro.borrar()
    except OSError:
        return _fallo(_("No se pudieron eliminar las voces naturales. Vuelve "
                        "a intentarlo."), FALLO)
    if restantes:
        return _bien(_("Las voces naturales se eliminaron."), ELIMINADO)
    for carpeta in (raiz, raiz.parent):
        try:
            carpeta.rmdir()
        except OSError:
            pass
    return _resultado_quitar(ajeno, queda_carpeta)

# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Prueba del MCP de Guyrapu con una aplicación de IA y un modelo real.

Corre a mano: `python qa/mcp_real.py`. No entra en la suite ni en ningún
gancho. Habla con un OBS de prueba aparte y con Guyrapu con datos temporales,
y deja el informe en `qa/salida/mcp-real.txt`.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "qa"))
MODELO = "commandcode/deepseek/deepseek-v4.1-flash"
VECES = 3
PYTHON = RAIZ / ".venv" / "Scripts" / "python.exe"
SALIDA = RAIZ / "qa" / "salida" / "mcp-real.txt"
OPENCODE = shutil.which("opencode") or "opencode"


def config_opencode(raiz, python, ambiente):
    """La configuración aislada: el proveedor del repo, el MCP y el agente."""
    propio = json.loads(
        (Path(raiz) / "opencode.json").read_text(encoding="utf-8"))
    return {
        "$schema": propio.get("$schema", ""),
        "provider": propio["provider"],
        "mcp": {"guyrapu": {
            "type": "local",
            "command": [str(python), "main.py", "--mcp"],
            "cwd": str(raiz),
            "environment": dict(ambiente),
        }},
        "agent": {"usuario": {
            "permission": {"*": "deny", "guyrapu_*": "allow"},
        }},
    }


def entorno_opencode(entorno, tmp):
    """opencode toma la carpeta de PWD antes que la del proceso.

    Usa base y configuración propias fuera de la carpeta de trabajo.
    """
    limpio = {clave: valor for clave, valor in entorno.items()
              if clave not in ("PWD", "OLDPWD")}
    configuracion = Path(tmp) / "opencode-config"
    configuracion.mkdir(parents=True, exist_ok=True)
    limpio.update({
        "OPENCODE_DB": str(Path(tmp) / "opencode.db"),
        "OPENCODE_CONFIG_DIR": str(configuracion),
        "OPENCODE_DISABLE_AUTOUPDATE": "1",
    })
    return limpio


def reglas_permiten(salida):
    """Si el agente usuario solo deja herramientas de Guyrapu tras negar todo."""
    try:
        datos = json.loads(salida) if isinstance(salida, str) else salida
        agente = next(item for item in datos if item.get("id") == "usuario")
        reglas = agente.get("permissions")
    except (ValueError, AttributeError, TypeError, StopIteration):
        return False
    if not isinstance(reglas, list):
        return False
    negacion = None
    for indice, regla in enumerate(reglas):
        if (isinstance(regla, dict)
                and regla.get("action") == "*"
                and regla.get("resource") == "*"
                and regla.get("effect") == "deny"):
            negacion = indice
    if negacion is None:
        return False
    return all(
        isinstance(regla, dict)
        and (regla.get("effect") == "deny"
             or str(regla.get("action") or "").startswith("guyrapu_"))
        for regla in reglas[negacion + 1:])


def _texto_error(error):
    return str(error.get("message") or error) if isinstance(error, dict) else str(error)


def _leer_evento(resultado, evento):
    parte = evento.get("part") or {}
    if evento.get("sessionID") and not resultado["sesion"]:
        resultado["sesion"] = evento["sessionID"]
    tipo = evento.get("type") or ""
    if tipo == "tool_use":
        estado = parte.get("state") or {}
        herramienta = parte.get("tool") or parte.get("name") or ""
        if herramienta:
            resultado["llamadas"].append({
                "herramienta": herramienta,
                "argumentos": estado.get("input") or {},
                "respuesta": _comienzo(str(estado.get("output") or ""))})
        if estado.get("error"):
            resultado["errores"].append(_texto_error(estado["error"]))
    elif tipo == "text":
        resultado["texto"] += str(parte.get("text") or "")
    elif tipo == "step_finish":
        for clave, valor in (parte.get("tokens") or {}).items():
            if isinstance(valor, (int, float)):
                resultado["tokens"][clave] = resultado["tokens"].get(
                    clave, 0) + valor
        resultado["costo"] += float(parte.get("cost") or 0)
    elif tipo == "error":
        resultado["errores"].append(
            _texto_error(evento.get("error") or parte.get("error")))


def leer_eventos(lineas):
    """Lo que importa de los eventos JSON de `opencode run`."""
    if isinstance(lineas, str):
        lineas = lineas.splitlines()
    resultado = {"llamadas": [], "errores": [], "texto": "", "tokens": {},
                 "costo": 0.0, "sesion": ""}
    for linea in lineas:
        if not linea or not linea.strip():
            continue
        try:
            evento = json.loads(linea)
        except (ValueError, TypeError):
            continue
        if isinstance(evento, dict):
            _leer_evento(resultado, evento)
    return resultado


def _comienzo(texto, limite=160):
    texto = " ".join(str(texto).split())
    return texto if len(texto) <= limite else texto[:limite] + "..."


def informe(datos):
    """El contenido de `qa/salida/mcp-real.txt`, sin claves ni datos del dueño."""
    lineas = [
        "Prueba del MCP de Guyrapu con una aplicación de IA real - "
        + datos["fecha"],
        "Modelo: " + datos["modelo"],
        "opencode: " + datos["version"], ""]
    if datos.get("nota"):
        lineas.extend([datos["nota"], ""])
    for corrida in datos["corridas"]:
        lineas.append("Pedido: {} - corrida {}: {}".format(
            corrida["nombre"], corrida["corrida"], corrida["resultado"]))
        for llamada in corrida["llamadas"]:
            lineas.append("  Herramienta: {} {}".format(
                llamada["herramienta"],
                json.dumps(llamada["argumentos"], ensure_ascii=False)))
            lineas.append("    Respuesta: " + _comienzo(llamada["respuesta"]))
        for error in corrida["errores"]:
            lineas.append("  Error: " + _comienzo(error))
        lineas.append("  Texto final: " + _comienzo(corrida["texto"]))
        lineas.append("  Segundos: {}, tokens: {}, costo: {}".format(
            round(corrida["segundos"], 1),
            json.dumps(corrida["tokens"], ensure_ascii=False),
            round(corrida["costo"], 6)))
        lineas.append("")
    lineas.extend(datos["resumen"])
    lineas.append("Costo total: {}".format(datos["costo"]))
    return "\n".join(lineas) + "\n"


def _ambiente(datos, python, carpeta_config):
    return dict(os.environ, PYTHONPATH=str(python),
                GUYRAPU_QA_RAIZ=str(RAIZ),
                GUYRAPU_QA_DATOS=str(datos),
                GUYRAPU_QA_OBS_CONFIG_DIR=str(carpeta_config),
                GUYRAPU_IDIOMA="es", PYTHONWARNINGS="ignore")


def _verificar(datos, ambiente):
    import obs_aparte
    if not (datos / "docs" / "es" / "MANUAL.md").is_file():
        return "guide_get no encontraría el manual"
    codigo = ("from guyrapu.core import config_mcp; "
              "from guyrapu.obs import obs_cliente; "
              "print(config_mcp.activo(), config_mcp.solo_mirar(), "
              "obs_cliente.leer_ajustes().puerto)")
    respuesta = subprocess.run([str(PYTHON), "-c", codigo], cwd=str(RAIZ),
                               env=ambiente, capture_output=True, text=True)
    try:
        activo, solo, puerto = respuesta.stdout.split()[-3:]
    except ValueError:
        return "no se pudo leer la configuración de Guyrapu"
    if activo != "True" or solo != "False":
        return "Guyrapu no abre el MCP para cambiar ajustes"
    if int(puerto) != obs_aparte.PUERTO:
        return f"Guyrapu usaría el puerto {puerto}, no el {obs_aparte.PUERTO}"
    return ""


def _version_opencode():
    respuesta = subprocess.run([OPENCODE, "--version"],
                               capture_output=True, text=True)
    return respuesta.stdout.strip() or respuesta.stderr.strip()


def _ejecutar_turno(ctx, modelo, texto, sesion):
    argumentos = [OPENCODE, "run", "--standalone", "--agent", "usuario",
                  "--format", "json", "-m", modelo]
    if sesion:
        argumentos.extend(["-s", sesion])
    argumentos.append(texto)
    inicio = time.monotonic()
    respuesta = subprocess.run(
        argumentos, cwd=ctx["opencode_dir"],
        env=ctx["ambiente_opencode"], capture_output=True, text=True,
        stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace",
        timeout=600)
    return (respuesta.stdout, respuesta.stderr, respuesta.returncode,
            time.monotonic() - inicio)


def _corrida(pedido, numero, ctx, modelo):
    import mcp_pedidos
    import obs_aparte
    obs_aparte.preparar_estado(ctx["gestor"], pedido.estado)
    inicial = obs_aparte.estado_actual(ctx["gestor"], ctx["datos"] / "config.ini")
    registro = {"nombre": pedido.nombre, "corrida": numero,
                "resultado": "exploratorio", "llamadas": [], "errores": [],
                "texto": "", "segundos": 0.0, "tokens": {}, "costo": 0.0}
    finales, sesion = [], ""
    for texto in pedido.turnos:
        salida, _err, codigo, segundos = _ejecutar_turno(
            ctx, modelo, texto, sesion)
        leido = leer_eventos(salida)
        sesion = leido["sesion"] or sesion
        registro["llamadas"].extend(leido["llamadas"])
        registro["errores"].extend(leido["errores"])
        if leido["texto"]:
            registro["texto"] = leido["texto"]
        registro["segundos"] += segundos
        registro["costo"] += leido["costo"]
        for clave, valor in leido["tokens"].items():
            registro["tokens"][clave] = registro["tokens"].get(clave, 0) + valor
        if codigo and not leido["llamadas"]:
            registro["errores"].append(f"opencode salió con {codigo}: {_comienzo(_err, 120)}")
        finales.append(obs_aparte.estado_actual(
            ctx["gestor"], ctx["datos"] / "config.ini"))
    if len(pedido.turnos) > 1 and not sesion:
        registro["errores"].append("sin identificador de sesión para el seguimiento")
    resultado = mcp_pedidos.comprobar(pedido, inicial, finales)
    if resultado is not None:
        registro["resultado"] = "aprobado" if resultado else "reprobado"
    return registro


def _resumen(resultados, pedidos):
    lineas = []
    for pedido in pedidos:
        propios = [item for item in resultados
                   if item["nombre"] == pedido.nombre]
        if not propios:
            continue
        if pedido.comprueba is None:
            lineas.append(f"{pedido.nombre}: exploratorio ({len(propios)})")
        else:
            buenos = sum(item["resultado"] == "aprobado" for item in propios)
            lineas.append(f"{pedido.nombre}: {buenos}/{len(propios)}")
    return lineas


def _iniciar(ctx, con_ia=False):
    import mcp_datos
    import obs_aparte
    if con_ia:
        motivo = mcp_datos.comprobar_clave()
        if motivo:
            ctx["nota"] = motivo
            return 2
    tmp = Path(tempfile.mkdtemp(prefix="mcp-real-"))
    ctx["tmp"] = tmp
    datos, python, opencode_dir = mcp_datos.preparar(tmp, con_ia=con_ia)
    ctx.update(datos=datos, python=python, opencode_dir=opencode_dir)
    ctx["ambiente"] = _ambiente(datos, python, obs_aparte.carpeta_config())
    ctx["ambiente_opencode"] = entorno_opencode(dict(os.environ), tmp)
    problema = _verificar(datos, ctx["ambiente"])
    if problema:
        ctx["nota"] = problema
        return 2
    configuracion = config_opencode(RAIZ, PYTHON, ctx["ambiente"])
    (opencode_dir / "opencode.json").write_text(
        json.dumps(configuracion, ensure_ascii=False, indent=2),
        encoding="utf-8")
    debug = subprocess.run([OPENCODE, "--standalone", "debug", "agents"],
                           cwd=opencode_dir, env=ctx["ambiente_opencode"],
                           capture_output=True, text=True,
                           stdin=subprocess.DEVNULL)
    if debug.returncode or not reglas_permiten(debug.stdout):
        ctx["nota"] = "el agente usuario no deja fuera lo que no es de Guyrapu"
        return 2
    ctx["version"] = _version_opencode()
    ctx["obs"], ctx["nota"] = obs_aparte.iniciar()
    if ctx["nota"]:
        return 2
    ctx["gestor"] = obs_aparte.conectar(plazo=60)
    ctx["ventanas"] = obs_aparte.abrir_ventanas(RAIZ, PYTHON)
    ctx["app"] = subprocess.Popen([str(PYTHON), "main.py"], cwd=str(RAIZ),
                                  env=ctx["ambiente"])
    puerta = datos / "mcp.puerta"
    fin = time.monotonic() + 60
    while time.monotonic() < fin and not (
            puerta.is_file() and puerta.stat().st_size):
        time.sleep(1)
    if not puerta.is_file() or not puerta.stat().st_size:
        ctx["nota"] = "Guyrapu no abrió el canal para aplicaciones de IA"
        return 2
    return 0


def _limpiar(ctx):
    import obs_aparte
    app = ctx.get("app")
    if app is not None and app.poll() is None:
        subprocess.run(["taskkill", "/PID", str(app.pid), "/T", "/F"],
                       capture_output=True, text=True)
        try:
            app.wait(timeout=10)
        except subprocess.TimeoutExpired:
            app.kill()
    if ctx.get("gestor") is not None:
        ctx["gestor"].cerrar()
    obs_aparte.detener(ctx.get("obs"))
    obs_aparte.cerrar_ventanas(ctx.get("ventanas"))
    if ctx.get("tmp") is not None:
        shutil.rmtree(ctx["tmp"])


def _guardar(ctx, modelo):
    corridas = ctx.get("resultados") or []
    texto = informe({
        "fecha": time.strftime("%Y-%m-%d %H:%M"), "modelo": modelo,
        "version": ctx.get("version") or _version_opencode(),
        "corridas": corridas, "resumen": ctx.get("resumen") or [],
        "costo": sum(item["costo"] for item in corridas),
        "nota": ctx.get("nota", ""),
    })
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    SALIDA.write_text(texto, encoding="utf-8")
    print(texto)


def _correr(args):
    import mcp_pedidos
    pedidos = tuple(pedido for pedido in mcp_pedidos.PEDIDOS
                    if not args.solo or pedido.nombre == args.solo)
    if not pedidos:
        print(f"no hay ningún pedido llamado {args.solo}")
        return 2
    ctx = {}
    codigo = 2
    try:
        codigo = _iniciar(ctx, args.con_ia)
        if codigo == 0:
            resultados = []
            for pedido in pedidos:
                for numero in range(1, args.veces + 1):
                    resultados.append(_corrida(pedido, numero, ctx, args.modelo))
            ctx["resultados"] = resultados
            ctx["resumen"] = _resumen(resultados, pedidos)
            codigo = 1 if any(item["resultado"] == "reprobado"
                              for item in resultados) else 0
    except Exception as error:
        ctx["nota"] = f"falló la prueba: {error}"
        codigo = 1
    finally:
        _limpiar(ctx)
        _guardar(ctx, args.modelo)
    return codigo


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Prueba del MCP con un modelo real. Corre a mano.")
    parser.add_argument("--veces", type=int, default=VECES)
    parser.add_argument("--solo", default="")
    parser.add_argument("--modelo", default=MODELO)
    parser.add_argument("--con-ia", action="store_true",
                        dest="con_ia",
                        help="usa la IA de Guyrapu con la clave de Gemini")
    args = parser.parse_args(argv)
    return _correr(args)


if __name__ == "__main__":
    sys.exit(main())

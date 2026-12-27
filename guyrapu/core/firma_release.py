# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Firma de las releases: decide si un `.sha256` bajado viene firmado por Guyrapu.

Recibe bytes, devuelve verdadero o falso. No toca red ni archivos.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import re
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey


CLAVE_PUBLICA = "6tY5MtYaKa8G72ohrxnMD6VocJl4KyzugOsqwL1Y39o="

_FIRMA_RE = re.compile(r"[0-9a-fA-F]{64}")


def leer_firma(texto: str | None) -> str:
    """Devuelve el primer bloque de 64 hex del archivo de firma, en minúsculas.

    Ignora el nombre de archivo que venga al lado, porque GitHub cambia
    los espacios de los nombres de los activos por puntos y el nombre
    escrito adentro deja de coincidir. Cadena vacía si no hay ninguno.
    """
    if not isinstance(texto, str):
        return ""
    encontrado = _FIRMA_RE.search(texto)
    return encontrado.group(0).lower() if encontrado else ""


def sha256_de_archivo(ruta: Path) -> str:
    """Devuelve el SHA-256 en minúsculas del archivo, leído por bloques."""
    resumen = hashlib.sha256()
    with ruta.open("rb") as archivo:
        for bloque in iter(lambda: archivo.read(1024 * 1024), b""):
            resumen.update(bloque)
    return resumen.hexdigest().lower()


def firma_valida(datos: bytes, firma: bytes | str) -> bool:
    """Dice si `firma` (base64 de 64 bytes Ed25519) corresponde a `datos`.

    Un base64 roto, un largo equivocado o una firma que no verifica dan
    falso, nunca una excepción hacia arriba.
    """
    try:
        if isinstance(firma, str):
            firma = firma.encode("ascii")
        if not isinstance(firma, (bytes, bytearray)):
            return False
        crudo = base64.b64decode(firma.strip(), validate=True)
        if len(crudo) != 64:
            return False
        publica = Ed25519PublicKey.from_public_bytes(
            base64.b64decode(CLAVE_PUBLICA))
        publica.verify(crudo, datos)
        return True
    except (InvalidSignature, ValueError, TypeError, binascii.Error):
        return False

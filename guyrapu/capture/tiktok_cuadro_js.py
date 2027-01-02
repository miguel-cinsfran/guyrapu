# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El guion que corre en la página del cuadro de TikTok.

Solo muestra el cuadro de escribir, le pone su nombre, atiende las teclas que
la página no debe usar y avisa por `window.guyrapu.postMessage` con texto
JSON. No escribe en el cuadro ni manda ningún mensaje: lo que escribe la
persona lo recibe la página. Lo que avisa lo lee `tiktok_cuadro_avisos`.
"""

from __future__ import annotations

import json
import re

_PLANTILLA = r"""(() => {
if (window.top !== window) return;
const NOMBRE = @NOMBRE@;
const COLORES = @COLORES@;
const CUADRO = '[data-e2e=room-chat-input-field]';
const PEDIDO_CHAT = '/webcast/room/chat/';
const VIDEO = /\.flv|\.m3u8|pull-|stage\/stream-|\.m4s|\.mp4/;
const EDICION = 'acvxyz';
const MODIFICADORES = ['Alt', 'AltGraph', 'Control', 'Meta', 'Shift'];
const INTERVALO_MS = 300;
const AUSENCIAS_PARA_AVISAR = 10;

const avisar = (datos) => window.guyrapu.postMessage(JSON.stringify(datos));
const caja = () => document.querySelector(CUADRO);
const direccion = (x) => typeof x === 'string' ? x : (x && x.url) || String(x);
const contenido = (url) => {
  try { return new URL(url, location.href).searchParams.get('content') || ''; }
  catch (e) { return ''; }
};
const parar = (e) => { e.preventDefault(); e.stopPropagation(); };
const enviado = (texto, estado, cuerpo) =>
  avisar({ tipo: 'respuesta', texto, status: estado, body: cuerpo });

const callar = () => document.querySelectorAll('video, audio').forEach((m) => {
  m.autoplay = false; m.preload = 'none'; m.muted = true;
});
HTMLMediaElement.prototype.play = () =>
  Promise.reject(new DOMException('sin vídeo', 'NotAllowedError'));
HTMLMediaElement.prototype.load = () => {};
new MutationObserver(callar).observe(document, { childList: true, subtree: true });

const f = window.fetch;
window.fetch = function (x) {
  const url = direccion(x);
  if (VIDEO.test(url)) return Promise.reject(new TypeError('vídeo bloqueado'));
  const r = f.apply(this, arguments);
  if (url.includes(PEDIDO_CHAT)) {
    const texto = contenido(url);
    r.then((res) => res.clone().text().then(
      (cuerpo) => enviado(texto, res.status, cuerpo),
      () => enviado(texto, res.status, '')),
      () => enviado(texto, 0, ''));
  }
  return r;
};

const abrir = XMLHttpRequest.prototype.open;
const mandar = XMLHttpRequest.prototype.send;
XMLHttpRequest.prototype.open = function (metodo, url) {
  this.guyrapuUrl = direccion(url);
  return abrir.apply(this, arguments);
};
XMLHttpRequest.prototype.send = function () {
  const url = this.guyrapuUrl || '';
  if (VIDEO.test(url)) return;
  if (url.includes(PEDIDO_CHAT)) {
    const texto = contenido(url);
    this.addEventListener('loadend', () => {
      let cuerpo = '';
      try { cuerpo = this.responseText || ''; }
      catch (e) { cuerpo = ''; }
      enviado(texto, this.status, cuerpo);
    });
  }
  return mandar.apply(this, arguments);
};

const colorear = (b) => {
  if (!COLORES) return;
  b.style.setProperty('background-color', COLORES.fondo, 'important');
  b.style.setProperty('color', COLORES.texto, 'important');
};
const mostrarSolo = (b) => {
  if (document.title !== 'TikTok') document.title = 'TikTok';
  document.body.setAttribute('role', 'application');
  b.setAttribute('aria-label', NOMBRE);
  b.setAttribute('role', 'textbox');
  b.setAttribute('aria-multiline', 'false');
  colorear(b);
  let e = b;
  while (e && e !== document.body) {
    if (e !== b) { e.removeAttribute('tabindex'); e.setAttribute('role', 'presentation'); }
    for (const x of e.parentElement.children) {
      if (x !== e && !/STYLE|SCRIPT/.test(x.tagName)) {
        x.setAttribute('aria-hidden', 'true');
        x.style.setProperty('display', 'none', 'important');
      }
    }
    e = e.parentElement;
  }
};

const usuario = () => {
  const datos = document.getElementById('__UNIVERSAL_DATA_FOR_REHYDRATION__');
  if (!datos) return null;
  try {
    return JSON.parse(datos.textContent)['__DEFAULT_SCOPE__']['webapp.app-context']
      .user.uniqueId || '';
  } catch (e) {
    return '';
  }
};

let visto = false;
let decidido = false;
let ausencias = 0;
const tic = () => {
  callar();
  const b = caja();
  if (b) {
    visto = true;
    ausencias = 0;
    mostrarSolo(b);
    if (!decidido) {
      decidido = true;
      const u = usuario();
      avisar(u ? { tipo: 'listo', usuario: u } : { tipo: 'sin_sesion' });
    }
    return;
  }
  if (!decidido) {
    if (document.readyState === 'complete' && usuario() === '') {
      decidido = true;
      avisar({ tipo: 'sin_sesion' });
    }
    return;
  }
  // La página vuelve a dibujar el cuadro: una ausencia corta no cuenta.
  if (visto && ++ausencias === AUSENCIAS_PARA_AVISAR) {
    avisar({ tipo: 'sin_cuadro' });
    clearInterval(reloj);
  }
};
const reloj = setInterval(tic, INTERVALO_MS);

window.guyrapuEnfocar = () => { const b = caja(); if (b) b.focus(); };

addEventListener('keydown', (e) => {
  const k = e.key;
  if (MODIFICADORES.includes(k)) return;
  if (k === 'Escape') { parar(e); avisar({ tipo: 'escape' }); return; }
  if (k === 'Tab' && !e.altKey && !e.ctrlKey) {
    parar(e);
    avisar({ tipo: 'navegar', hacia: e.shiftKey ? 'atras' : 'adelante' });
    return;
  }
  // AltGr llega como Ctrl+Alt y tiene que seguir escribiendo.
  if (e.altKey && e.ctrlKey) return;
  const letra = /^[a-z]$/i.test(k) && !EDICION.includes(k.toLowerCase());
  const tecla = /^F\d+$/.test(k) || e.altKey || (e.ctrlKey && (k === 'Tab' || letra));
  if (!tecla) return;
  parar(e);
  avisar({ tipo: 'tecla', tecla: k, alt: e.altKey, ctrl: e.ctrlKey, shift: e.shiftKey });
}, true);
})()"""

_MARCA = re.compile(r"@(NOMBRE|COLORES)@")


def guion(nombre: str, colores: dict | None) -> str:
    """El guion listo para la página, con el nombre y los colores adentro.

    `nombre` ya viene traducido; `colores` es {"fondo": "#...", "texto": "#..."}
    o None para no pintar nada propio (alto contraste). Cada valor entra con
    json.dumps en una sola pasada, nunca pegado a mano.
    """
    valores = {"NOMBRE": json.dumps(nombre, ensure_ascii=True),
               "COLORES": json.dumps(colores, ensure_ascii=True)}
    return _MARCA.sub(lambda m: valores[m.group(1)], _PLANTILLA)

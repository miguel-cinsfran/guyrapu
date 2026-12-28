# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué se le pide a la página de TikTok al escribir un mensaje."""

_JS_SALA = (
    "async (usuario) => {"
    " const r = await fetch('/api-live/user/room/?"
    "aid=1988&app_name=tiktok_web&device_platform=web_pc&uniqueId='"
    " + encodeURIComponent(usuario) + '&sourceType=54',"
    " {credentials:'include'});"
    " return {status: r.status, body: await r.text()};"
    "}"
)
_BASE_JS = (
    "const tpl=performance.getEntriesByType('resource')"
    ".find(e=>e.name.includes('/webcast/feed/')).name;"
    "const base=p=>{const u=new URL(tpl);"
    "['X-Bogus','X-Gnarly','X-Dynosaur','msToken','channel_id','req_from',"
    "'search_keywords','max_time','related_live_tag','content_type',"
    "'need_room_count'].forEach(k=>u.searchParams.delete(k));"
    "u.pathname=p;return u};"
)
_JS_ENTRAR = (
    "async (sala) => {"
    + _BASE_JS +
    " const en=await fetch(base('/webcast/room/enter/'),{method:'POST',"
    "credentials:'include',headers:{'Content-Type':"
    "'application/x-www-form-urlencoded'},body:new URLSearchParams("
    "{room_id:sala,enter_source:'others-others'}).toString()});"
    " return {status: en.status, body: await en.text()};"
    "}"
)
_JS_MENSAJE = (
    "async (sala, texto) => {"
    + _BASE_JS +
    " const m={room_id:sala,content:texto,emotes_with_index:'',"
    "input_type:0,client_start_timestamp_millisecond:Date.now()};"
    " const u=base('/webcast/room/chat/');"
    " for(const k in m)u.searchParams.set(k,m[k]);"
    " const q=await fetch(u,{method:'POST',credentials:'include',headers:"
    "{'Content-Type':'application/json; charset=UTF-8'},"
    "body:JSON.stringify(m)});"
    " return {status: q.status, body: await q.text()};"
    "}"
)

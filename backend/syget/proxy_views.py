"""
Reverse proxy léger vers l'application SYGET (epdtinjs) pour permettre
l'affichage natif et interactif d'epdtinjs dans le Hub SYGET d'INJS LMD
sans appel localhost côté navigateur.
"""

from __future__ import annotations

import os
import re
import urllib.error
import urllib.request

from http.cookies import SimpleCookie
from urllib.parse import parse_qs

from django.http import HttpResponse
from django.views.decorators.clickjacking import xframe_options_sameorigin
from django.views.decorators.csrf import csrf_exempt

SYGET_UPSTREAM = os.environ.get("SYGET_UPSTREAM_URL", "http://127.0.0.1:8001").rstrip("/")
PROXY_PREFIX = "/syget-app"

_HTML_URL_RE = re.compile(r'(href|src|action)=(["\'])/(?!syget-app/|/)(.*?)(\2)', re.IGNORECASE)


_EMBED_HIDE_NAV_CSS = (
    "<style>"
    ":root { --sky-blue: #1267D6 !important; --bs-primary: #1267D6 !important; --bs-primary-rgb: 18,103,214 !important; --accent: #1267D6 !important; --accent-strong: #1852B5 !important; }"
    ".app-sidebar, .mobile-topbar, #nav-sidebar, #toggle-nav-sidebar { display: none !important; }"
    ".app-shell { padding: 12px !important; gap: 0 !important; }"
    ".app-main, .main-content { width: 100% !important; max-width: 100% !important; margin-left: 0 !important; }"
    ".btn-primary, .btn-primary *, .btn-sky, .btn-sky *, .btn-accent, .btn-accent *, .btn-info, .btn-info *, .btn-dark, .btn-dark *, .nav-pills .nav-link.active, .nav-pills .nav-link.active *, .page-item.active .page-link { color: #ffffff !important; }"
    ".btn-primary, .btn-sky, .btn-accent, .btn-info, .btn-dark, .nav-pills .nav-link.active, .page-item.active .page-link { background-color: #1267D6 !important; border-color: #1267D6 !important; color: #ffffff !important; }"
    ".btn-primary:hover, .btn-sky:hover, .btn-accent:hover, .btn-info:hover, .btn-dark:hover { background-color: #1852B5 !important; border-color: #1852B5 !important; color: #ffffff !important; }"
    ".btn-outline-primary, .btn-outline-info { color: #1267D6 !important; border-color: #1267D6 !important; }"
    ".btn-outline-primary:hover, .btn-outline-primary:hover *, .btn-outline-info:hover, .btn-outline-info:hover * { background-color: #1267D6 !important; border-color: #1267D6 !important; color: #ffffff !important; }"
    ".bg-primary:not(.bg-opacity-10):not(.bg-opacity-25), .badge.bg-primary:not(.bg-opacity-10):not(.bg-opacity-25) { background-color: #1267D6 !important; color: #ffffff !important; }"
    ".bg-primary.bg-opacity-10, .bg-primary-subtle { background-color: rgba(18, 103, 214, 0.12) !important; color: #1267D6 !important; }"
    ".text-primary:not(.btn):not(.bg-primary) { color: #1267D6 !important; }"
    ".table-responsive, .card .list-group { max-height: 360px !important; overflow-y: auto !important; }"
    ".table-responsive thead th { position: sticky; top: 0; background: #f8fafc; z-index: 2; }"
    "</style></head>"
)


_EMBED_EXPORT_SCRIPT = (
    "<script>"
    "(function(){"
    "document.addEventListener('click',function(e){"
    "var a=e.target&&e.target.closest?e.target.closest('a[href]'):null;"
    "if(!a)return;"
    "var href=a.getAttribute('href')||'';"
    "if(!/export/i.test(href))return;"
    "e.preventDefault();"
    "var toast=document.getElementById('syget-export-toast');"
    "if(!toast){"
    "toast=document.createElement('div');toast.id='syget-export-toast';"
    "toast.style.cssText='position:fixed;bottom:20px;right:20px;z-index:99999;background:#1267D6;color:#fff;padding:12px 18px;border-radius:10px;font-size:13px;font-weight:600;box-shadow:0 8px 24px rgba(15,23,42,.25);';"
    "document.body.appendChild(toast);"
    "}"
    "toast.style.background='#1267D6';"
    "toast.textContent='Génération de l\\'export en cours… veuillez patienter';"
    "toast.style.display='block';"
    "fetch(href,{credentials:'same-origin'}).then(function(r){"
    "if(!r.ok)throw new Error('HTTP '+r.status);"
    "var cd=r.headers.get('Content-Disposition')||'';"
    "var m=cd.match(/filename\\*?=(?:UTF-8''|\"?)([^\";\\n]+)/i);"
    "var fname=m?decodeURIComponent(m[1].replace(/\"/g,'')):'export_syget';"
    "return r.blob().then(function(b){return{b:b,fname:fname};});"
    "}).then(function(res){"
    "var url=URL.createObjectURL(res.b);"
    "var dl=document.createElement('a');dl.href=url;dl.download=res.fname;document.body.appendChild(dl);dl.click();"
    "setTimeout(function(){URL.revokeObjectURL(url);dl.remove();},3000);"
    "toast.style.background='#15803d';toast.textContent='Export téléchargé : '+res.fname;"
    "setTimeout(function(){toast.style.display='none';},4000);"
    "}).catch(function(err){"
    "toast.style.background='#b91c1c';toast.textContent='Erreur export : '+err.message;"
    "setTimeout(function(){toast.style.display='none';},6000);"
    "});"
    "},true);"
    "})();"
    "</script>"
)


def _rewrite_html(html: bytes) -> bytes:
    try:
        text = html.decode("utf-8")
    except UnicodeDecodeError:
        return html
    text = _HTML_URL_RE.sub(rf'\1=\2{PROXY_PREFIX}/\3\2', text)
    if "</head>" in text:
        text = text.replace("</head>", _EMBED_HIDE_NAV_CSS, 1)
    if "</body>" in text:
        text = text.replace("</body>", _EMBED_EXPORT_SCRIPT + "</body>", 1)
    return text.encode("utf-8")


@csrf_exempt
@xframe_options_sameorigin
def syget_proxy(request, subpath: str = ""):
    qs = request.META.get("QUERY_STRING", "")
    target = f"{SYGET_UPSTREAM}/{subpath.lstrip('/')}"
    if qs:
        target = f"{target}?{qs}"

    headers = {}
    for hdr in ("COOKIE", "CONTENT_TYPE", "ACCEPT", "ACCEPT_LANGUAGE", "USER_AGENT"):
        val = request.META.get(f"HTTP_{hdr}") if hdr != "CONTENT_TYPE" else request.META.get("CONTENT_TYPE")
        if val:
            headers[hdr.replace("_", "-").title()] = val
    headers["Host"] = "127.0.0.1:8001"
    headers["Origin"] = SYGET_UPSTREAM
    headers["Referer"] = f"{SYGET_UPSTREAM}/{subpath.lstrip('/')}"

    body = request.body if request.method in ("POST", "PUT", "PATCH", "DELETE") else None
    # Si le navigateur bloque le cookie csrftoken dans l'iframe, synchroniser depuis csrfmiddlewaretoken
    if request.method == "POST" and body:
        cookie_hdr = headers.get("Cookie", "")
        if "csrftoken=" not in cookie_hdr:
            csrf_val = ""
            ct = headers.get("Content-Type", "")
            if "application/x-www-form-urlencoded" in ct:
                parsed = parse_qs(body.decode("utf-8", errors="ignore"))
                csrf_val = (parsed.get("csrfmiddlewaretoken") or [""])[0]
            elif "multipart/form-data" in ct:
                m = re.search(rb'name="csrfmiddlewaretoken"\r\n\r\n([^\r\n]+)', body)
                if m:
                    csrf_val = m.group(1).decode("utf-8", errors="ignore")
            if csrf_val:
                headers["Cookie"] = f"{cookie_hdr}; csrftoken={csrf_val}".lstrip("; ")
                headers["X-CSRFToken"] = csrf_val

    req = urllib.request.Request(target, data=body, headers=headers, method=request.method)

    class _NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, hdrs, newurl):
            return None

    opener = urllib.request.build_opener(_NoRedirect)
    try:
        resp = opener.open(req, timeout=180)
        status = resp.status
        raw = resp.read()
        resp_headers = resp.headers
    except urllib.error.HTTPError as err:
        status = err.code
        raw = err.read()
        resp_headers = err.headers
    except Exception as exc:
        return HttpResponse(
            f"<div style='padding:24px;font-family:sans-serif'><h3>SYGET (epdtinjs) indisponible</h3><p>{exc}</p></div>",
            status=502,
        )

    content_type = resp_headers.get("Content-Type", "text/html; charset=utf-8")
    if "text/html" in content_type:
        raw = _rewrite_html(raw)

    django_resp = HttpResponse(raw, status=status, content_type=content_type)
    for key, val in resp_headers.items():
        lk = key.lower()
        if lk in ("content-length", "transfer-encoding", "connection", "x-frame-options", "content-type"):
            continue
        if lk == "location":
            if val.startswith("/"):
                val = f"{PROXY_PREFIX}{val}"
            elif val.startswith(SYGET_UPSTREAM):
                val = f"{PROXY_PREFIX}{val[len(SYGET_UPSTREAM):]}"
            django_resp["Location"] = val
        elif lk == "set-cookie":
            continue
        else:
            django_resp[key] = val

    # Préserver TOUS les cookies (sessionid + csrftoken) avec compatibilité iframe HTTPS
    is_https = request.is_secure() or request.META.get("HTTP_X_FORWARDED_PROTO") == "https"
    if hasattr(resp_headers, "get_all"):
        for raw_cookie in resp_headers.get_all("Set-Cookie") or []:
            sc = SimpleCookie()
            sc.load(raw_cookie)
            for cname, morsel in sc.items():
                django_resp.set_cookie(
                    cname,
                    morsel.value,
                    path="/",
                    httponly=bool(morsel["httponly"]),
                    secure=is_https,
                    samesite="None" if is_https else "Lax",
                )
    django_resp["X-Frame-Options"] = "SAMEORIGIN"
    return django_resp

"""
Reverse proxy léger vers l'application SYGET (epdtinjs) pour permettre
l'affichage natif et interactif d'epdtinjs dans le Hub SYGET d'INJS LMD
sans appel localhost côté navigateur.

SSO sans fenêtre de connexion : le proxy transmet l'utilisateur INJS LMD
connecté via l'en-tête ``X-INJS-LMD-USER`` (lu par
``epdtinjs/config/sso_middleware.py`` quand ``INJS_LMD_SSO_TRUSTED=1``).
Priorité : utilisateur authentifié de la requête → paramètre ``injs_user``
posé par le hub React (``SygetHub``) → ``INJS_LMD_SSO_USERNAME`` (défaut
``admin``). Le paramètre est retiré de la chaîne transmise à SYGET.
"""

from __future__ import annotations

import io
import os
import re
import urllib.error
import urllib.request

from http.cookies import SimpleCookie
from urllib.parse import parse_qs

from django.http import HttpResponse
from django.views.decorators.clickjacking import xframe_options_sameorigin
from django.views.decorators.csrf import csrf_exempt

_PDF_CACHE: dict[str, tuple[str, bytes]] = {}
_PDF_CACHE_ORDER: list[str] = []


def _render_pdf_page_png(pdf_bytes: bytes, page_num: int) -> tuple[bytes, int]:
    import pypdfium2 as pdfium

    doc = pdfium.PdfDocument(pdf_bytes)
    total = len(doc)
    idx = max(0, min(page_num - 1, max(0, total - 1)))
    bitmap = doc[idx].render(scale=1.6)
    buf = io.BytesIO()
    bitmap.to_pil().save(buf, format="PNG")
    return buf.getvalue(), total

SYGET_UPSTREAM = os.environ.get("SYGET_UPSTREAM_URL", "http://127.0.0.1:8001").rstrip("/")
PROXY_PREFIX = "/syget-app"

# ── SSO INJS LMD → SYGET (sans fenêtre de connexion) ─────────────────────
SSO_HEADER = "X-INJS-LMD-USER"
SSO_QUERY_PARAM = "injs_user"
_USERNAME_RE = re.compile(r"^[A-Za-z0-9._\-]{1,64}$")


def _sso_username(request) -> str:
    """Nom d'utilisateur INJS LMD à transmettre à SYGET (jamais vide)."""
    user = getattr(request, "user", None)
    if user is not None and getattr(user, "is_authenticated", False):
        candidat = (getattr(user, "username", "") or "").strip()
        if _USERNAME_RE.match(candidat):
            return candidat
    candidat = (request.GET.get(SSO_QUERY_PARAM) or "").strip()
    if _USERNAME_RE.match(candidat):
        return candidat
    return (os.environ.get("INJS_LMD_SSO_USERNAME", "admin").strip() or "admin")


def _csrf_relaye(request, cookie_hdr: str) -> str:
    """Jeton CSRF à relayer vers SYGET : en-tête du navigateur, sinon le cookie.

    Sans ce relais, les écritures (POST/AJAX) faites depuis l'iframe SYGET
    échouent en 403 « Jeton ou origine CSRF invalide » : SYGET serait en
    lecture seule dans INJS LMD.
    """
    jeton = (request.META.get("HTTP_X_CSRFTOKEN") or "").strip()
    if jeton:
        return jeton
    dans_cookie = re.search(r"csrftoken=([^;]+)", cookie_hdr or "")
    return dans_cookie.group(1).strip() if dans_cookie else ""


def _strip_sso_params(qs: str) -> str:
    """Retire les paramètres internes du proxy (SSO, rendu PDF) de la requête."""
    qs = re.sub(r"(^|&)render_page=[^&]*", "", qs)
    qs = re.sub(rf"(^|&){SSO_QUERY_PARAM}=[^&]*", "", qs)
    return qs.strip("&")

# Attributs porteurs d'URL à préfixer : liens, ressources, formulaires ET
# attributs htmx (hx-get/hx-post/…) — sans ces derniers, un formulaire htmx
# sorti d'une fenêtre SYGET partirait vers l'hôte INJS LMD au lieu d'epdtinjs.
_HTML_URL_RE = re.compile(
    r'(href|src|action|hx-get|hx-post|hx-put|hx-patch|hx-delete)=(["\'])/(?!syget-app/|/)(.*?)(\2)',
    re.IGNORECASE,
)




# Fenêtres embarquées dans le hub SYGET : le chrome des pages SYGET
# (barre latérale + barre de titre) est retiré côté epdtinjs (base.html,
# mode « syget_fenetre_embed » déclenché par l'en-tête SSO du proxy).
# Reste l'administration Django (Unfold) qui n'étend pas base.html :
# son en-tête et sa nav latérale sont masqués ici, uniquement via le proxy.
_EMBED_HIDE_NAV_CSS = (
    "<style>"
    "#header, #header-inner, #branding, #user-tools, #nav-sidebar, #nav-sidebar-inner, "
    "#nav-sidebar-apps, #toggle-nav-sidebar, .breadcrumbs, nav.breadcrumbs { display: none !important; }"
    "div:has(> .container > #header-inner), div:has(> #header-inner) { display: none !important; }"
    "#content, #content-main, .main { width: 100% !important; max-width: 100% !important; "
    "margin-left: 0 !important; padding-top: 0 !important; }"
    "</style>"
)


_EMBED_EXPORT_SCRIPT = (
    "<script>"
    "(function(){"
    "function showExportModal(fname, blob, url, origHref){"
    "var old=document.getElementById('syget-export-modal');if(old)old.remove();"
    "var isPdf=(blob.type==='application/pdf'||/\\.pdf$/i.test(fname));"
    "var sizeKb=Math.max(1,Math.round(blob.size/1024));"
    "var sizeStr=sizeKb>1024?(sizeKb/1024).toFixed(2)+' Mo':sizeKb+' Ko';"
    "var wrap=document.createElement('div');wrap.id='syget-export-modal';"
    "wrap.style.cssText='position:fixed;inset:0;z-index:100000;background:rgba(15,23,42,.65);display:flex;align-items:center;justify-content:center;padding:20px;';"
    "var card=document.createElement('div');"
    "card.style.cssText='background:#fff;border-radius:14px;width:min(1040px,96vw);max-height:90vh;display:flex;flex-direction:column;overflow:hidden;box-shadow:0 24px 60px rgba(15,23,42,.35);';"
    "var hdr=document.createElement('div');"
    "hdr.style.cssText='background:linear-gradient(135deg,#0B3D91,#1267D6);color:#fff;padding:14px 20px;display:flex;align-items:center;justify-content:space-between;gap:12px;';"
    "hdr.innerHTML='<div style=\"font-weight:700;font-size:15px;\">'+fname+' <span style=\"opacity:.85;font-weight:400;font-size:12px;\">('+sizeStr+')</span></div>';"
    "var actions=document.createElement('div');actions.style.cssText='display:flex;gap:8px;align-items:center;';"
    "var dlBtn=document.createElement('a');dlBtn.href=url;dlBtn.download=fname;dlBtn.textContent='Télécharger';"
    "dlBtn.style.cssText='background:#fff;color:#0B3D91;padding:6px 14px;border-radius:8px;font-weight:700;font-size:13px;text-decoration:none;';"
    "var closeBtn=document.createElement('button');closeBtn.type='button';closeBtn.textContent='Fermer';"
    "closeBtn.style.cssText='background:rgba(255,255,255,.18);color:#fff;border:1px solid rgba(255,255,255,.35);padding:6px 12px;border-radius:8px;font-weight:600;font-size:13px;cursor:pointer;';"
    "closeBtn.onclick=function(){wrap.remove();};"
    "actions.appendChild(dlBtn);actions.appendChild(closeBtn);hdr.appendChild(actions);card.appendChild(hdr);"
    "var body=document.createElement('div');body.style.cssText='flex:1;overflow:auto;background:#e2e8f0;padding:16px;text-align:center;';"
    "if(isPdf){"
    "var curPage=1,totalPages=1;"
    "var nav=document.createElement('div');nav.style.cssText='display:flex;align-items:center;justify-content:center;gap:12px;margin-bottom:12px;';"
    "var prevBtn=document.createElement('button');prevBtn.type='button';prevBtn.textContent='◀ Précédent';"
    "prevBtn.style.cssText='background:#fff;border:1px solid #cbd5e1;border-radius:8px;padding:6px 12px;font-size:13px;font-weight:600;cursor:pointer;';"
    "var pageInfo=document.createElement('span');pageInfo.style.cssText='font-size:13px;font-weight:700;color:#0f172a;';pageInfo.textContent='Chargement…';"
    "var nextBtn=document.createElement('button');nextBtn.type='button';nextBtn.textContent='Suivant ▶';"
    "nextBtn.style.cssText='background:#fff;border:1px solid #cbd5e1;border-radius:8px;padding:6px 12px;font-size:13px;font-weight:600;cursor:pointer;';"
    "nav.appendChild(prevBtn);nav.appendChild(pageInfo);nav.appendChild(nextBtn);body.appendChild(nav);"
    "var img=document.createElement('img');img.style.cssText='max-width:100%;height:auto;background:#fff;border-radius:8px;box-shadow:0 8px 28px rgba(15,23,42,.18);display:inline-block;';"
    "body.appendChild(img);"
    "function loadPage(p){"
    "pageInfo.textContent='Chargement page '+p+'…';"
    "var sep=origHref.indexOf('?')===-1?'?':'&';"
    "fetch(origHref+sep+'render_page='+p,{credentials:'same-origin'}).then(function(r){"
    "totalPages=parseInt(r.headers.get('X-PDF-Total-Pages')||'1',10)||1;"
    "curPage=Math.max(1,Math.min(p,totalPages));"
    "pageInfo.textContent='Page '+curPage+' / '+totalPages;"
    "prevBtn.disabled=(curPage<=1);nextBtn.disabled=(curPage>=totalPages);"
    "return r.blob();"
    "}).then(function(pb){img.src=URL.createObjectURL(pb);});"
    "}"
    "prevBtn.onclick=function(){if(curPage>1)loadPage(curPage-1);};"
    "nextBtn.onclick=function(){if(curPage<totalPages)loadPage(curPage+1);};"
    "loadPage(1);"
    "}else{"
    "body.innerHTML='<div style=\"padding:32px;text-align:center;\"><div style=\"font-size:16px;font-weight:700;color:#0f172a;margin-bottom:8px;\">Fichier prêt : '+fname+'</div><div style=\"color:#475569;font-size:13px;margin-bottom:18px;\">Taille : '+sizeStr+' — Cliquez sur <strong>Télécharger</strong> en haut à droite pour enregistrer le fichier.</div></div>';"
    "}"
    "card.appendChild(body);wrap.appendChild(card);document.body.appendChild(wrap);"
    "}"
    "document.addEventListener('click',function(e){"
    "var a=e.target&&e.target.closest?e.target.closest('a[href]'):null;"
    "if(!a||a.closest('#syget-export-modal'))return;"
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
    "toast.style.display='none';"
    "showExportModal(res.fname,res.b,url,href);"
    "var dl=document.createElement('a');dl.href=url;dl.download=res.fname;document.body.appendChild(dl);dl.click();dl.remove();"
    "}).catch(function(err){"
    "toast.style.background='#b91c1c';toast.textContent='Erreur export : '+err.message;"
    "setTimeout(function(){toast.style.display='none';},6000);"
    "});"
    "},true);"
    "})();"
    "</script>"
)


# ── Prototype A1 : mode fragment (intégration native INJS LMD) ────────────
# L'hôte React (<FenetreSyget>) demande le mode fragment via l'en-tête
# X-INJS-LMD-FRAGMENT: 1. Le proxy transforme la page SYGET (rendue en mode
# fenêtre embarquée : sidebar + topbar déjà retirées par epdtinjs) en un
# fragment injectable dans le DOM :
#   - extraction du contenu (<main>), des modales et des scripts de page ;
#   - CSS (global + extra_css) rescopé sous .syget-fragment ;
#   - librairies vendor avec src retirées (Bootstrap, jQuery, flatpickr) :
#     l'hôte React les charge une fois et fournit le runtime d'interception.
# Additif et réversible : sans l'en-tête, la page complète est servie telle
# quelle. Les 324 routes admin Django/Unfold sont EXCLUES du prototype
# (traitement spécifique documenté), conformément au cahier des charges §3.
FRAGMENT_HEADER = "HTTP_X_INJS_LMD_FRAGMENT"

_STYLE_RE = re.compile(r"<style[^>]*>(.*?)</style>", re.DOTALL | re.IGNORECASE)
_SCRIPT_RE = re.compile(r"<script([^>]*)>(.*?)</script>", re.DOTALL | re.IGNORECASE)
_MAIN_RE = re.compile(r"<main\b[^>]*>(.*)</main>", re.DOTALL | re.IGNORECASE)
_CSS_AT_RE = re.compile(r"@(media|supports|document|layer|scope|container)\b", re.IGNORECASE)


def _scoper_selecteurs_css(css: str) -> str:
    """Préfixe les sélecteurs CSS par `.syget-fragment` (règle par règle).

    Transformation volontairement conservative : règles @at préservées avec
    rescopage de leur contenu, sélecteurs html/body/:root repliés sur le
    conteneur. Le prototype préfère un style imparfaitement scopé à du CSS
    cassé ; les cas limites sont documentés au rapport A1.
    """
    sorties = []
    i, n = 0, len(css)

    def _fin_bloc(chaine, debut):
        """Index de l'accolade fermante appariée (profondeur 0), ou -1."""
        profondeur = 0
        for j in range(debut, len(chaine)):
            if chaine[j] == "{":
                profondeur += 1
            elif chaine[j] == "}":
                profondeur -= 1
                if profondeur == 0:
                    return j
        return -1

    while i < n:
        ouvre = css.find("{", i)
        if ouvre == -1:
            sorties.append(css[i:])
            break
        selecteurs = css[i:ouvre]
        ferme = _fin_bloc(css, ouvre)
        if ferme == -1:
            sorties.append(css[i:])
            break
        corps = css[ouvre + 1:ferme]
        if selecteurs.strip().startswith("@"):
            if _CSS_AT_RE.search(selecteurs):
                sorties.append(selecteurs + "{" + _scoper_selecteurs_css(corps) + "}")
            else:
                sorties.append(selecteurs + "{" + corps + "}")
        elif re.search(r"\b(from|to)\s*\{|\d+%", corps):
            # Contenu de @keyframes : étapes d'animation, à ne pas rescoper.
            sorties.append(selecteurs + "{" + corps + "}")
        else:
            parties = [x.strip() for x in selecteurs.split(",") if x.strip()]
            scopees = []
            for partie in parties:
                if re.match(r"^(html|body|:root)(\b|\.|#|\[|:|\s|$)", partie, re.IGNORECASE):
                    scopees.append(".syget-fragment")
                else:
                    scopees.append(".syget-fragment " + partie)
            sorties.append(", ".join(scopees) + " {" + corps + "}")
        i = ferme + 1
    return "".join(sorties)


def _construire_fragment(html: str) -> str:
    """Extrait de la page SYGET un fragment injectable dans le DOM React."""
    # 1) Styles : globaux (<head>) + extra_css (corps), rescopés.
    entete = ""
    m_head = re.search(r"<head\b[^>]*>(.*)</head>", html, re.DOTALL | re.IGNORECASE)
    if m_head:
        entete = m_head.group(1)
    css = "\n".join(m.group(1) for m in _STYLE_RE.finditer(entete))
    corps_html = html[m_head.end():] if m_head else html
    css_corps = "\n".join(m.group(1) for m in _STYLE_RE.finditer(corps_html))

    # 2) Contenu : dernier <main>…</main> (la page n'en porte qu'un).
    contenu = ""
    mains = list(_MAIN_RE.finditer(corps_html))
    if mains:
        contenu = mains[-1].group(1)

    # 3) Modales : page_modals + modale de confirmation globale. Bootstrap 5
    #    les accepte hors <body> direct ; l'hôte React les ré-ancre si besoin.
    modales = []
    for m in re.finditer(
        r'<div class="modal[^"]*"[^>]*id="(page[^"]*|[^"]*Modal[^"]*)"', corps_html
    ):
        debut = m.start()
        profondeur, i = 0, debut
        while i < len(corps_html):
            ouvre = corps_html.find("<div", i)
            ferme = corps_html.find("</div>", i)
            if ferme == -1:
                break
            if ouvre != -1 and ouvre < ferme:
                profondeur += 1
                i = ouvre + 4
            else:
                profondeur -= 1
                i = ferme + 6
                if profondeur == 0:
                    modales.append(corps_html[debut:i])
                    break

    # 4) Scripts : inline conservés (init flatpickr, modale de confirmation,
    #    extra_js) ; vendor avec src retirés (chargés une fois par l'hôte).
    scripts_inline = []
    for m in _SCRIPT_RE.finditer(corps_html):
        attrs, body = m.group(1), m.group(2)
        if "src=" not in attrs and body.strip():
            scripts_inline.append(body)

    morceaux = []
    tout_css = (css + "\n" + css_corps).strip()
    if tout_css:
        morceaux.append("<style data-syget-fragment>\n" + _scoper_selecteurs_css(tout_css) + "\n</style>")
    morceaux.append('<div class="syget-fragment">\n' + contenu + "\n</div>")
    morceaux.extend(modales)
    for script in scripts_inline:
        morceaux.append("<script data-syget-inline>\n" + script + "\n</script>")
    # Export PDF/Excel : le gestionnaire blob du proxy est conservé en mode
    # fragment (l'hôte React ré-exécute les scripts inline à l'injection).
    morceaux.append(_EMBED_EXPORT_SCRIPT)
    return "\n".join(morceaux)


_MESSAGES_ERREUR_FRAGMENT = {
    403: "Accès refusé : votre profil INJS LMD ne dispose pas des permissions SYGET requises pour cette page (contrôle côté serveur epdtinjs).",
    404: "Page SYGET introuvable.",
    405: "Méthode non autorisée sur cette ressource SYGET.",
}


def _fragment_erreur(status: int) -> str:
    """Fragment d'erreur lisible (le fragment d'une page d'erreur Django
    serait vide : pas de <main>) — les permissions restent côté serveur."""
    message = _MESSAGES_ERREUR_FRAGMENT.get(
        status, f"Erreur SYGET (HTTP {status})."
    )
    return (
        '<div class="syget-fragment">'
        f'<div class="alert alert-danger" role="alert">HTTP {status} — {message}</div>'
        "</div>"
    )


def _rewrite_html(html: bytes, mode_fragment: bool = False, status: int = 200) -> bytes:
    try:
        text = html.decode("utf-8")
    except UnicodeDecodeError:
        return html
    text = _HTML_URL_RE.sub(rf'\1=\2{PROXY_PREFIX}/\3\2', text)
    if mode_fragment:
        if status >= 400:
            return _fragment_erreur(status).encode("utf-8")
        return _construire_fragment(text).encode("utf-8")
    if "</head>" in text:
        text = text.replace("</head>", _EMBED_HIDE_NAV_CSS + "</head>", 1)
    if "</body>" in text:
        text = text.replace("</body>", _EMBED_EXPORT_SCRIPT + "</body>", 1)
    return text.encode("utf-8")


@csrf_exempt
@xframe_options_sameorigin
def syget_proxy(request, subpath: str = ""):
    render_page_str = request.GET.get("render_page")
    qs_raw = request.META.get("QUERY_STRING", "")
    cache_key = f"{subpath.lstrip('/')}?{re.sub(r'(^|&)render_page=[^&]*', '', qs_raw).strip('&')}"
    if render_page_str and cache_key in _PDF_CACHE:
        try:
            page_num = max(1, int(render_page_str))
            _, pdf_bytes = _PDF_CACHE[cache_key]
            png_bytes, total = _render_pdf_page_png(pdf_bytes, page_num)
            resp_png = HttpResponse(png_bytes, content_type="image/png")
            resp_png["X-PDF-Total-Pages"] = str(total)
            resp_png["X-Frame-Options"] = "SAMEORIGIN"
            return resp_png
        except Exception:
            pass

    qs = _strip_sso_params(qs_raw)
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
    # SSO : l'utilisateur INJS LMD connecté est transmis à SYGET pour
    # éviter toute fenêtre de connexion dans le hub (menus directs).
    headers[SSO_HEADER] = _sso_username(request)
    # Prototype A1 : mode fragment demandé par l'hôte React <FenetreSyget>.
    mode_fragment = (request.META.get(FRAGMENT_HEADER) or "").strip() == "1"
    if mode_fragment:
        headers["X-INJS-LMD-FRAGMENT"] = "1"

    # CSRF : relayer l'en-tête du navigateur (X-CSRFToken) — sinon le déduire du
    # cookie csrftoken — pour que les écritures passent dans l'iframe. Sans cela,
    # SYGET restait en lecture seule côté INJS LMD (403 « Jeton ou origine CSRF
    # invalide ») sur les requêtes JSON/AJAX.
    csrf_entete = _csrf_relaye(request, headers.get("Cookie", ""))
    if csrf_entete:
        headers["X-CSRFToken"] = csrf_entete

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

    # Mode fragment : suivre les redirections (302 après POST de formulaire…)
    # côté proxy pour que l'hôte React reçoive directement le fragment final ;
    # l'URL effective est exposée via X-SYGET-Fragment-URL pour la
    # synchronisation de l'historique navigateur côté React.
    suivi_fragment = None
    if mode_fragment and status in (301, 302, 303, 307, 308):
        for _ in range(6):
            location = resp_headers.get("Location") if resp_headers else None
            if not location:
                break
            if location.startswith("/"):
                location = SYGET_UPSTREAM + location
            elif not location.startswith(SYGET_UPSTREAM):
                break
            req_suivi = urllib.request.Request(location, headers=headers, method="GET")
            try:
                resp = opener.open(req_suivi, timeout=180)
                status, raw, resp_headers = resp.status, resp.read(), resp.headers
            except urllib.error.HTTPError as err:
                status, raw, resp_headers = err.code, err.read(), err.headers
            except Exception:
                break
            suivi_fragment = location[len(SYGET_UPSTREAM):]
            if status not in (301, 302, 303, 307, 308):
                break

    content_type = resp_headers.get("Content-Type", "text/html; charset=utf-8")
    if "application/pdf" in content_type and status == 200 and raw:
        _PDF_CACHE[cache_key] = (resp_headers.get("Content-Disposition", ""), raw)
        if cache_key not in _PDF_CACHE_ORDER:
            _PDF_CACHE_ORDER.append(cache_key)
        while len(_PDF_CACHE_ORDER) > 5:
            _PDF_CACHE.pop(_PDF_CACHE_ORDER.pop(0), None)
        if render_page_str:
            page_num = max(1, int(render_page_str))
            png_bytes, total = _render_pdf_page_png(raw, page_num)
            resp_png = HttpResponse(png_bytes, content_type="image/png")
            resp_png["X-PDF-Total-Pages"] = str(total)
            resp_png["X-Frame-Options"] = "SAMEORIGIN"
            return resp_png
    if "text/html" in content_type:
        raw = _rewrite_html(raw, mode_fragment=mode_fragment, status=status)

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
    if mode_fragment and suivi_fragment:
        django_resp["X-SYGET-Fragment-URL"] = suivi_fragment
        if django_resp.has_header("Location"):
            del django_resp["Location"]
    return django_resp

"""Sens retour de l'interop : SYGET (epdtinjs) → INJS LMD (`backend/`).

Jusqu'ici la communication n'allait que dans un sens (INJS LMD → SYGET : proxy
`/syget-app/`, SSO, pont Présences QR). Ce module ouvre le sens retour, c'est-à-
dire la capacité pour SYGET de **pousser** ses événements de séance vers INJS
LMD, afin que Présences QR et les emplois du temps LMD voient les séances
publiées, modifiées, clôturées ou annulées dans SYGET.

Deux canaux, une seule intégration :

- **push** (`SygetWebhookView`) : SYGET livre son outbox sur
  `POST /api/interop/webhook/syget/` avec signature HMAC-SHA256
  (`X-SYGET-Signature: sha256=<hex>`), type d'événement
  (`X-SYGET-Event-Type`) et clé d'idempotence (`X-Idempotency-Key`). C'est le
  contrat exact de ``livrer_evenements_outbox_vers_presences_qr`` côté epdtinjs
  (``PRESENCES_QR_WEBHOOK_URL`` + ``PRESENCES_QR_WEBHOOK_SECRET``, URL HTTPS
  exigée) ;
- **pull** (``tirer_evenements_syget``) : INJS LMD consomme le flux
  incrémental ``GET /api/interop/evenements/`` de SYGET puis acquitte chaque
  événement. Ce canal fonctionne en HTTP local (sandbox/dev), là où le push
  exige une URL HTTPS joignable.

Les deux canaux passent par ``ingester_evenement_syget`` : la clé d'idempotence
fournie par SYGET empêche toute double intégration.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import os
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple
from uuid import UUID

from django.conf import settings
from django.db import transaction
from django.db.models import Max

from syget.models import SeancePublicationRegistry, SygetInboundEvent

logger = logging.getLogger(__name__)

# Types d'événements émis par l'outbox SYGET (`SyncOutboxEvent.EventType`).
TYPES_PUBLICATION = frozenset(
    {"SEANCE_PUBLIEE", "SEANCE_MODIFIEE", "SEANCE_REPROGRAMMEE", "SNAPSHOT"}
)
TYPES_CLOTURE = frozenset({"SEANCE_CLOTUREE"})
TYPES_RETRAIT = frozenset({"SEANCE_DEPUBLIEE", "SEANCE_ANNULEE"})
TYPES_CONS = TYPES_PUBLICATION | TYPES_CLOTURE | TYPES_RETRAIT

# Signature de transport injectable (tests sans réseau).
TransportCallable = Callable[[str, str, Dict[str, str], Optional[bytes]], Tuple[int, Any, bytes]]

CHEMIN_EVENEMENTS = "/api/interop/evenements/"
CHEMIN_ACQUITTEMENT = "/api/interop/evenements/{event_id}/acquitter/"
CHEMIN_SESSION = "/accueil/"


class SygetInboundError(Exception):
    """Événement SYGET refusé (contrat non respecté)."""

    def __init__(self, code: str, message: str, http_status: int = 400) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.http_status = http_status


def _uuid_ou_none(valeur: Any) -> Optional[UUID]:
    try:
        return UUID(str(valeur).strip())
    except (AttributeError, TypeError, ValueError):
        return None


def _statut_pour(event_type: str) -> str:
    """Statut de publication INJS LMD correspondant à un événement SYGET."""
    mapping = {
        "SEANCE_PUBLIEE": SeancePublicationRegistry.Statut.PUBLIEE,
        "SEANCE_MODIFIEE": SeancePublicationRegistry.Statut.MODIFIEE,
        "SEANCE_REPROGRAMMEE": SeancePublicationRegistry.Statut.REPROGRAMMEE,
        "SEANCE_DEPUBLIEE": SeancePublicationRegistry.Statut.DEPUBLIEE,
        "SEANCE_ANNULEE": SeancePublicationRegistry.Statut.ANNULEE,
        "SEANCE_CLOTUREE": SeancePublicationRegistry.Statut.CLOTUREE,
    }
    return mapping.get(
        event_type,
        SeancePublicationRegistry.Statut.PUBLIEE
        if event_type == "SNAPSHOT"
        else SeancePublicationRegistry.Statut.PUBLIEE,
    )


def _est_badgeable(event_type: str) -> bool:
    """Une séance reste badgeable par Présences QR tant qu'elle n'est pas retirée."""
    return event_type not in TYPES_RETRAIT


@transaction.atomic
def ingester_evenement_syget(
    *,
    event_type: str,
    payload: Dict[str, Any],
    idempotency_key: str,
    canal: str = SygetInboundEvent.Canal.PUSH,
    event_uuid: Any = None,
    source_event_id: Optional[int] = None,
) -> Dict[str, Any]:
    """Intègre un événement SYGET dans INJS LMD (idempotent).

    Effets :
    - trace l'événement dans ``SygetInboundEvent`` (canal, clé d'idempotence) ;
    - reporte le statut sur le registre local ``SeancePublicationRegistry`` si
      la séance y est déjà connue (miroir SYGET) : clôture, annulation,
      dépublication, nouvelle version ;
    - rend la séance visible de Présences QR via
      ``lister_seances_syget_distantes`` (canal distant).

    Un doublon (même clé d'idempotence) renvoie ``statut=IGNORE`` sans effet.
    """
    cle = (idempotency_key or "").strip()
    if not cle:
        raise SygetInboundError("CLE_IDEMPOTENCE_ABSENTE", "Clé d'idempotence absente.")
    type_evt = (event_type or "").strip().upper()
    if not type_evt:
        raise SygetInboundError("TYPE_ABSENT", "Type d'événement absent.")

    payload = payload if isinstance(payload, dict) else {}
    seance_uuid = _uuid_ou_none(payload.get("seance_uuid"))

    existant = SygetInboundEvent.objects.filter(idempotency_key=cle).first()
    if existant is not None:
        return {
            "statut": SygetInboundEvent.Statut.IGNORE,
            "idempotency_key": cle,
            "event_type": existant.event_type,
            "seance_uuid": str(existant.seance_uuid) if existant.seance_uuid else None,
            "doublon": True,
        }

    version = payload.get("version") or payload.get("seance_version") or 1
    try:
        version = max(1, int(version))
    except (TypeError, ValueError):
        version = 1

    message = ""
    if type_evt not in TYPES_CONS:
        message = "Type d'événement non reconnu : conservé sans effet sur le registre."
        logger.warning("SYGET entrant : type d'événement inconnu %r (clé %s)", type_evt, cle)

    evenement = SygetInboundEvent.objects.create(
        idempotency_key=cle,
        event_uuid=_uuid_ou_none(event_uuid or payload.get("event_uuid")),
        event_type=type_evt[:30],
        seance_uuid=seance_uuid,
        version=version,
        canal=canal,
        source_event_id=source_event_id,
        payload=payload,
        statut=SygetInboundEvent.Statut.INTEGRE,
        message=message,
    )

    registre_touche = False
    if seance_uuid is not None:
        registre_touche = _appliquer_sur_registre_local(seance_uuid, type_evt, version, payload)

    return {
        "statut": evenement.statut,
        "idempotency_key": cle,
        "event_type": type_evt,
        "seance_uuid": str(seance_uuid) if seance_uuid else None,
        "version": version,
        "canal": canal,
        "registre_local_mis_a_jour": registre_touche,
        "doublon": False,
        "message": message,
    }


def _appliquer_sur_registre_local(
    seance_uuid: UUID, event_type: str, version: int, payload: Dict[str, Any]
) -> bool:
    """Reporte un événement SYGET sur le registre local, s'il connaît la séance."""
    registre = (
        SeancePublicationRegistry.objects.select_for_update()
        .filter(seance_uuid=seance_uuid)
        .first()
    )
    if registre is None:
        return False

    if event_type in TYPES_RETRAIT:
        registre.statut = _statut_pour(event_type)
        if event_type == "SEANCE_ANNULEE":
            registre.motif_annulation = (payload.get("annulation") or {}).get("motif") or ""
    elif event_type in TYPES_CLOTURE:
        registre.statut = SeancePublicationRegistry.Statut.CLOTUREE
        registre.etat_pointage = SeancePublicationRegistry.EtatPointage.CLOTUREE
        registre.verrouillee = True
    else:
        # Publication / modification : une séance déjà verrouillée par un
        # pointage Présences QR n'est pas rétrogradée.
        if registre.verrouillee:
            return False
        registre.statut = _statut_pour(event_type)

    registre.version = max(registre.version, version)
    registre.snapshot_payload = payload
    registre.save(
        update_fields=[
            "statut",
            "etat_pointage",
            "verrouillee",
            "motif_annulation",
            "version",
            "snapshot_payload",
            "updated_at",
        ]
    )
    return True


def lister_seances_syget_distantes(date_iso: Optional[str] = None) -> List[Dict[str, Any]]:
    """Séances SYGET (epdtinjs) reçues par le sens retour, badgeables.

    Retourne le dernier événement de chaque séance distante, hors séances
    dépubliées/annulées, et hors séances déjà portées par le registre local
    (celles-ci sont exposées par ``construire_payload_seance``). Le format suit
    le contrat Présences QR : ``seance_uuid``, ``programmation``, ``groupes``,
    ``enseignant``, ``salle``, ``attendus``.
    """
    evenements = SygetInboundEvent.objects.filter(seance_uuid__isnull=False).order_by("id")
    derniers: Dict[str, SygetInboundEvent] = {}
    for evt in evenements:
        derniers[str(evt.seance_uuid)] = evt

    locaux = {str(u) for u in SeancePublicationRegistry.objects.values_list("seance_uuid", flat=True)}

    seances: List[Dict[str, Any]] = []
    for cle_uuid, evt in derniers.items():
        if cle_uuid in locaux:
            continue
        if not _est_badgeable(evt.event_type):
            continue
        payload = dict(evt.payload or {})
        programmation = payload.get("programmation") or {}
        if date_iso and (programmation.get("date") or "") != date_iso:
            continue
        payload.update(
            {
                "source": payload.get("source") or "SYGET-INJS",
                "canal": evt.canal,
                "event_type": evt.event_type,
                "seance_uuid": cle_uuid,
                "version": evt.version,
                "statut": _statut_pour(evt.event_type),
                "etat_pointage": (
                    SeancePublicationRegistry.EtatPointage.CLOTUREE
                    if evt.event_type in TYPES_CLOTURE
                    else SeancePublicationRegistry.EtatPointage.AUCUN
                ),
            }
        )
        seances.append(payload)
    seances.sort(key=lambda p: ((p.get("programmation") or {}).get("date") or "", str(p.get("seance_uuid"))))
    return seances


# --------------------------------------------------------------------------- pull


def _transport_urllib(
    methode: str, url: str, entetes: Dict[str, str], corps: Optional[bytes] = None, delai: float = 30
) -> Tuple[int, Any, bytes]:
    """Transport HTTP par défaut (aucune redirection suivie)."""
    schema = urllib.parse.urlsplit(url).scheme.lower()
    if schema not in {"http", "https"}:
        raise SygetInboundError(
            "SCHEMA_REFUSE",
            f"Schéma d'URL refusé pour l'appel SYGET : {schema or '(absent)'} ; http ou https attendu.",
            http_status=400,
        )

    class _SansRedirection(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, hdrs, newurl):  # noqa: D102
            return None

    requete = urllib.request.Request(url, data=corps, headers=entetes, method=methode)
    opener = urllib.request.build_opener(_SansRedirection)
    try:
        with opener.open(requete, timeout=delai) as reponse:  # noqa: S310
            return reponse.status, reponse.headers, reponse.read()
    except urllib.error.HTTPError as exc:
        try:
            return exc.code, exc.headers, exc.read()
        finally:
            exc.close()


# Délai court pour les appels sortants déclenchés pendant un badgeage : SYGET ne
# doit jamais ralentir ni bloquer un scan Présences QR.
DELAI_APPEL_SORTANT = float(os.environ.get("SYGET_OUTBOUND_TIMEOUT", "8") or 8)


def _transport_sortant(
    methode: str, url: str, entetes: Dict[str, str], corps: Optional[bytes] = None
) -> Tuple[int, Any, bytes]:
    return _transport_urllib(methode, url, entetes, corps, delai=DELAI_APPEL_SORTANT)


def _cookies_depuis_entetes(entetes: Any) -> Dict[str, str]:
    """Extrait ``csrftoken``/``sessionid`` des en-têtes ``Set-Cookie``.

    Les cookies SYGET sont marqués ``Secure`` (iframe) : un jar Python ne les
    renverrait pas en HTTP local. On les relève donc explicitement pour les
    rejouer dans l'en-tête ``Cookie`` des écritures (acquittement).
    """
    bruts: List[str] = []
    if entetes is None:
        return {}
    recuperer = getattr(entetes, "get_all", None)
    if callable(recuperer):
        bruts = list(recuperer("Set-Cookie") or [])
    elif isinstance(entetes, dict):
        valeur = entetes.get("Set-Cookie") or entetes.get("set-cookie")
        if isinstance(valeur, (list, tuple)):
            bruts = list(valeur)
        elif valeur:
            bruts = [str(valeur)]
    cookies: Dict[str, str] = {}
    for brut in bruts:
        morceau = str(brut).split(";", 1)[0].strip()
        if "=" in morceau:
            nom, _, valeur = morceau.partition("=")
            nom = nom.strip()
            if nom.lower() in {"csrftoken", "sessionid"}:
                cookies[nom.lower()] = valeur.strip()
    return cookies


def _en_tete_cookie(cookies: Dict[str, str]) -> str:
    return "; ".join(f"{nom}={valeur}" for nom, valeur in sorted(cookies.items()))


def _signature_webhook(corps: bytes, secret: str) -> str:
    """Signature HMAC-SHA256 attendue par SYGET sur le corps octet pour octet."""
    return "sha256=" + hmac.new(secret.encode("utf-8"), corps, hashlib.sha256).hexdigest()


def signature_valide(corps: bytes, entete_signature: str, secret: str) -> bool:
    """Vérifie ``X-SYGET-Signature`` en temps constant."""
    if not secret or not entete_signature:
        return False
    algorithme, _, valeur = entete_signature.partition("=")
    if algorithme.strip().lower() != "sha256" or not valeur.strip():
        return False
    attendue = hmac.new(secret.encode("utf-8"), corps, hashlib.sha256).hexdigest()
    return hmac.compare_digest(attendue, valeur.strip().lower())


def _cible_syget(base_url: Optional[str] = None, utilisateur: Optional[str] = None) -> Tuple[str, str]:
    """Résout l'instance SYGET (epdtinjs) à appeler et l'utilisateur SSO."""
    base = (
        base_url
        or os.environ.get("SYGET_UPSTREAM_URL")
        or getattr(settings, "SYGET_UPSTREAM_URL", "")
        or "http://127.0.0.1:8001"
    ).rstrip("/")
    compte = utilisateur or os.environ.get("INJS_LMD_SSO_USERNAME", "").strip() or "admin"
    return base, compte


def tirer_evenements_syget(
    *,
    base_url: Optional[str] = None,
    utilisateur: Optional[str] = None,
    limite: int = 200,
    acquitter: bool = True,
    transport: Optional[TransportCallable] = None,
) -> Dict[str, Any]:
    """Consomme le flux d'événements SYGET (pull) et l'intègre dans INJS LMD.

    Le curseur est porté par ``SygetInboundEvent.source_event_id`` : aucun état
    externe à gérer. Chaque événement intégré (ou déjà connu) est acquitté côté
    SYGET pour ne pas être rejoué.
    """
    base, utilisateur = _cible_syget(base_url, utilisateur)
    envoyer = transport or _transport_urllib

    curseur = SygetInboundEvent.objects.exclude(source_event_id__isnull=True).aggregate(
        maximum=Max("source_event_id")
    )["maximum"]
    params = {"non_consommes": "1"}
    if curseur:
        params["apres"] = str(curseur)
    url = f"{base}{CHEMIN_EVENEMENTS}?{urllib.parse.urlencode(params)}"

    entetes_lecture = {
        "Accept": "application/json",
        "X-INJS-LMD-USER": utilisateur,
    }
    statut, entetes, corps = envoyer("GET", url, entetes_lecture, None)
    if statut != 200:
        return {
            "mode": "pull",
            "erreur": f"Flux SYGET indisponible (HTTP {statut}).",
            "lus": 0,
            "integres": 0,
            "doublons": 0,
            "echecs": 0,
            "acquittes": 0,
            "curseur": curseur or 0,
        }
    try:
        donnees = json.loads((corps or b"{}").decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return {
            "mode": "pull",
            "erreur": "Réponse SYGET non JSON.",
            "lus": 0,
            "integres": 0,
            "doublons": 0,
            "echecs": 0,
            "acquittes": 0,
            "curseur": curseur or 0,
        }

    # SYGET plafonne sa page à 300 événements ; `limite` borne le traitement local.
    recus = donnees.get("evenements") or []
    evenements: Iterable[Dict[str, Any]] = recus[: max(1, int(limite))] if limite else recus
    bilan = {
        "mode": "pull",
        "erreur": "",
        "lus": 0,
        "integres": 0,
        "doublons": 0,
        "echecs": 0,
        "acquittes": 0,
        "curseur": curseur or 0,
    }
    if donnees.get("barriere_quarantaine"):
        bilan["erreur"] = "Flux SYGET suspendu : quarantaine outbox en amont."
        return bilan

    cookies = _cookies_depuis_entetes(entetes)
    for evt in evenements:
        if not isinstance(evt, dict):
            bilan["echecs"] += 1
            continue
        bilan["lus"] += 1
        identifiant_source = evt.get("id")
        try:
            resultat = ingester_evenement_syget(
                event_type=evt.get("event_type") or "",
                payload=evt.get("payload") or {},
                idempotency_key=evt.get("idempotency_key") or "",
                canal=SygetInboundEvent.Canal.PULL,
                event_uuid=evt.get("event_uuid"),
                source_event_id=identifiant_source if isinstance(identifiant_source, int) else None,
            )
        except SygetInboundError as exc:
            bilan["echecs"] += 1
            logger.warning("SYGET pull : événement refusé (%s) — %s", exc.code, exc.message)
            continue
        if resultat.get("doublon"):
            bilan["doublons"] += 1
        else:
            bilan["integres"] += 1
        if isinstance(identifiant_source, int) and identifiant_source > bilan["curseur"]:
            bilan["curseur"] = identifiant_source
        if acquitter and identifiant_source is not None:
            if _acquitter_evenement(
                envoyer=envoyer,
                base=base,
                utilisateur=utilisateur,
                event_id=identifiant_source,
                cookies=cookies,
            ):
                bilan["acquittes"] += 1
            else:
                logger.warning(
                    "SYGET pull : acquittement impossible pour l'événement %s (sera relu).",
                    identifiant_source,
                )
    return bilan


def _acquitter_evenement(
    *,
    envoyer: TransportCallable,
    base: str,
    utilisateur: str,
    event_id: int,
    cookies: Dict[str, str],
) -> bool:
    """Acquitte un événement pull côté SYGET (écriture protégée par CSRF)."""
    url = f"{base}{CHEMIN_ACQUITTEMENT.format(event_id=event_id)}"
    if "csrftoken" not in cookies:
        # Le flux API ne pose pas toujours le jeton : on ouvre une session sur
        # une page HTML (qui porte {% csrf_token %}) pour le récupérer.
        try:
            _, entetes_session, _ = envoyer(
                "GET",
                f"{base}{CHEMIN_SESSION}",
                {"X-INJS-LMD-USER": utilisateur},
                None,
            )
            cookies.update(_cookies_depuis_entetes(entetes_session))
        except Exception:  # noqa: BLE001 — l'acquittement reste optionnel
            logger.debug("SYGET pull : session CSRF indisponible", exc_info=True)

    entetes = {
        "Content-Type": "application/json",
        "X-INJS-LMD-USER": utilisateur,
        "Origin": base,
        "Referer": url,
    }
    if cookies:
        entetes["Cookie"] = _en_tete_cookie(cookies)
    if cookies.get("csrftoken"):
        entetes["X-CSRFToken"] = cookies["csrftoken"]
    try:
        statut, _, _ = envoyer("POST", url, entetes, b"{}")
    except Exception:  # noqa: BLE001 — ne jamais casser la consommation du flux
        logger.debug("SYGET pull : échec de transport sur l'acquittement", exc_info=True)
        return False
    return 200 <= statut < 300


# ----------------------------------------------------------------- sens aller HTTP

CHEMIN_NOTIFIER_POINTAGE = "/api/interop/seances/{seance_uuid}/notifier-pointage/"


def notifier_pointage_vers_syget(
    seance_uuid: Any,
    etat_pointage: str,
    nb_pointages: int = 0,
    *,
    base_url: Optional[str] = None,
    utilisateur: Optional[str] = None,
    transport: Optional[TransportCallable] = None,
) -> Dict[str, Any]:
    """Notifie l'application SYGET (epdtinjs) d'un pointage saisi dans INJS LMD.

    Contrat cible : ``POST /api/interop/seances/<uuid>/notifier-pointage/`` avec
    ``{"etat_pointage": …, "nb_pointages": …}`` — SYGET verrouille alors la
    séance (``OUVERTE_EN_COURS``, ``DEJA_POINTEE``, ``CLOTUREE``).

    **Best-effort** : aucune exception ne remonte (le badgeage Présences QR ne
    doit jamais être bloqué par SYGET) ; le résultat porte ``ok`` et, le cas
    échéant, ``statut_http`` / ``detail``.
    """
    uuid_texte = str(seance_uuid or "").strip()
    if not uuid_texte:
        return {"ok": False, "detail": "Séance SYGET inconnue (uuid absent)."}

    base, compte = _cible_syget(base_url, utilisateur)
    envoyer = transport or _transport_sortant
    url = f"{base}{CHEMIN_NOTIFIER_POINTAGE.format(seance_uuid=uuid_texte)}"

    # Écriture protégée par CSRF côté SYGET : ouvrir une session pour obtenir le
    # jeton (les cookies sont Secure, donc relevés à la main puis rejoués).
    cookies: Dict[str, str] = {}
    try:
        _, entetes_session, _ = envoyer("GET", f"{base}{CHEMIN_SESSION}", {"X-INJS-LMD-USER": compte}, None)
        cookies = _cookies_depuis_entetes(entetes_session)
    except Exception:  # noqa: BLE001 — best-effort
        logger.debug("SYGET sortant : session CSRF indisponible", exc_info=True)

    corps = json.dumps(
        {"etat_pointage": str(etat_pointage or "").strip().upper(), "nb_pointages": int(nb_pointages or 0)},
        ensure_ascii=False,
    ).encode("utf-8")
    entetes = {
        "Content-Type": "application/json",
        "X-INJS-LMD-USER": compte,
        "Origin": base,
        "Referer": url,
    }
    if cookies:
        entetes["Cookie"] = _en_tete_cookie(cookies)
    if cookies.get("csrftoken"):
        entetes["X-CSRFToken"] = cookies["csrftoken"]

    try:
        statut, _, reponse = envoyer("POST", url, entetes, corps)
    except Exception as exc:  # noqa: BLE001 — best-effort
        logger.warning("SYGET sortant : notification impossible pour %s (%s)", uuid_texte, type(exc).__name__)
        return {"ok": False, "seance_uuid": uuid_texte, "detail": f"SYGET injoignable ({type(exc).__name__})."}

    detail = ""
    try:
        detail = json.loads((reponse or b"{}").decode("utf-8")).get("detail", "")
    except (UnicodeDecodeError, ValueError, AttributeError):
        detail = ""
    ok = 200 <= statut < 300
    if not ok:
        logger.warning(
            "SYGET sortant : notification refusée pour %s (HTTP %s) %s", uuid_texte, statut, detail
        )
    return {
        "ok": ok,
        "seance_uuid": uuid_texte,
        "etat_pointage": str(etat_pointage or "").strip().upper(),
        "nb_pointages": int(nb_pointages or 0),
        "statut_http": statut,
        "detail": detail,
    }

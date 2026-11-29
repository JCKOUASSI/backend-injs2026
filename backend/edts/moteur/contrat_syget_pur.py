"""Validation pure de l'enveloppe des événements SYGET, sans effet métier.

Ce module n'importe ni Django, ni configuration, ni client réseau. Vérifier une
signature établit seulement l'intégrité des octets avec une clé partagée ; cela
n'atteste ni l'identité d'un étudiant, ni son inscription, ni un droit de scan.
"""
from collections.abc import Mapping
import hashlib
import hmac
import json
import math
import re
from uuid import UUID


TYPES_EVENEMENT = frozenset({
    "SEANCE_PUBLIEE",
    "SEANCE_MODIFIEE",
    "SEANCE_DEPUBLIEE",
    "SEANCE_ANNULEE",
    "SEANCE_REPROGRAMMEE",
    "SEANCE_CLOTUREE",
})
_PREFIXE_SIGNATURE = "sha256="
_HEX_SHA256 = re.compile(r"[0-9a-fA-F]{64}\Z")
_MAX_CORPS_OCTETS = 256 * 1024
_MAX_PROFONDEUR_JSON = 64


class ContratSygetInvalide(ValueError):
    """Enveloppe ou authentification hors du contrat minimal attendu."""


def _objet_sans_doublons(paires):
    resultat = {}
    for cle, valeur in paires:
        if cle in resultat:
            raise ContratSygetInvalide("Clé JSON dupliquée.")
        resultat[cle] = valeur
    return resultat


def _constante_non_finie(valeur):
    raise ContratSygetInvalide("Constante numérique non finie interdite.")


def _nombre_flottant_fini(texte):
    valeur = float(texte)
    if not math.isfinite(valeur):
        raise ContratSygetInvalide("Nombre flottant non fini interdit.")
    return valeur


def _verifier_profondeur_json(texte):
    profondeur = 0
    dans_chaine = False
    echappe = False
    for caractere in texte:
        if dans_chaine:
            if echappe:
                echappe = False
            elif caractere == "\\":
                echappe = True
            elif caractere == '"':
                dans_chaine = False
        elif caractere == '"':
            dans_chaine = True
        elif caractere in "[{":
            profondeur += 1
            if profondeur > _MAX_PROFONDEUR_JSON:
                raise ContratSygetInvalide("Profondeur JSON maximale dépassée.")
        elif caractere in "]}":
            profondeur -= 1


def _entetes_insensibles_casse(entetes):
    if not isinstance(entetes, Mapping):
        raise ContratSygetInvalide("En-têtes invalides.")
    normalises = {}
    for nom, valeur in entetes.items():
        if not isinstance(nom, str) or not isinstance(valeur, str):
            raise ContratSygetInvalide("En-tête invalide.")
        cle = nom.casefold()
        if cle in normalises:
            raise ContratSygetInvalide("En-têtes ambigus.")
        normalises[cle] = valeur
    return normalises


def _signature_attendue(corps, secret):
    if isinstance(secret, str):
        secret = secret.encode("utf-8")
    if not isinstance(secret, bytes) or not secret:
        raise ContratSygetInvalide("Clé de vérification invalide.")
    return hmac.new(secret, corps, hashlib.sha256).hexdigest()


def verifier_et_parser_corps(corps, entetes, secret):
    """Vérifie HMAC-SHA256 sur les octets bruts, puis valide l'enveloppe JSON.

    Le dictionnaire JSON est renvoyé tel quel : les champs facultatifs ne sont
    ni complétés ni interprétés comme des identités ou des autorisations.
    """
    if not isinstance(corps, bytes):
        raise ContratSygetInvalide("Le corps doit être fourni en octets.")
    if len(corps) > _MAX_CORPS_OCTETS:
        raise ContratSygetInvalide("Taille maximale du corps dépassée.")
    normalises = _entetes_insensibles_casse(entetes)
    signature = normalises.get("x-syget-signature")
    if (not isinstance(signature, str)
            or not signature.startswith(_PREFIXE_SIGNATURE)
            or not _HEX_SHA256.fullmatch(signature[len(_PREFIXE_SIGNATURE):])):
        raise ContratSygetInvalide("Signature absente ou mal formée.")
    attendue = _signature_attendue(corps, secret)
    if not hmac.compare_digest(signature[len(_PREFIXE_SIGNATURE):].lower(), attendue):
        raise ContratSygetInvalide("Signature invalide.")

    try:
        texte = corps.decode("utf-8", errors="strict")
        _verifier_profondeur_json(texte)
        charge = json.loads(
            texte,
            object_pairs_hook=_objet_sans_doublons,
            parse_constant=_constante_non_finie,
            parse_float=_nombre_flottant_fini,
        )
    except (UnicodeDecodeError, ValueError, RecursionError) as exc:
        raise ContratSygetInvalide("Corps UTF-8/JSON invalide.") from exc
    if not isinstance(charge, dict):
        raise ContratSygetInvalide("L'événement JSON doit être un objet.")

    if charge.get("source") != "SYGET-INJS":
        raise ContratSygetInvalide("Source d'événement inconnue.")

    identifiant = charge.get("seance_uuid")
    if not isinstance(identifiant, str):
        raise ContratSygetInvalide("UUID de séance invalide.")
    try:
        uuid_parse = UUID(identifiant)
    except (ValueError, AttributeError, TypeError) as exc:
        raise ContratSygetInvalide("UUID de séance invalide.") from exc
    # Forme canonique imposée : minuscules et tirets, exactement UUID.__str__.
    if str(uuid_parse) != identifiant:
        raise ContratSygetInvalide("UUID de séance non canonique.")

    version = charge.get("version")
    if type(version) is not int or version < 1:
        raise ContratSygetInvalide("Version de séance invalide.")

    type_evenement = charge.get("event_type")
    if not isinstance(type_evenement, str) or type_evenement not in TYPES_EVENEMENT:
        raise ContratSygetInvalide("Type d'événement inconnu.")

    cle_attendue = f"syget:{identifiant}:v{version}:{type_evenement}"
    if charge.get("idempotency_key") != cle_attendue:
        raise ContratSygetInvalide("Clé d'idempotence du corps incohérente.")
    if normalises.get("x-idempotency-key") != cle_attendue:
        raise ContratSygetInvalide("En-tête d'idempotence incohérent.")
    if normalises.get("x-syget-event-type") != type_evenement:
        raise ContratSygetInvalide("En-tête de type d'événement incohérent.")

    return charge

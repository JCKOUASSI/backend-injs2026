"""Lot C — API « présence par QR, séance LMD » (automatique + émargement manuel).

Modèle fonctionnel MODULE 08 appliqué aux séances d'EDT (``edts.AffectationCreneau``) :

- `GET  /api/presences/seances-edt/du-jour/?date=JJJJ-MM-JJ` — séances du jour ;
- `GET  /api/presences/seances-edt/<affectation>/qr/?date=` — état du QR ;
- `POST /api/presences/seances-edt/<affectation>/qr/?date=` — générer/rafraîchir ;
- `POST /api/presences/seances-edt/scan/` {token_qr, device_id} — badge auto
  (anti-fraude : identité déduite du compte, groupe contrôlé, 1 E + 1 S) ;
- `GET  /api/presences/seances-edt/<affectation>/presences/?date=` — liste nominative ;
- `POST /api/presences/seances-edt/<affectation>/emargement/?date=` {entries, motif}
  — cases de l'enseignant / administratif habilité ; motif obligatoire pour
  corriger un badge existant (forçage contrôlé) ;
- `POST /api/presences/seances-edt/<affectation>/autoclore/?date=` — clôture auto.

Gating : classes legacy étendues (jamais restreintes) + codes CURP du catalogue
(`presences.qr.generer`, `presences.emargement.*`, `presences.seance_emargement.*`)
branchés en pilote, moteur en observation (règle du LOT 5).
"""
from datetime import date as _date_cls
from uuid import UUID

from rest_framework import status
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from authentication.throttles import ScanRateThrottle
from edts.models import AffectationCreneau
from habilitations.permissions import ExigePermission

from . import seances_edt_services as service
from . import seances_supervision as supervision
from .models import Pointage
from .views import _require_mobile_device_id, _resolve_authenticated_personne


def _notifier_syget(affectation, etat_pointage, date):
    """Pont SYGET↔Présences QR (best-effort) : propage l'état de pointage.

    Ne fait rien pour les séances legacy (non miroir SYGET) et ne lève jamais
    d'exception : le badgeage Présences QR reste prioritaire.
    """
    try:
        from syget.presences_bridge import notifier_pointage_depuis_affectation

        nb = Pointage.objects.filter(seance_edt=affectation, date_journee=date).count()
        notifier_pointage_depuis_affectation(affectation, etat_pointage, nb)
    except Exception:  # noqa: BLE001 — pont best-effort, jamais bloquant
        pass


def _date(request):
    brut = (request.query_params.get('date') or '').strip()
    if not brut:
        from django.utils import timezone
        return timezone.localdate(), None
    try:
        annee, mois, jour = (int(x) for x in brut.split('-'))
        return _date_cls(annee, mois, jour), None
    except (TypeError, ValueError):
        return None, {'detail': 'Paramètre « date » invalide (JJJJ-MM-JJ attendu).'}


def _affectation_ou_404(pk):
    return AffectationCreneau.objects.select_related(
        'creneau_template', 'emploi_du_temps', 'emploi_du_temps__annee_academique',
        'groupe', 'formation').filter(pk=pk).first()


def _erreur(serviceErreur):
    return Response({'code': serviceErreur.code, 'detail': serviceErreur.detail},
                    status=serviceErreur.status_code)


def _entier(request, nom):
    """Entier optionnel : absent → ``None`` (filtre non appliqué, jamais 0)."""
    brut = (request.query_params.get(nom) or '').strip()
    if not brut:
        return None
    try:
        return int(brut)
    except (TypeError, ValueError):
        return None


def _parse_date_param(request, nom):
    brut = (request.query_params.get(nom) or '').strip()
    if not brut:
        return None, None
    try:
        annee, mois, jour = (int(x) for x in brut.split('-'))
        return _date_cls(annee, mois, jour), None
    except (TypeError, ValueError):
        return None, {'detail': f'Paramètre « {nom} » invalide (JJJJ-MM-JJ attendu).'}




# ── Contrats OpenAPI (séances EDT : supervision, QR, émargement) ─────


class SeanceEdtDetailErreurSerializer(serializers.Serializer):
    detail = serializers.CharField()


class SeanceEdtCodeErreurSerializer(serializers.Serializer):
    code = serializers.CharField()
    detail = serializers.CharField()


class QrSeanceReponseSerializer(serializers.Serializer):
    actif = serializers.BooleanField()
    token = serializers.CharField(allow_null=True)
    expire_a = serializers.CharField(allow_null=True)
    ouvre_a = serializers.CharField(required=False)
    url_badgeage = serializers.CharField(required=False)


class EmargementSeanceReponseSerializer(serializers.Serializer):
    detail = serializers.CharField()
    journal = serializers.JSONField()


class EmargementUnitaireReponseSerializer(serializers.Serializer):
    detail = serializers.CharField()
    participant = serializers.JSONField()
    statut = serializers.CharField()
    pointage_id = serializers.IntegerField(allow_null=True)


@extend_schema(responses={200: OpenApiTypes.OBJECT, 400: OpenApiTypes.OBJECT})
@api_view(['GET'])
@permission_classes([IsAuthenticated, ExigePermission.pour('presences.emargement.consulter')])
def historique_api(request):
    """Registre historique des présences LMD (lecture seule).

    `GET /api/presences/seances-edt/historique/?date_debut=&date_fin=
    &type=&mode=&nom=&groupe=&seance_id=&limite=` — filtres appliqués
    côté serveur sur les pointages rattachés aux séances des EDT
    publiés. Aucune coordonnée GPS brute n'est restituée.

    Chargement explicite (additif) : `limite` seul (sans `date_debut`)
    charge les `limite` derniers pointages jusqu'à `date_fin`
    (plafond 500 ; l'écran du registre demande 200).
    """
    from . import seances_supervision
    date_debut, err = _parse_date_param(request, 'date_debut')
    if err:
        return Response(err, status=status.HTTP_400_BAD_REQUEST)
    date_fin, err = _parse_date_param(request, 'date_fin')
    if err:
        return Response(err, status=status.HTTP_400_BAD_REQUEST)
    limite = _entier(request, 'limite')
    return Response(seances_supervision.historique_presences(
        request.user,
        date_debut=date_debut, date_fin=date_fin,
        limite=limite or 500,
        borne_debut=not (limite and date_debut is None),
        type_participant=(request.query_params.get('type') or '').strip().upper() or None,
        mode=(request.query_params.get('mode') or '').strip().upper() or None,
        nom=(request.query_params.get('nom') or '').strip() or None,
        groupe=(request.query_params.get('groupe') or '').strip() or None,
        seance_id=_entier(request, 'seance_id'),
    ))


@extend_schema(responses={200: OpenApiTypes.OBJECT, 400: OpenApiTypes.OBJECT})
@api_view(['GET'])
@permission_classes([IsAuthenticated, ExigePermission.pour('presences.emargement.consulter')])
def supervision_api(request):
    """Séances d'une journée + suivi de leurs présences (bloc « Séances en direct »).

    `GET /api/presences/seances-edt/supervision/?date=&statut=&formation_id=&groupe_id=&enseignant_id=`

    Mode **chargement explicite** (additif) : dès que `limite` est
    fourni (`&limite=200&horizon=120`), la réponse charge les séances
    les plus proches de `date` (jours candidats explorés par proximité
    dans l'horizon, plafond `limite`), avec un bloc `periode`
    décrivant la fenêtre réellement explorée. Sans `limite`, le
    comportement historique (une journée) est strictement inchangé.

    Vue **consultative** : statut de séance dérivé des horaires planifiés,
    contexte LMD par clés étrangères, présences réellement rattachées
    (``Pointage.seance_edt``). Aucune écriture, aucun badgeage, aucun QR
    généré, aucune clôture : ouvrir, filtrer ou rafraîchir le dashboard est
    sans effet de bord.
    """
    jour, err = _date(request)
    if err:
        return Response(err, status=status.HTTP_400_BAD_REQUEST)
    statut = (request.query_params.get('statut') or '').strip().upper() or None
    if statut and statut not in supervision.STATUTS_SEANCE:
        return Response(
            {'detail': 'Statut inconnu. Valeurs acceptées : '
                       + ', '.join(supervision.STATUTS_SEANCE) + '.'},
            status=status.HTTP_400_BAD_REQUEST)
    filtres = {
        'statut': statut,
        'formation_id': _entier(request, 'formation_id'),
        'groupe_id': _entier(request, 'groupe_id'),
        'enseignant_id': _entier(request, 'enseignant_id'),
    }
    if (request.query_params.get('limite') or '').strip():
        return Response(supervision.supervision_seances_plage(
            request.user, jour,
            horizon=_entier(request, 'horizon') or 120,
            limite=_entier(request, 'limite') or 200,
            **filtres,
        ))
    return Response(supervision.supervision_seances(request.user, jour, **filtres))


@extend_schema(responses={200: OpenApiTypes.OBJECT, 400: OpenApiTypes.OBJECT})
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def seances_du_jour(request):
    date, err = _date(request)
    if err:
        return Response(err, status=400)
    return Response(service.seances_du_jour(request.user, date))


@extend_schema(responses={200: OpenApiTypes.OBJECT, 400: OpenApiTypes.OBJECT})
@api_view(['GET'])
@permission_classes([IsAuthenticated, ExigePermission.pour('presences.emargement.consulter')])
def syget_publiees_api(request):
    """Séances SYGET publiées consommables par Présences QR (lecture seule).

    `GET /api/presences/seances-edt/syget-publiees/?date=JJJJ-MM-JJ` —
    expose le pont SYGET↔Présences QR : les séances publiées dans SYGET
    (registre ``SeancePublicationRegistry``) que le hub Présences QR peut
    badger. Sans ``date``, toutes les séances publiées (plafond 500).
    """
    from syget.presences_bridge import lister_seances_publiees_pour_presences

    brut = (request.query_params.get('date') or '').strip()
    if brut:
        try:
            annee, mois, jour = (int(x) for x in brut.split('-'))
            _date_cls(annee, mois, jour)
        except (TypeError, ValueError):
            return Response({'detail': 'Paramètre « date » invalide (JJJJ-MM-JJ attendu).'},
                            status=400)
    seances = lister_seances_publiees_pour_presences(brut or None)
    return Response({'count': len(seances), 'seances': seances})


@extend_schema(request=None, responses={200: QrSeanceReponseSerializer, 400: SeanceEdtDetailErreurSerializer, 403: SeanceEdtDetailErreurSerializer, 404: SeanceEdtDetailErreurSerializer})
@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated, ExigePermission.pour('presences.qr.generer')])
def qr_seance(request, pk):
    affectation = _affectation_ou_404(pk)
    if affectation is None:
        return Response({'detail': 'Séance introuvable.'}, status=404)
    date, err = _date(request)
    if err:
        return Response(err, status=400)
    if not service.est_seance_du_jour(affectation, date):
        return Response({'detail': 'Aucune séance planifiée ce jour pour ce créneau.'}, status=400)
    # Le GET restitue le secret actif : il exige la même garde objet que le
    # POST, même si l'appelant dispose de la permission QR globale.
    if not service.peut_gerer_seance(request.user, affectation):
        return Response({'detail': 'Seul l’enseignant de la séance (ou un compte habilité) '
                                   'peut ouvrir le QR.'}, status=403)
    if request.method == 'GET':
        jeton = service.jeton_actif(affectation, date)
        if jeton is None:
            return Response({'actif': False, 'token': None, 'expire_a': None})
        return Response({'actif': True, 'token': str(jeton.token),
                         'expire_a': jeton.expire_at.isoformat()})
    jeton = service.generer_jeton(request, affectation, date)
    debut, _ = service.horodatages(affectation, date)
    return Response({
        'actif': True,
        'token': str(jeton.token),
        'expire_a': jeton.expire_at.isoformat(),
        'ouvre_a': debut.isoformat(),
        'url_badgeage': f'/presences/scan-edt?token={jeton.token}',
    }, status=201)


@extend_schema(request=OpenApiTypes.OBJECT, responses={200: OpenApiTypes.OBJECT, 400: SeanceEdtCodeErreurSerializer, 403: SeanceEdtCodeErreurSerializer})
@api_view(['POST'])
@throttle_classes([ScanRateThrottle])
@permission_classes([IsAuthenticated])
def scan_seance(request):
    """Scan du QR de séance LMD par le mobile de l'auditeur (ou de l'enseignant).

    Sont acceptés : l'auditeur inscrit au groupe de la séance, ainsi que
    l'enseignant / l'encadrant **désigné sur le créneau** (affectation
    planifiée ou affectation pédagogique) — jamais un rapprochement par nom.
    """
    from uuid import UUID as _UUID

    token = (request.data.get('token_qr') or '').strip()
    if not token:
        return Response({'detail': '« token_qr » requis.'}, status=400)
    try:
        token = _UUID(token)
    except ValueError:
        return Response({'code': 'INVALID_TOKEN', 'detail': 'QR code invalide.'}, status=400)
    if getattr(request.user, 'must_change_password', False):
        return Response({'code': 'PASSWORD_CHANGE_REQUIRED',
                         'detail': 'Changez votre mot de passe avant de badger.'}, status=403)
    device_id = (request.data.get('device_id') or '').strip()
    personne, type_str, erreur = _resolve_authenticated_personne(request.user)
    if erreur is not None:
        return erreur
    device_err = _require_mobile_device_id(type_str, device_id)
    if device_err is not None:
        return device_err

    jeton, erreur = service.resoudre_jeton_lmd(token)
    if erreur is not None:
        return Response(service.normaliser_erreur(erreur), status=400)

    affectation = jeton.seance_edt
    from django.utils import timezone
    date = timezone.localdate()
    if not service.est_seance_du_jour(affectation, date):
        return Response(service.normaliser_erreur(
            {'code': 'HORS_SEANCE',
             'detail': 'Ce créneau n’a pas séance aujourd’hui.'}), status=400)

    autorise, code, detail, statut_http = service.autorisation_badgeage(
        request.user, personne, type_str, affectation)
    if not autorise:
        return Response(
            service.normaliser_erreur({'code': code, 'detail': detail},
                                      type_personne=type_str),
            status=statut_http or 403)

    coords = {}
    for cle, champ in (('latitude', 'last_latitude'), ('longitude', 'last_longitude'),
                       ('accuracy_m', 'last_accuracy_m'), ('battery_level', 'last_battery_level'),
                       ('is_charging', 'last_is_charging')):
        if cle in (request.data or {}):
            coords[champ] = request.data.get(cle)

    action, pointage, erreur = service.badger_scan(
        request, personne=personne, affectation=affectation, date=date,
        device_id=device_id, coords=coords or None, type_personne=type_str,
        jeton=jeton)
    if erreur:
        return Response(service.normaliser_erreur(
            erreur, type_personne=type_str), status=400)
    # Pont SYGET↔Présences QR : la séance miroir SYGET passe en cours.
    _notifier_syget(affectation, 'OUVERTE_EN_COURS', date)
    return Response({
        'action': action,
        'canal': 'EDT_LMD',
        'mode': Pointage.Mode.QR_AUTOMATIQUE,
        'type_sortie': pointage.type_sortie,
        'type_personne': type_str,
        'seance': {'id': affectation.pk,
                   'libelle': affectation.intitule or str(affectation.creneau_template),
                   'date': date.isoformat()},
        'statut_assiduite': pointage.statut_assiduite,
        'pointage_id': pointage.pk,
    }, status=status.HTTP_201_CREATED if action == 'ENTREE' else status.HTTP_200_OK)


@extend_schema(responses={200: OpenApiTypes.OBJECT, 404: SeanceEdtDetailErreurSerializer})
@api_view(['GET'])
@permission_classes([IsAuthenticated, ExigePermission.pour('presences.emargement.consulter')])
def presences_seance(request, pk):
    """Liste nominative de la séance avec états (pour les « cases » de l'écran)."""
    affectation = _affectation_ou_404(pk)
    if affectation is None:
        return Response({'detail': 'Séance introuvable.'}, status=404)
    if not service.peut_gerer_seance(request.user, affectation):
        return Response({'detail': 'Accès réservé à l’enseignant de la séance et aux '
                                   'comptes habilités.'}, status=403)
    date, err = _date(request)
    if err:
        return Response(err, status=400)
    pointages = service.pointages_du_jour(affectation, date)
    lignes = []
    membres = list(service.membres_groupe(affectation))
    for membre in membres:
        pointage = pointages.get(membre.pk)
        lignes.append({
            'participant': membre.pk,
            'matricule': getattr(membre, 'matricule', '') or getattr(membre, 'numero', ''),
            'nom': f'{membre.nom} {membre.prenom or ""}'.strip(),
            'badge_entree': pointage.timestamp_entree.isoformat() if pointage else None,
            'badge_sortie': (pointage.timestamp_sortie.isoformat()
                             if pointage and pointage.timestamp_sortie else None),
            'statut_badgeage': pointage.statut if pointage else None,
            'statut': pointage.statut_assiduite if pointage else None,
            'pointage_id': pointage.pk if pointage else None,
            # Canal du badgeage : MANUEL identifiable sans ambiguïté
            # (mode explicite ; device_id pour l'historique antérieur).
            'mode': (pointage.mode if pointage else None),
            'motif_manuel': (pointage.motif_manuel if pointage else ''),
            'type_sortie': (pointage.type_sortie if pointage else None),
        })
    effectif = len(lignes)
    presents = sum(1 for l in lignes if l['statut'] in (Pointage.StatutAssiduite.PRESENT,
                                                        Pointage.StatutAssiduite.RETARD))
    retards = sum(1 for l in lignes if l['statut'] == Pointage.StatutAssiduite.RETARD)
    absents = sum(1 for l in lignes if l['statut'] in (
        Pointage.StatutAssiduite.ABSENT, Pointage.StatutAssiduite.ABSENCE_JUSTIFIEE,
        Pointage.StatutAssiduite.EXCUSE))
    # Anomalies et gestes manuels : lus sur les pointages (jamais déduits).
    presences_manuelles = sum(1 for p in pointages.values()
                              if p.mode == Pointage.Mode.MANUEL
                              or p.device_id == 'EMARGEMENT_MANUEL')
    anomalies_gps = sum(1 for p in pointages.values()
                        if (p.outside_geofence_count or 0) > 0)
    sorties_automatiques = sum(1 for p in pointages.values()
                               if p.statut == Pointage.Statut.SORTIE_AUTO)
    absents_non_badges = sum(1 for p in pointages.values()
                             if p.statut == Pointage.Statut.ABSENT_NON_BADGE)
    return Response({
        'seance': {'id': affectation.pk, 'date': date.isoformat(),
                   'groupe_libelle': (getattr(affectation.groupe, 'nom', '')
                                      or getattr(affectation.groupe, 'libelle', ''))
                   if affectation.groupe_id else '',
                   'intitule': affectation.intitule or str(affectation.creneau_template)},
        'effectif': effectif,
        'attendus': effectif,
        'presents': presents,
        'retards': retards,
        'absents': absents,
        'non_pointes': max(0, effectif - len(pointages)),
        'presences_manuelles': presences_manuelles,
        'anomalies_gps': anomalies_gps,
        'sorties_automatiques': sorties_automatiques,
        'absents_non_badges': absents_non_badges,
        'lignes': lignes,
    })


@extend_schema(request=OpenApiTypes.OBJECT, responses={201: EmargementSeanceReponseSerializer, 400: OpenApiTypes.OBJECT, 404: SeanceEdtDetailErreurSerializer})
@api_view(['POST'])
@permission_classes([IsAuthenticated, ExigePermission.pour('presences.emargement.saisir')])
def emargement_seance(request, pk):
    """Émargement manuel de masse (badger tout le monde, puis exceptions)."""
    affectation = _affectation_ou_404(pk)
    if affectation is None:
        return Response({'detail': 'Séance introuvable.'}, status=404)
    if not service.peut_gerer_seance(request.user, affectation):
        return Response({'detail': 'Seuls l’enseignant de la séance, le secrétariat et la '
                                   'direction émargent.'}, status=403)
    date, err = _date(request)
    if err:
        return Response(err, status=400)
    if not service.est_seance_du_jour(affectation, date):
        return Response({'detail': 'Aucune séance planifiée ce jour pour ce créneau.'}, status=400)
    entries = request.data.get('entries')
    if not isinstance(entries, list) or not entries:
        return Response({'detail': '« entries » : liste non vide attendue '
                                   '([{participant, statut, motif?}]).'}, status=400)
    motif_global = (request.data.get('motif') or '').strip()
    try:
        journal = service.emarger(request, affectation, date, entries, motif_global=motif_global)
    except service.ErreurEmargement as exc:
        return _erreur(exc)
    # Pont SYGET↔Présences QR : l'émargement verrouille la séance SYGET.
    _notifier_syget(affectation, 'DEJA_POINTEE', date)
    return Response({'detail': f'{len(journal)} ligne(s) d’émargement enregistrée(s).',
                     'journal': journal}, status=201)


@extend_schema(request=OpenApiTypes.OBJECT, responses={200: EmargementUnitaireReponseSerializer, 400: OpenApiTypes.OBJECT, 404: SeanceEdtDetailErreurSerializer})
@api_view(['POST'])
@permission_classes([IsAuthenticated, ExigePermission.pour('presences.emargement.saisir')])
def emargement_unitaire(request, pk):
    """Badgeage manuel **unitaire** : un participant, un motif catalogué.

    `POST /api/presences/seances-edt/<pk>/emargement/unitaire/?date=`
    `{participant, statut?, motif, commentaire?}` — le motif est
    obligatoire (catalogue `MOTIFS_EMARGEMENT_MANUEL`) et le motif AUTRE
    exige un commentaire. Même RBAC et même garde que l'émargement de
    masse ; la réponse expose `mode: MANUEL` pour que la présence soit
    identifiable sans ambiguïté.
    """
    affectation = _affectation_ou_404(pk)
    if affectation is None:
        return Response({'detail': 'Séance introuvable.'}, status=404)
    if not service.peut_gerer_seance(request.user, affectation):
        return Response({'detail': 'Seuls l’enseignant de la séance, le secrétariat et la '
                                   'direction émargent.'}, status=403)
    date, err = _date(request)
    if err:
        return Response(err, status=400)
    if not service.est_seance_du_jour(affectation, date):
        return Response({'detail': 'Aucune séance planifiée ce jour pour ce créneau.'}, status=400)
    participant_id = request.data.get('participant')
    if participant_id in (None, ''):
        return Response({'detail': '« participant » requis.'}, status=400)
    try:
        ligne = service.emarger_unitaire(
            request, affectation, date, participant_id,
            statut=(request.data.get('statut') or 'PRESENT'),
            motif=request.data.get('motif') or '',
            commentaire=request.data.get('commentaire') or '',
        )
    except service.ErreurEmargement as exc:
        return _erreur(exc)
    return Response({
        'detail': 'Badgeage manuel enregistré.',
        'participant': ligne['participant'],
        'statut': ligne['statut'],
        'pointage_id': ligne['pointage_id'],
        'corrige': ligne['corrige'],
        'mode': Pointage.Mode.MANUEL,
        'motif': (request.data.get('motif') or '').strip().upper(),
    }, status=201)


@extend_schema(request=None, responses={200: OpenApiTypes.OBJECT, 400: OpenApiTypes.OBJECT, 404: SeanceEdtDetailErreurSerializer})
@api_view(['POST'])
@permission_classes([IsAuthenticated, ExigePermission.pour('presences.seance_emargement.cloturer')])
def autoclore_seance(request, pk):
    """Clôture de séance à la demande (les commandes planifiées restent actives)."""
    affectation = _affectation_ou_404(pk)
    if affectation is None:
        return Response({'detail': 'Séance introuvable.'}, status=404)
    if not service.peut_gerer_seance(request.user, affectation):
        return Response({'detail': 'Clôture réservée à l’enseignant de la séance et aux '
                                   'comptes habilités.'}, status=403)
    date, err = _date(request)
    if err:
        return Response(err, status=400)
    resultat = service.auto_clore(request, affectation, date)
    # Pont SYGET↔Présences QR : la clôture clôture aussi la séance SYGET.
    _notifier_syget(affectation, 'CLOTUREE', date)
    return Response(resultat)


@api_view(['GET', 'POST'])
@permission_classes([])
def scan_public(request):
    """Pointage mobile QR public (Android/iOS) par jeton QR + matricule étudiant ou badge enseignant."""
    from django.utils import timezone
    from formations.models import QRToken, Participant, Formateur
    from presences.models import Pointage

    token_raw = (request.GET.get('token') or request.data.get('token') or '').strip()
    if not token_raw:
        return Response({'detail': 'Jeton QR manquant.'}, status=400)
    try:
        token_uuid = UUID(token_raw)
    except ValueError:
        return Response({'detail': 'Jeton QR invalide.'}, status=400)

    qr = QRToken.objects.select_related('seance_edt', 'seance_edt__groupe', 'seance_edt__formation').filter(
        token=token_uuid, actif=True, seance_edt__isnull=False
    ).first()
    if not qr:
        return Response({'detail': 'QR Code introuvable ou expiré.'}, status=404)

    aff = qr.seance_edt
    seance_info = {
        'id': aff.id,
        'intitule': aff.intitule or 'Séance INJS',
        'date': aff.date_seance.isoformat() if aff.date_seance else timezone.localdate().isoformat(),
        'horaire': (
            f"{aff.minute_debut // 60:02d}H{aff.minute_debut % 60:02d} - {aff.minute_fin // 60:02d}H{aff.minute_fin % 60:02d}"
            if aff.minute_debut is not None and aff.minute_fin is not None else ''
        ),
        'salle': aff.salle_nom or 'INJS Marcory',
        'groupe': getattr(aff.groupe, 'nom', '') if aff.groupe_id else '',
        'enseignant': aff.enseignant_nom or '',
    }

    if request.method == 'GET':
        return Response({'valide': True, 'seance': seance_info})

    matricule = (request.data.get('matricule') or '').strip().upper()
    if not matricule:
        return Response({'detail': 'Veuillez saisir votre matricule étudiant (ex. INJS26-0001) ou numéro enseignant (ex. F001).'}, status=400)

    participant = Participant.objects.filter(matricule__iexact=matricule).first()
    formateur = None if participant else Formateur.objects.filter(numerobadge__iexact=matricule).first()
    if not participant and not formateur:
        return Response({'detail': f'Aucun étudiant ni enseignant trouvé pour « {matricule} ».'}, status=404)

    now = timezone.now()
    date_j = aff.date_seance or timezone.localdate()
    lookup = {'seance_edt': aff, 'date_journee': date_j}
    if participant:
        lookup['participant'] = participant
    else:
        lookup['formateur'] = formateur

    existing = Pointage.objects.filter(**lookup).first()
    if existing:
        if not existing.timestamp_sortie:
            existing.timestamp_sortie = now
            existing.statut = Pointage.Statut.TERMINE
            existing.save(update_fields=['timestamp_sortie', 'statut'])
            nom_affiche = f'{participant.prenom} {participant.nom}' if participant else f'{formateur.prenom} {formateur.nom}'
            return Response({
                'action': 'SORTIE',
                'message': f'Sortie enregistrée pour {nom_affiche} ({matricule}).',
                'seance': seance_info,
            }, status=200)
        nom_affiche = f'{participant.prenom} {participant.nom}' if participant else f'{formateur.prenom} {formateur.nom}'
        return Response({
            'action': 'DEJA_BADGE',
            'message': f'Présence déjà complète (entrée + sortie) pour {nom_affiche} ({matricule}).',
            'seance': seance_info,
        }, status=200)

    Pointage.objects.create(
        **lookup,
        timestamp_entree=now,
        statut=Pointage.Statut.EN_COURS,
        statut_assiduite=Pointage.StatutAssiduite.PRESENT,
        mode=Pointage.Mode.QR_AUTOMATIQUE,
        device_id=(request.data.get('device_id') or 'MOBILE-QR')[:100],
    )
    nom_affiche = f'{participant.prenom} {participant.nom}' if participant else f'{formateur.prenom} {formateur.nom}'
    return Response({
        'action': 'ENTREE',
        'message': f'Présence validée (entrée) pour {nom_affiche} ({matricule}) !',
        'seance': seance_info,
    }, status=201)

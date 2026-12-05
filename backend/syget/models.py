"""
Modèles SYGET intégrés dans INJS LMD (`backend/syget`).

Conception strictement additive (tables préfixées `syget_*`, aucune modification
destructive de `edts`, `formations`, `scolarite` ou `presences`).
"""

from __future__ import annotations

import uuid
from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class SygetSpecialite(models.Model):
    code = models.CharField(max_length=50, unique=True)
    libelle = models.CharField(max_length=200)

    class Meta:
        db_table = "syget_specialite"
        verbose_name = "Spécialité SYGET"
        verbose_name_plural = "Spécialités SYGET"
        ordering = ["code"]

    def __str__(self) -> str:
        return f"{self.code} — {self.libelle}"


class SygetTypeFormation(models.Model):
    code = models.CharField(max_length=20, unique=True)
    libelle = models.CharField(max_length=100)

    class Meta:
        db_table = "syget_type_formation"
        verbose_name = "Type de formation SYGET"
        verbose_name_plural = "Types de formation SYGET"
        ordering = ["code"]

    def __str__(self) -> str:
        return f"{self.code} — {self.libelle}"


class SygetModule(models.Model):
    titre = models.CharField(max_length=200, unique=True)
    actif = models.BooleanField(default=True)
    specialite = models.ForeignKey(
        SygetSpecialite,
        on_delete=models.PROTECT,
        related_name="modules",
    )

    class Meta:
        db_table = "syget_module"
        verbose_name = "Module SYGET"
        verbose_name_plural = "Modules SYGET"
        ordering = ["titre"]

    def __str__(self) -> str:
        return self.titre


class SygetFormation(models.Model):
    intitule = models.CharField(max_length=200)
    type_formation = models.ForeignKey(
        SygetTypeFormation,
        on_delete=models.PROTECT,
        related_name="formations",
    )
    vague = models.CharField(max_length=50, blank=True, default="")
    date_debut = models.DateField(null=True, blank=True)
    date_fin = models.DateField(null=True, blank=True)
    responsable = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="syget_formations_responsable",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "syget_formation"
        verbose_name = "Formation SYGET"
        verbose_name_plural = "Formations SYGET"
        ordering = ["-created_at", "intitule"]

    def __str__(self) -> str:
        return f"{self.intitule} ({self.vague})" if self.vague else self.intitule


class SygetGroupe(models.Model):
    formation = models.ForeignKey(
        SygetFormation,
        on_delete=models.CASCADE,
        related_name="groupes",
    )
    nom = models.CharField(max_length=100)
    type_groupe = models.CharField(max_length=30, default="GROUPE")

    class Meta:
        db_table = "syget_groupe"
        verbose_name = "Groupe SYGET"
        verbose_name_plural = "Groupes SYGET"
        ordering = ["formation", "nom"]
        constraints = [
            models.UniqueConstraint(
                fields=["formation", "nom"],
                name="uniq_syget_groupe_formation_nom",
            )
        ]

    def __str__(self) -> str:
        return f"{self.formation.intitule} — {self.nom}"


class SygetSeance(models.Model):
    groupe = models.ForeignKey(
        SygetGroupe,
        on_delete=models.CASCADE,
        related_name="seances",
    )
    module = models.ForeignKey(
        SygetModule,
        on_delete=models.PROTECT,
        related_name="seances",
    )
    site_nom = models.CharField(max_length=100, blank=True, default="")
    batiment_nom = models.CharField(max_length=100, blank=True, default="")
    salle_nom = models.CharField(max_length=100, blank=True, default="")
    formateur_nom = models.CharField(max_length=150, blank=True, default="")
    formateur_prenom = models.CharField(max_length=150, blank=True, default="")
    formateur_numero = models.CharField(max_length=30, blank=True, default="")
    formateur_email = models.EmailField(blank=True, default="")
    date = models.DateField()
    heure_debut = models.TimeField()
    heure_fin = models.TimeField()
    duree_minutes = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "syget_seance"
        verbose_name = "Séance SYGET"
        verbose_name_plural = "Séances SYGET"
        ordering = ["date", "heure_debut"]

    def __str__(self) -> str:
        return f"{self.groupe.nom} — {self.module.titre} — {self.date} {self.heure_debut}"


class ExternalEntityMapping(models.Model):
    """Correspondance stable entre entités SYGET et référentiels INJS LMD / GET INJS."""

    class SourceSystem(models.TextChoices):
        INJS_LMD = "INJS_LMD", "INJS LMD"
        PRESENCES_QR = "PRESENCES_QR", "Présences QR"
        GET_INJS = "GET_INJS", "GET INJS (historique)"

    class EntityType(models.TextChoices):
        ANNEE_ACADEMIQUE = "ANNEE_ACADEMIQUE", "Année académique"
        FILIERE = "FILIERE", "Filière"
        PARCOURS = "PARCOURS", "Parcours"
        NIVEAU = "NIVEAU", "Niveau"
        SEMESTRE = "SEMESTRE", "Semestre"
        FORMATION = "FORMATION", "Formation"
        UE = "UE", "UE"
        ECUE = "ECUE", "ECUE"
        MODULE = "MODULE", "Module"
        FORMATEUR = "FORMATEUR", "Formateur"
        AUDITEUR = "AUDITEUR", "Auditeur / Étudiant"
        GROUPE = "GROUPE", "Groupe"
        SALLE = "SALLE", "Salle"
        SEANCE = "SEANCE", "Séance"

    source_system = models.CharField(
        max_length=30,
        choices=SourceSystem.choices,
        default=SourceSystem.INJS_LMD,
    )
    entity_type = models.CharField(max_length=30, choices=EntityType.choices)
    syget_id = models.CharField(max_length=100)
    injs_id = models.CharField(max_length=100)
    external_code = models.CharField(max_length=120, blank=True, default="")
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "syget_external_entity_mapping"
        verbose_name = "Mapping d'entité SYGET"
        verbose_name_plural = "Mappings d'entités SYGET"
        constraints = [
            models.UniqueConstraint(
                fields=["source_system", "entity_type", "syget_id"],
                name="uniq_syget_ext_mapping_syget",
            ),
            models.UniqueConstraint(
                fields=["source_system", "entity_type", "injs_id"],
                name="uniq_syget_ext_mapping_injs",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.source_system}:{self.entity_type} SYGET({self.syget_id}) <-> INJS({self.injs_id})"


class SeancePublicationRegistry(models.Model):
    """Registre canonique de publication d'une séance SYGET vers Présences QR."""

    class Statut(models.TextChoices):
        PUBLIEE = "PUBLIEE", "Publiée"
        MODIFIEE = "MODIFIEE", "Modifiée"
        DEPUBLIEE = "DEPUBLIEE", "Dépubliée"
        ANNULEE = "ANNULEE", "Annulée"
        REPROGRAMMEE = "REPROGRAMMEE", "Reprogrammée"
        CLOTUREE = "CLOTUREE", "Clôturée"

    class EtatPointage(models.TextChoices):
        AUCUN = "AUCUN", "Aucun"
        OUVERTE_EN_COURS = "OUVERTE_EN_COURS", "Ouverte / en cours"
        DEJA_POINTEE = "DEJA_POINTEE", "Déjà pointée"
        CLOTUREE = "CLOTUREE", "Clôturée"

    seance_uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    seance = models.OneToOneField(
        SygetSeance,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="publication_registry",
    )
    cle_logique = models.CharField(max_length=255, db_index=True)
    version = models.PositiveIntegerField(default=1)
    empreinte = models.CharField(max_length=64, blank=True, default="")
    statut = models.CharField(max_length=20, choices=Statut.choices, default=Statut.PUBLIEE)
    etat_pointage = models.CharField(
        max_length=25, choices=EtatPointage.choices, default=EtatPointage.AUCUN
    )
    nb_pointages_signales = models.PositiveIntegerField(default=0)
    verrouillee = models.BooleanField(default=False)
    mise_en_quarantaine = models.BooleanField(default=False)
    motif_annulation = models.TextField(blank=True, default="")
    snapshot_payload = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "syget_seance_publication_registry"
        verbose_name = "Registre de publication de séance SYGET"
        verbose_name_plural = "Registres de publication de séances SYGET"
        ordering = ["-updated_at"]

    def __str__(self) -> str:
        return f"{self.seance_uuid} (v{self.version} — {self.statut})"


class InstantaneAttendusSeance(models.Model):
    registre = models.ForeignKey(
        SeancePublicationRegistry,
        on_delete=models.CASCADE,
        related_name="instantanes_attendus",
    )
    version = models.PositiveIntegerField()
    effectif = models.PositiveIntegerField(default=0)
    liste = models.JSONField(default=list, blank=True)
    base = models.CharField(max_length=50, default="INJS_LMD")
    frozen_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "syget_instantane_attendus"
        ordering = ["-version", "-frozen_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["registre", "version"],
                name="uniq_syget_instantane_registre_version",
            )
        ]


class SyncOutboxEvent(models.Model):
    class EventType(models.TextChoices):
        SEANCE_PUBLIEE = "SEANCE_PUBLIEE", "Séance publiée"
        SEANCE_MODIFIEE = "SEANCE_MODIFIEE", "Séance modifiée"
        SEANCE_DEPUBLIEE = "SEANCE_DEPUBLIEE", "Séance dépubliée"
        SEANCE_ANNULEE = "SEANCE_ANNULEE", "Séance annulée"
        SEANCE_CLOTUREE = "SEANCE_CLOTUREE", "Séance clôturée"

    class StatutLivraison(models.TextChoices):
        PENDING = "PENDING", "En attente"
        DELIVERED = "DELIVERED", "Livré"
        FAILED = "FAILED", "Échec"

    event_uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    idempotency_key = models.CharField(max_length=255, unique=True)
    registre = models.ForeignKey(
        SeancePublicationRegistry,
        on_delete=models.CASCADE,
        related_name="outbox_events",
    )
    event_type = models.CharField(max_length=30, choices=EventType.choices)
    seance_version = models.PositiveIntegerField(default=1)
    payload = models.JSONField(default=dict, blank=True)
    statut_livraison = models.CharField(
        max_length=20,
        choices=StatutLivraison.choices,
        default=StatutLivraison.PENDING,
        db_index=True,
    )
    tentatives = models.PositiveIntegerField(default=0)
    consomme_par_pull = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "syget_sync_outbox_event"
        ordering = ["created_at", "id"]


class SygetInboundEvent(models.Model):
    """Événement SYGET (epdtinjs) reçu par INJS LMD — sens retour de l'interop.

    Deux canaux d'entrée coexistent :

    - ``PUSH`` : webhook signé HMAC-SHA256 (en-têtes ``X-SYGET-Signature``,
      ``X-SYGET-Event-Type``, ``X-Idempotency-Key``) émis par
      ``livrer_evenements_outbox_vers_presences_qr`` côté epdtinjs ;
    - ``PULL`` : consommation du flux incrémental
      ``GET /api/interop/evenements/`` puis acquittement
      ``POST /api/interop/evenements/<id>/acquitter/``.

    La clé d'idempotence fournie par SYGET garantit qu'un rejeu (push et pull
    simultanés, ou relance après échec) n'intègre pas deux fois le même
    événement côté INJS LMD.
    """

    class Canal(models.TextChoices):
        PUSH = "PUSH", "Webhook signé (push)"
        PULL = "PULL", "Flux incrémental (pull)"

    class Statut(models.TextChoices):
        INTEGRE = "INTEGRE", "Intégré"
        IGNORE = "IGNORE", "Ignoré (doublon)"
        ECHEC = "ECHEC", "Échec d'intégration"

    idempotency_key = models.CharField(max_length=255, unique=True)
    event_uuid = models.UUIDField(null=True, blank=True, db_index=True)
    event_type = models.CharField(max_length=30, db_index=True)
    seance_uuid = models.UUIDField(null=True, blank=True, db_index=True)
    version = models.PositiveIntegerField(default=1)
    canal = models.CharField(max_length=10, choices=Canal.choices, default=Canal.PUSH)
    # Identifiant de l'événement dans l'outbox SYGET : curseur du flux pull.
    source_event_id = models.BigIntegerField(null=True, blank=True, db_index=True)
    payload = models.JSONField(default=dict, blank=True)
    statut = models.CharField(
        max_length=10, choices=Statut.choices, default=Statut.INTEGRE, db_index=True
    )
    message = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "syget_inbound_event"
        ordering = ["created_at", "id"]
        verbose_name = "Événement SYGET entrant"
        verbose_name_plural = "Événements SYGET entrants"

    def __str__(self) -> str:
        return f"{self.event_type} · {self.seance_uuid or '—'} ({self.canal})"

from rest_framework import serializers

from syget.models import (
    ExternalEntityMapping,
    SeancePublicationRegistry,
    SygetFormation,
    SygetGroupe,
    SygetModule,
    SygetSeance,
    SygetSpecialite,
    SygetTypeFormation,
    SyncOutboxEvent,
)


class SygetSpecialiteSerializer(serializers.ModelSerializer):
    class Meta:
        model = SygetSpecialite
        fields = ["id", "code", "libelle"]


class SygetTypeFormationSerializer(serializers.ModelSerializer):
    class Meta:
        model = SygetTypeFormation
        fields = ["id", "code", "libelle"]


class SygetModuleSerializer(serializers.ModelSerializer):
    specialite_code = serializers.CharField(source="specialite.code", read_only=True)

    class Meta:
        model = SygetModule
        fields = ["id", "titre", "actif", "specialite", "specialite_code"]


class SygetFormationSerializer(serializers.ModelSerializer):
    type_formation_code = serializers.CharField(source="type_formation.code", read_only=True)

    class Meta:
        model = SygetFormation
        fields = [
            "id",
            "intitule",
            "type_formation",
            "type_formation_code",
            "vague",
            "date_debut",
            "date_fin",
            "responsable",
            "created_at",
        ]


class SygetGroupeSerializer(serializers.ModelSerializer):
    formation_intitule = serializers.CharField(source="formation.intitule", read_only=True)

    class Meta:
        model = SygetGroupe
        fields = ["id", "formation", "formation_intitule", "nom", "type_groupe"]


class SygetSeanceSerializer(serializers.ModelSerializer):
    groupe_nom = serializers.CharField(source="groupe.nom", read_only=True)
    module_titre = serializers.CharField(source="module.titre", read_only=True)

    class Meta:
        model = SygetSeance
        fields = [
            "id",
            "groupe",
            "groupe_nom",
            "module",
            "module_titre",
            "site_nom",
            "batiment_nom",
            "salle_nom",
            "formateur_nom",
            "formateur_prenom",
            "formateur_numero",
            "formateur_email",
            "date",
            "heure_debut",
            "heure_fin",
            "duree_minutes",
            "created_at",
        ]
        read_only_fields = ["created_at"]


class ExternalEntityMappingSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExternalEntityMapping
        fields = [
            "id",
            "source_system",
            "entity_type",
            "syget_id",
            "injs_id",
            "external_code",
            "metadata",
            "updated_at",
        ]


class SyncOutboxEventSerializer(serializers.ModelSerializer):
    registre_uuid = serializers.UUIDField(source="registre.seance_uuid", read_only=True)

    class Meta:
        model = SyncOutboxEvent
        fields = [
            "event_uuid",
            "idempotency_key",
            "registre_uuid",
            "event_type",
            "seance_version",
            "payload",
            "statut_livraison",
            "tentatives",
            "consomme_par_pull",
            "created_at",
        ]

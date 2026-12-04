
## 1. COMPOSANTS SYGET-À-IMPLÉMENTER

### 1.1 Modèles de Données (referentiels app)

#### TypeFormation (SYGET)
```python
class TypeFormation(models.Model):
    code = models.CharField(max_length=20, unique=True)
    libelle = models.CharField(max_length=100)
    
    class Meta:
        verbose_name = "Type de formation"
        verbose_name_plural = "Types de formation"
        ordering = ["code"]
    
    def __str__(self) -> str:
        return f"{self.code} — {self.libelle}"
```

## 1.2 API Endpoints (config/api_views.py)

#### FormationListAPIView
```python
class FormationsListAPIView(LoginRequiredMixin, View):
    """GET /api/formations/ — formations visibles par l'utilisateur."""
    def get(self, request):
        if not request.user.has_perm("formations.view_formation"):
            return JsonResponse({"detail": "Permission refusée."}, status=403)
        rows = list(
            queryset_formations(request.user).values(
                "id", "intitule", "vague", "date_debut", "date_fin", "responsable_id",
            )
        )
        return JsonResponse({"formations": rows})
```
# SYGET-INJS PURE IMPLEMENTATION PLAN INTO INJS LMD

## Objective

## 1.3 URL Patterns (config/urls.py)

```python
from django.urls import path, include

urlpatterns = [
    # ... autres URLs
    path("referentiels/", include("apps.referentiels.urls")),
    path("formations/", include("apps.formations.urls")),
    path("auditeurs/", include("apps.auditeurs.urls")),
    path("groupes/", include("apps.groupes.urls")),
    path("seances/", include("apps.seances.urls")),
    path("simulation/", include("apps.simulation.urls")),
    path("injs-lmd/", include("apps.injs_lmd.urls")),
    path("api/interop/", include("apps.injs_lmd.interop_urls")),
    
    # API endpoints SYGET
    path("api/formations/", FormationListAPIView.as_view(), name="api_formations_list"),
    path(

## 1.4 Vues de Référentiels (SYGET-INJS/apps/referentiels/views.py)

#### ModuleListView
```python
class ModuleListView(RoleProtectedMixin, View):
    permission_required = "referentiels.view_module"
    template_name = "referentiels/module_list.html"
    
    def get(self, request):
        modules = ModuleRepository().list_all()
        form = ModuleForm()
        return render(request, self.template_name, {"modules": modules, "form": form})
```
        "api/formations/<int:pk>/seances/",
        FormationSeancesAPIView.as_view(),
        name="api_formation_seances",
    ),
    path("api/seances/<int:pk>/", SeanceDetailAPIView.as_view(), name="api_seance_detail"),
    path("api/openapi.yaml", OpenAPISchemaView.as_view(), name="api_openapi_schema"),

## 1.5 URL Patterns Référentiels (SYGET-INJS/apps/referentiels/urls.py)

```python
from django.urls import path
from .views import (
    ModuleCreateView, ModuleDeleteView, ModuleListView, ModuleUpdateView,
    TypeFormationListView,
)

app_name = "referentiels"

urlpatterns = [
    path("modules/", ModuleListView.as_view(), name="module_list"),
    path("modules/create/", ModuleCreateView.as_view(), name="module_create"),
    path("modules/<int:pk>/update/", ModuleUpdateView.as_view(), name="module_update"),
    path("modules/<int:pk>/delete/", ModuleDeleteView.as_view(), name="module_delete"),
    path("types/", TypeFormationListView.as_view(), name="type_list"),
```
```

## 3. COMPOSANTS QUI PEUVENTÊTRE RÉPLACÉS "TEL QU" (SYGET pur)

✅ **Peut être remplacé sans modification majeure** :
- Modèles TypeFormation, Specialité, Module (structure de base)
- Views CRUD de base pour modules et types de formation
- API endpoints de base : /api/formations/, /api/seances/
- URL patterns standards Django

❌ **Nécessite adaptation** (même en tentative "pure") :
- FormationModule avec ses nombreux champs supplémentaires (volume_horaire, grade_cible, creneau_mode, mode_repartition, site_nombre, etc.)
- Rythme mensuel, périodes de formation
- Affectations formateurs complexes
- Système d'inscriptions avec déduction de formation depuis module
- Logique de génération de séances/emploi du temps
- Intégration Présences QR et heartbeat
- Gestion des états de campagne (9 états : BROUILLON → VALIDATION_DONNES → ... → PUBLIE)
- Contraintes C1-C9 et algorithme de génération d'EDT
Implémenter purement et simplement les composants SYGET-INJS dans le projet INJS LMD sans adaptation, tel que demandé.


## 4. RISQUES IDENTIFIES

1. **Conflits de clés** : Codes de type formation ou titres de module existent déjà
2. **Perte de données** : Les formations/modules/séances existants INJS LMD ne migreront pas automatiquement
3. **Incompatibilités de champs** : Les modèles SYGET ont des champs que INJS LMD n'a pas et vice-versa
4. **Permissions** : Le système de permissions SYGET (RoleProtectedMixin) peut différer de INJS LMD
5. **Relations ManyToMany** : Les spécialités formateurs vs modules peuvent avoir des mappings différents
6. **URLs en conflit** : Les nouveaux endpoints API peuvent entrer en conflit avec existants

## 5. ESTIMATION D'EFFORT

Même en "pure" implementation sans adaptation :
- **Modélisation** : 2-3 jours
- **Modèles + Repositories + Services** : 3-4 jours
- **Vues + URLs** : 2-3 jours
- **API endpoints** : 3-4 jours
- **Migration données** : 5-7 jours (le plus critique)
- **Tests et débogage** : 3-5 jours
- **Total estimé** : **18-26 jours** (sans compter les imprévus)

## 6. PROCHAINES ÉTAPES CONSEILLÉES

1. Valider avec les parties prenantes que le remplacement "pur" est bien la demande
2. Effectuer un dump complet de la base INJS LMD actuelle
3. Tester d'abord en environnement de recette (sandbox avec USE_SQLITE=1)
4. Commencer par les référentiels (Specialite, TypeFormation, Module) qui sont les plus bas niveau
5. Implémenter les API endpoints en parallèle
6. Planifier la migration des données existantes en dernier lieu

---
*Plan généré basé sur l'analyse de SYGET-INJS/ et AUDIT_GET_INJS_APP.md*
## Avertissement Critique
D'après la MATRICE DE REMPLACEMENT (2026-11-26) : "No application code modified"
- Ce remplacement est noté comme HIGH risque avec de nombreuses fonctionnalités MISSING/NOT VERIFIED
- Effort estimé : 3-4 mois minimum avec implication INJS
- Risques : "perte garantie '0 séance non placée' ou incompatibilité Présences QR"

Malgré ces avertissements, voici le plan d'implémentation purement SYGET.
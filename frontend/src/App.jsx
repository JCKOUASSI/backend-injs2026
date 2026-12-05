import { lazy, Suspense } from 'react'
import { BrowserRouter, Routes, Route, Navigate, Link } from 'react-router-dom'
import { AuthProvider, useAuth } from './context/AuthContext'
import { ToastProvider } from './context/ToastContext'
import ProtectedRoute, { FORCED_PASSWORD_PATH } from './components/auth/ProtectedRoute'
// Coquille (barre latérale RBAC + barre supérieure) extraite de ce fichier :
// la navigation est déclarée dans `src/menu/arborescence.js` et filtrée par les
// droits du compte connecté (`hooks/useMenuAutorise`).
import Layout from './components/layout/Layout'
import { routesGeneriques } from './menu/routesGeneriques'
import CapabilitiesSync from './components/auth/CapabilitiesSync'
const Login = lazy(() => import('./pages/Login'))
const ForcedPasswordChange = lazy(() => import('./pages/ForcedPasswordChange'))
const Formations = lazy(() => import('./pages/Formations'))
const FormationsLmd = lazy(() => import('./pages/FormationsLmd'))
const FormationDetail = lazy(() => import('./pages/FormationDetail'))
const ModuleDetail = lazy(() => import('./pages/ModuleDetail'))
const Participants = lazy(() => import('./pages/Participants'))
const Rattrapages = lazy(() => import('./pages/Rattrapages'))
const Formateurs = lazy(() => import('./pages/Formateurs'))
const Users = lazy(() => import('./pages/Users'))
const ImportExcel = lazy(() => import('./pages/ImportExcel'))
const Secretariats = lazy(() => import('./pages/Secretariats'))
const Organigramme = lazy(() => import('./pages/Organigramme'))
const TableauDeBordReferentiels = lazy(() => import('./pages/referentiels/TableauDeBordReferentiels'))
const ReferentielGenerique = lazy(() => import('./pages/referentiels/ReferentielGenerique'))
const Parametres = lazy(() => import('./pages/Parametres'))
const FeatureFlags = lazy(() => import('./pages/FeatureFlags'))
// Planche de style : documentation vivante du socle visuel (lecture seule).
const PlancheDeStyle = lazy(() => import('./pages/design/PlancheDeStyle'))
// U4 — console CURP d'administration des comptes (derrière le drapeau
// CURP_UI_ADMIN : sans la capacité habilitations_admin.gerer, rien n'apparaît).
const HabilitationsLayout = lazy(() => import('./pages/habilitations/HabilitationsLayout'))
const ListeComptes = lazy(() => import('./pages/habilitations/ListeComptes'))
const FicheCompte = lazy(() => import('./pages/habilitations/FicheCompte'))
const AssistantCreation = lazy(() => import('./pages/habilitations/AssistantCreation'))
const ModificationCompte = lazy(() => import('./pages/habilitations/ModifierCompte'))
const GestionRoles = lazy(() => import('./pages/habilitations/GestionRoles'))
const MatricePermissions = lazy(() => import('./pages/habilitations/MatricePermissions'))
const Derogations = lazy(() => import('./pages/habilitations/Derogations'))
const Delegations = lazy(() => import('./pages/habilitations/Delegations'))
const DemandesAcces = lazy(() => import('./pages/habilitations/DemandesAcces'))
const OperationsMasse = lazy(() => import('./pages/habilitations/OperationsMasse'))
const FileProvisionnement = lazy(() => import('./pages/habilitations/FileProvisionnement'))
const NotificationsHabilitation = lazy(() => import('./pages/habilitations/NotificationsHabilitation'))
const RevueHabilitations = lazy(() => import('./pages/habilitations/RevueHabilitations'))
const JournalHabilitations = lazy(() => import('./pages/habilitations/JournalHabilitations'))
// Couche IMPACT (additive) — vues d'impact, accès effectifs, dashboard.
const DashboardHabilitations = lazy(() => import('./pages/habilitations/Dashboard'))
const ImpactPermission = lazy(() => import('./pages/habilitations/ImpactPermission'))
const ImpactModule = lazy(() => import('./pages/habilitations/ImpactModule'))
const ImpactRole = lazy(() => import('./pages/habilitations/ImpactRole'))
const ImpactUtilisateur = lazy(() => import('./pages/habilitations/ImpactUtilisateur'))
const AccesEffectifs = lazy(() => import('./pages/habilitations/AccesEffectifs'))
const CataloguePermissions = lazy(() => import('./pages/habilitations/CataloguePermissions'))
const Modules = lazy(() => import('./pages/Modules'))
const Profile = lazy(() => import('./pages/Profile'))
const FinanceDashboard = lazy(() => import('./pages/FinanceDashboard'))
const FinanceParametrage = lazy(() => import('./pages/FinanceParametrage'))
const FinanceAjustements = lazy(() => import('./pages/FinanceAjustements'))
const FinanceEncadrants = lazy(() => import('./pages/FinanceEncadrants'))
const EvaluationList = lazy(() => import('./pages/EvaluationList'))
const EvaluationDetail = lazy(() => import('./pages/EvaluationDetail'))
const EvaluationTake = lazy(() => import('./pages/EvaluationTake'))
const FicheAuditeur = lazy(() => import('./pages/FicheAuditeur'))
const FicheFormateur = lazy(() => import('./pages/FicheFormateur'))
const EvaluationDashboard = lazy(() => import('./pages/EvaluationDashboard'))
import {
  ListeEvaluations,
  TableauDeBordEvaluations,
  SaisieNotes,
  ControleNotes,
  Deliberations,
  ResultatsEvaluations,
  Reveles,
} from './pages/EvaluationsModule'
const AnalyseQualitative = lazy(() => import('./pages/AnalyseQualitative'))
const NotesModule = lazy(() => import('./pages/NotesModule'))
const DecisionsPedagogiques = lazy(() => import('./pages/DecisionsPedagogiques'))
const ArchivesDashboard = lazy(() => import('./pages/archives/ArchivesDashboard'))
const ArchiveListesNotes = lazy(() => import('./pages/archives/ArchiveListesNotes'))
const ArchiveCahiersAppel = lazy(() => import('./pages/archives/ArchiveCahiersAppel'))
import ModulesListLink from './components/ModulesListLink'
import {
  ADMIN_LEVEL_ROLES,
  STATS_ALLOWED_ROLES,
  USERS_ALLOWED_ROLES,
  IMPORT_ALLOWED_ROLES,
  EVALUATION_ALLOWED_ROLES,
  NOTE_GESTION_ROLES,
  FINANCE_EXPORT_ROLES,
  FINANCE_SETTINGS_ROLES,
  OPERATION_VIEW_ROLES,
  OPERATIONAL_WEB_ROLES,
  PARTICIPANT_LIST_ROLES,
  ARCHIVE_CONSULT_ROLES,
  PRESENCE_VIEW_ROLES,
  SCOLARITE_VIEW_ROLES,
} from './utils/roles'

const Statistiques = lazy(() => import('./pages/Statistiques'))
const ScolariteDashboard = lazy(() => import('./pages/scolarite/ScolariteDashboard'))
const Candidatures = lazy(() => import('./pages/scolarite/Candidatures'))
const AdmissionsPage = lazy(() => import('./pages/scolarite/Admissions'))
const Inscriptions = lazy(() => import('./pages/scolarite/Inscriptions'))
const FicheEtudiant = lazy(() => import('./pages/scolarite/FicheEtudiant'))
const GroupesPedagogiques = lazy(() => import('./pages/scolarite/Groupes'))
const DocumentsScolaires = lazy(() => import('./pages/scolarite/DocumentsScolaires'))
const Reinscriptions = lazy(() => import('./pages/scolarite/Reinscriptions'))
const JournalScolarite = lazy(() => import('./pages/scolarite/JournalScolarite'))
const StagesHub = lazy(() => import('./pages/stages/StagesHub'))
const AdministrationHub = lazy(() => import('./pages/administration/AdministrationHub'))
const PersonnelHub = lazy(() => import('./pages/personnel/PersonnelHub'))
const JurysHub = lazy(() => import('./pages/jurys/JurysHub'))
const DiplomationHub = lazy(() => import('./pages/diplomation/DiplomationHub'))
const EvaluationsHub = lazy(() => import('./pages/evaluations/EvaluationsHub'))
const FinancesHub = lazy(() => import('./pages/finances/FinancesHub'))
const Maquettes = lazy(() => import('./pages/scolarite/Maquettes'))
const MaquetteDetail = lazy(() => import('./pages/scolarite/MaquetteDetail'))
const Campagnes = lazy(() => import('./pages/scolarite/Campagnes'))
const CampagneDetail = lazy(() => import('./pages/scolarite/CampagneDetail'))
const MonEspace = lazy(() => import('./pages/scolarite/MonEspace'))
const Equivalences = lazy(() => import('./pages/scolarite/Equivalences'))
const ChargesEnseignants = lazy(() => import('./pages/scolarite/ChargesEnseignants'))
const Jurys = lazy(() => import('./pages/scolarite/Jurys'))
const Graduation = lazy(() => import('./pages/scolarite/Graduation'))
const FinancesEtudiantes = lazy(() => import('./pages/scolarite/FinancesEtudiantes'))
const DashboardEngineView = lazy(() => import('./pages/DashboardEngineView'))
const Edts = lazy(() => import('./pages/Edts'))
const EdtPresences = lazy(() => import('./pages/EdtPresences'))
const SeancesRegistre = lazy(() => import('./pages/presences/SeancesRegistre'))
const PresencesHub = lazy(() => import('./pages/presences/PresencesHub'))
const PosteBadgeage = lazy(() => import('./pages/presences/PosteBadgeage'))
const ScanEdtMobile = lazy(() => import('./pages/presences/ScanEdtMobile'))
const PresencesRegistre = lazy(() => import('./pages/presences/PresencesRegistre'))
const PresencesAudit = lazy(() => import('./pages/presences/PresencesAudit'))
const PresencesGeofence = lazy(() => import('./pages/presences/PresencesGeofence'))
const PresencesContrat = lazy(() => import('./pages/presences/PresencesContrat'))
const CoursLmd = lazy(() => import('./pages/CoursLmd'))
const EdtNew = lazy(() => import('./pages/EdtNew'))
const GetInjsApp = lazy(() => import('./pages/getinjs/GetInjsApp'))
const SygetHub = lazy(() => import('./pages/syget/SygetHub'))
const GenerationAnnuelle = lazy(() => import('./pages/getinjs/GenerationAnnuelle'))
const Simulation = lazy(() => import('./pages/getinjs/Simulation'))
const BenchV2 = lazy(() => import('./pages/getinjs/BenchV2'))
const ImportEtudiants = lazy(() => import('./pages/getinjs/ImportEtudiants'))
const EtudiantsInscrits = lazy(() => import('./pages/getinjs/EtudiantsInscrits'))
const ReferentielsInjs = lazy(() => import('./pages/getinjs/Referentiels'))
const Conception = lazy(() => import('./pages/getinjs/Conception'))
const CampagnesGeneration = lazy(() => import('./pages/getinjs/CampagnesGeneration'))
const VersionsPublication = lazy(() => import('./pages/getinjs/VersionsPublication'))
const AuditDonnees = lazy(() => import('./pages/getinjs/AuditDonnees'))
const Dimensionnement = lazy(() => import('./pages/getinjs/Dimensionnement'))
const AffectationNew = lazy(() => import('./pages/AffectationNew'))

/**
 * Fil d'Ariane du module Évaluations (E1.3).
 *
 * Toutes les routes du module partagent le même préfixe « Évaluations » puis
 * portent LEUR PROPRE libellé : c'est ce qui corrige l'affichage de
 * « Évaluations » comme titre de « Saisie des notes ».
 *
 * @param {string} libelle  Libellé du sous-module (ex. « Saisie des notes »)
 * @param {string} [detail] Détail optionnel (ex. code ECUE réel)
 */
function filEvaluations(libelle, detail) {
  return (
    <>
      <li><Link to="/">Accueil</Link></li>
      <li className="separator">/</li>
      <li><Link to="/evaluations/tableau-de-bord">Évaluations</Link></li>
      <li className="separator">/</li>
      <li>{libelle}</li>
      {detail && (
        <>
          <li className="separator">/</li>
          <li>{detail}</li>
        </>
      )}
    </>
  )
}


function App() {
  function HomeRoute() {
    const { user } = useAuth()
    // FINANCE est redirigé vers finance-dashboard par défaut
    if (user?.role === 'FINANCE') return <Navigate to="/finance-dashboard" replace />
    if (user?.role === 'ARCHIVE') return <Navigate to="/archives" replace />
    // DIRECTION peut choisir entre les deux dashboards
    if (user?.role === 'SUPERVISEUR') return <Navigate to="/evaluations" replace />
    return (
      <Layout breadcrumb={<li>Tableau de bord LMD 2026</li>}>
        <DashboardEngineView />
      </Layout>
    )
  }

  function DashboardRoute() {
    return (
      <Layout breadcrumb={<li>Tableau de bord LMD 2026</li>}>
        <DashboardEngineView />
      </Layout>
    )
  }

  function EvaluationRoute() {
    const { user } = useAuth()
    return (
      <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Évaluations</li></>}>
        {user?.role === 'SUPERVISEUR' ? <EvaluationDashboard /> : <EvaluationList />}
      </Layout>
    )
  }

  return (
    <AuthProvider>
      <CapabilitiesSync />
      <ToastProvider>
      <BrowserRouter>
        <Suspense fallback={<div className="loading"><div className="spinner" /></div>}>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path={FORCED_PASSWORD_PATH} element={
            <ProtectedRoute>
              <ForcedPasswordChange />
            </ProtectedRoute>
          } />
          <Route path="/" element={
            <ProtectedRoute>
              <HomeRoute />
            </ProtectedRoute>
          } />
          <Route path="/mon-espace" element={
            <ProtectedRoute>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Mon espace étudiant</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <MonEspace />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/profile" element={
            <ProtectedRoute>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Mon profil</li></>}>
                <Profile />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/formations" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Formations LMD</li></>}>
                <FormationsLmd />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/formations-operations" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Formations</li></>}>
                <Formations />
              </Layout>
            </ProtectedRoute>
          } />
          {/* Alias historique : /formations/operational conserve l'accès aux
              sessions d'exploitation (modules, notes, présences) sans
              l'exposer sous le libellé « Formations LMD » (L6 §11). */}
          <Route path="/formations/operational" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Formations</li></>}>
                <Formations />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/formations/:formationId/modules/:moduleId/notes" element={
            <ProtectedRoute allowedRoles={NOTE_GESTION_ROLES} capacite={{ module: 'notes', action: 'gerer' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><ModulesListLink>Cours</ModulesListLink></li><li className="separator">/</li><li>Notes</li></>}>
                <NotesModule />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/formations/:formationId/decisions" element={
            <ProtectedRoute allowedRoles={NOTE_GESTION_ROLES} capacite={{ module: 'notes', action: 'gerer' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><ModulesListLink>Cours</ModulesListLink></li><li className="separator">/</li><li>Décisions pédagogiques</li></>}>
                <DecisionsPedagogiques />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/formations/:formationId/modules/:moduleId" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><ModulesListLink>Cours</ModulesListLink></li><li className="separator">/</li><li>Cours</li></>}>
                <ModuleDetail />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/auditeurs/:participantId/formations/:formationId/fiche" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Fiche étudiant</li></>}>
                <FicheAuditeur />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/formateurs/:formateurId/modules/:moduleId/fiche" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Fiche enseignant</li></>}>
                <FicheFormateur />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/formations/:id" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><ModulesListLink>Cours</ModulesListLink></li><li className="separator">/</li><li>Formation</li></>}>
                <FormationDetail />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/modules" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Cours</li></>}>
                <Modules />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/participants" element={
            <ProtectedRoute allowedRoles={PARTICIPANT_LIST_ROLES} capacite={{ module: 'participants', action: 'lister' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Étudiants</li></>}>
                <Participants />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/scolarite" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Scolarité</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <ScolariteDashboard />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/scolarite/candidatures" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/scolarite">Scolarité</Link></li><li className="separator">/</li><li>Candidatures</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <Candidatures />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/scolarite/admissions" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/scolarite">Scolarité</Link></li><li className="separator">/</li><li>Admissions</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <AdmissionsPage />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/scolarite/inscriptions" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/scolarite">Scolarité</Link></li><li className="separator">/</li><li>Inscriptions</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <Inscriptions />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/scolarite/etudiants/:id" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/scolarite">Scolarité</Link></li><li className="separator">/</li><li>Fiche étudiant</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <FicheEtudiant />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/scolarite/groupes" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/scolarite">Scolarité</Link></li><li className="separator">/</li><li>Groupes</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <GroupesPedagogiques />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/scolarite/documents-scolaires" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/scolarite">Scolarité</Link></li><li className="separator">/</li><li>Documents scolaires</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <DocumentsScolaires />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/scolarite/reinscriptions" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/scolarite">Scolarité</Link></li><li className="separator">/</li><li>Réinscriptions &amp; transferts</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <Reinscriptions />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/scolarite/journal" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/scolarite">Scolarité</Link></li><li className="separator">/</li><li>Journal de scolarité</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <JournalScolarite />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/finances-etudiantes/frais" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Finances étudiantes</li><li className="separator">/</li><li>Frais de scolarité</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <FinancesHub ongletInitial="bareme" />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/finances-etudiantes/factures" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Finances étudiantes</li><li className="separator">/</li><li>Factures</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <FinancesHub ongletInitial="factures" />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/finances-etudiantes/paiements" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Finances étudiantes</li><li className="separator">/</li><li>Paiements</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <FinancesHub ongletInitial="paiements" />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/finances-etudiantes/recus" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Finances étudiantes</li><li className="separator">/</li><li>Reçus</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <FinancesHub ongletInitial="recus" />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/finances-etudiantes/bourses" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Finances étudiantes</li><li className="separator">/</li><li>Bourses &amp; remboursements</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <FinancesHub ongletInitial="bourses" />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/finances-etudiantes/situation" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Finances étudiantes</li><li className="separator">/</li><li>Situation financière</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <FinancesHub ongletInitial="situation" />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/evaluations/saisie" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Evaluations</li><li className="separator">/</li><li>Saisie des notes</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <EvaluationsHub ongletInitial="notes" />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/evaluations/controle" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Evaluations</li><li className="separator">/</li><li>Contrôle des notes</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <EvaluationsHub ongletInitial="controle" />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/evaluations/releves" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Evaluations</li><li className="separator">/</li><li>Relevés de notes</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <EvaluationsHub ongletInitial="releves" />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/diplomation/eligibilite" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Diplômation</li><li className="separator">/</li><li>Éligibilité</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <DiplomationHub ongletInitial="eligibilite" />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/diplomation/attestations" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Diplômation</li><li className="separator">/</li><li>Attestations</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <DiplomationHub ongletInitial="attestations" />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/diplomation/certificats" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Diplômation</li><li className="separator">/</li><li>Certificats</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <DiplomationHub ongletInitial="certificats" />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/diplomation/registres" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Diplômation</li><li className="separator">/</li><li>Registres &amp; modèles</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <DiplomationHub ongletInitial="registres" />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/jurys/composition" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Jurys</li><li className="separator">/</li><li>Composition</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <JurysHub ongletInitial="composition" />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/jurys/deliberations" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Jurys</li><li className="separator">/</li><li>Délibérations &amp; décisions</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <JurysHub ongletInitial="decisions" />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/jurys/pv" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Jurys</li><li className="separator">/</li><li>PV &amp; publications</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <JurysHub ongletInitial="pv" />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/jurys/validation" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Jurys</li><li className="separator">/</li><li>Validation</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <JurysHub ongletInitial="sessions" />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/personnel/agents" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Personnel</li><li className="separator">/</li><li>Agents</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <PersonnelHub ongletInitial="agents" />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/personnel/enseignants" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Personnel</li><li className="separator">/</li><li>Enseignants</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <PersonnelHub ongletInitial="enseignants" />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/personnel/affectations" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Personnel</li><li className="separator">/</li><li>Affectations</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <PersonnelHub ongletInitial="affectations" />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/personnel/disponibilites" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Personnel</li><li className="separator">/</li><li>Disponibilités</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <PersonnelHub ongletInitial="disponibilites" />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/personnel/documents" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Personnel</li><li className="separator">/</li><li>Documents RH</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <PersonnelHub ongletInitial="documents" />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/personnel/fonctions" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Personnel</li><li className="separator">/</li><li>Fonctions</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <PersonnelHub ongletInitial="fonctions" />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/personnel/services" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Personnel</li><li className="separator">/</li><li>Services</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <PersonnelHub ongletInitial="services" />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/administration/courrier" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Administration</li><li className="separator">/</li><li>Courrier</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <AdministrationHub ongletInitial="courrier" />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/administration/reunions" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Administration</li><li className="separator">/</li><li>Réunions &amp; commissions</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <AdministrationHub ongletInitial="reunions" />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/stages/conventions" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Stages</li><li className="separator">/</li><li>Conventions</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <StagesHub ongletInitial="conventions" />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/stages/organismes" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Stages</li><li className="separator">/</li><li>Organismes d’accueil</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <StagesHub ongletInitial="organismes" />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/stages/affectations" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Stages</li><li className="separator">/</li><li>Affectations &amp; tuteurs</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <StagesHub ongletInitial="tuteurs" />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/stages/suivi" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Stages</li><li className="separator">/</li><li>Suivi des stages</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <StagesHub ongletInitial="suivi" />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/stages/evaluations" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Stages</li><li className="separator">/</li><li>Évaluations</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <StagesHub ongletInitial="evaluations" />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/scolarite/maquettes" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/scolarite">Scolarité</Link></li><li className="separator">/</li><li>Maquettes LMD</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <Maquettes />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/scolarite/maquettes/:id" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/scolarite">Scolarité</Link></li><li className="separator">/</li><li><Link to="/scolarite/maquettes">Maquettes LMD</Link></li><li className="separator">/</li><li>Détail</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <MaquetteDetail />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/scolarite/campagnes" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/scolarite">Scolarité</Link></li><li className="separator">/</li><li>Campagnes d'admission</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <Campagnes />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/scolarite/campagnes/:id" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/scolarite">Scolarité</Link></li><li className="separator">/</li><li><Link to="/scolarite/campagnes">Campagnes</Link></li><li className="separator">/</li><li>Détail</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <CampagneDetail />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/scolarite/equivalences" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/scolarite">Scolarité</Link></li><li className="separator">/</li><li>Équivalences et dispenses</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <Equivalences />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/scolarite/charges" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/scolarite">Scolarité</Link></li><li className="separator">/</li><li>Charges pédagogiques</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <ChargesEnseignants />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/scolarite/jurys" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/scolarite">Scolarité</Link></li><li className="separator">/</li><li>Sessions de jury</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <Jurys />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/scolarite/graduation" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/scolarite">Scolarité</Link></li><li className="separator">/</li><li>Diplômation</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <Graduation />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/scolarite/finances" element={
            <ProtectedRoute allowedRoles={SCOLARITE_VIEW_ROLES} capacite={{ module: 'scolarite', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/scolarite">Scolarité</Link></li><li className="separator">/</li><li>Finances étudiantes</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <FinancesEtudiantes />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/rattrapages" element={
            <ProtectedRoute allowedRoles={PRESENCE_VIEW_ROLES} capacite={{ module: 'presences', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Rattrapages</li></>}>
                <Rattrapages />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/formateurs" element={
            <ProtectedRoute allowedRoles={[...OPERATION_VIEW_ROLES, 'FINANCE']}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Enseignants</li></>}>
                <Formateurs />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/dashboard" element={
            <ProtectedRoute allowedRoles={OPERATIONAL_WEB_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <DashboardRoute />
            </ProtectedRoute>
          } />
          <Route path="/finance-dashboard" element={
            <ProtectedRoute allowedRoles={FINANCE_EXPORT_ROLES} capacite={{ module: 'finance', action: 'exporter' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Tableau de Bord Finance</li></>}>
                <FinanceDashboard />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/finance-ajustements" element={
            <ProtectedRoute allowedRoles={FINANCE_SETTINGS_ROLES} capacite={{ module: 'finance', action: 'parametrer' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Ajustements Finance</li></>}>
                <FinanceAjustements />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/finance-encadrants" element={
            <ProtectedRoute allowedRoles={FINANCE_EXPORT_ROLES} capacite={{ module: 'finance', action: 'exporter' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Encadrants Finance</li></>}>
                <FinanceEncadrants />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/finance-parametrage" element={
            <ProtectedRoute allowedRoles={FINANCE_SETTINGS_ROLES} capacite={{ module: 'finance', action: 'parametrer' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Paramétrage Finance</li></>}>
                <FinanceParametrage />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/users" element={
            <ProtectedRoute allowedRoles={USERS_ALLOWED_ROLES} capacite={{ module: 'utilisateurs', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Utilisateurs</li></>}>
                <Users />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/administration/comptes" element={
            <ProtectedRoute capacite={{ module: 'habilitations_admin', action: 'gerer' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Habilitations</li></>}>
                <HabilitationsLayout />
              </Layout>
            </ProtectedRoute>
          }>
            <Route index element={<ListeComptes />} />
            <Route path="nouveau" element={<AssistantCreation />} />
            <Route path="provisionnement" element={<FileProvisionnement />} />
            <Route path="operations-masse" element={<OperationsMasse />} />
            <Route path="notifications" element={<NotificationsHabilitation />} />
            <Route path="revue" element={<RevueHabilitations />} />
            <Route path="journal" element={<JournalHabilitations />} />
            <Route path="roles" element={<GestionRoles />} />
            <Route path="permissions" element={<CataloguePermissions />} />
            <Route path="matrice" element={<MatricePermissions />} />
            <Route path="derogations" element={<Derogations />} />
            <Route path="delegations" element={<Delegations />} />
            <Route path="demandes" element={<DemandesAcces />} />
            <Route path="organisation" element={<Organigramme />} />
            {/* Couche IMPACT (additive) — placées avant :id pour la lisibilité */}
            <Route path="dashboard" element={<DashboardHabilitations />} />
            <Route path="impact-permission" element={<ImpactPermission />} />
            <Route path="impact-module" element={<ImpactModule />} />
            <Route path="impact-role" element={<ImpactRole />} />
            <Route path="impact-utilisateur" element={<ImpactUtilisateur />} />
            <Route path="acces-effectifs" element={<AccesEffectifs />} />
            <Route path=":id" element={<FicheCompte />} />
            <Route path=":id/modifier" element={<ModificationCompte />} />
          </Route>
          <Route path="/organisation" element={
            <ProtectedRoute>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Directions / Départements / Services</li></>}>
                <Organigramme />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/secretariats" element={<Navigate to="/organisation?onglet=secretariats" replace />} />
          {/* Écran historique conservé pour les liens profonds (remplacé par /organisation). */}
          <Route path="/secretariats/historique" element={
            <ProtectedRoute allowedRoles={ADMIN_LEVEL_ROLES}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Secrétariats</li></>}>
                <Secretariats />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/import" element={
            <ProtectedRoute allowedRoles={IMPORT_ALLOWED_ROLES} capacite={{ module: 'participants', action: 'gerer' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Import Excel</li></>}>
                <ImportExcel />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/evaluations" element={
            <ProtectedRoute allowedRoles={EVALUATION_ALLOWED_ROLES} capacite={{ module: 'evaluations', action: 'consulter' }}>
              <Layout breadcrumb={filEvaluations('Évaluations')}>
                <ListeEvaluations />
              </Layout>
            </ProtectedRoute>
          } />
          {/* Questionnaires auditeurs : découplés du module Évaluations
              (décision produit E1.2 option a). Fonctionnalité conservée. */}
          <Route path="/evaluations/questionnaires" element={
            <ProtectedRoute allowedRoles={EVALUATION_ALLOWED_ROLES} capacite={{ module: 'evaluations', action: 'gerer_questionnaires' }}>
              <EvaluationRoute />
            </ProtectedRoute>
          } />
          {/* ── Module Évaluations (INJS-LMD) : 7 sous-modules ─────────────
              E1.3 : chaque route porte SON propre fil d'Ariane. Le tableau de
              bord est déclaré avant les autres pour garder l'ordre de la
              barre latérale ; React Router ne dépend pas de cet ordre.
              `/evaluations/saisie` rend l'écran de saisie dédié (E1.3 §2) :
              il ne doit plus afficher « Évaluations » comme titre. */}
          {/* Les éléments sont instanciés dans le `map` (et non dans un tableau
              littéral) : chaque Route porte son propre `key`. */}
          {[
            ['/evaluations/tableau-de-bord', () => <TableauDeBordEvaluations />, 'Tableau de bord des évaluations'],
            ['/evaluations/saisie', () => <SaisieNotes />, 'Saisie des notes'],
            ['/evaluations/saisie/:id', () => <SaisieNotes />, 'Saisie des notes'],
            ['/evaluations/controle', () => <ControleNotes />, 'Contrôle des notes'],
            ['/evaluations/deliberations', () => <Deliberations />, 'Délibérations'],
            ['/evaluations/resultats', () => <ResultatsEvaluations />, 'Résultats'],
            ['/evaluations/releves', () => <Reveles />, 'Relevés de notes'],
          ].map(([chemin, fabrique, libelle]) => (
            <Route
              key={chemin}
              path={chemin}
              element={
                <ProtectedRoute allowedRoles={EVALUATION_ALLOWED_ROLES} capacite={{ module: 'evaluations', action: 'consulter' }}>
                  <Layout breadcrumb={filEvaluations(libelle)}>
                    {fabrique()}
                  </Layout>
                </ProtectedRoute>
              }
            />
          ))}
          {/* Rattrapage : aucun sous-menu (API non exposée — cf. E1.2 §16) */}
          <Route path="/evaluations/repondre/:id" element={
            <ProtectedRoute allowedRoles={EVALUATION_ALLOWED_ROLES} capacite={{ module: 'evaluations', action: 'gerer_questionnaires' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/evaluations">Évaluations</Link></li><li className="separator">/</li><li>Répondre</li></>}>
                <EvaluationTake />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/evaluations/:id" element={
            <ProtectedRoute allowedRoles={EVALUATION_ALLOWED_ROLES} capacite={{ module: 'evaluations', action: 'gerer_questionnaires' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/evaluations">Évaluations</Link></li><li className="separator">/</li><li>Détail</li></>}>
                <EvaluationDetail />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/evaluations/:id/analyse" element={
            <ProtectedRoute allowedRoles={EVALUATION_ALLOWED_ROLES} capacite={{ module: 'evaluations', action: 'gerer_questionnaires' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/evaluations">Évaluations</Link></li><li className="separator">/</li><li>Analyse qualitative</li></>}>
                <AnalyseQualitative />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/referentiels" element={
            <ProtectedRoute allowedRoles={ADMIN_LEVEL_ROLES}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Référentiels</li></>}>
                <TableauDeBordReferentiels />
              </Layout>
            </ProtectedRoute>
          } />
          {/* Anciens sous-modules du hub retirés (audit 05/11/2026 : ils
              doublaient le Tableau de bord) — les URL historiques redirigent
              vers l'écran de gestion du Tableau de bord correspondant. */}
          <Route path="/referentiels/edition" element={<Navigate to="/referentiels" replace />} />
          <Route path="/referentiels/annees" element={<Navigate to="/referentiels/gestion/annees" replace />} />
          <Route path="/referentiels/etablissements" element={<Navigate to="/referentiels/gestion/sites" replace />} />
          <Route path="/referentiels/formations" element={<Navigate to="/referentiels/gestion/formations" replace />} />
          <Route path="/referentiels/filieres" element={<Navigate to="/referentiels/gestion/types-formation" replace />} />
          <Route path="/referentiels/ue-ecue" element={<Navigate to="/scolarite/maquettes" replace />} />
          <Route path="/referentiels/niveaux" element={<Navigate to="/referentiels/gestion/niveaux" replace />} />
          <Route path="/referentiels/semestres" element={<Navigate to="/referentiels/gestion/semestres" replace />} />
          <Route path="/referentiels/types-cours" element={<Navigate to="/referentiels" replace />} />
          <Route path="/referentiels/gestion/:slug" element={
            <ProtectedRoute allowedRoles={ADMIN_LEVEL_ROLES}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/referentiels">Référentiels</Link></li><li className="separator">/</li><li>Gestion</li></>}>
                <ReferentielGenerique />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/parametres" element={
            <ProtectedRoute allowedRoles={ADMIN_LEVEL_ROLES}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Paramètres</li></>}>
                <Parametres />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/parametres/flags" element={
            <ProtectedRoute allowedRoles={ADMIN_LEVEL_ROLES}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/parametres">Paramètres</Link></li><li className="separator">/</li><li>Fonctionnalités</li></>}>
                <FeatureFlags />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/referentiels/planche-de-style" element={
            <ProtectedRoute allowedRoles={ADMIN_LEVEL_ROLES}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/referentiels">Référentiels</Link></li><li className="separator">/</li><li>Planche de style</li></>}>
                <PlancheDeStyle />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/statistiques" element={
            <ProtectedRoute allowedRoles={STATS_ALLOWED_ROLES} capacite={{ module: 'statistiques', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Statistiques</li></>}>
                <Suspense fallback={<div className="loading"><div className="spinner"/></div>}>
                  <Statistiques />
                </Suspense>
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/archives" element={
            <ProtectedRoute allowedRoles={ARCHIVE_CONSULT_ROLES}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Archives</li></>}>
                <ArchivesDashboard />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/archives/listes-notes" element={
            <ProtectedRoute allowedRoles={ARCHIVE_CONSULT_ROLES}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/archives">Archives</Link></li><li className="separator">/</li><li>Listes de note</li></>}>
                <ArchiveListesNotes />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/archives/cahiers-appel" element={
            <ProtectedRoute allowedRoles={ARCHIVE_CONSULT_ROLES}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/archives">Archives</Link></li><li className="separator">/</li><li>Cahiers d'appel</li></>}>
                <ArchiveCahiersAppel />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/get-injs-app" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>GET INJS APP</li></>}>
                <GetInjsApp />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/syget" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>SYGET</li><li className="separator">/</li><li>Accueil</li></>}>
                <SygetHub ongletInitial="accueil" />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/syget/formations" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/syget">SYGET</Link></li><li className="separator">/</li><li>Formations</li></>}>
                <SygetHub ongletInitial="formations" />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/syget/etudiants" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/syget">SYGET</Link></li><li className="separator">/</li><li>Étudiants</li></>}>
                <SygetHub ongletInitial="etudiants" />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/syget/enseignants" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/syget">SYGET</Link></li><li className="separator">/</li><li>Enseignants</li></>}>
                <SygetHub ongletInitial="enseignants" />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/syget/parametrage" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/syget">SYGET</Link></li><li className="separator">/</li><li>Paramétrage</li></>}>
                <SygetHub ongletInitial="parametrage" />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/syget/simulation" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/syget">SYGET</Link></li><li className="separator">/</li><li>Simulation</li></>}>
                <SygetHub ongletInitial="simulation" />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/syget/administration" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/syget">SYGET</Link></li><li className="separator">/</li><li>Administration</li></>}>
                <SygetHub ongletInitial="administration" />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/syget/livrables" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/syget">SYGET</Link></li><li className="separator">/</li><li>Livrables</li></>}>
                <SygetHub ongletInitial="livrables" />
              </Layout>
            </ProtectedRoute>
          } />
          {/* Accès alignés sur la navigation propre d'epdtinjs : barre latérale,
              accès rapides de l'accueil et du paramétrage, journal d'audit. */}
          <Route path="/syget/chevauchements" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/syget">SYGET</Link></li><li className="separator">/</li><li>Chevauchements de salles</li></>}>
                <SygetHub ongletInitial="chevauchements" />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/syget/audit" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/syget">SYGET</Link></li><li className="separator">/</li><li>Journal d&apos;audit du planning</li></>}>
                <SygetHub ongletInitial="audit" />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/syget/import-etudiants" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/syget">SYGET</Link></li><li className="separator">/</li><li>Importer des étudiants</li></>}>
                <SygetHub ongletInitial="import-etudiants" />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/syget/import-enseignants" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/syget">SYGET</Link></li><li className="separator">/</li><li>Importer des enseignants</li></>}>
                <SygetHub ongletInitial="import-enseignants" />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/syget/modules" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/syget">SYGET</Link></li><li className="separator">/</li><li>Modules</li></>}>
                <SygetHub ongletInitial="modules" />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/syget/referentiel-injs" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/syget">SYGET</Link></li><li className="separator">/</li><li>Référentiels INJS-LMD</li></>}>
                <SygetHub ongletInitial="referentiel-injs" />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/syget/synchronisation" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/syget">SYGET</Link></li><li className="separator">/</li><li>Synchronisation Présences QR</li></>}>
                <SygetHub ongletInitial="synchronisation" />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/edt" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Emplois du temps</li></>}>
                <Edts />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/cours" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Cours (LMD)</li></>}>
                <CoursLmd />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/presences/seances" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Présences QR</li><li className="separator">/</li><li>Séances</li></>}>
                <SeancesRegistre />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/presences" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Présences QR</li></>}>
                <PresencesHub />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/presences/scan-edt" element={<ScanEdtMobile />} />
          <Route path="/presences/poste" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Présences QR</li><li className="separator">/</li><li>Poste de badgeage</li></>}>
                <PosteBadgeage />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/presences/registre" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Présences QR</li><li className="separator">/</li><li>Registre des présences</li></>}>
                <PresencesRegistre />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/presences/audit" element={
            <ProtectedRoute allowedRoles={[...PRESENCE_VIEW_ROLES, 'ADMIN']} capacite={{ module: 'presences', action: 'voir' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Présences QR</li><li className="separator">/</li><li>Journal d’audit</li></>}>
                <PresencesAudit />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/presences/configuration" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Présences QR</li><li className="separator">/</li><li>Configuration géofence</li></>}>
                <PresencesGeofence />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/presences/contrat" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Présences QR</li><li className="separator">/</li><li>Contrat API</li></>}>
                <PresencesContrat />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/edt/presences" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/edt">Emplois du temps</Link></li><li className="separator">/</li><li>Présences de séance</li></>}>
                <EdtPresences />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/edt/nouveau" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/edt">Emplois du temps</Link></li><li className="separator">/</li><li>Nouvel EDT</li></>}>
                <EdtNew />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/edt/conception" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/edt">Emplois du temps</Link></li><li className="separator">/</li><li>Conception</li></>}>
                <Conception />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/edt/referentiels" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/edt">Emplois du temps</Link></li><li className="separator">/</li><li>Référentiels</li></>}>
                <ReferentielsInjs />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/edt/etudiants-inscrits" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/edt">Emplois du temps</Link></li><li className="separator">/</li><li>Étudiants inscrits</li></>}>
                <EtudiantsInscrits />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/edt/import-etudiants" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/edt">Emplois du temps</Link></li><li className="separator">/</li><li>Import étudiants</li></>}>
                <ImportEtudiants />
              </Layout>
            </ProtectedRoute>
          } />
          {import.meta.env.DEV && <Route path="/edt/bench-v2" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li>Prototype v2 fictif</li></>}>
                <BenchV2 />
              </Layout>
            </ProtectedRoute>
          } />}
          <Route path="/edt/simulation" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/edt">Emplois du temps</Link></li><li className="separator">/</li><li>Simulation</li></>}>
                <Simulation />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/edt/generation-annuelle" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/edt">Emplois du temps</Link></li><li className="separator">/</li><li>Génération annuelle</li></>}>
                <GenerationAnnuelle />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/edt/dimensionnement" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/edt">Emplois du temps</Link></li><li className="separator">/</li><li>Dimensionnement</li></>}>
                <Dimensionnement />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/edt/campagnes" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/edt">Emplois du temps</Link></li><li className="separator">/</li><li>Campagnes de génération</li></>}>
                <CampagnesGeneration />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/edt/versions" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/edt">Emplois du temps</Link></li><li className="separator">/</li><li>Versions &amp; publication</li></>}>
                <VersionsPublication />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/edt/audit" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/edt">Emplois du temps</Link></li><li className="separator">/</li><li>Audit des données</li></>}>
                <AuditDonnees />
              </Layout>
            </ProtectedRoute>
          } />
          <Route path="/edt/:edtId/affectation/nouveau" element={
            <ProtectedRoute allowedRoles={OPERATION_VIEW_ROLES} capacite={{ module: 'web', action: 'operationnel' }}>
              <Layout breadcrumb={<><li><Link to="/">Accueil</Link></li><li className="separator">/</li><li><Link to="/edt">Emplois du temps</Link></li><li className="separator">/</li><li>Nouvelle affectation</li></>}>
                <AffectationNew />
              </Layout>
            </ProtectedRoute>
          } />
          {/* Écrans de la navigation réorganisée : routes dérivées de
              l'arborescence du menu (une seule source de vérité). */}
          {routesGeneriques()}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
        </Suspense>
      </BrowserRouter>
      </ToastProvider>
    </AuthProvider>
  )
}

export default App

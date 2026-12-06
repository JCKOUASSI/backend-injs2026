import api from './api'

/**
 * Service API du module SYGET intégré dans INJS LMD.
 * Consomme /api/syget/* et /api/interop/*.
 */

export const sygetApi = {
  // Référentiels & synchronisation
  syncReferentiels: () => api.post('/syget/sync-referentiels/'),
  // Remplissage du Paramétrage SYGET depuis le Tableau de bord Référentiels
  // (huit liaisons du contrat docs/liaisons-referentiels-syget.md).
  getParametrageLiaisons: () => api.get('/syget/parametrage/sync/'),
  pousserParametrage: (slugs) => api.post('/syget/parametrage/sync/', slugs ? { slugs } : {}),
  getFormations: () => api.get('/syget/formations/'),
  getModules: () => api.get('/syget/modules/'),
  getSpecialites: () => api.get('/syget/specialites/'),
  getTypesFormation: () => api.get('/syget/types-formation/'),

  // Groupes & séances
  getGroupes: () => api.get('/syget/groupes/'),
  createGroupe: (payload) => api.post('/syget/groupes/', payload),
  publierGroupe: (id) => api.post(`/syget/groupes/${id}/publier/`),
  genererPlanningGroupe: (id, payload) =>
    api.post(`/syget/groupes/${id}/generer-planning/`, payload),

  getSeances: () => api.get('/syget/seances/'),
  getConflits: () => api.get('/syget/seances/conflits/'),
  createSeance: (payload) => api.post('/syget/seances/', payload),
  publierSeance: (id) => api.post(`/syget/seances/${id}/publier/`),

  // Interop & Outbox Présences QR
  getInteropSeances: () => api.get('/interop/seances/'),
  depublierSeance: (seanceUuid, motif = '') =>
    api.post(`/interop/seances/${seanceUuid}/depublier/`, { motif }),
  getOutboxEvents: (nonConsommes = true) =>
    api.get(`/interop/evenements/?non_consommes=${nonConsommes ? 'true' : 'false'}`),
  acquitterEvent: (eventUuid) => api.post(`/interop/evenements/${eventUuid}/acquitter/`),

  // Référentiels INJS LMD en lecture (auditeurs, formateurs, salles)
  getAuditeursInjs: () => api.get('/formations/participants/?page_size=50').catch(() => ({ data: [] })),
  getFormateursInjs: () => api.get('/formateurs/list/').catch(() => ({ data: [] })),
  getSallesInjs: () => api.get('/formations/referentiels/salles/').catch(() => ({ data: [] })),
}

export default sygetApi

import React, { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'

export default function ScanEdtMobile() {
  const [params] = useSearchParams()
  const token = (params.get('token') || '').trim()

  const [chargement, setChargement] = useState(true)
  const [seance, setSeance] = useState(null)
  const [matricule, setMatricule] = useState('')
  const [envoi, setEnvoi] = useState(false)
  const [resultat, setResultat] = useState(null)
  const [erreur, setErreur] = useState('')

  useEffect(() => {
    if (!token) {
      setErreur('Aucun jeton QR détecté dans le lien.')
      setChargement(false)
      return
    }
    fetch(`/api/presences/seances-edt/scan-public/?token=${encodeURIComponent(token)}`)
      .then(async (res) => {
        const data = await res.json().catch(() => ({}))
        if (!res.ok) throw new Error(data.detail || 'QR Code introuvable ou expiré.')
        setSeance(data.seance || null)
      })
      .catch((err) => {
        setErreur(err.message || 'QR Code introuvable ou expiré.')
      })
      .finally(() => setChargement(false))
  }, [token])

  const valider = async (e) => {
    e.preventDefault()
    setErreur('')
    setResultat(null)
    if (!matricule.trim()) {
      setErreur('Veuillez saisir votre matricule (ex. INJS26-0001) ou code enseignant (ex. F001).')
      return
    }
    setEnvoi(true)
    try {
      const res = await fetch('/api/presences/seances-edt/scan-public/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          token,
          matricule: matricule.trim(),
          device_id: `ANDROID-${(navigator.userAgent || 'WEB').slice(0, 32)}`,
        }),
      })
      const data = await res.json().catch(() => ({}))
      if (!res.ok) throw new Error(data.detail || 'Impossible de valider la présence.')
      setResultat(data)
    } catch (err) {
      setErreur(err.message || 'Impossible de valider la présence.')
    } finally {
      setEnvoi(false)
    }
  }

  return (
    <div style={{
      minHeight: '100vh',
      background: 'linear-gradient(160deg, #0B3D91 0%, #1267D6 55%, #f1f5f9 55%)',
      padding: '24px 16px',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      fontFamily: 'system-ui, -apple-system, sans-serif',
    }}>
      <div style={{
        width: '100%',
        maxWidth: 440,
        background: '#ffffff',
        borderRadius: 18,
        boxShadow: '0 20px 50px rgba(15, 23, 42, 0.22)',
        overflow: 'hidden',
      }}>
        <div style={{
          background: 'linear-gradient(135deg, #0B3D91, #1267D6)',
          color: '#ffffff',
          padding: '20px 22px',
        }}>
          <div style={{ fontSize: 12, opacity: 0.85, fontWeight: 600, letterSpacing: '0.05em' }}>
            INJS LMD — PRÉSENCES QR
          </div>
          <h1 style={{ margin: '6px 0 0', fontSize: 20, fontWeight: 700 }}>
            Badgeage de séance
          </h1>
        </div>

        <div style={{ padding: '20px 22px' }}>
          {chargement && (
            <div style={{ textAlign: 'center', padding: '24px 0', color: '#475569' }}>
              Vérification du QR Code en cours…
            </div>
          )}

          {!chargement && seance && (
            <div style={{
              background: '#f8fafc',
              border: '1px solid #e2e8f0',
              borderRadius: 12,
              padding: '14px 16px',
              marginBottom: 18,
              fontSize: 14,
              color: '#1e293b',
            }}>
              <div style={{ fontWeight: 700, fontSize: 15, color: '#0B3D91', marginBottom: 6 }}>
                {seance.intitule}
              </div>
              <div><strong>Date :</strong> {seance.date} {seance.horaire ? `· ${seance.horaire}` : ''}</div>
              {seance.groupe && <div><strong>Groupe :</strong> {seance.groupe}</div>}
              {seance.salle && <div><strong>Salle :</strong> {seance.salle}</div>}
              {seance.enseignant && <div><strong>Enseignant :</strong> {seance.enseignant}</div>}
            </div>
          )}

          {erreur && (
            <div style={{
              background: '#fef2f2',
              border: '1px solid #fecaca',
              color: '#991b1b',
              borderRadius: 10,
              padding: '12px 14px',
              marginBottom: 16,
              fontSize: 14,
              fontWeight: 500,
            }}>
              {erreur}
            </div>
          )}

          {resultat && (
            <div style={{
              background: '#f0fdf4',
              border: '1px solid #bbf7d0',
              color: '#166534',
              borderRadius: 10,
              padding: '14px 16px',
              marginBottom: 16,
              fontSize: 14,
              fontWeight: 600,
            }}>
              ✓ {resultat.message}
            </div>
          )}

          {!chargement && seance && (
            <form onSubmit={valider}>
              <label style={{ display: 'block', fontSize: 13, fontWeight: 600, color: '#334155', marginBottom: 6 }}>
                Matricule étudiant ou code enseignant
              </label>
              <input
                type="text"
                value={matricule}
                onChange={(e) => setMatricule(e.target.value)}
                placeholder="Ex : INJS26-0001 ou F001"
                autoComplete="off"
                style={{
                  width: '100%',
                  boxSizing: 'border-box',
                  padding: '12px 14px',
                  fontSize: 16,
                  borderRadius: 10,
                  border: '1px solid #cbd5e1',
                  marginBottom: 14,
                }}
              />
              <button
                type="submit"
                disabled={envoi}
                style={{
                  width: '100%',
                  background: '#1267D6',
                  color: '#ffffff',
                  border: 'none',
                  borderRadius: 10,
                  padding: '13px 16px',
                  fontSize: 15,
                  fontWeight: 700,
                  cursor: envoi ? 'wait' : 'pointer',
                  opacity: envoi ? 0.7 : 1,
                }}
              >
                {envoi ? 'Validation en cours…' : 'Valider ma présence'}
              </button>
            </form>
          )}
        </div>
      </div>
    </div>
  )
}

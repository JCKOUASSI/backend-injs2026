#!/usr/bin/env bash
# =============================================================================
# Démarrage complet de l'environnement de démonstration INJS-LMD (mode local)
#
# Architecture utilisée dans la sandbox (une seule origine, zéro proxy maison) :
#   - « frontend » (port 3000) : build React servi PAR Django (PREVIEW_SPA=1),
#     donc l'application web, l'API et l'admin sont sur la même origine.
#   - « backend »  (port 8000) : Django en mode API uniquement (JSON à la racine).
#   - « syget »    (port 8001) : application SYGET (epdtinjs), proxifiée par le
#     backend sous /syget-app/ avec SSO (aucune fenêtre de connexion).
#   - « cron »     : worker de tâches planifiées (équivalent du service cron
#     Docker) ; il consomme aussi le sens retour SYGET → INJS LMD.
#
# Communication bidirectionnelle SYGET ↔ INJS LMD :
#   - aller  : proxy /syget-app/ (SSO X-INJS-LMD-USER) + pont Présences QR ;
#   - retour : flux d'événements SYGET intégré par `manage.py
#     tirer_evenements_syget` (pull, lancé par « cron »), ou par webhook push
#     signé HMAC sur POST /api/interop/webhook/syget/ (secret partagé
#     SYGET_WEBHOOK_SECRET généré dans backend/.env, transmis à epdtinjs en
#     PRESENCES_QR_WEBHOOK_SECRET ; PRESENCES_QR_WEBHOOK_URL doit être HTTPS).
#
# Le sandbox n'ayant pas Docker/PostgreSQL, la base utilisée est SQLite
# (USE_SQLITE=1 dans backend/.env). Le script est idempotent : il crée
# l'environnement virtuel, installe les dépendances, applique les migrations
# et charge les données de démo seulement si c'est nécessaire.
#
# Usage :
#   ./scripts/start_dev.sh            # démarre frontend(3000) + backend(8000) + syget(8001) + cron
#   ./scripts/start_dev.sh frontend   # application web (Django + SPA) sur 3000
#   ./scripts/start_dev.sh backend    # API Django sur 8000
#   ./scripts/start_dev.sh syget      # application SYGET (epdtinjs) sur 8001 (SSO actif)
#   ./scripts/start_dev.sh cron       # worker de tâches planifiées
#   FRONTEND_MODE=dev ./scripts/start_dev.sh frontend  # Vite + HMR (dev local réel)
# =============================================================================
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND="$ROOT/backend"
FRONTEND="$ROOT/frontend"
SYGET="$ROOT/epdtinjs"
VENV="$BACKEND/.venv"
SYGET_VENV="$SYGET/.venv"

log() { printf '\033[1;36m[start_dev]\033[0m %s\n' "$*"; }

ensure_backend() {
  if [ ! -x "$VENV/bin/python" ]; then
    log "Création de l'environnement virtuel Python…"
    python3 -m venv "$VENV"
  fi
  if [ ! -f "$VENV/.deps_ok" ] || [ "$BACKEND/requirements.txt" -nt "$VENV/.deps_ok" ]; then
    log "Installation des dépendances Python…"
    "$VENV/bin/pip" install --quiet --upgrade pip
    "$VENV/bin/pip" install --quiet -r "$BACKEND/requirements.txt"
    touch "$VENV/.deps_ok"
  fi
  if [ ! -f "$BACKEND/.env" ]; then
    log "Création de backend/.env (SQLite, développement)…"
    cat > "$BACKEND/.env" <<'ENV'
SECRET_KEY=django-insecure-dev-demo-key-1234567890
DEBUG=true
USE_SQLITE=1
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,.e2b.app
CORS_ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
CORS_ALLOWED_ORIGIN_REGEXES=^https://[a-z0-9-]+\.e2b\.app$
# Django CSRF accepte les wildcard hôtes (https://*.domaine), pas les regex.
CSRF_TRUSTED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000,https://*.e2b.app,http://*.e2b.app
FRONTEND_URL=http://localhost:3000
TRUST_FORWARDED_PROTO=1
USE_X_FORWARDED_HOST=1
DEV_FRAME_ANCESTORS=*
# Iframe d'aperçu (cookies tiers bloqués) : refresh/session/CSRF en SameSite=None
JWT_COOKIE_SAMESITE=None
JWT_COOKIE_SECURE=1
COOKIE_SAMESITE=None
# Démo uniquement : admin Django accessible sans cookie dans l'iframe (inertes en prod)
DEMO_ADMIN_AUTOLOGIN=1
ENV
  fi
  # Secret partagé SYGET ↔ INJS LMD (sens retour : webhook push signé HMAC).
  # Généré une seule fois, jamais versionné (backend/.env est ignoré par git).
  if ! grep -q '^SYGET_WEBHOOK_SECRET=' "$BACKEND/.env"; then
    log "Génération du secret d'interop SYGET (SYGET_WEBHOOK_SECRET)…"
    printf 'SYGET_WEBHOOK_SECRET=%s\n' "$(python3 -c 'import secrets;print(secrets.token_hex(32))')" \
      >> "$BACKEND/.env"
  fi
  log "Application des migrations…"
  (cd "$BACKEND" && USE_SQLITE=1 "$VENV/bin/python" manage.py migrate --noinput)
  if [ ! -f "$BACKEND/.seed_ok" ]; then
    log "Chargement des données de démonstration (une seule fois)…"
    (cd "$BACKEND" && USE_SQLITE=1 "$VENV/bin/python" seed_data.py) && touch "$BACKEND/.seed_ok"
  fi
  # Référentiels officiels INJS (écoles, mentions, 8 filières, cycles LMD,
  # modules officiels, lieux, volumes) : import idempotent depuis les JSON
  # versionnés de backend/referentiels/data/. Sans cette étape, une base
  # reconstruite après réinitialisation du bac à sable restait vide côté
  # référentiels (écran « Filières : 0 valeur »). Le marqueur est invalidé
  # dès qu'un fichier de données change.
  local marqueur_ref="$BACKEND/.referentiels_ok"
  if [ ! -f "$marqueur_ref" ] \
     || [ -n "$(find "$BACKEND/referentiels/data" -name '*.json' -newer "$marqueur_ref" -print -quit 2>/dev/null)" ]; then
    log "Import des référentiels officiels INJS (idempotent)…"
    (cd "$BACKEND" && USE_SQLITE=1 "$VENV/bin/python" manage.py importer_referentiels_injs) \
      && touch "$marqueur_ref"
  fi
  # Système LMD : niveaux/semestres puis maquettes/UE/ECUE officielles
  # (323 UE, 397 ECUE) depuis le jeu de données versionné de scolarite.
  # Ordre imposé : les cycles (import ci-dessus) et les niveaux doivent
  # exister avant la configuration des maquettes. Sans cette étape, les
  # cartes « Système LMD » restaient à 0 sur une base reconstruite.
  local marqueur_lmd="$BACKEND/.lmd_ok"
  if [ ! -f "$marqueur_lmd" ] \
     || [ "$BACKEND/scolarite/data/referentiel_offre_formation.json" -nt "$marqueur_lmd" ] \
     || [ "$BACKEND/scolarite/data/complement_referentiel_lmd_pdf.json" -nt "$marqueur_lmd" ]; then
    log "Référentiels LMD et maquettes officielles (idempotent)…"
    (cd "$BACKEND" && USE_SQLITE=1 "$VENV/bin/python" manage.py init_referentiels_lmd \
      && USE_SQLITE=1 "$VENV/bin/python" manage.py configurer_referentiel_injs \
      && USE_SQLITE=1 "$VENV/bin/python" manage.py completer_referentiel_lmd) \
      && touch "$marqueur_lmd"
  fi
}

ensure_frontend() {
  if [ ! -d "$FRONTEND/node_modules" ]; then
    log "Installation des dépendances npm…"
    (cd "$FRONTEND" && npm install --silent)
  fi
  if [ ! -f "$FRONTEND/.env" ]; then
    cat > "$FRONTEND/.env" <<'ENV'
# URLs relatives : l'application et l'API sont servies sur la même origine (Django)
VITE_API_URL=/api
VITE_ADMIN_URL=/admin/
# Aperçu en iframe : refresh aussi en stockage local (les cookies tiers peuvent être bloqués)
VITE_REFRESH_FALLBACK=1
ENV
  fi
}

build_frontend() {
  ensure_frontend
  log "Build de production du frontend (dist/)…"
  (cd "$FRONTEND" && VITE_DEMO_AUTOLOGIN=1 npm run build)
}

start_backend() {
  ensure_backend
  log "Démarrage de l'API Django sur http://0.0.0.0:8000"
  cd "$BACKEND"
  exec "$VENV/bin/python" manage.py runserver 0.0.0.0:8000
}

start_frontend() {
  if [ "${FRONTEND_MODE:-spa}" = "dev" ]; then
    # Développement local réel : Vite (3000) + API Django à lancer à côté (8000)
    ensure_frontend
    log "Mode dev Vite (HMR) sur http://0.0.0.0:3000 (pensez à lancer ./start_dev.sh backend)"
    cd "$FRONTEND"
    exec npm run dev
  fi
  # Mode par défaut : build React servi par Django sur 3000 (app + API + admin).
  build_frontend
  ensure_backend
  log "Démarrage application complète (Django + SPA) sur http://0.0.0.0:3000"
  cd "$BACKEND"
  exec env PREVIEW_SPA=1 "$VENV/bin/python" manage.py runserver 0.0.0.0:3000
}

start_cron() {
  ensure_backend
  log "Démarrage du worker de tâches planifiées (heartbeats / pointages / sessions / SYGET)"
  cd "$BACKEND"
  while true; do
    "$VENV/bin/python" manage.py process_mobile_heartbeats || true
    "$VENV/bin/python" manage.py auto_close_pointages --skip-heartbeat || true
    "$VENV/bin/python" manage.py auto_sessions || true
    # Sens retour SYGET → INJS LMD : consomme le flux d'événements de SYGET
    # (séances publiées/modifiées/clôturées) pour Présences QR et les EDT.
    "$VENV/bin/python" manage.py tirer_evenements_syget || true
    sleep 300
  done
}

secret_syget() {
  # Secret partagé du sens retour SYGET → INJS LMD (webhook push signé HMAC),
  # lu dans backend/.env où ensure_backend l'a généré.
  sed -n 's/^SYGET_WEBHOOK_SECRET=//p' "$BACKEND/.env" 2>/dev/null | head -n 1
}

ensure_syget() {
  if [ ! -x "$SYGET_VENV/bin/python" ]; then
    log "Création de l'environnement virtuel SYGET (epdtinjs)…"
    python3 -m venv "$SYGET_VENV"
  fi
  if [ ! -f "$SYGET_VENV/.deps_ok" ] || [ "$SYGET/requirements.txt" -nt "$SYGET_VENV/.deps_ok" ]; then
    log "Installation des dépendances SYGET…"
    "$SYGET_VENV/bin/pip" install --quiet --upgrade pip
    "$SYGET_VENV/bin/pip" install --quiet -r "$SYGET/requirements.txt"
    touch "$SYGET_VENV/.deps_ok"
  fi
  log "Application des migrations SYGET…"
  (cd "$SYGET" && DJANGO_USE_SQLITE=1 "$SYGET_VENV/bin/python" manage.py migrate --noinput)
  # Compte de démonstration pour le SSO (INJS_LMD_SSO_USERNAME, défaut admin).
  (cd "$SYGET" && DJANGO_USE_SQLITE=1 "$SYGET_VENV/bin/python" manage.py shell -c "
from django.contrib.auth import get_user_model
U = get_user_model()
u, _ = U.objects.get_or_create(username='admin', defaults={'is_superuser': True, 'is_staff': True, 'is_active': True})
u.is_superuser = True; u.is_staff = True; u.is_active = True; u.save()
print('SYGET admin OK')
" 2>/dev/null || true)
}

start_syget() {
  ensure_syget
  ensure_backend   # garantit la présence du secret partagé (backend/.env)
  local secret
  secret="$(secret_syget)"
  log "Démarrage de SYGET (epdtinjs) sur http://0.0.0.0:8001 (SSO INJS LMD actif)"
  # Sens retour SYGET → INJS LMD :
  #   - INJS_LMD_BASE_URL : backend INJS LMD joignable par SYGET ;
  #   - PRESENCES_QR_WEBHOOK_SECRET : secret HMAC du webhook de réception
  #     (POST /api/interop/webhook/syget/) ;
  #   - PRESENCES_QR_WEBHOOK_URL : à renseigner en production (HTTPS exigé par
  #     epdtinjs). Vide ici : le sandbox n'expose pas d'URL HTTPS joignable par
  #     SYGET, le sens retour passe alors par le pull (manage.py
  #     tirer_evenements_syget, lancé par la cible « cron »).
  cd "$SYGET"
  exec env DJANGO_USE_SQLITE=1 INJS_LMD_SSO_TRUSTED=1 \
    ALLOWED_HOSTS="localhost,127.0.0.1,.e2b.app" \
    DJANGO_SYGET_DEMO_DATE="${DJANGO_SYGET_DEMO_DATE:-2026-11-25}" \
    DJANGO_ALLOW_IFRAME=1 DJANGO_IFRAME_COOKIES=1 DJANGO_TRUST_PROXY_SSL=1 \
    INJS_LMD_BASE_URL="${INJS_LMD_BASE_URL:-http://127.0.0.1:8000}" \
    PRESENCES_QR_WEBHOOK_SECRET="$secret" \
    PRESENCES_QR_WEBHOOK_URL="${PRESENCES_QR_WEBHOOK_URL:-}" \
    "$SYGET_VENV/bin/python" manage.py runserver 0.0.0.0:8001
}

case "${1:-all}" in
  backend)  start_backend ;;
  frontend) start_frontend ;;
  syget)    start_syget ;;
  cron)     start_cron ;;
  all)
    ensure_backend
    build_frontend
    log "Lancement frontend(3000) + backend(8000) + syget(8001) + cron"
    "$0" frontend &
    PID_F=$!
    "$0" backend  &
    PID_B=$!
    "$0" syget    &
    PID_S=$!
    "$0" cron     &
    PID_C=$!
    trap 'kill $PID_F $PID_B $PID_S $PID_C 2>/dev/null || true' INT TERM EXIT
    wait -n
    ;;
  *)
    echo "Usage: $0 [all|frontend|backend|syget|cron]" >&2
    exit 1
    ;;
esac

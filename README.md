# Plateforme Digitale - Koperativ Saint-Louis du Nord

Architecture fintech Django : site vitrine public + CMS/Page Builder + espace membre (core banking) + Payment Engine.

## Modules

| App | Role |
|---|---|
| `apps.accounts` | Utilisateurs, roles, 2FA, devices, audit log, PIN (hache) |
| `apps.cms` | Apparence (couleurs, fonts, animations), Page Builder (blocks), produits, actualites, agences, FAQ |
| `apps.finance` | Membres (KYC), comptes, transactions (idempotentes + atomiques), prets, comptabilite en double ecriture |
| `apps.payments` | Payment Gateway Manager : MonCash, NatCash, Sogebank, Unitransfer, CAM Transfer (adapters + webhooks signes) |
| `apps.notifications` | SMS / Email / WhatsApp / Push via Celery |
| `apps.website` | Site vitrine public pilote 100% par le CMS |
| `apps.portal` | Espace membre : dashboard, transfert (PIN), depot, pret, releves, securite |

## Demarrage

```bash
cp .env.example .env    # remplir les valeurs
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver   # dev
# prod : gunicorn config.wsgi + Nginx + HTTPS + PostgreSQL + Redis + Celery
```

## Securite integree

- HSTS, HTTPS force, cookies Secure/HttpOnly/SameSite, CSP stricte, X-Frame-Options DENY
- Argon2 pour mots de passe ET PIN de transaction (jamais en clair, jamais au frontend)
- Rate limiting (connexion 5/min par IP, transferts 10/h)
- Verrouillage de compte apres echecs, historique de connexion, detection d'activite suspecte
- 2FA (TOTP) par membre, device management
- Audit trail immuable de toute requete modifiante
- Webhooks verifies par signature HMAC-SHA256 ; events invalides journalises et ignores
- Idempotency keys sur paiements et transactions
- Secrets uniquement via variables d'environnement (.env, jamais dans le code ou le frontend)
- Transactions atomiques avec `select_for_update` (pas de race condition sur les soldes)

## Brancher un nouveau provider

1. Ajouter un adapter dans `apps/payments/engine.py` (classe avec `initiate` + `check_status`)
2. L'enregistrer dans le dict `ADAPTERS`
3. Creer la ligne dans Admin -> Payment Providers et l'activer
4. Mettre le secret webhook dans l'env (`<CODE>_WEBHOOK_SECRET`)

## A faire avant production

- KYC/AML : procedure de conformite formelle
- Contrats + credentials officiels avec chaque provider avant d'activer
- Tests automatises (unit + integration sur le transaction engine)
- Backups PostgreSQL chiffres automatiques + plan de restauration teste
- Monitoring/alerting (Sentry, uptime)

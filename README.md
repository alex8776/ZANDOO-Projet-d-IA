<<<<<<< HEAD
# ZANDO — Marketplace e-commerce

Application e-commerce mettant en relation vendeurs et clients, en architecture
microservices : **client-service**, **vendor-service**, **admin-service**, chacun
un serveur FastAPI indépendant, partageant une base MySQL commune.

## Stack

- **Frontend** : HTML / CSS / JavaScript (vanilla, pas de framework)
- **Backend** : Python, FastAPI, SQLAlchemy 2.0
- **Base de données** : MySQL 8
- **Paiement** : API PawaPay (mobile money)
- **Sécurité** : JWT (access + refresh token), mots de passe hachés avec bcrypt (sel intégré), HTTPS en production

## Arborescence

```
zando/
├── database/
│   ├── schema.sql          # Schéma MySQL complet
│   └── seed_admin.py       # Script de création du premier compte admin
├── shared/                 # Code partagé par les 3 microservices
│   ├── config.py           # Variables d'environnement centralisées
│   ├── database.py         # Connexion SQLAlchemy
│   ├── models.py           # Modèles ORM (tables)
│   ├── schemas.py          # Schémas Pydantic (validation API)
│   ├── security.py         # Hachage mots de passe + JWT
│   ├── deps.py             # Dépendances FastAPI (auth, rôles)
│   └── pawapay.py          # Client HTTP pour l'API PawaPay
├── client-service/         # API interface Client — port 8001
├── vendor-service/         # API interface Vendeur — port 8002
├── admin-service/          # API interface Admin — port 8003
├── frontend/
│   ├── client/              # Site acheteurs
│   ├── vendor/              # Espace vendeur
│   └── admin/                # Back-office admin
├── docker-compose.yml
├── .env.example
└── README.md
```

## 1. Installation (sans Docker)

### Prérequis
- Python 3.11+
- MySQL 8 installé et démarré

### Étapes

```bash
# 1. Cloner / se placer dans le dossier du projet
cd zando

# 2. Copier le fichier d'environnement et le remplir
cp .env.example .env
# -> éditer .env : mot de passe MySQL, JWT_SECRET_KEY, clé PawaPay...

# 3. Créer la base de données
mysql -u root -p < database/schema.sql

# 4. Installer les dépendances de chaque service (ou un seul venv partagé)
python -m venv venv
source venv/bin/activate        # Windows : venv\Scripts\activate
pip install -r client-service/requirements.txt

# 5. Lancer chaque microservice dans un terminal séparé
cd client-service && uvicorn main:app --reload --port 8001
cd vendor-service && uvicorn main:app --reload --port 8002
cd admin-service  && uvicorn main:app --reload --port 8003

# 6. Créer le premier compte administrateur
python database/seed_admin.py
```

Chaque service expose sa documentation interactive Swagger :
- http://localhost:8001/docs (client)
- http://localhost:8002/docs (vendeur)
- http://localhost:8003/docs (admin)

### Lancer les frontends

Les fichiers HTML sont statiques — servez chaque dossier avec un petit serveur local
(ex. l'extension "Live Server" de VS Code, ou Python) :

```bash
cd frontend/client && python -m http.server 5500
cd frontend/vendor && python -m http.server 5501
cd frontend/admin  && python -m http.server 5502
```

Puis ouvrez http://localhost:5500 (client), 5501 (vendeur), 5502 (admin).

> Si vous changez les ports des frontends, pensez à les ajouter dans
> `ALLOWED_ORIGINS` du fichier `.env` (CORS).

## 2. Installation avec Docker

```bash
cp .env.example .env
# -> éditer .env

docker compose up --build
```

Cela démarre MySQL (avec le schéma importé automatiquement) + les 3 microservices.
Créez ensuite le compte admin :

```bash
docker compose exec admin-service python ../database/seed_admin.py
```

## 3. Comptes & rôles

- Un client s'inscrit librement depuis `frontend/client/register.html`
- Un vendeur s'inscrit librement depuis `frontend/vendor/register.html`, puis
  doit créer sa boutique depuis son tableau de bord avant de vendre
- Un admin **ne peut pas** s'auto-inscrire (aucune route API ne le permet) —
  il est créé uniquement via `database/seed_admin.py`

## 4. Intégration PawaPay

- `shared/pawapay.py` encapsule les appels de dépôt (achat client) et de
  décaissement (retrait vendeur)
- Les webhooks `/commandes/pawapay/webhook` (client-service) et
  `/dashboard/retraits/pawapay/webhook` (vendor-service) reçoivent la
  confirmation asynchrone de PawaPay et mettent à jour le statut de la
  commande / du retrait
- **Avant la mise en production** : vérifier le format exact des payloads
  PawaPay dans leur documentation officielle (les noms de champs peuvent
  différer légèrement de ce qui est utilisé ici) et implémenter la
  vérification de signature des webhooks

## 5. Notes de sécurité

- Les mots de passe sont hachés avec **bcrypt** (le sel est généré et stocké
  automatiquement dans le hash — pas besoin de colonne `salt` séparée)
- Les tokens JWT sont signés avec `JWT_SECRET_KEY` — à générer aléatoirement
  et à ne **jamais** committer dans le code
- Les refresh tokens sont stockés hachés en base et révocables
- En production, chaque service doit être servi en **HTTPS** (via un reverse
  proxy comme Nginx ou Traefik devant les 3 microservices)

## 6. Prochaines étapes possibles

- Upload réel d'images produits (actuellement placeholders visuels)
- Pagination avancée / tri sur la marketplace
- Notifications email/SMS (confirmation de commande, statut de retrait)
- Tests automatisés (pytest) pour chaque microservice
=======
"# ZANDOO-Projet-d-IA" 
>>>>>>> 5dd5d1f679c9bc86e828126d99437c1cda216f71

# 🎾 Corpo Padel — Plateforme de Gestion de Tournois

![Vue.js](https://img.shields.io/badge/Vue.js_3-35495E?style=flat&logo=vuedotjs&logoColor=4FC08D)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat&logo=fastapi&logoColor=white)
![Python](https://img.shields.io/badge/Python_3.11-3776AB?style=flat&logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-316192?style=flat&logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat&logo=docker&logoColor=white)
![Cypress](https://img.shields.io/badge/Cypress-17202C?style=flat&logo=cypress&logoColor=white)

Application web fullstack de gestion de tournois corporatifs de padel (inscriptions, constitution des équipes et poules, planification des matchs et suivi des classements en temps réel).  
*Projet réalisé en équipe Agile de 4 étudiants dans le cadre du cycle d'ingénieur informatique à **Polytech Tours**.*

> **Note :** Ce dépôt a été transféré depuis le dépôt GitLab universitaire de Polytech Tours à des fins de présentation portfolio (historique consolidé en un commit initial).

---

## ✨ Fonctionnalités Principales

- **Authentification & Sécurité :** Connexion par tokens **JWT**, gestion fine des rôles (**RBAC** : Administrateur / Joueur), protection anti-brute force (blocage après 5 tentatives) et sécurisation des accès aux ressources (prévention des failles IDOR).
- **Gestion des Joueurs & Équipes :** Création et administration des profils joueurs, composition des binômes et répartition par niveaux/poules.
- **Planning & Événements :** Planification des créneaux de matchs, affectation des terrains et calendrier interactif des rencontres.
- **Matchs & Classements en temps réel :** Saisie des scores, calcul automatique des points et mise à jour dynamique des tableaux de classement.

---

## 🛠️ Stack Technique & Architecture

- **Frontend :** Vue.js 3 (Composition API), Vue Router (navigation guards), Pinia (gestion d'état), Axios.
- **Backend :** Python, FastAPI, SQLAlchemy (ORM), Pydantic.
- **Base de données :** PostgreSQL (production) / SQLite (développement local).
- **Qualité, Tests & DevOps :** Pytest (tests unitaires et d'intégration backend), Cypress (tests End-to-End), Docker & CI/CD GitLab (~78 % de couverture de code).

```text
padel-tournament-manager/
├── backend/
│   ├── app/
│   │   ├── api/             # Endpoints REST (auth, joueurs, équipes, matchs, planning)
│   │   ├── core/            # Configuration, sécurité JWT, hashing & contrôle d'accès
│   │   ├── models/          # Modèles SQLAlchemy
│   │   ├── schemas/         # Validation des données (Pydantic)
│   │   ├── database.py      # Connexion et initialisation BDD
│   │   └── main.py          # Point d'entrée FastAPI
│   ├── tests/               # Suite de tests Pytest (auth, sécurité, logique métier)
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/      # Composants UI réutilisables
│   │   ├── router/          # Routes et protection par rôles
│   │   ├── services/        # Client Axios & intercepteurs JWT
│   │   ├── stores/          # Stores Pinia
│   │   └── views/           # Vues applicatives (Dashboard, Tournois, Planning, Profil)
│   ├── cypress/             # Tests E2E automatisés
│   └── package.json
└── docker-compose.yml       # Orchestration des services
```

---

## 👨‍💻 Contributions Principales (Amine KASSEMI)

- Conception et développement de l'**API REST** sous FastAPI et modélisation de la base de données relationnelle.
- Implémentation de la couche de **sécurité** (authentification JWT, gestion des permissions RBAC et correction des vulnérabilités IDOR).
- Développement des interfaces réactives sous **Vue.js 3** et intégration avec les stores Pinia.
- Mise en place des **tests automatisés** (Pytest / Cypress) et configuration du pipeline **CI/CD**.

---

## 🚀 Installation & Démarrage Rapide

### 1. Backend (FastAPI)
```bash
cd backend
python -m venv venv
source venv/bin/activate        # Linux / macOS
# venv\Scripts\activate         # Windows

pip install -r requirements.txt
cp .env.example .env
# Générer une clé secrète : python -c "import secrets; print(secrets.token_urlsafe(32))"
python -c "from app.database import init_db; init_db()"
uvicorn app.main:app --reload
```
*Documentation interactive Swagger accessible sur : `http://localhost:8000/docs`*

### 2. Frontend (Vue.js 3)
```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```
*Application accessible sur : `http://localhost:5173`*

### 🔐 Identifiants de démonstration
- **Email :** `admin@padel.com`
- **Mot de passe :** `Admin@2025!`

---

## 🧪 Exécution des Tests

```bash
# Tests Backend (Pytest)
cd backend && pytest --cov=app

# Tests End-to-End Frontend (Cypress)
cd frontend && npx cypress run
```

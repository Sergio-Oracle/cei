# 🎓 Système de Notation Avancé avec Maquette Pédagogique

## 📋 Description

Système complet de correction automatique d'examens avec IA, incluant :
- ✅ Gestion de la maquette pédagogique (Formation, Semestre, UE, EC)
- ✅ Authentification multi-rôles (Admin, Professeur, Étudiant)
- ✅ **Filtrage des sujets par professeur** (chaque professeur ne voit que ses propres sujets)
- ✅ Création de sujets liés aux ECs
- ✅ Correction automatique avec Claude Sonnet 4
- ✅ Correction en lot avec accès dossier
- ✅ Statistiques détaillées (moyenne, médiane, écart-type, etc.)
- ✅ Système de réclamations
- ✅ Export PDF et graphiques

## 🚀 Démarrage Rapide
```bash
# 1. Démarrer le système
./start_system.sh

# 2. Accéder à l'application
# Ouvrir dans le navigateur: http://localhost:5000
```

## 👥 Comptes de Test

### Professeurs
- **Email:** ahamadinasry@gmail.com
- **Password:** passer

- **Email:** zenerbounguele@gmail.com
- **Password:** passer

### Admin (à créer)
```bash
python create_admin.py
```

## 📚 Structure de la Maquette

### Formation
- **Master Télécommunications & Réseaux**
  - Options: Cybersécurité et DevOps
  - Niveau: Master 1

### Semestre 1 (30 crédits)
- **UEM111:** Informatique générale (3 ECs)
- **UEM112:** Spécialisation (3 ECs)
- **UEM113:** Approche objet et web services (3 ECs)
- **UEM114:** Déploiement et sécurité (3 ECs)
- **UEM115:** Professionnalisation (3 ECs)

### Semestre 2 (30 crédits)
- **UEM121:** Ingénierie des réseaux (2 ECs)
- **UEM122:** Spécialisation (2 ECs)
- **UEM123:** Services innovants (2 ECs)
- **UEM124:** Cybersécurité et IA (2 ECs)
- **UEM125:** Pratique managériale (3 ECs)

## 🔑 Fonctionnalités Clés

### Pour les Professeurs
1. **Création de sujets** liés à un EC
2. **Correction unique** (1 copie à la fois)
3. **Correction en lot** (dossier complet)
4. **Consultation des statistiques** (uniquement pour ses sujets)
5. **Gestion des réclamations**

### Pour les Étudiants
1. Consultation des notes
2. Téléchargement des corrections
3. Création de réclamations

### Pour les Admins
1. Gestion complète des utilisateurs
2. Vue d'ensemble de tous les sujets
3. Consultation de la maquette pédagogique

## 📊 Statistiques Disponibles

- 📈 Moyenne de la classe
- 📊 Médiane
- ⬆️ Note maximale
- ⬇️ Note minimale
- 📏 Écart-type
- ✅ Taux de réussite
- 📉 Distribution des notes (0-5, 5-10, 10-15, 15-20)

## 🗂️ Organisation des Fichiers
```
exam-grading-system/
├── app.py                 # Application Flask principale
├── models.py             # Modèles de base de données
├── utils.py              # Fonctions utilitaires
├── populate_maquette.py  # Script de peuplement
├── start_system.sh       # Script de démarrage
├── static/
│   ├── css/
│   │   ├── style.css
│   │   └── landing.css
│   ├── js/
│   │   └── app.js
│   └── uploads/          # Fichiers uploadés
├── templates/
│   ├── index.html
│   └── landing.html
└── exam_grading.db       # Base de données SQLite
```

## 🔧 Technologies Utilisées

- **Backend:** Flask, SQLAlchemy, Flask-JWT-Extended
- **Frontend:** Vanilla JavaScript, CSS3
- **IA:** Anthropic Claude Sonnet 4
- **Base de données:** SQLite, PostgreSQL 
- **Authentification:** JWT + Bcrypt

## 🆕 Nouveautés de cette Version

1. ✅ **Maquette pédagogique complète** (Formation → Semestre → UE → EC)
2. ✅ **Filtrage strict par professeur** (isolation des sujets)
3. ✅ **Liaison Sujet ↔ EC** (traçabilité pédagogique)
4. ✅ **Upload de dossier** pour correction en lot
5. ✅ **Calcul de l'écart-type** dans les statistiques
6. ✅ **Interface responsive** améliorée

## 📝 Notes Importantes

- Chaque professeur voit **UNIQUEMENT** ses propres sujets
- Les statistiques sont **filtrées** par professeur
- La correction en lot accepte des **dossiers complets**
- Les étudiants sont créés automatiquement si nécessaires
- Format des fichiers supportés: **PDF, DOCX, TXT**

## 🐛 Résolution de Problèmes

### Les statistiques affichent "undefined"
✅ **Résolu** - Le backend utilise maintenant camelCase

### Les notes sont à 0/20
✅ **Résolu** - Amélioration de l'extraction de scores avec 8 patterns regex

### Un professeur voit les sujets d'autres professeurs
✅ **Résolu** - Filtrage strict implémenté dans `/api/subjects`

## 📞 Support

Pour toute question ou problème, consultez les logs dans le terminal où l'application est lancée.

---
**Version:** 2.0 - Maquette Pédagogique & Filtrage Professeur
**Date:** Novembre 2025

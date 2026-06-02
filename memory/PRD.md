# Élan - Personal Stylist App PRD

## Overview
Application mobile de conseil vestimentaire personnalisé utilisant l'IA pour générer des tenues adaptées à la météo, au profil physique et aux préférences de style de l'utilisateur.

## Core Features

### 1. Onglet Tenue
- Génération de tenue basée sur la météo (température)
- Smart layering: t-shirt + pull + veste (pas juste une veste seule)
- Conseils couleur personnalisés selon le profil
- Conseils morphologie personnalisés
- Système de réactions: Like, Neutre, Dislike
- Feedback IA instantané (Entrée = ajustement direct)

### 2. Onglet Garde-robe
- Ajout de vêtements avec détection IA (catégorie, couleurs, marque)
- Organisation par catégories et marques
- Suppression de vêtements

### 3. Onglet Profil
- Genre (Homme, Femme, Non-binaire)
- Pays d'origine (17 pays avec drapeaux)
- Couleur de peau (12 teintes: Porcelaine à Ébène)
- Couleur des cheveux (14 options)
- Couleur des yeux (11 options)
- Morphologie (avec silhouettes illustrées, adaptées au genre)
- Taille (5 catégories)
- Style préféré (10 styles)
- Conseils personnalisés automatiques

## Tech Stack
- Frontend: Expo/React Native
- Backend: FastAPI + MongoDB
- IA: OpenAI GPT-4o-mini via Emergent LLM Key
- Météo: OpenWeatherMap API

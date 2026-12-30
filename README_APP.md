# Application web des TP de NLP

Ce site présente deux TP sur des commentaires Reddit en anglais : le prétraitement (TP1), puis la textométrie et la classification (TP2).

## Démarrer

1. Double-clique sur `start.bat`.
2. Deux fenêtres noires s'ouvrent : le backend et le frontend. **Laisse-les ouvertes.**
3. Le site s'ouvre tout seul sur http://127.0.0.1:5173

Pour arrêter, ferme les deux fenêtres noires.

Le site fonctionne seulement sur cet ordinateur, car les serveurs écoutent sur `127.0.0.1`.

### Démarrer à la main

Ouvre deux terminaux PowerShell à la racine du projet.

```powershell
# Terminal 1 : backend
cd backend
..\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```

```powershell
# Terminal 2 : frontend
cd frontend
npm.cmd run dev
```

### Sur un nouvel ordinateur

Il faut Python 3.12 et Node.js. À la racine du projet :

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

`start.bat` installe le frontend tout seul la première fois (avec Internet).

## Architecture

```
Navigateur                  Backend                      Fichiers du projet
React, port 5173   --->     FastAPI, port 8000   --->    models/best_model.joblib
                   JSON                                  results/*.json
                   <---                                  data/corpus_emotions.txt
```

- Le **frontend** affiche les pages. Il ne calcule aucun résultat de NLP.
- Le **backend** fait les calculs et renvoie les résultats en JSON.
- L'**API REST** est le lien entre les deux : une liste d'adresses que le frontend peut appeler.

| Fichier | Rôle |
|---|---|
| `backend/main.py` | Les adresses de l'API, la vérification des textes, CORS |
| `backend/pretraitement_tp1.py` | Les étapes du TP1, reprises du notebook |
| `backend/corpus_tp2.py` | Corpus, concordance et spécificités |
| `backend/test_api.py` | Les tests de l'API |
| `frontend/src/api.js` | Le seul fichier qui appelle le backend |
| `frontend/src/main.jsx` | Le menu et le message « backend éteint » |
| `frontend/src/ui.jsx` | Les cartes, les barres et les formulaires |
| `frontend/src/pages/` | Une page par fichier |

Le modèle SVM est chargé **une seule fois**, au démarrage. Il n'est jamais réentraîné. Le texte passe par la même fonction `clean()` que pendant l'entraînement (`src/common.py`).

## Les adresses de l'API

| Méthode | Adresse | Réponse |
|---|---|---|
| GET | `/api/health` | Le backend est-il allumé ? |
| POST | `/api/predict` | La classe et le score de chaque classe |
| POST | `/api/preprocess` | Tokens, mots vides, lemmes, étiquettes POS |
| GET | `/api/metrics` | Les résultats enregistrés et la matrice de confusion |
| GET | `/api/corpus` | Les totaux et la recherche dans les commentaires |
| GET | `/api/concordance?word=happy` | Le mot dans ses contextes |
| GET | `/api/specificities?part=joy` | Les mots typiques d'une partie |

La documentation complète, où l'on peut essayer chaque adresse, est sur http://127.0.0.1:8000/docs

## Comment le frontend appelle l'API

Exemple : tu écris une phrase et tu cliques sur « Classer ».

1. React envoie la phrase au backend, en JSON :
   ```js
   fetch("http://127.0.0.1:8000/api/predict", {
     method: "POST",
     headers: { "Content-Type": "application/json" },
     body: JSON.stringify({ text: "This is awful, I hate it." }),
   });
   ```
2. FastAPI vérifie le texte : ni vide, ni plus de 1000 caractères.
3. Le texte est nettoyé, puis le SVM calcule un score par classe.
4. Le backend répond (extrait) :
   ```json
   {
     "label": "negative",
     "scores": { "positive": -1.1541, "negative": 1.9794, "ambiguous": -1.4311, "neutral": -1.7034 }
   }
   ```
5. React affiche la classe et les barres.

**GET ou POST ?** GET sert à lire des données. POST sert ici à envoyer un texte à analyser.

**En cas d'erreur**, le backend renvoie le code 422 et un message en français, que le site affiche.

**CORS** : un navigateur bloque les appels d'un site vers une autre adresse, sauf si elle l'autorise. Ici, le backend autorise seulement le frontend (port 5173).

## À savoir expliquer

- **Les scores ne sont pas des probabilités.** Un SVM linéaire donne des scores de décision, positifs ou négatifs. Le plus grand gagne.
- **Le macro F1 sur test est de 0,643.** C'est la moyenne du F1 des quatre classes.
- **Deux nettoyages différents.** La page TP1 montre un nettoyage pédagogique. Le classifieur garde `!`, `?`, les chiffres et les emojis, comme pendant l'entraînement.
- **Le découpage du TP2** donne 16 831 occurrences et 3 806 formes. Les majuscules comptent. La liste des séparateurs a été choisie pour retrouver ces totaux ; quelques signes, comme les guillemets courbes `“ ”`, restent donc collés aux mots.
- **Les spécificités** sont recalculées en Python avec la loi hypergéométrique. Elles peuvent différer de celles d'iTrameur.

## Tester l'API

```powershell
.\.venv\Scripts\python.exe backend\test_api.py
```

## Problèmes fréquents

| Problème | Solution |
|---|---|
| « Le backend est éteint » | Relance `start.bat` et attends quelques secondes |
| « Port already in use » | Ferme les anciennes fenêtres noires, puis relance |
| Node.js introuvable | Installe-le depuis https://nodejs.org, puis relance |

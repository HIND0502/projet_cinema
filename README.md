# Cinéma : un gros budget garantit-il une grosse recette ?

Projet d'analyse des données (CI2, ISMAGI, 2026/2027).
Source : Wikipédia en anglais (https://en.wikipedia.org), textes sous licence CC BY-SA.

## Installation (Windows)

1. Installer **Python 3.11 ou plus** (https://www.python.org/downloads/) en cochant **Add python.exe to PATH**.
2. Installer **VS Code** et ses extensions **Python** et **Jupyter**.
3. Dans VS Code : **Fichier > Ouvrir le dossier**, choisir `projet_cinema` (celui qui contient ce README).
4. **Terminal > Nouveau terminal**, petite flèche à côté du `+`, choisir **Command Prompt**.
5. Taper, une ligne à la fois :

```
python -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
```

Mac ou Linux : `python3 -m venv .venv` puis `source .venv/bin/activate`.

## Étape 1 : collecter

1. Le contact envoyé à Wikipédia est déjà renseigné dans `code/01_collecte.py` (ligne `CONTACT`). Pour relancer la collecte, vous pouvez y mettre votre propre email ou le lien de votre GitHub.

2. Lancer : `python code/01_collecte.py`

Durée : environ 15 minutes. Si le script s'arrête, le relancer le même jour : il reprend où il en était.
Résultat : `brut/films_AAAA-MM-JJ.jsonl`. **Ne jamais modifier ce fichier.**

## Étape 2 : contrôler

Ouvrir `1_audit_donnees_brutes.ipynb`, choisir le noyau `.venv` en haut à droite, puis **Exécuter tout**.

## Étape 3 : nettoyer

1. Télécharger `title.basics.tsv.gz` et `title.ratings.tsv.gz` sur https://datasets.imdbws.com et les placer, sans les décompresser, dans un dossier `imdb/`. **Ne pas les mettre sur GitHub.**
2. Ouvrir `2_nettoyage.ipynb`, puis **Exécuter tout**.

Résultat : `propre/films.parquet` et `propre/films.csv`.

Le fichier brut complet n'est pas sur GitHub, car ses catégories citent quelques personnalités. `brut_github/` en contient une copie sans cette colonne. Les notebooks 1 et 2 ont besoin du fichier complet : lancer la collecte ou le demander à l'équipe.

*Information courtesy of IMDb (https://www.imdb.com). Used with permission.*

## Étape 4 : explorer

Ouvrir `3_exploration.ipynb`, puis **Exécuter tout**. Il lit `propre/films.parquet`.

## Étape 5 : transformer et réduire

Ouvrir `4_transformations_acp.ipynb`, puis **Exécuter tout**. Il a besoin de `imdb/films_imdb.parquet`, créé par le notebook 2.

## Étape 6 : lancer l'application

Depuis le dossier du projet :

```
.venv\Scripts\python.exe -m streamlit run app/Accueil.py
```

Ouvrir http://localhost:8501. Pour l'arrêter : Ctrl+C dans le terminal.
Sans le dossier `imdb/`, l'application fonctionne aussi : l'ACP utilise alors 4 variables au lieu de 6.

Pour importer un CSV, il doit contenir les colonnes `titre`, `annee`, `genre`, `duree` (minutes), `budget` et `recette` (dollars).

## Bonus : le modèle

Ouvrir `5_bonus_modele.ipynb`, puis **Exécuter tout**. Il crée `modele/modele.joblib`, utilisé par la page Prédiction. Si cette page dit que le modèle est illisible, exécuter de nouveau ce notebook.

## Organisation

| Élément | Contenu |
|---|---|
| `code/` | scripts |
| `cours/` | énoncé et chapitres du cours (PDF, non envoyés sur GitHub) |
| `brut/` | données collectées, jamais modifiées |
| `brut_github/` | copie des données brutes sans les catégories, pour GitHub |
| `imdb/` | fichiers officiels IMDb, non envoyés sur GitHub |
| `propre/` | données nettoyées et liste des films écartés |
| `1_audit_donnees_brutes.ipynb` | contrôle et audit |
| `2_nettoyage.ipynb` | nettoyage |
| `3_exploration.ipynb` | exploration et graphiques |
| `4_transformations_acp.ipynb` | transformations, sélection et ACP |
| `5_bonus_modele.ipynb` | bonus : comparaison de modèles |
| `modele/` | modèle enregistré pour la page Prédiction |
| `app/` | application Streamlit : `Accueil.py`, `commun.py` et `pages/` |
| `.streamlit/` | réglages de l'application |
| `figures/` | graphiques pour le rapport |

## En cas de problème

| Message | Solution |
|---|---|
| `python` n'est pas reconnu | essayer `py`, sinon réinstaller Python en cochant *Add to PATH* |
| `No module named ...` | `(.venv)` n'est pas affiché : relancer `.venv\Scripts\activate.bat` |
| `can't open file` | le mauvais dossier est ouvert : refaire l'étape 3 de l'installation |
| `list index out of range` dans le notebook | la collecte n'a pas encore été lancée |

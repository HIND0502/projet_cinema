"""
PARTIE 2 - Collecte des données (chapitre « Web scraping »)

1. On lit la liste des films américains de chaque année (Wikipédia en anglais).
2. On tire 40 films au hasard par année.
3. On ouvre la page de chaque film et on lit sa fiche (encadré de droite).

Les données sont gardées BRUTES : "$70 million [3]" reste du texte.
Une ligne du fichier = un film (format JSON Lines, convention du cours).

Lancer depuis le dossier du projet :   python code/01_collecte.py
"""

import json
import random
import re
import sys
import time
from datetime import date
from pathlib import Path
from urllib.parse import unquote, urljoin
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

# ------------------------------------------------------------ 1. Réglages
CONTACT = "https://github.com/HIND0502"   # email d'un membre ou lien de votre GitHub
SITE = "https://en.wikipedia.org"
ANNEES = range(2010, 2020)       # avant la fermeture des cinémas (Covid)
FILMS_PAR_ANNEE = 40

# Sélecteurs CSS, regroupés ici : si le site change, on corrige à un seul endroit
SEL_FILMS = "table.wikitable td i a[href]"       # titres de films (en italique)
SEL_FICHE = "table.infobox tr"                   # lignes de la fiche du film
SEL_CATEGORIES = "#mw-normal-catlinks li a"      # catégories en bas de page
SEL_IMDB = 'a[href*="imdb.com/title/tt"]'        # lien vers la fiche IMDb du film

# Nom de notre variable -> début du libellé dans la fiche
CHAMPS = {
    "date_sortie": "Release date",       # "Release date" ou "Release dates"
    "duree": "Running time",
    "pays": "Countr",                    # "Country" ou "Countries"
    "langue": "Language",
    "distributeur": "Distributed by",
    "societes": "Production compan",     # "company" ou "companies"
    "budget": "Budget",
    "recette": "Box office",
}

if "@" not in CONTACT and "github.com" not in CONTACT:
    sys.exit("Ouvrez code/01_collecte.py et complétez la ligne CONTACT.")

session = requests.Session()             # réutilise la connexion
session.headers["User-Agent"] = f"projet-cinema-ismagi/1.0 (contact : {CONTACT})"

DOSSIER = Path(__file__).resolve().parent.parent / "brut"
FICHIER = DOSSIER / f"films_{date.today()}.jsonl"
ERREURS = DOSSIER / f"erreurs_{date.today()}.txt"


# ----------------------------------------------------------- 2. Fonctions
def telecharger(url):
    """Renvoie le HTML de la page, ou None si on n'y arrive pas."""
    for essai in range(3):
        time.sleep(1.5)                  # politesse : au moins 1 s entre 2 requêtes
        try:
            r = session.get(url, timeout=20)
            if r.status_code in (429, 503):      # trop rapide : on ralentit
                print("   le site demande de ralentir : pause de 60 s")
                time.sleep(60)
                continue
            r.raise_for_status()                 # exception si code 4xx ou 5xx
            return r.text
        except requests.HTTPError as e:
            print("   erreur :", e)
            if r.status_code < 500:              # 404, 403 : inutile d'insister
                break
        except requests.RequestException as e:   # pas de réseau, délai dépassé
            print("   erreur :", e)
    with open(ERREURS, "a", encoding="utf-8") as f:
        f.write(url + "\n")                      # journal des URL en erreur
    return None


def extraire_liens(html):
    """Adresses des films d'une page « List of American films of ... »."""
    soup = BeautifulSoup(html, "html.parser")
    liens = {urljoin(SITE, a["href"]) for a in soup.select(SEL_FILMS)}
    # Les liens vers des pages pas encore écrites ne commencent pas par /wiki/
    return sorted(u for u in liens if u.startswith(SITE + "/wiki/"))


def extraire_film(html, url, annee):
    """Dictionnaire d'un film. Un champ absent de la fiche reste vide ("")."""
    soup = BeautifulSoup(html, "html.parser")
    titre = unquote(url.split("/wiki/")[1]).replace("_", " ")
    film = {"titre": titre, "annee": annee}
    film.update({champ: "" for champ in CHAMPS})

    for tr in soup.select(SEL_FICHE):
        th, td = tr.select_one("th"), tr.select_one("td")
        if th is None or td is None:
            continue
        libelle = th.get_text(" ", strip=True)
        for champ, debut in CHAMPS.items():
            if libelle.startswith(debut):
                film[champ] = td.get_text(" ", strip=True)

    # Les catégories serviront à trouver le genre. Minimisation : on écarte
    # « Films directed by ... » pour ne garder aucun nom de personne.
    noms = [a.get_text() for a in soup.select(SEL_CATEGORIES)]
    film["categories"] = [n for n in noms if "films" in n.lower() and " by " not in n]

    # Identifiant IMDb (tt...) : on lit seulement l'adresse du lien, sans ouvrir IMDb.
    # On prend le dernier lien, car la section « External links » est en bas de page.
    liens_imdb = soup.select(SEL_IMDB)
    film["imdb_id"] = re.search(r"tt\d+", liens_imdb[-1]["href"]).group() if liens_imdb else ""
    film["url"] = url
    film["date_collecte"] = str(date.today())
    return film


# ------------------------------------------------- 3. Programme principal
DOSSIER.mkdir(exist_ok=True)

# a) Que dit robots.txt ?
texte = telecharger(SITE + "/robots.txt")
if texte is None:
    sys.exit("robots.txt illisible : vérifiez votre connexion Internet.")
robots = RobotFileParser()
robots.parse(texte.splitlines())


def autorise(url):
    return robots.can_fetch(session.headers["User-Agent"], url)


# b) Listes de films, puis tirage au hasard
random.seed(42)                          # même tirage à chaque lancement
a_visiter = []
for annee in ANNEES:
    url = f"{SITE}/wiki/List_of_American_films_of_{annee}"
    html = telecharger(url) if autorise(url) else None
    liens = extraire_liens(html) if html else []
    tirage = random.sample(liens, min(FILMS_PAR_ANNEE, len(liens)))
    print(f"{annee} : {len(liens)} films dans la liste, {len(tirage)} tirés")
    a_visiter += [(annee, lien) for lien in tirage]

if not a_visiter:
    sys.exit("Aucun film trouvé : la structure du site a peut-être changé.")

# c) Reprise : si le script a été arrêté, on ne re-télécharge pas les films déjà lus
deja_lus = set()
if FICHIER.exists():
    with open(FICHIER, encoding="utf-8") as f:
        deja_lus = {json.loads(ligne)["url"] for ligne in f}
    print(len(deja_lus), "films déjà collectés aujourd'hui")

# d) Une page par film, une ligne ajoutée au fichier à chaque film
for i, (annee, url) in enumerate(a_visiter, start=1):
    if url in deja_lus or not autorise(url):
        continue
    print(f"{i}/{len(a_visiter)}", unquote(url.split("/wiki/")[1]))
    html = telecharger(url)
    if html:
        film = extraire_film(html, url, annee)
        with open(FICHIER, "a", encoding="utf-8") as f:
            f.write(json.dumps(film, ensure_ascii=False) + "\n")
        deja_lus.add(url)

print(f"\nTerminé : {len(deja_lus)} films dans {FICHIER}")

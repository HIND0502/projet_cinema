"""Fonctions partagées par toutes les pages de l'application."""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import streamlit as st
from sklearn import preprocessing
from sklearn.decomposition import PCA
from sklearn.impute import KNNImputer

sns.set_theme(style="whitegrid", palette=["#105A96", "#C8742A", "#2E9E8F"])
BLEU, ORANGE = "#105A96", "#C8742A"

PROJET = Path(__file__).resolve().parent.parent
FICHIER = PROJET / "propre" / "films.parquet"
FICHIER_IMDB = PROJET / "imdb" / "films_imdb.parquet"
FICHIER_MODELE = PROJET / "modele" / "modele.joblib"

COLONNES_REQUISES = ["titre", "annee", "genre", "duree", "budget", "recette"]
NOMBRES = ["annee", "duree", "budget", "recette"]
COLONNES_IMDB = ["note", "votes", "log_votes", "averageRating", "numVotes", "primaryTitle", "originalTitle",
                 "runtimeMinutes", "genres", "tconst"]           # jamais exportées
CLASSES = ["moins de 10 M$", "10 à 30 M$", "30 à 100 M$", "100 M$ et plus"]


# ------------------------------------------------------------ 1. Données
@st.cache_data
def charger():
    """Notre jeu de données propre (notebook 2)."""
    return pd.read_parquet(FICHIER)


def lire_csv(fichier):
    """Lit un CSV importé. Lève une ValueError avec un message clair s'il est inutilisable."""
    try:
        texte = fichier.getvalue().decode("utf-8-sig")
        premiere_ligne = texte.split("\n")[0]
        separateur = ";" if premiere_ligne.count(";") > premiere_ligne.count(",") else ","
        fichier.seek(0)
        df = pd.read_csv(fichier, sep=separateur, encoding="utf-8-sig", index_col=False)
    except (UnicodeDecodeError, pd.errors.ParserError, pd.errors.EmptyDataError):
        raise ValueError("Fichier illisible. Choisissez un vrai fichier CSV, enregistré en UTF-8, avec une ligne de titres.")

    absentes = [c for c in COLONNES_REQUISES if c not in df.columns]
    if absentes:
        raise ValueError(f"Colonne absente : {', '.join(absentes)}. "
                         f"Le fichier doit contenir : {', '.join(COLONNES_REQUISES)}.")

    for colonne in NOMBRES:                                   # un texte dans une colonne de nombres devient manquant
        df[colonne] = pd.to_numeric(df[colonne], errors="coerce").replace([np.inf, -np.inf], np.nan)
    for colonne in ["budget", "recette", "duree"]:
        df.loc[df[colonne] <= 0, colonne] = np.nan            # 0 ou négatif : valeur manquante déguisée
    df["titre"] = df["titre"].fillna("sans titre").astype(str)
    df["genre"] = df["genre"].fillna("Autre").astype(str)
    if len(films_complets(df)) == 0:
        raise ValueError("Aucun film n'a à la fois une année, un budget et une recette. Vérifiez que ce sont bien des nombres.")
    return df


def donnees():
    """Le CSV importé s'il y en a un, sinon notre jeu. Affiche la source dans la barre latérale."""
    if "import" in st.session_state:
        st.sidebar.info(f"Données : votre fichier **{st.session_state['nom_import']}**")
        return st.session_state["import"]
    if not FICHIER.exists():
        st.error("Le fichier propre/films.parquet est absent. Exécutez d'abord le notebook 2_nettoyage.ipynb.")
        st.stop()
    st.sidebar.info("Données : **notre jeu** (Wikipédia)")
    return charger()


def films_complets(df):
    """Garde les films dont le budget ET la recette sont connus, et ajoute les variables utiles."""
    films = df.dropna(subset=["annee", "budget", "recette"]).copy()
    films["annee"] = films["annee"].astype(int)
    films["budget_M"] = films["budget"] / 1e6
    films["recette_M"] = films["recette"] / 1e6
    films["ratio"] = films["recette"] / films["budget"]
    films["classe_budget"] = pd.cut(films["budget_M"], [0, 10, 30, 100, np.inf], right=False, labels=CLASSES)
    return films


def en_csv(df):
    """Prépare l'export : les colonnes IMDb sont toujours retirées."""
    sans_imdb = df.drop(columns=[c for c in COLONNES_IMDB if c in df.columns])
    return sans_imdb.to_csv(index=False).encode("utf-8-sig")


# ------------------------------------------------------------ 2. Préparation
def bornes_iqr(s):
    """Bornes de la règle 1,5 x IQR."""
    q1, q3 = s.quantile([0.25, 0.75])
    return q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1)


def compter_aberrants(s):
    bas, haut = bornes_iqr(s)
    return int(((s < bas) | (s > haut)).sum())


@st.cache_data
def preparer(df, manquants, aberrants, echelle):
    """Renvoie (avant, après, après mise à l'échelle). Budget et recette sont en log10, la durée en minutes."""
    avant = pd.DataFrame({"budget": np.log10(df["budget"]), "recette": np.log10(df["recette"]), "duree": df["duree"]})
    apres = avant.copy()

    if manquants == "Supprimer les lignes":
        apres = apres.dropna()
    elif manquants == "Médiane":
        apres = apres.fillna(apres.median())
    else:                                                     # kNN : moyenne des 5 films les plus proches
        mise = preprocessing.StandardScaler()
        rempli = KNNImputer(n_neighbors=5).fit_transform(mise.fit_transform(apres))
        apres = pd.DataFrame(mise.inverse_transform(rempli), columns=apres.columns, index=apres.index)

    if aberrants == "Écrêter (1,5 x IQR)":                    # ramène les extrêmes à la borne
        for colonne in apres:
            apres[colonne] = apres[colonne].clip(*bornes_iqr(apres[colonne]))

    outils = {"Standardisation": preprocessing.StandardScaler(), "Min-Max": preprocessing.MinMaxScaler(),
              "Robuste": preprocessing.RobustScaler()}
    reduit = apres.copy()
    if echelle in outils and len(apres) > 0:
        reduit = pd.DataFrame(outils[echelle].fit_transform(apres), columns=apres.columns, index=apres.index)
    return avant, apres, reduit


# ------------------------------------------------------------ 3. ACP
def variables_acp(films):
    """6 variables si tous les films sont dans le fichier IMDb, sinon 4. Renvoie (tableau, avec_imdb)."""
    X = pd.DataFrame({"budget (log)": np.log10(films["budget"]), "recette (log)": np.log10(films["recette"]),
                      "durée": films["duree"], "année": films["annee"]})
    if FICHIER_IMDB.exists() and "imdb_id" in films.columns:
        imdb = pd.read_parquet(FICHIER_IMDB).set_index("imdb_id")
        note, votes = films["imdb_id"].map(imdb["averageRating"]), films["imdb_id"].map(imdb["numVotes"])
        if note.notna().all() and votes.notna().all():
            X["note IMDb"], X["votes IMDb (log)"] = note, np.log10(votes)
            return X, True
    return X, False


def faire_acp(X):
    """ACP normée, comme le TP. Renvoie les coordonnées, la variance expliquée, le cercle et le cos2 par axe."""
    Z = preprocessing.scale(X)
    pca = PCA()
    coords = pca.fit(Z).transform(Z)
    k = X.shape[1]
    cercle = np.array([[np.corrcoef(Z[:, j], coords[:, a])[0, 1] for a in range(k)] for j in range(k)])
    cos2 = coords ** 2 / (coords ** 2).sum(axis=1, keepdims=True)
    return coords, pca.explained_variance_ratio_, cercle, cos2


# ------------------------------------------------------------ 4. Affichage
def montrer(fig):
    st.pyplot(fig)
    plt.close(fig)


def barres_reussite(films, seuil):
    """Part des films dont la recette dépasse `seuil` fois le budget, par classe de budget."""
    parts = films.groupby("classe_budget", observed=True)["ratio"].agg(n="size", part=lambda s: 100 * (s > seuil).mean())
    fig, ax = plt.subplots(figsize=(8, 3))
    sns.barplot(x=parts["part"].values, y=[f"{c} (n={n})" for c, n in parts["n"].items()], color=BLEU, width=0.6, ax=ax)
    ax.bar_label(ax.containers[0], fmt="%.0f %%", padding=3)
    ax.set(xlim=(0, 110), xlabel=f"films dont la recette dépasse {seuil} fois le budget (%)", ylabel="classe de budget",
           title="Part de films qui dépassent le seuil, par classe de budget")
    return fig


def limites():
    st.warning("""**Limites à garder en tête**
- **Recette n'est pas bénéfice** : les salles gardent une partie de la recette, et la publicité n'est pas comptée dans le budget.
- **Un lien n'est pas une cause** : budget et recette augmentent ensemble, cela ne prouve pas que l'un produit l'autre.
- **Les petits films ont souvent un budget inconnu** : ils sont sous-représentés ici.
- Les montants ne sont pas corrigés de l'inflation.""")

import matplotlib.pyplot as plt
import numpy as np
import plotly.express as px
import seaborn as sns
import streamlit as st

from commun import BLEU, ORANGE, donnees, films_complets, montrer

st.set_page_config(page_title="Exploration", layout="wide")
st.title("Exploration")
films = films_complets(donnees())

# ---------------------------------------------------------------- Filtres
st.sidebar.header("Filtres")
genres = st.sidebar.multiselect("Genre", sorted(films["genre"].unique()), placeholder="Tous les genres")
debut, fin = int(films["annee"].min()), int(films["annee"].max())
annees = st.sidebar.slider("Année", debut, fin, (debut, fin)) if debut < fin else (debut, fin)
paliers = [0, 1, 5, 10, 20, 30, 50, 100, 150, 200, 300, "max"]
bas, haut = st.sidebar.select_slider("Budget (millions de dollars)", paliers, value=(0, "max"))
maximum = films["budget_M"].max()
bas, haut = [maximum if palier == "max" else palier for palier in (bas, haut)]

choix = films[films["annee"].between(*annees) & films["budget_M"].between(bas, haut)]
if genres:                                                    # aucun genre choisi = tous les genres
    choix = choix[choix["genre"].isin(genres)]
n = len(choix)

if n == 0:
    st.warning("Aucun film ne correspond à ces filtres. Élargissez le budget, les années ou les genres.")
    st.stop()

c1, c2, c3 = st.columns(3)
c1.metric("Films sélectionnés", f"{n} sur {len(films)}")
c2.metric("Recette médiane", f"{choix['recette_M'].median():.1f} M$")
c3.metric("Recette > budget", f"{100 * (choix['ratio'] > 1).mean():.0f} %")
if n < 10:
    st.warning(f"Seulement {n} film(s) : ces résultats sont fragiles.")

# ---------------------------------------------------------------- Graphiques
onglet1, onglet2, onglet3, onglet4, onglet5 = st.tabs(["Budget et recette", "Distribution", "Genres", "Corrélations", "Films"])

with onglet1:
    position = np.where(choix["ratio"] > 1, "recette > budget", "recette ≤ budget")
    fig = px.scatter(choix, x="budget_M", y="recette_M", color=position, symbol=position, log_x=True, log_y=True,
                     hover_name="titre", hover_data={"annee": True, "genre": True, "budget_M": ":.1f", "recette_M": ":.1f"},
                     color_discrete_map={"recette > budget": BLEU, "recette ≤ budget": ORANGE},
                     symbol_map={"recette > budget": "circle", "recette ≤ budget": "x"},
                     labels={"budget_M": "budget (millions de dollars, échelle log)",
                             "recette_M": "recette (millions de dollars, échelle log)", "color": "", "symbol": ""},
                     title=f"Chaque point est un film (n={n})")
    petit, grand = choix["budget_M"].min(), choix["budget_M"].max()
    fig.add_scatter(x=[petit, grand], y=[petit, grand], mode="lines", name="recette = budget", line={"color": "black", "dash": "dash"})
    st.plotly_chart(fig)
    st.caption("Passez la souris sur un point pour voir le film. Au-dessus de la ligne, la recette dépasse le budget.")

with onglet2:
    nom = st.radio("Variable", ["recette", "budget"], horizontal=True)
    valeurs = choix[nom + "_M"]
    en_log = valeurs.nunique() > 1                            # une seule valeur : pas d'échelle log possible
    fig, ax = plt.subplots(figsize=(8, 3.5))
    sns.histplot(x=valeurs, bins=20 if en_log else 1, log_scale=en_log, color=BLEU, ax=ax)
    ax.axvline(valeurs.median(), color=ORANGE, linewidth=2, label=f"médiane : {valeurs.median():.1f} M$")
    ax.set(title=f"Répartition : {nom} (n={n})", xlabel=f"{nom} (millions de dollars{', échelle log' if en_log else ''})",
           ylabel="nombre de films")
    ax.legend()
    montrer(fig)

with onglet3:
    groupes = choix.groupby("genre")["recette_M"].agg(["median", "size"]).sort_values("median", ascending=False)
    fig, ax = plt.subplots(figsize=(8, 1.2 + 0.45 * len(groupes)))
    sns.barplot(x=groupes["median"].values, y=[f"{g} (n={k})" for g, k in groupes["size"].items()], color=BLEU, width=0.6, ax=ax)
    ax.bar_label(ax.containers[0], fmt="%.0f", padding=3)
    ax.margins(x=0.1)
    ax.set(title="Recette médiane par genre", xlabel="recette médiane (millions de dollars)", ylabel="")
    montrer(fig)
    st.caption("Les genres n'ont pas les mêmes budgets : l'écart ne vient pas forcément du genre.")

with onglet4:
    if n < 10:
        st.info("Il faut au moins 10 films pour calculer des corrélations.")
    else:
        tableau = choix.assign(**{"log budget": np.log10(choix["budget"]), "log recette": np.log10(choix["recette"])})
        corr = tableau[["log budget", "log recette", "duree", "annee"]].rename(columns={"duree": "durée", "annee": "année"}).corr()
        fig, ax = plt.subplots(figsize=(5.5, 4.2))
        sns.heatmap(corr, annot=True, fmt=".2f", cmap="PuOr_r", vmin=-1, vmax=1, square=True, linewidths=2,
                    cbar_kws={"label": "corrélation r"}, ax=ax)
        ax.set_title(f"Quelles variables évoluent ensemble ? (n={n})")
        montrer(fig)
        st.caption("Une corrélation n'est pas une cause. Case vide : la variable ne change pas dans la sélection.")

with onglet5:
    st.dataframe(choix[["titre", "annee", "genre", "budget_M", "recette_M", "ratio"]].round(2), hide_index=True,
                 column_config={"budget_M": "budget (M$)", "recette_M": "recette (M$)", "ratio": "recette / budget"})

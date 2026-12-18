import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from commun import BLEU, donnees, faire_acp, films_complets, montrer, variables_acp

st.set_page_config(page_title="Réduction (ACP)", layout="wide")
st.title("Réduction (ACP)")
st.write("L'ACP résume plusieurs variables par quelques axes. Elle donne une **carte des films**.")

films = films_complets(donnees()).dropna(subset=["duree"])
if len(films) < 10:
    st.warning(f"Il faut au moins 10 films avec budget, recette et durée. Il y en a {len(films)}.")
    st.stop()

X, avec_imdb = variables_acp(films)
if avec_imdb:
    st.info("ACP avec **6 variables** : budget, recette, durée, année, note et votes IMDb.")
    st.caption("Information courtesy of IMDb (https://www.imdb.com). Used with permission.")
else:
    st.info("ACP avec **4 variables** : budget, recette, durée et année. Les données IMDb sont absentes ou incomplètes "
            "pour ces films. Le README explique comment les ajouter.")

constantes = [c for c in X if X[c].nunique() == 1]
if constantes:
    st.warning(f"Variable retirée car elle ne change jamais : {', '.join(constantes)}.")
    X = X.drop(columns=constantes)
if X.shape[1] < 2:
    st.error("Il reste moins de 2 variables : l'ACP est impossible.")
    st.stop()

coords, variance, cercle, cos2 = faire_acp(X)
numeros = list(range(X.shape[1]))


def nom_axe(i):
    return f"axe {i + 1} ({100 * variance[i]:.0f} % de la variance)"


st.sidebar.header("Choix des axes")
a = st.sidebar.selectbox("Axe horizontal", numeros, format_func=nom_axe)
b = st.sidebar.selectbox("Axe vertical", [i for i in numeros if i != a], format_func=nom_axe)
st.metric("Information gardée par ces deux axes", f"{100 * (variance[a] + variance[b]):.0f} %")

onglet1, onglet2, onglet3 = st.tabs(["Variance expliquée", "Plan des films", "Cercle des corrélations"])
with onglet1:
    fig, ax = plt.subplots(figsize=(7, 3.5))
    barres = ax.bar([str(i + 1) for i in numeros], 100 * variance, color=BLEU, width=0.6)
    ax.bar_label(barres, fmt="%.0f %%", padding=3)
    ax.set(title=f"Part d'information portée par chaque axe (n={len(films)})", xlabel="Composante principale",
           ylabel="variance expliquée (%)", ylim=(0, 110))
    montrer(fig)
    st.write("Cumul :", " ; ".join(f"{i + 1} axe(s) = {v:.0f} %" for i, v in enumerate(100 * variance.cumsum())))

with onglet2:
    plan = pd.DataFrame({"titre": films["titre"].values, "x": coords[:, a], "y": coords[:, b], "cos2": cos2[:, a] + cos2[:, b],
                         "recette / budget": films["ratio"].values, "couleur": np.log10(films["ratio"].values).clip(-2, 2)})
    seuil = st.slider("Cacher les films mal représentés : cos2 minimal", 0.0, 0.9, 0.0, 0.1)
    visibles = plan[plan["cos2"] >= seuil]
    if len(visibles) == 0:
        st.warning("Aucun film n'atteint ce cos2. Baissez le seuil.")
    else:
        fig = px.scatter(visibles, x="x", y="y", color="couleur", color_continuous_scale="PuOr", range_color=(-2, 2), hover_name="titre",
                         hover_data={"x": False, "y": False, "couleur": False, "cos2": ":.2f", "recette / budget": ":.2f"},
                         labels={"x": nom_axe(a), "y": nom_axe(b)}, title=f"Carte des films (n={len(visibles)})", height=550)
        fig.update_traces(marker={"size": 9, "line": {"width": 0.5, "color": "grey"}})
        fig.update_coloraxes(colorbar={"title": "recette / budget", "tickvals": [-2, -1, 0, 1, 2],
                                       "ticktext": ["÷ 100", "÷ 10", "égal", "× 10", "× 100"]})
        st.plotly_chart(fig)
    st.caption("Passez la souris sur un point pour voir le film. Ne commentez que les films dont le cos2 est d'au moins 0,5.")

with onglet3:
    fig, ax = plt.subplots(figsize=(6, 6))
    ax.add_patch(plt.Circle((0, 0), 1, fill=False, color="black"))
    ax.axhline(0, color="grey", linewidth=1)
    ax.axvline(0, color="grey", linewidth=1)
    for numero, (x, y) in enumerate(cercle[:, [a, b]], start=1):
        ax.annotate("", xy=(x, y), xytext=(0, 0), arrowprops={"arrowstyle": "->", "color": BLEU, "lw": 2})
        recul = 1.08 + 0.02 * numero                          # décale un peu les numéros pour qu'ils ne se touchent pas
        ax.text(recul * x, recul * y, str(numero), ha="center", va="center", weight="bold")
    ax.set(xlim=(-1.2, 1.2), ylim=(-1.2, 1.2), aspect="equal", title="Cercle des corrélations", xlabel=nom_axe(a), ylabel=nom_axe(b))
    gauche, droite = st.columns([3, 2])
    with gauche:
        montrer(fig)
    droite.dataframe(pd.DataFrame({"n°": range(1, X.shape[1] + 1), "variable": X.columns, f"axe {a + 1}": cercle[:, a].round(2),
                                   f"axe {b + 1}": cercle[:, b].round(2)}), hide_index=True)
    droite.caption("Flèche longue : variable bien représentée. Flèches dans le même sens : variables liées. Angle droit : peu liées.")

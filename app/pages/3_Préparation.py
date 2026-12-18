import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
import streamlit as st

from commun import BLEU, ORANGE, compter_aberrants, donnees, en_csv, montrer, preparer

st.set_page_config(page_title="Préparation", layout="wide")
st.title("Préparation")
st.write("Testez des traitements sur le budget, la recette et la durée. Budget et recette sont traités en logarithme, "
         "car leurs valeurs sont très étalées.")
df = donnees()

if (df[["budget", "recette", "duree"]].notna().sum() < 2).any():
    st.error("Il faut au moins 2 valeurs connues pour le budget, la recette et la durée. Vérifiez le fichier importé.")
    st.stop()

with st.sidebar.form("traitements"):
    st.header("Traitements")
    manquants = st.radio("Valeurs manquantes", ["Supprimer les lignes", "Médiane", "kNN"])
    aberrants = st.radio("Valeurs aberrantes", ["Conserver", "Écrêter (1,5 x IQR)"])
    echelle = st.radio("Mise à l'échelle", ["Aucune", "Standardisation", "Min-Max", "Robuste"])
    st.form_submit_button("Appliquer", type="primary")

avant, apres, reduit = preparer(df, manquants, aberrants, echelle)
if len(apres) == 0:
    st.warning("Aucun film n'a à la fois un budget, une recette et une durée. Choisissez « Médiane » ou « kNN ».")
    st.stop()

if manquants != "Supprimer les lignes":
    st.warning("Les valeurs remplacées sont **estimées**, pas réelles. La page « Réponse et simulation » ne les utilise jamais.")
if aberrants != "Conserver":
    st.warning("Écrêter change les montants de vrais films. Dans notre étude, nous avons choisi de conserver ces valeurs.")

onglet1, onglet2, onglet3 = st.tabs(["Avant / après", "Mise à l'échelle", "Export CSV"])
with onglet1:
    st.dataframe(pd.DataFrame({
        "avant": [len(avant), avant.isna().sum().sum(), sum(compter_aberrants(avant[c]) for c in avant)],
        "après": [len(apres), apres.isna().sum().sum(), sum(compter_aberrants(apres[c]) for c in apres)],
    }, index=["films", "valeurs manquantes", "valeurs signalées par 1,5 x IQR"]))

    UNITES = {"budget": "log10 du budget en dollars (7 = 10 M$)", "recette": "log10 de la recette en dollars (7 = 10 M$)",
              "duree": "durée (minutes)"}
    variable = st.selectbox("Variable à regarder", list(UNITES))
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.5), sharex=True, sharey=True)
    for ax, valeurs, nom, couleur in [(axes[0], avant[variable].dropna(), "Avant", BLEU), (axes[1], apres[variable], "Après", ORANGE)]:
        sns.histplot(x=valeurs, bins=20, color=couleur, ax=ax)
        ax.set(title=f"{nom} (n={len(valeurs)})", ylabel="nombre de films", xlabel=UNITES[variable])
    montrer(fig)
    if aberrants != "Conserver":
        st.caption("Après l'écrêtage, les valeurs extrêmes sont ramenées à la borne : une barre peut grandir au bord.")

with onglet2:
    st.write(f"Mise à l'échelle choisie : **{echelle}**")
    mesures = ["mean", "std", "min", "median", "max"]
    st.write("Avant la mise à l'échelle (budget et recette en log10)")
    st.dataframe(apres.agg(mesures).round(2))
    st.write("Après la mise à l'échelle")
    st.dataframe(reduit.agg(mesures).round(2))
    st.caption("Standardisation : moyenne 0 et écart type 1. Min-Max : entre 0 et 1. Robuste : médiane 0, peu sensible aux extrêmes.")

with onglet3:
    prepare = df.loc[apres.index].copy()
    prepare["valeur_estimee"] = avant.loc[apres.index].isna().any(axis=1)        # vrai si au moins une valeur est remplacée
    prepare["budget"] = (10 ** apres["budget"]).round(0)
    prepare["recette"] = (10 ** apres["recette"]).round(0)
    prepare["duree"] = apres["duree"].round(1)
    if echelle != "Aucune":
        for colonne in reduit:
            prepare[colonne + "_echelle"] = reduit[colonne]
    st.dataframe(prepare.head(10), hide_index=True)
    st.download_button("Télécharger les données préparées (CSV)", en_csv(prepare), "films_prepares.csv", "text/csv", type="primary")
    st.caption("La colonne « valeur_estimee » indique les films dont une valeur a été remplacée. Aucune colonne IMDb n'est exportée.")

import joblib
import numpy as np
import pandas as pd
import streamlit as st

from commun import FICHIER_MODELE, limites

st.set_page_config(page_title="Prédiction", layout="wide")
st.title("Prédiction")
st.write("Le modèle estime si la recette d'un film dépassera **2 fois son budget**, avec ce que l'on sait avant la sortie.")


@st.cache_resource
def charger_modele():
    """Le modèle entraîné et évalué dans le notebook 5."""
    return joblib.load(FICHIER_MODELE)


try:
    infos = charger_modele()
except Exception:                                             # fichier absent, abîmé ou créé avec une autre version de scikit-learn
    st.error("Le modèle est absent ou illisible. Exécutez le notebook 5_bonus_modele.ipynb, puis rechargez la page.")
    st.stop()

modele, test, bornes = infos["modele"], infos["test"], infos["bornes"]
st.error(f"**Modèle peu fiable.** Sur {infos['n_test']} films de test, il donne {infos['bien_classes']} bonnes réponses. "
         f"Répondre toujours « réussite » en donne {infos['bien_classes_reference']}. C'est une démonstration, pas un conseil.")
if "import" in st.session_state:
    st.info("Le modèle a été entraîné sur notre jeu de films, pas sur votre fichier.")

with st.form("film"):
    c1, c2, c3 = st.columns(3)
    budget = c1.number_input("Budget (millions de dollars)", min_value=0.1, max_value=500.0, value=50.0, step=5.0)
    duree = c2.number_input("Durée (minutes)", min_value=40, max_value=300, value=int(bornes.loc["median", "duree"]))
    annee = c3.number_input("Année de sortie", min_value=2010, max_value=2030, value=2019)
    genre = c1.selectbox("Genre", infos["genres"])
    saison = c2.selectbox("Saison de sortie", ["hiver", "printemps", "été", "automne"])
    valider = st.form_submit_button("Estimer", type="primary")

if valider:
    film = pd.DataFrame([{"log_budget": np.log10(budget * 1e6), "duree": duree, "annee": annee, "genre": genre, "saison": saison}])
    proba = modele.predict_proba(film)[0, 1]

    hors = [nom for colonne, nom in [("log_budget", "budget"), ("duree", "durée"), ("annee", "année")]
            if not bornes.loc["min", colonne] <= film.loc[0, colonne] <= bornes.loc["max", colonne]]
    if hors:
        st.warning(f"En dehors des films connus du modèle : {', '.join(hors)}. L'estimation est encore moins sûre.")

    c1, c2 = st.columns(2)
    c1.metric("Probabilité estimée de réussite", f"{100 * proba:.0f} %")
    c2.metric("Part de réussites en général", f"{100 * infos['part_reussite']:.0f} %")
    st.write(f"Réponse du modèle : la recette **{'dépasserait' if proba > 0.5 else 'ne dépasserait pas'}** 2 fois le budget.")

    if infos["nom"] == "KNN":
        voisins = modele[-1].kneighbors(modele[:-1].transform(film), return_distance=False)[0]
        proches = infos["films"].iloc[voisins].copy()
        proches["budget"], proches["recette"] = proches["budget"] / 1e6, proches["recette"] / 1e6
        st.write(f"Le modèle regarde les {len(proches)} films les plus proches. "
                 f"**{(proches['ratio'] > 2).sum()} sur {len(proches)}** ont dépassé 2 fois leur budget :")
        st.dataframe(proches.round(2), hide_index=True,
                     column_config={"budget": "budget (M$)", "recette": "recette (M$)", "ratio": "recette / budget"})
        st.caption("La probabilité ne peut donc valoir que 0, 20, 40, 60, 80 ou 100 %. « 100 % » n'est jamais une certitude.")

st.subheader("Les limites du modèle")
st.dataframe(test.round(2))
st.markdown(f"""
- **Peu de films :** {infos['n_train']} pour apprendre et {infos['n_test']} pour tester, sortis de 2010 à 2019.
- **Il lui manque l'essentiel :** scénario, publicité, acteurs, suite d'un film connu.
- **« 2 fois le budget » est un repère approximatif** pour tenir compte de la part des salles et de la publicité.""")
limites()

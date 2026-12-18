import pandas as pd
import streamlit as st

from commun import COLONNES_REQUISES, donnees, films_complets, lire_csv

st.set_page_config(page_title="Données", layout="wide")
st.title("Données")

with st.expander("Importer votre fichier CSV", expanded=True):
    st.write("Colonnes obligatoires :", ", ".join(COLONNES_REQUISES) + ". Budget et recette en dollars, durée en minutes.")
    with st.form("import_csv"):
        fichier = st.file_uploader("Fichier CSV")              # le contenu est vérifié par lire_csv
        valider = st.form_submit_button("Utiliser ce fichier", type="primary")
    if valider and fichier is None:
        st.warning("Choisissez d'abord un fichier.")
    elif valider:
        try:
            st.session_state["import"] = lire_csv(fichier)
            st.session_state["nom_import"] = fichier.name
            st.success("Fichier chargé. Toutes les pages l'utilisent maintenant.")
        except ValueError as erreur:
            st.error(f"{erreur} Les données précédentes sont conservées.")
    if "import" in st.session_state and st.button("Revenir à notre jeu"):
        del st.session_state["import"]
        st.rerun()

df = donnees()
c1, c2, c3, c4 = st.columns(4)
c1.metric("Lignes (films)", len(df))
c2.metric("Colonnes", df.shape[1])
c3.metric("Valeurs manquantes", int(df.isna().sum().sum()))
c4.metric("Films avec budget et recette", len(films_complets(df)))

onglet1, onglet2 = st.tabs(["Premières lignes", "Valeurs manquantes"])
with onglet1:
    nombre = st.slider("Nombre de lignes à afficher", 5, 50, 10)
    st.dataframe(df.head(nombre), hide_index=True)
with onglet2:
    st.dataframe(pd.DataFrame({"type": df.dtypes.astype(str), "manquants": df.isna().sum(),
                               "manquants (%)": (100 * df.isna().mean()).round(1)}).sort_values("manquants", ascending=False))
    if "import" not in st.session_state:
        st.caption("Le budget manque bien plus souvent quand la recette est inconnue : ce n'est pas dû au pur hasard.")

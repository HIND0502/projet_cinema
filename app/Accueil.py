import streamlit as st

from commun import donnees, films_complets, limites

st.set_page_config(page_title="Budget et recette au cinéma", layout="wide")
st.title("Un gros budget garantit-il une grosse recette ?")
st.caption("Application d'aide à la décision pour un producteur ou un investisseur. Projet CI2, ISMAGI.")

df = donnees()
films = films_complets(df)
gros, petits = films[films["budget_M"] >= 100], films[films["budget_M"] < 10]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Films dans les données", len(df))
c2.metric("Avec budget et recette", len(films))
c3.metric("Recette médiane", f"{films['recette_M'].median():.0f} M$")
c4.metric("Recette > budget", f"{100 * (films['ratio'] > 1).mean():.0f} %")

st.subheader("La réponse en bref")
if len(gros) >= 10 and len(petits) >= 10:
    part_gros, part_petits = 100 * (gros["ratio"] > 1).mean(), 100 * (petits["ratio"] > 1).mean()
    st.markdown(f"""La recette dépasse le budget pour :
- **{part_gros:.0f} %** des films à 100 M\\$ et plus ({len(gros)} films) ;
- **{part_petits:.0f} %** des films à moins de 10 M\\$ ({len(petits)} films).""")
    if part_gros > part_petits:
        st.success("Un gros budget va avec de **meilleures chances**, mais il ne **garantit pas** une grosse recette.")
    else:
        st.info("Dans ces données, les films à gros budget ne dépassent pas plus souvent leur budget.")
else:
    st.info("Il faut au moins 10 gros films et 10 petits films pour comparer. Ces données n'en contiennent pas assez.")

st.subheader("Les pages")
st.markdown("""
1. **Données** : notre jeu ou votre fichier CSV.
2. **Exploration** : des graphiques qui suivent vos filtres.
3. **Préparation** : valeurs manquantes, valeurs aberrantes et mise à l'échelle.
4. **Réduction** : l'ACP, une carte des films.
5. **Réponse et simulation** : testez un budget, un genre et un seuil de réussite.
6. **Prédiction** (bonus) : un modèle simple et ses limites.""")

st.subheader("Source")
if "import" in st.session_state:
    st.write("Vous utilisez votre propre fichier. L'application ne vérifie pas sa source.")
else:
    st.markdown(f"""Wikipédia en anglais (https://en.wikipedia.org), textes sous licence CC BY-SA.
Date de collecte : **{df['date_collecte'].iloc[0]}**. Films sortis en salles de 2010 à 2019.""")
limites()

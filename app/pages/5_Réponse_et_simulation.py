import streamlit as st

from commun import barres_reussite, donnees, films_complets, limites, montrer

st.set_page_config(page_title="Réponse et simulation", layout="wide")
st.title("Réponse et simulation")
films = films_complets(donnees())

with st.sidebar.form("simulation"):
    st.header("Votre projet de film")
    budget = st.number_input("Budget (millions de dollars)", min_value=0.1, max_value=500.0, value=50.0, step=5.0)
    genre = st.selectbox("Genre", ["Tous les genres"] + sorted(films["genre"].unique()))
    seuil = st.radio("Réussite : la recette dépasse", [1, 2, 3], format_func=lambda k: f"{k} fois le budget")
    st.form_submit_button("Voir la réponse", type="primary")

# Films comparables : budget entre la moitié et le double de celui choisi, et même genre
compares = films[films["budget_M"].between(budget / 2, budget * 2)]
if genre != "Tous les genres":
    compares = compares[compares["genre"] == genre]
n = len(compares)

st.subheader("Films comparables au vôtre")
st.write(f"Budget entre {budget / 2:g} et {budget * 2:g} M\\$. Genre : {genre}.")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Films comparés", n)

if n == 0:
    st.warning("Aucun film comparable. Changez le budget ou choisissez « Tous les genres ».")
else:
    reussis = int((compares["ratio"] > seuil).sum())
    part = 100 * reussis / n
    c2.metric("Dépassent le seuil", f"{part:.0f} %")
    c3.metric("Même seuil, tous les films", f"{100 * (films['ratio'] > seuil).mean():.0f} %")
    c4.metric("Recette médiane", f"{compares['recette_M'].median():.0f} M$")

    if n < 10:
        st.warning(f"Seulement {n} film(s) comparé(s), moins de 10 : ce pourcentage est très fragile. Ne décidez pas avec ce seul chiffre.")
    phrase = f"Sur **{n}** film(s) comparable(s), **{reussis}** ont une recette supérieure à **{seuil} fois** leur budget, soit **{part:.0f} %**. "
    if part >= 75:
        st.success(phrase + "La plupart dépassent le seuil, mais ce n'est **pas garanti**.")
    elif part >= 50:
        st.info(phrase + "Au moins un film sur deux dépasse le seuil, mais le risque est **réel**.")
    else:
        st.error(phrase + "**Moins d'un film sur deux** dépasse le seuil : le pari est risqué.")

    if n >= 10:
        q1, q3 = compares["recette_M"].quantile([0.25, 0.75])
        st.write(f"La moitié centrale de ces films a une recette entre **{q1:.0f}** et **{q3:.0f} M\\$**.")
    with st.expander("Voir les films comparés"):
        st.dataframe(compares[["titre", "annee", "genre", "budget_M", "recette_M", "ratio"]].sort_values("ratio", ascending=False).round(2),
                     hide_index=True, column_config={"budget_M": "budget (M$)", "recette_M": "recette (M$)", "ratio": "recette / budget"})

st.subheader("Un gros budget garantit-il une grosse recette ?")
gros, petits = films[films["budget_M"] >= 100], films[films["budget_M"] < 10]
if len(gros) >= 10 and len(petits) >= 10:
    part_gros, part_petits = 100 * (gros["ratio"] > seuil).mean(), 100 * (petits["ratio"] > seuil).mean()
    if part_gros > part_petits + 5:
        debut = "Un gros budget va avec de meilleures chances, sans garantie"
    elif part_gros < part_petits - 5:
        debut = "Un gros budget va avec de moins bonnes chances"
    else:
        debut = "Petits et gros budgets ont des chances proches"
    st.markdown(f"**{debut}.** La recette dépasse {seuil} fois le budget pour **{part_gros:.0f} %** des {len(gros)} films à "
                f"100 M\\$ et plus, contre **{part_petits:.0f} %** des {len(petits)} films à moins de 10 M\\$.")
else:
    st.info("Moins de 10 gros films ou moins de 10 petits films : impossible de les comparer.")
montrer(barres_reussite(films, seuil))
limites()

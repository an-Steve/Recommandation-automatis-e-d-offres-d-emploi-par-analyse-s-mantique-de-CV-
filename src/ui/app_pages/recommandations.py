"""Page « Recommandations » : CV -> offres expliquées (POST /api/recommend)."""

import hashlib
from typing import Any, Dict

import streamlit as st

import api_client
from components import badges, format_date, run_async_job

SORT_RELEVANCE, SORT_RECENT = "Pertinence", "Plus récentes"
TIPS = ["Votre CV n'est pas conservé en entier : seul votre profil est enregistré.",
        "L'affinité mesure la proximité de sens entre votre CV et l'offre, pas une chance d'embauche.",
        "Les compétences « à renforcer » sont celles de l'offre que votre CV ne mentionne pas.",
        "Vous pourrez trier les résultats par pertinence ou par date de publication."]

CONTRACTS = ["CDI", "CDD", "Stage", "Alternance", "Freelance"]
TOP_K_CHOICES = [3, 5, 10]
DEGREE_LABEL = {0: "non détecté", 2: "Bac+2", 3: "Bac+3", 4: "Bac+4", 5: "Bac+5", 8: "Doctorat"}


def render_profile(profile: Dict[str, Any]) -> None:
    degree = DEGREE_LABEL.get(int(profile.get("parcours_academique") or 0), f"Bac+{profile.get('parcours_academique')}")
    years = float(profile.get("total_experience_years") or 0)
    with st.container(border=True):
        st.markdown("##### Votre profil tel que nous l'avons compris")
        facts = [("Poste visé", profile.get("target_role") or "—"), ("Niveau d'études", degree),
                 ("Expérience", f"{years:g} an{'s' if years >= 2 else ''}" if years else "—")]
        for col, (label, value) in zip(st.columns([2, 1, 1]), facts):
            col.caption(label)
            col.markdown(f"**{value}**")
        if profile.get("competences"):
            st.markdown(badges(profile["competences"], "gray"))
        st.caption("Si une information est fausse, vérifiez la lisibilité de votre CV : l'analyse repose sur son texte.")


def render_offer(rank: int, offer: Dict[str, Any], published: str | None) -> None:
    meta = " · ".join(x for x in (offer.get("company"), offer.get("location"), offer.get("type_de_contrat")) if x)
    meta += f" · Publiée le {format_date(published)}" if format_date(published) else " · Date de publication non précisée"
    with st.container(border=True):
        left, right = st.columns([5, 1.4], vertical_alignment="center")
        with left:
            st.markdown(f"#### {rank}. {offer.get('poste') or 'Poste non précisé'}")
            st.caption(meta or "—")
        with right:
            st.caption("Affinité")
            st.markdown(f"### {offer.get('final_score', 0)} :gray[/100]")
        if offer.get("matched_skills"):
            st.markdown("**Vous avez** " + badges(offer["matched_skills"], "green"))
        if offer.get("missing_skills"):
            st.markdown("**À renforcer** " + badges(offer["missing_skills"], "orange"))
        with st.expander("Pourquoi cette offre"):
            if offer.get("justification"):
                st.write(offer["justification"])
            if offer.get("conseils_candidature"):
                st.markdown(f":material/lightbulb: **Conseil.** {offer['conseils_candidature']}")
            scores = offer.get("scores") or {}
            detail = " · ".join(f"{label} {scores[k]:.2f}" for k, label in
                                (("dense", "Sémantique"), ("bm25", "Mots-clés"), ("reranker", "Reranker"))
                                if isinstance(scores.get(k), (int, float)))
            if detail:
                st.caption(detail)
        if offer.get("source_url"):
            st.link_button("Voir l'offre", offer["source_url"], icon=":material/open_in_new:")


def render_results(result: Dict[str, Any]) -> None:
    recs = result.get("recommendations") or []
    render_profile(result.get("profile") or {})
    st.markdown(f"### {len(recs)} offre{'s' if len(recs) > 1 else ''} pour vous")
    if not recs:
        st.info("Aucune offre ne correspond pour l'instant. Essayez d'élargir les contrats, les sites ou le lieu.", icon=":material/search_off:")
        return
    dates = api_client.published_dates(tuple(o["offre_id"] for o in recs))
    sort_choice = st.segmented_control("Trier par", [SORT_RELEVANCE, SORT_RECENT], default=SORT_RELEVANCE,
                                       key="reco_sort") or SORT_RELEVANCE
    if sort_choice == SORT_RECENT:  # date de publication décroissante ; à égalité, la meilleure affinité d'abord
        recs = sorted(recs, key=lambda o: (dates.get(o["offre_id"]) or "", o.get("final_score", 0)), reverse=True)
    else:
        recs = sorted(recs, key=lambda o: o.get("final_score", 0), reverse=True)
    st.caption("L'affinité compare le sens de votre CV et celui de l'offre. Ce n'est pas une probabilité d'embauche.")
    for i, offer in enumerate(recs, start=1):
        render_offer(i, offer, dates.get(offer["offre_id"]))
    if not result.get("persisted", True):
        st.caption("Ces résultats n'ont pas pu être enregistrés côté serveur.")


st.title("Trouvez les offres qui vous ressemblent")
st.markdown("Déposez votre CV. Nous le comparons au sens des offres collectées, "
            "et nous vous disons pourquoi chacune vous correspond, ou non.")

with st.form("cv_form", border=False):
    upload = st.file_uploader("Votre CV", type=["pdf", "docx"], help="PDF ou DOCX, un seul fichier.")
    contracts = st.pills("Contrats souhaités", CONTRACTS, selection_mode="multi",
                         help="Laissez vide pour ne pas filtrer.")
    options = api_client.filter_options()
    regions_label = {o["value"]: o["label"] for o in options["regions"]}
    places = st.multiselect("Lieu", list(regions_label), format_func=regions_label.get, placeholder="Partout",
                            help="« France » regroupe tous les lieux en France. Laissez vide pour ne pas filtrer.")
    sites = st.pills("Sites", api_client.SOURCES, selection_mode="multi",
                     format_func=api_client.SOURCE_LABEL.get, help="Laissez vide pour tous les sites.")
    top_k = st.segmented_control("Nombre d'offres", TOP_K_CHOICES, default=5)
    submitted = st.form_submit_button("Analyser mon CV", type="primary", icon=":material/search:")

if submitted:
    if upload is None:
        st.warning("Ajoutez d'abord votre CV.", icon=":material/upload_file:")
    else:
        content = upload.getvalue()
        key = hashlib.sha256(content + repr((contracts, sites, places, top_k)).encode()).hexdigest()
        if st.session_state.get("result_key") != key:  # même CV + mêmes choix : pas de nouvel appel
            try:
                st.session_state["result"] = run_async_job(
                    lambda: api_client.recommend_async(upload.name, content, contracts or [], top_k or 5, sites or [], places),
                    api_client.recommend_job, title="Analyse de votre CV", tips=TIPS)
                st.session_state["result_key"] = key
            except api_client.ApiError as err:
                st.session_state.pop("result", None)
                st.session_state.pop("result_key", None)
                st.error(str(err), icon=":material/error:")

if "result" in st.session_state:
    render_results(st.session_state["result"])

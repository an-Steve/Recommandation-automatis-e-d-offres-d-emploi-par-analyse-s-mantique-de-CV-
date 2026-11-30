"""Page « Mise à jour » : collecter de nouvelles offres pour un domaine (POST /api/jobs/scrape-daily)."""

from typing import Any, Dict

import pandas as pd
import streamlit as st

import api_client
from components import run_with_progress

ALL = "all"
LIMIT_CHOICES = [10, 20, 30, 50]
SECONDS_PER_OFFER = 48  # estimation indicative (une collecte de 10 offres par site a duré environ 8 minutes)
STAGES = [(0.0, "Collecte sur les sites"), (0.5, "Déduplication et sauvegarde"),
          (0.7, "Extraction des compétences"), (0.9, "Indexation")]
TIPS = ["Vous pouvez relancer sans risque : les offres déjà connues sont ignorées.",
        "Certains sites bloquent parfois la collecte ; le rapport final le signalera.",
        "Les nouvelles offres apparaîtront en premier dans la page Offres."]


def render_report(report: Dict[str, Any]) -> None:
    stats = report.get("statistiques_globales") or report.get("statistiques") or {}
    with st.container(border=True):
        st.markdown("##### Résultat de la collecte")
        cols = st.columns(4)
        for col, (label, key) in zip(cols, (("Collectées", "total_collecte_brute"), ("Nouvelles", "nouvelles_offres_sql"),
                                            ("Doublons ignorés", "doublons_ignores"), ("Indexées", "vecteurs_indexes_chroma"))):
            col.caption(label)
            col.markdown(f"### {stats.get(key, 0)}")

    per_source = stats.get("par_plateforme")
    if per_source:  # un seul domaine : le détail par site montre aussi qui a été bloqué
        frame = pd.DataFrame({"Site": [api_client.SOURCE_LABEL.get(s, s) for s in per_source],
                              "Offres collectées": list(per_source.values())})
        st.dataframe(frame, hide_index=True, alt="Nombre d'offres collectées par site")
        empty = [api_client.SOURCE_LABEL.get(s, s) for s, n in per_source.items() if not n]
        if empty:
            st.warning("Aucune offre reçue de : " + ", ".join(empty) + ". Le site a pu bloquer la collecte ; "
                       "vous pouvez relancer plus tard.", icon=":material/block:")
    details = report.get("details_par_secteur")
    if details:  # tous les domaines : un récapitulatif par domaine
        sectors = api_client.sectors()
        rows = [{"Domaine": sectors.get(d.get("secteur"), d.get("secteur")),
                 "Collectées": d.get("statistiques", {}).get("total_collecte_brute", 0),
                 "Nouvelles": d.get("statistiques", {}).get("nouvelles_offres_sql", 0)} for d in details]
        st.dataframe(pd.DataFrame(rows), hide_index=True, alt="Offres collectées et nouvelles par domaine")
    if stats.get("total_collecte_brute", 0) == 0:
        st.info("Rien n'a été collecté. Essayez un autre mot-clé ou une autre date.", icon=":material/search_off:")
    st.page_link("app_pages/offres.py", label="Voir les offres", icon=":material/list_alt:")


st.title("Mettre à jour la base")
st.markdown("Collectez les offres récentes d'un domaine : elles sont ajoutées à la base, analysées puis indexées. "
            "Les offres déjà connues sont ignorées, vous pouvez donc relancer sans risque.")
st.warning("La collecte dure de 2 à 10 minutes. Gardez cette page ouverte. Pendant ce temps, "
           "le serveur est occupé et l'analyse d'un CV sera plus lente.", icon=":material/schedule:")

sector_labels = api_client.sectors()
with st.form("scrape_form", border=False):
    domain_options = [ALL, *sector_labels]
    domain = st.selectbox("Domaine", domain_options, index=domain_options.index("it_data") if "it_data" in sector_labels else 0,
                          format_func=lambda c: "Tous les domaines (très long)" if c == ALL else sector_labels[c])
    query = st.text_input("Précision (facultatif)", placeholder="ex. data scientist",
                          help="Remplace le mot-clé du domaine. Les offres restent classées dans le domaine choisi.")
    sources = st.pills("Sites", api_client.SOURCES, selection_mode="multi", default=api_client.SOURCES,
                       format_func=lambda s: api_client.SOURCE_LABEL[s])
    regions_label = {o["value"]: o["label"] for o in api_client.filter_options()["regions"]}
    places = st.multiselect("Lieux (facultatif)", list(regions_label), format_func=regions_label.get,
                            placeholder="France entière",
                            help="Une collecte est lancée par lieu : la durée est multipliée d'autant.")
    c1, c2 = st.columns(2)
    limit = c1.segmented_control("Offres par site", LIMIT_CHOICES, default=20)
    day = c2.date_input("Date visée (facultatif)", value=None, format="DD/MM/YYYY",
                        help="Laissez vide pour les offres du jour.")
    submitted = st.form_submit_button("Lancer la collecte", type="primary", icon=":material/sync:")

if submitted:
    if not sources:
        st.warning("Choisissez au moins un site.", icon=":material/web:")
    else:
        per_domain_s = SECONDS_PER_OFFER * (limit or 20)  # mesuré une fois : ~8 min pour 10 offres par site (4 sites)
        try:
            st.session_state["scrape_report"] = run_with_progress(
                lambda: api_client.scrape_daily(domain, list(sources), limit or 20,
                                                query.strip() or None, day.isoformat() if day else None, places),
                title="Collecte en cours", stages=STAGES,
                typical_s=per_domain_s * (len(sector_labels) if domain == ALL else 1) * max(1, len(places)),
                tips=TIPS)
            api_client.clear_read_caches()
        except api_client.ApiError as err:
            st.session_state.pop("scrape_report", None)
            st.error(str(err), icon=":material/error:")

if "scrape_report" in st.session_state:
    render_report(st.session_state["scrape_report"])

"""Page « Offres » : parcourir et filtrer les offres de la base, de la plus récente à la plus ancienne.

Sources : GET /api/jobs (liste), POST /api/jobs/search-vector (recherche par sens).
Filtres à choix multiples (site, contrat, lieu) appliqués par le serveur ; tri et pagination faits ici.
"""

from typing import Any, Dict, List

import pandas as pd
import streamlit as st

import api_client

PAGE_SIZE = 25
MAX_FETCH = 1000  # une seule requête, puis tri et pagination ici
ALL = "Tous"


def years_label(value: Any) -> str:
    years = float(value or 0)
    return f"{years:g} an{'s' if years >= 2 else ''}" if years else "—"


def degree_label(value: Any) -> str:
    return f"Bac+{int(value)}" if value else "—"


def sort_recent(jobs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Date de publication, puis date d'ajout pour départager ; les dates manquantes finissent en bas."""
    return sorted(jobs, key=lambda j: (j.get("date_posted") or "", j.get("created_at") or ""), reverse=True)


def to_frame(jobs: List[Dict[str, Any]]) -> pd.DataFrame:
    """Une ligne par offre ; les dates deviennent de vraies dates pour un tri correct dans le tableau."""
    columns: Dict[str, Any] = {}
    columns.update({
        "Poste": [j.get("poste") for j in jobs],
        "Entreprise": [j.get("company") for j in jobs],
        "Lieu": [j.get("location") for j in jobs],
        "Contrat": [j.get("type_de_contrat") for j in jobs],
        "Site": [api_client.SOURCE_LABEL.get(j.get("source"), j.get("source")) for j in jobs],
        "Publiée le": pd.to_datetime([j.get("date_posted") for j in jobs], errors="coerce"),
        "Ajoutée le": pd.to_datetime([j.get("created_at") for j in jobs], errors="coerce", utc=True).tz_localize(None),
        "Études": [degree_label(j.get("niveau_etude_min")) for j in jobs],
        "Expérience": [years_label(j.get("min_experience_years")) for j in jobs],
        "Compétences": [j.get("competences_necessaires") or [] for j in jobs],
        "Annonce": [j.get("source_url") or None for j in jobs],
    })
    return pd.DataFrame(columns)


st.title("Les offres de la base")
st.markdown("Toutes les offres collectées, avec leur lieu, leur site d'origine et leurs dates. "
            "Les plus récentes d'abord.")

try:
    status = api_client.health()
except api_client.ApiError as err:
    st.error(str(err), icon=":material/error:")
    st.stop()

by_source = status.get("database", {}).get("repartition_sources", {})
total_db = status.get("database", {}).get("total_offres_sql", 0)
st.caption(f"{total_db} offres au total · " + " · ".join(
    f"{api_client.SOURCE_LABEL.get(s, s)} {n}" for s, n in sorted(by_source.items(), key=lambda kv: -kv[1])))

sector_labels = api_client.sectors()
options = api_client.filter_options()
site_label = {o["value"]: f"{o['label']} · {o['count']}" if "count" in o else o["label"] for o in options["sources"]}
contract_label = {o["value"]: f"{o['value']} · {o['count']}" if "count" in o else o["value"] for o in options["contracts"]}
region_label = {o["value"]: f"{o['label']} ({o['count']})" if "count" in o else o["label"] for o in options["regions"]}

with st.form("filters", border=False):
    c1, c2 = st.columns(2)
    sector_choice = c1.selectbox("Domaine", [ALL, *sector_labels], format_func=lambda c: c if c == ALL else sector_labels[c])
    place_choice = c2.multiselect("Lieu", list(region_label), format_func=region_label.get, placeholder="Toute la France et l'étranger",
                                  help="« France » regroupe tous les lieux en France. Les offres dont le lieu est seulement "
                                       "« France » ne ressortent qu'avec ce choix, pas avec une région.")
    source_choice = st.pills("Site", list(site_label), selection_mode="multi", format_func=site_label.get,
                             help="Aucun choix : tous les sites.")
    contract_choice = st.pills("Contrat", list(contract_label), selection_mode="multi", format_func=contract_label.get,
                               help="Aucun choix : tous les contrats.")
    query = st.text_input("Rechercher par sens (facultatif)", placeholder="ex. data scientist NLP, conducteur de travaux…",
                          help="Ne garde que les offres proches de votre recherche. "
                               "Ne porte que sur les offres déjà indexées.").strip()
    st.form_submit_button("Filtrer", icon=":material/filter_list:")

sector = None if sector_choice == ALL else sector_choice
try:
    data = api_client.list_jobs(sector, tuple(source_choice or ()), tuple(contract_choice or ()), tuple(place_choice),
                                MAX_FETCH, 0)
    jobs: List[Dict[str, Any]] = data.get("jobs", [])
    if query and jobs:
        by_id = {j["id"]: j for j in jobs}
        one_site = source_choice[0] if source_choice and len(source_choice) == 1 else None  # la recherche ne filtre qu'un site
        jobs = [by_id[h["job_id"]] for h in api_client.search_jobs(query, sector, one_site) if h.get("job_id") in by_id]
except api_client.ApiError as err:
    st.error(str(err), icon=":material/error:")
    st.stop()

state = (sector_choice, tuple(source_choice or ()), tuple(contract_choice or ()), tuple(place_choice), query)
if st.session_state.get("offers_state") != state:  # nouveau filtre : retour à la première page
    st.session_state["offers_state"] = state
    st.session_state["offers_page"] = 0
page = st.session_state.get("offers_page", 0)

if not jobs:
    st.info("Aucune offre ne correspond à ces filtres.", icon=":material/search_off:")
    st.stop()

jobs = sort_recent(jobs)
total = len(jobs)
pages = -(-total // PAGE_SIZE)
page = min(page, pages - 1)
visible = jobs[page * PAGE_SIZE:(page + 1) * PAGE_SIZE]

st.markdown(f"**{total} offre{'s' if total > 1 else ''}**")
if data.get("total", 0) > MAX_FETCH:
    st.caption(f"Seules les {MAX_FETCH} offres les plus récentes sont chargées : affinez avec les filtres.")
st.dataframe(
    to_frame(visible),
    hide_index=True,
    width="stretch",
    height=38 + 35 * len(visible),  # tout le tableau visible, sans défilement interne
    alt="Liste des offres d'emploi, une ligne par offre",
    column_config={  # largeurs en pixels : l'ensemble tient dans la page large, sans défilement horizontal
        "Poste": st.column_config.TextColumn(width=230),
        "Entreprise": st.column_config.TextColumn(width=140),
        "Lieu": st.column_config.TextColumn(width=140),
        "Contrat": st.column_config.TextColumn(width=65),
        "Site": st.column_config.TextColumn(width=95),
        "Publiée le": st.column_config.DateColumn(format="DD/MM/YYYY", width=95),
        "Ajoutée le": st.column_config.DatetimeColumn(format="DD/MM/YYYY", width=95),
        "Études": st.column_config.TextColumn(width=65),
        "Expérience": st.column_config.TextColumn(width=85),
        "Compétences": st.column_config.ListColumn(width=200),
        "Annonce": st.column_config.LinkColumn(display_text="Ouvrir", width=70),
    },
)

prev_col, label_col, next_col = st.columns([1, 2, 1], vertical_alignment="center")
if prev_col.button("Précédent", icon=":material/chevron_left:", disabled=page == 0):
    st.session_state["offers_page"] = page - 1
    st.rerun()
label_col.caption(f"Page {page + 1} sur {pages}")
if next_col.button("Suivant", icon=":material/chevron_right:", icon_position="right", disabled=page + 1 >= pages):
    st.session_state["offers_page"] = page + 1
    st.rerun()

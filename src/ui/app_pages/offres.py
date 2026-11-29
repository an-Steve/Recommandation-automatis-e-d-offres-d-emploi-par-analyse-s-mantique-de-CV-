"""Page « Offres » : parcourir et filtrer les offres de la base, de la plus récente à la plus ancienne.

Sources : GET /api/jobs (liste), POST /api/jobs/search-vector (recherche par sens).
Filtres à choix multiples (site, contrat, lieu) appliqués par le serveur ; tri et pagination faits ici.
"""

from typing import Any, Dict, List

import pandas as pd
import streamlit as st

import api_client
from i18n_theme import format_years, t, translate_sectors

PAGE_SIZE = 25
MAX_FETCH = 1000  # une seule requête, puis tri et pagination ici
ALL = "__all__"


def degree_label(value: Any) -> str:
    return f"Bac+{int(value)}" if value else "—"


def sort_recent(jobs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Date de publication, puis date d'ajout pour départager ; les dates manquantes finissent en bas."""
    return sorted(jobs, key=lambda j: (j.get("date_posted") or "", j.get("created_at") or ""), reverse=True)


def to_frame(jobs: List[Dict[str, Any]]) -> pd.DataFrame:
    """Une ligne par offre ; les dates deviennent de vraies dates pour un tri correct dans le tableau."""
    columns: Dict[str, Any] = {
        t("offers_col_role"): [j.get("poste") for j in jobs],
        t("offers_col_company"): [j.get("company") for j in jobs],
        t("offers_col_location"): [j.get("location") for j in jobs],
        t("offers_col_contract"): [j.get("type_de_contrat") for j in jobs],
        t("offers_col_site"): [api_client.SOURCE_LABEL.get(j.get("source"), j.get("source")) for j in jobs],
        t("offers_col_published"): pd.to_datetime([j.get("date_posted") for j in jobs], errors="coerce"),
        t("offers_col_added"): pd.to_datetime([j.get("created_at") for j in jobs], errors="coerce", utc=True).tz_localize(None),
        t("offers_col_studies"): [degree_label(j.get("niveau_etude_min")) for j in jobs],
        t("offers_col_experience"): [format_years(j.get("min_experience_years")) for j in jobs],
        t("offers_col_skills"): [j.get("competences_necessaires") or [] for j in jobs],
        t("offers_col_link"): [j.get("source_url") or None for j in jobs],
    }
    return pd.DataFrame(columns)


def render_page() -> None:
    st.title(t("offers_title"))
    st.markdown(t("offers_subtitle"))

    try:
        status = api_client.health()
    except api_client.ApiError as err:
        st.error(str(err), icon=":material/error:")
        return

    by_source = status.get("database", {}).get("repartition_sources", {})
    total_db = int(status.get("database", {}).get("total_offres_sql", 0) or 0)
    total_vec = int(status.get("vector_store", {}).get("total_vectors", 0) or 0)
    active_sources = sum(1 for n in by_source.values() if n)

    with st.container(border=True):
        s1, s2, s3 = st.columns(3)
        s1.caption(t("offers_stat_total"))
        s1.markdown(f"### {total_db}")
        s2.caption(t("offers_stat_indexed"))
        s2.markdown(f"### {total_vec}")
        s3.caption(t("offers_stat_sources"))
        s3.markdown(f"### {active_sources}")
        if by_source:
            st.caption(
                " · ".join(
                    f"{api_client.SOURCE_LABEL.get(s, s)} {n}"
                    for s, n in sorted(by_source.items(), key=lambda kv: -kv[1])
                )
            )

    if total_db == 0:
        st.info(t("reco_empty_db_info"), icon=":material/inbox:")
        st.page_link("app_pages/mise_a_jour.py", label=t("offers_empty_db_cta"), icon=":material/sync:")
        return

    sector_labels = translate_sectors(api_client.sectors())
    options = api_client.filter_options()
    site_label = {o["value"]: f"{o['label']} · {o['count']}" if "count" in o else o["label"] for o in options["sources"]}
    contract_label = {o["value"]: f"{o['value']} · {o['count']}" if "count" in o else o["value"] for o in options["contracts"]}
    region_label = {o["value"]: f"{o['label']} ({o['count']})" if "count" in o else o["label"] for o in options["regions"]}

    with st.form("filters", border=False):
        c1, c2 = st.columns(2)
        domain_labels = {ALL: t("offers_all"), **sector_labels}
        sector_choice = c1.selectbox(
            t("offers_domain"),
            list(domain_labels),
            format_func=domain_labels.get,
        )
        place_choice = c2.multiselect(
            t("offers_place"),
            list(region_label),
            format_func=region_label.get,
            placeholder=t("offers_place_placeholder"),
            help=t("offers_place_help"),
        )
        source_choice = st.pills(
            t("offers_site"),
            list(site_label),
            selection_mode="multi",
            format_func=site_label.get,
            help=t("offers_site_help"),
        )
        contract_choice = st.pills(
            t("offers_contract"),
            list(contract_label),
            selection_mode="multi",
            format_func=contract_label.get,
            help=t("offers_contract_help"),
        )
        query = st.text_input(
            t("offers_query"),
            placeholder=t("offers_query_placeholder"),
            help=t("offers_query_help"),
        ).strip()
        st.form_submit_button(t("offers_filter_btn"), type="primary", icon=":material/filter_list:")

    sector = None if sector_choice == ALL else sector_choice
    try:
        data = api_client.list_jobs(
            sector,
            tuple(source_choice or ()),
            tuple(contract_choice or ()),
            tuple(place_choice),
            MAX_FETCH,
            0,
        )
        jobs: List[Dict[str, Any]] = data.get("jobs", [])
        if query and jobs:
            by_id = {j["id"]: j for j in jobs}
            one_site = source_choice[0] if source_choice and len(source_choice) == 1 else None
            jobs = [by_id[h["job_id"]] for h in api_client.search_jobs(query, sector, one_site) if h.get("job_id") in by_id]
    except api_client.ApiError as err:
        st.error(str(err), icon=":material/error:")
        return

    state = (sector_choice, tuple(source_choice or ()), tuple(contract_choice or ()), tuple(place_choice), query)
    if st.session_state.get("offers_state") != state:  # nouveau filtre : retour à la première page
        st.session_state["offers_state"] = state
        st.session_state["offers_page"] = 0
    page = st.session_state.get("offers_page", 0)

    if not jobs:
        st.info(t("offers_none"), icon=":material/search_off:")
        return

    jobs = sort_recent(jobs)
    total = len(jobs)
    pages = -(-total // PAGE_SIZE)
    page = min(page, pages - 1)
    visible = jobs[page * PAGE_SIZE:(page + 1) * PAGE_SIZE]

    count_key = "offers_count_many" if total > 1 else "offers_count_one"
    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
        st.markdown(f"**{t(count_key, n=total)}**")
        st.download_button(
            t("offers_export_csv"),
            data=to_frame(jobs).to_csv(index=False).encode("utf-8-sig"),
            file_name="jobmatch_offres.csv",
            mime="text/csv",
            icon=":material/download:",
            width="content",
        )

    if data.get("total", 0) > MAX_FETCH:
        st.caption(t("offers_max_fetch_note", max_fetch=MAX_FETCH))
    st.dataframe(
        to_frame(visible),
        hide_index=True,
        width="stretch",
        height=38 + 35 * len(visible),  # tout le tableau visible, sans défilement interne
        alt=t("offers_table_alt"),
        column_config={
            t("offers_col_role"): st.column_config.TextColumn(width=230),
            t("offers_col_company"): st.column_config.TextColumn(width=140),
            t("offers_col_location"): st.column_config.TextColumn(width=140),
            t("offers_col_contract"): st.column_config.TextColumn(width=65),
            t("offers_col_site"): st.column_config.TextColumn(width=95),
            t("offers_col_published"): st.column_config.DateColumn(format="DD/MM/YYYY", width=95),
            t("offers_col_added"): st.column_config.DatetimeColumn(format="DD/MM/YYYY", width=95),
            t("offers_col_studies"): st.column_config.TextColumn(width=65),
            t("offers_col_experience"): st.column_config.TextColumn(width=85),
            t("offers_col_skills"): st.column_config.ListColumn(width=200),
            t("offers_col_link"): st.column_config.LinkColumn(display_text=t("offers_open_link"), width=70),
        },
    )

    prev_col, label_col, next_col = st.columns([1, 2, 1], vertical_alignment="center")
    if prev_col.button(t("offers_prev"), icon=":material/chevron_left:", disabled=page == 0):
        st.session_state["offers_page"] = page - 1
        st.rerun()
    label_col.caption(t("offers_page_of", page=page + 1, pages=pages))
    if next_col.button(t("offers_next"), icon=":material/chevron_right:", icon_position="right", disabled=page + 1 >= pages):
        st.session_state["offers_page"] = page + 1
        st.rerun()


render_page()

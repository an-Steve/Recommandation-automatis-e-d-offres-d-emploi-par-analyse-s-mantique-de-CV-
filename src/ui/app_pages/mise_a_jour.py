"""Page « Mise à jour » : collecter de nouvelles offres pour un domaine (POST /api/jobs/scrape-daily)."""

from typing import Any, Dict

import pandas as pd
import streamlit as st

import api_client
from components import run_with_progress
from i18n_theme import t, translate_sectors

ALL = "all"
LIMIT_CHOICES = [10, 20, 30, 50]
SECONDS_PER_OFFER = 48  # estimation indicative (une collecte de 10 offres par site a duré environ 8 minutes)


def render_report(report: Dict[str, Any]) -> None:
    stats = report.get("statistiques_globales") or report.get("statistiques") or {}
    with st.container(border=True):
        st.markdown(f"##### {t('update_report_heading')}")
        cols = st.columns(4)
        for col, (label, key) in zip(
            cols,
            (
                (t("update_stat_collected"), "total_collecte_brute"),
                (t("update_stat_new"), "nouvelles_offres_sql"),
                (t("update_stat_dups"), "doublons_ignores"),
                (t("update_stat_indexed"), "vecteurs_indexes_chroma"),
            ),
        ):
            col.caption(label)
            col.markdown(f"### {stats.get(key, 0)}")

    per_source = stats.get("par_plateforme")
    if per_source:  # un seul domaine : le détail par site montre aussi qui a été bloqué
        frame = pd.DataFrame(
            {
                t("update_table_site"): [api_client.SOURCE_LABEL.get(s, s) for s in per_source],
                t("update_table_collected_offers"): list(per_source.values()),
            }
        )
        st.dataframe(frame, hide_index=True, alt=t("update_table_per_site_alt"))
        empty = [api_client.SOURCE_LABEL.get(s, s) for s, n in per_source.items() if not n]
        if empty:
            st.warning(t("update_blocked_warn", sites=", ".join(empty)), icon=":material/block:")
    details = report.get("details_par_secteur")
    if details:  # tous les domaines : un récapitulatif par domaine
        sectors = translate_sectors(api_client.sectors())
        rows = [
            {
                t("update_table_domain"): sectors.get(d.get("secteur"), d.get("secteur")),
                t("update_stat_collected"): d.get("statistiques", {}).get("total_collecte_brute", 0),
                t("update_stat_new"): d.get("statistiques", {}).get("nouvelles_offres_sql", 0),
            }
            for d in details
        ]
        st.dataframe(pd.DataFrame(rows), hide_index=True, alt=t("update_table_per_domain_alt"))
    if stats.get("total_collecte_brute", 0) == 0:
        st.info(t("update_nothing_collected"), icon=":material/search_off:")
    st.page_link("app_pages/offres.py", label=t("update_see_offers"), icon=":material/list_alt:")


st.title(t("update_title"))
st.markdown(t("update_subtitle"))
st.warning(t("update_warning"), icon=":material/schedule:")

sector_labels = translate_sectors(api_client.sectors())
with st.form("scrape_form", border=False):
    domain_labels = {ALL: t("update_all_domains"), **sector_labels}
    domain_options = list(domain_labels)

    c_dom, c_lim = st.columns([2, 1], vertical_alignment="bottom")
    domain = c_dom.selectbox(
        t("update_domain"),
        domain_options,
        index=domain_options.index("it_data") if "it_data" in sector_labels else 0,
        format_func=domain_labels.get,
    )
    limit = c_lim.segmented_control(t("update_limit"), LIMIT_CHOICES, default=20)

    sources = st.pills(
        t("update_sites"),
        api_client.SOURCES,
        selection_mode="multi",
        default=api_client.SOURCES,
        format_func=lambda s: api_client.SOURCE_LABEL[s],
    )

    with st.expander(t("update_advanced_expander"), icon=":material/tune:"):
        c_q, c_d = st.columns(2)
        query = c_q.text_input(
            t("update_query"),
            placeholder=t("update_query_placeholder"),
            help=t("update_query_help"),
        )
        day = c_d.date_input(
            t("update_date"),
            value=None,
            format="DD/MM/YYYY",
            help=t("update_date_help"),
        )
        regions_label = {o["value"]: o["label"] for o in api_client.filter_options()["regions"]}
        places = st.multiselect(
            t("update_places"),
            list(regions_label),
            format_func=regions_label.get,
            placeholder=t("update_places_placeholder"),
            help=t("update_places_help"),
        )

    est_sites = max(1, len(sources or api_client.SOURCES))
    est_mins = max(1, round((SECONDS_PER_OFFER * (limit or 20) * (est_sites / 4)) / 60))
    st.caption(t("update_estimate_caption", mins=est_mins, limit=limit or 20, sites=est_sites))
    submitted = st.form_submit_button(t("update_submit"), type="primary", icon=":material/sync:")

if submitted:
    if not sources:
        st.warning(t("update_warn_no_site"), icon=":material/web:")
    else:
        per_domain_s = SECONDS_PER_OFFER * (limit or 20)
        try:
            st.session_state["scrape_report"] = run_with_progress(
                lambda: api_client.scrape_daily(
                    domain,
                    list(sources),
                    limit or 20,
                    query.strip() or None,
                    day.isoformat() if day else None,
                    places,
                ),
                title=t("update_running_title"),
                stages=t("update_stages"),
                typical_s=per_domain_s * (len(sector_labels) if domain == ALL else 1) * max(1, len(places)),
                tips=t("update_tips"),
            )
            api_client.clear_read_caches()
        except api_client.ApiError as err:
            st.session_state.pop("scrape_report", None)
            st.error(str(err), icon=":material/error:")

if "scrape_report" in st.session_state:
    render_report(st.session_state["scrape_report"])

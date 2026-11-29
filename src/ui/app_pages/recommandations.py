"""Page « Recommandations » : CV -> offres expliquées (POST /api/recommend)."""

import hashlib
from typing import Any, Dict

import streamlit as st

import api_client
from components import badges, format_date, run_async_job
from i18n_theme import format_years, t

SORT_RELEVANCE, SORT_RECENT = "relevance", "recent"
CONTRACTS = ["CDI", "CDD", "Stage", "Alternance", "Freelance"]
TOP_K_CHOICES = [3, 5, 10]


def degree_label(level: Any) -> str:
    lvl = int(level or 0)
    mapping = {
        0: t("reco_degree_unknown"),
        2: "Bac+2",
        3: "Bac+3",
        4: "Bac+4",
        5: "Bac+5",
        8: t("reco_degree_phd"),
    }
    return mapping.get(lvl, f"Bac+{lvl}")


def render_profile(profile: Dict[str, Any]) -> None:
    degree = degree_label(profile.get("parcours_academique"))
    exp_str = format_years(profile.get("total_experience_years"))
    with st.container(border=True):
        st.markdown(f"##### {t('reco_profile_heading')}")
        facts = [
            (t("reco_target_role"), profile.get("target_role") or "—"),
            (t("reco_degree"), degree),
            (t("reco_experience"), exp_str),
        ]
        for col, (label, value) in zip(st.columns([2, 1, 1]), facts):
            col.caption(label)
            col.markdown(f"**{value}**")
        if profile.get("competences"):
            st.markdown(badges(profile["competences"], "gray"))
        st.caption(t("reco_profile_caption"))


def render_offer(rank: int, offer: Dict[str, Any], published: str | None) -> None:
    meta = " · ".join(x for x in (offer.get("company"), offer.get("location"), offer.get("type_de_contrat")) if x)
    formatted_pub = format_date(published)
    meta += f" · {t('reco_published_on', date=formatted_pub)}" if formatted_pub else f" · {t('reco_published_unknown')}"
    with st.container(border=True):
        left, right = st.columns([5, 1.4], vertical_alignment="center")
        with left:
            st.markdown(f"#### {rank}. {offer.get('poste') or t('reco_role_unknown')}")
            st.caption(meta or "—")
        with right:
            st.caption(t("reco_affinity"))
            st.markdown(f"### {offer.get('final_score', 0)} :gray[/100]")
        if offer.get("matched_skills"):
            st.markdown(f"**{t('reco_you_have')}** " + badges(offer["matched_skills"], "green"))
        if offer.get("missing_skills"):
            st.markdown(f"**{t('reco_to_strengthen')}** " + badges(offer["missing_skills"], "orange"))
        with st.expander(t("reco_why_offer")):
            if offer.get("justification"):
                st.write(offer["justification"])
            if offer.get("conseils_candidature"):
                st.markdown(f":material/lightbulb: **{t('reco_advice')}** {offer['conseils_candidature']}")
            scores = offer.get("scores") or {}
            detail = " · ".join(
                f"{label} {scores[k]:.2f}"
                for k, label in (
                    ("dense", t("reco_score_dense")),
                    ("bm25", t("reco_score_bm25")),
                    ("reranker", t("reco_score_reranker")),
                )
                if isinstance(scores.get(k), (int, float))
            )
            if detail:
                st.caption(detail)
        if offer.get("source_url"):
            st.link_button(t("reco_see_offer"), offer["source_url"], icon=":material/open_in_new:")


def render_results(result: Dict[str, Any]) -> None:
    recs = result.get("recommendations") or []
    render_profile(result.get("profile") or {})
    heading_key = "reco_offers_heading_many" if len(recs) > 1 else "reco_offers_heading_one"
    st.markdown(f"### {t(heading_key, n=len(recs))}")
    if not recs:
        st.info(t("reco_no_offers"), icon=":material/search_off:")
        return
    dates = api_client.published_dates(tuple(o["offre_id"] for o in recs))
    sort_labels = {
        SORT_RELEVANCE: t("reco_sort_relevance"),
        SORT_RECENT: t("reco_sort_recent"),
    }
    sort_choice = (
        st.segmented_control(
            t("reco_sort_label"),
            [SORT_RELEVANCE, SORT_RECENT],
            default=SORT_RELEVANCE,
            format_func=sort_labels.get,
            key="reco_sort",
        )
        or SORT_RELEVANCE
    )
    if sort_choice == SORT_RECENT:  # date de publication décroissante ; à égalité, la meilleure affinité d'abord
        recs = sorted(recs, key=lambda o: (dates.get(o["offre_id"]) or "", o.get("final_score", 0)), reverse=True)
    else:
        recs = sorted(recs, key=lambda o: o.get("final_score", 0), reverse=True)
    st.caption(t("reco_affinity_note"))
    for i, offer in enumerate(recs, start=1):
        render_offer(i, offer, dates.get(offer["offre_id"]))
    if not result.get("persisted", True):
        st.caption(t("reco_not_persisted"))


st.title(t("reco_title"))
st.markdown(t("reco_subtitle"))

with st.form("cv_form", border=False):
    upload = st.file_uploader(t("reco_upload_label"), type=["pdf", "docx"], help=t("reco_upload_help"))
    contracts = st.pills(
        t("reco_contracts_label"),
        CONTRACTS,
        selection_mode="multi",
        help=t("reco_contracts_help"),
    )
    options = api_client.filter_options()
    regions_label = {o["value"]: o["label"] for o in options["regions"]}
    places = st.multiselect(
        t("reco_place_label"),
        list(regions_label),
        format_func=regions_label.get,
        placeholder=t("reco_place_placeholder"),
        help=t("reco_place_help"),
    )
    sites = st.pills(
        t("reco_sites_label"),
        api_client.SOURCES,
        selection_mode="multi",
        format_func=api_client.SOURCE_LABEL.get,
        help=t("reco_sites_help"),
    )
    top_k = st.segmented_control(t("reco_topk_label"), TOP_K_CHOICES, default=5)
    submitted = st.form_submit_button(t("reco_submit"), type="primary", icon=":material/search:")

if submitted:
    if upload is None:
        st.warning(t("reco_warn_no_cv"), icon=":material/upload_file:")
    else:
        content = upload.getvalue()
        key = hashlib.sha256(content + repr((contracts, sites, places, top_k)).encode()).hexdigest()
        if st.session_state.get("result_key") != key:  # même CV + mêmes choix : pas de nouvel appel
            try:
                st.session_state["result"] = run_async_job(
                    lambda: api_client.recommend_async(
                        upload.name, content, contracts or [], top_k or 5, sites or [], places
                    ),
                    api_client.recommend_job,
                    title=t("reco_analyzing_title"),
                    tips=t("reco_tips"),
                )
                st.session_state["result_key"] = key
            except api_client.ApiError as err:
                st.session_state.pop("result", None)
                st.session_state.pop("result_key", None)
                st.error(str(err), icon=":material/error:")

if "result" in st.session_state:
    render_results(st.session_state["result"])

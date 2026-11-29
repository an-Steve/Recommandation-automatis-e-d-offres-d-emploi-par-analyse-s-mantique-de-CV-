"""Page « Recommandations » : CV -> offres expliquées (POST /api/recommend)."""

import hashlib
import html
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd
import streamlit as st

import api_client
from components import (
    badges,
    format_date,
    format_file_size,
    render_pdf_pages_b64,
    render_pdf_preview,
    run_async_job,
)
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


def recommendations_csv(recs: List[Dict[str, Any]], dates: Dict[str, str | None]) -> bytes:
    rows = [
        {
            t("offers_col_role"): o.get("poste") or "",
            t("offers_col_company"): o.get("company") or "",
            t("offers_col_location"): o.get("location") or "",
            t("offers_col_contract"): o.get("type_de_contrat") or "",
            t("reco_affinity"): o.get("final_score", 0),
            t("offers_col_published"): format_date(dates.get(o["offre_id"])) or "",
            t("reco_you_have"): ", ".join(o.get("matched_skills") or []),
            t("reco_to_strengthen"): ", ".join(o.get("missing_skills") or []),
            t("offers_col_link"): o.get("source_url") or "",
        }
        for o in recs
    ]
    return pd.DataFrame(rows).to_csv(index=False).encode("utf-8-sig")


def render_cv_uploader() -> Optional[Tuple[str, bytes]]:
    """Composant d'upload « Votre CV » : aperçu PDF en direct à la place de la pastille, repli pastille pour DOCX."""
    nonce = st.session_state.setdefault("cv_uploader_nonce", 0)
    uploader_key = f"cv_uploader_{nonce}"
    replacing = bool(st.session_state.get("cv_replacing", False))

    current_upload = st.session_state.get(uploader_key)
    if current_upload is not None:
        st.session_state["cv_file"] = (current_upload.name, current_upload.getvalue(), current_upload.size)
        st.session_state["cv_replacing"] = False
        replacing = False
    elif not replacing:
        # Si le fichier précédent était un non-PDF (DOCX), sa suppression via la croix native vide l'état
        prev = st.session_state.get("cv_file")
        if prev and not prev[0].lower().endswith(".pdf"):
            st.session_state.pop("cv_file", None)

    active_file = st.session_state.get("cv_file")
    is_pdf = bool(active_file and active_file[0].lower().endswith(".pdf"))
    show_pdf_preview = is_pdf and not replacing

    wrap_key = "cv_upload_hidden" if show_pdf_preview else "cv_upload_visible"
    with st.container(key=wrap_key):
        st.file_uploader(
            t("reco_upload_label"),
            type=["pdf", "docx"],
            help=t("reco_upload_help"),
            key=uploader_key,
        )

    if replacing and is_pdf:
        if st.button(t("cv_cancel_replace"), icon=":material/arrow_back:", key="btn_cv_cancel_replace", width="content"):
            st.session_state["cv_replacing"] = False
            st.rerun()

    if show_pdf_preview and active_file is not None:
        filename, content, size_bytes = active_file
        pdf_hash = hashlib.sha256(content).hexdigest()
        total_pages, _ = render_pdf_pages_b64(pdf_hash, content)
        size_str = format_file_size(size_bytes)
        pages_part = ""
        if total_pages > 0:
            pages_label = t("cv_pages_one") if total_pages == 1 else t("cv_pages_many", n=total_pages)
            pages_part = f" · {pages_label}"

        with st.container(key="cv_pdf_box"):
            with st.container(
                horizontal=True,
                horizontal_alignment="distribute",
                vertical_alignment="center",
                gap="small",
            ):
                st.markdown(
                    f'<div class="jm-pdf-meta">'
                    f'<span class="jm-pdf-name">{html.escape(filename)}</span>'
                    f'<span class="jm-pdf-size">{html.escape(size_str)}{html.escape(pages_part)}</span>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
                with st.container(
                    horizontal=True,
                    horizontal_alignment="right",
                    vertical_alignment="center",
                    gap="small",
                    width="content",
                ):
                    if st.button(
                        t("cv_replace"),
                        icon=":material/add:",
                        key="btn_cv_replace",
                        width="content",
                    ):
                        st.session_state["cv_replacing"] = True
                        st.session_state["cv_uploader_nonce"] = nonce + 1
                        st.rerun()
                    if st.button(
                        t("cv_remove"),
                        icon=":material/close:",
                        key="btn_cv_remove",
                        width="content",
                    ):
                        st.session_state.pop("cv_file", None)
                        st.session_state["cv_replacing"] = False
                        st.session_state["cv_uploader_nonce"] = nonce + 1
                        st.rerun()

            render_pdf_preview(content, height=500)

    if active_file is not None:
        return active_file[0], active_file[1]
    return None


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
    score = max(0, min(100, int(round(float(offer.get("final_score") or 0)))))
    with st.container(border=True):
        left, right = st.columns([5, 1.5], vertical_alignment="center")
        with left:
            st.markdown(f"#### {rank}. {offer.get('poste') or t('reco_role_unknown')}")
            st.caption(meta or "—")
        with right:
            st.caption(t("reco_affinity"))
            st.markdown(f"### {score} :gray[/100]")
            st.markdown(
                f'<div class="jm-score-track"><div class="jm-score-fill" style="width:{score}%"></div></div>',
                unsafe_allow_html=True,
            )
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
    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
        st.markdown(f"### {t(heading_key, n=len(recs))}")
        if st.button(t("reco_reset"), icon=":material/refresh:", width="content"):
            st.session_state.pop("result", None)
            st.session_state.pop("result_key", None)
            st.rerun()

    if not recs:
        st.info(t("reco_no_offers"), icon=":material/search_off:")
        return

    dates = api_client.published_dates(tuple(o["offre_id"] for o in recs))
    sort_labels = {
        SORT_RELEVANCE: t("reco_sort_relevance"),
        SORT_RECENT: t("reco_sort_recent"),
    }
    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="bottom"):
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
        if sort_choice == SORT_RECENT:
            recs = sorted(recs, key=lambda o: (dates.get(o["offre_id"]) or "", o.get("final_score", 0)), reverse=True)
        else:
            recs = sorted(recs, key=lambda o: o.get("final_score", 0), reverse=True)
        st.download_button(
            t("reco_export_csv"),
            data=recommendations_csv(recs, dates),
            file_name="jobmatch_recommandations.csv",
            mime="text/csv",
            icon=":material/download:",
            width="content",
        )

    st.caption(t("reco_affinity_note"))
    for i, offer in enumerate(recs, start=1):
        render_offer(i, offer, dates.get(offer["offre_id"]))
    if not result.get("persisted", True):
        st.caption(t("reco_not_persisted"))


st.title(t("reco_title"))
st.markdown(t("reco_subtitle"))

try:
    total_db = int(api_client.health().get("database", {}).get("total_offres_sql") or 0)
except api_client.ApiError:
    total_db = -1

if total_db == 0:
    with st.container(border=True):
        st.info(t("reco_empty_db_info"), icon=":material/inbox:")
        st.page_link("app_pages/mise_a_jour.py", label=t("reco_go_update"), icon=":material/sync:")

selected_cv = render_cv_uploader()

with st.form("cv_form", border=False):
    with st.expander(t("reco_filters_expander"), icon=":material/tune:"):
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

    c_topk, c_btn = st.columns([1.2, 2], vertical_alignment="bottom")
    top_k = c_topk.segmented_control(t("reco_topk_label"), TOP_K_CHOICES, default=5)
    submitted = c_btn.form_submit_button(t("reco_submit"), type="primary", icon=":material/search:", width="stretch")

if submitted:
    if selected_cv is None:
        st.warning(t("reco_warn_no_cv"), icon=":material/upload_file:")
    else:
        filename, content = selected_cv
        key = hashlib.sha256(content + repr((contracts, sites, places, top_k)).encode()).hexdigest()
        if st.session_state.get("result_key") != key:  # même CV + mêmes choix : pas de nouvel appel
            try:
                st.session_state["result"] = run_async_job(
                    lambda: api_client.recommend_async(
                        filename, content, contracts or [], top_k or 5, sites or [], places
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

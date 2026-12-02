"""
src/ui/app_streamlit.py
Démonstrateur Streamlit : insertion du CV -> choix d'une offre -> lettre de motivation générée par LLM.
Communique uniquement avec le backend Flask (main.py) via l'API REST.

Lancement : streamlit run src/ui/app_streamlit.py
"""

import io
import os

import requests
import streamlit as st

from jobmatch_theme import badges, inject_theme_css, render_footer, render_header

API_URL = os.getenv("API_URL", "http://127.0.0.1:5000/api").rstrip("/")
TIMEOUT_LLM = 600
TIMEOUT_CV = 600

st.set_page_config(page_title="JobMatch · Lettre de motivation", page_icon=":material/work:", layout="centered")


def api_get(path: str, **params):
    res = requests.get(f"{API_URL}{path}", params=params, timeout=30)
    res.raise_for_status()
    return res.json()


def api_post(path: str, timeout: int = 60, **kwargs):
    res = requests.post(f"{API_URL}{path}", timeout=timeout, **kwargs)
    try:
        payload = res.json()
    except ValueError:
        payload = {"error": res.text}
    if not res.ok:
        raise RuntimeError(payload.get("error", f"HTTP {res.status_code}") + (f" — {payload['details']}" if payload.get("details") else ""))
    return payload


def letter_to_docx(text: str) -> bytes:
    from docx import Document

    doc = Document()
    for block in text.split("\n\n"):
        doc.add_paragraph(block)
    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()


def job_label(job: dict) -> str:
    sim = f" — {job['similarity']:.0%}" if "similarity" in job else ""
    return f"{job.get('poste')} · {job.get('company')} ({job.get('location') or 'N/A'}){sim}"


def fetch_health():
    try:
        return api_get("/health")
    except Exception:
        return None


health = fetch_health()


def health_or_raise() -> dict:
    if health is None:
        raise RuntimeError("API injoignable")
    return health


inject_theme_css()
render_header(health_or_raise)

if health is None:
    st.error("Le serveur Flask est injoignable. Lancez `python main.py`, puis actualisez la page.", icon=":material/cloud_off:")
elif not health.get("ollama", {}).get("connected"):
    st.warning("Ollama est indisponible : la rédaction de la lettre échouera.", icon=":material/warning:")

st.title("Lettre de motivation")
st.markdown("Déposez votre CV, choisissez une offre et obtenez une lettre de motivation fondée sur votre parcours.")

# 1. Insertion du CV
with st.container(border=True):
    st.subheader("1. Votre CV", icon=":material/description:")
    uploaded = st.file_uploader(
        "CV (PDF, DOCX, TXT ou MD)",
        type=["pdf", "docx", "txt", "md"],
        help="Le texte est extrait localement, puis enregistré pour rédiger vos lettres.",
    )
    if uploaded and st.button("Analyser mon CV", type="primary", icon=":material/search:"):
        with st.spinner("Analyse du CV en cours. Cela peut prendre plusieurs minutes..."):
            try:
                st.session_state.cv = api_post(
                    "/candidates/upload",
                    timeout=TIMEOUT_CV,
                    files={"file": (uploaded.name, uploaded.getvalue(), uploaded.type or "application/octet-stream")},
                )
                st.session_state.pop("result", None)
            except requests.exceptions.Timeout:
                st.error(
                    "L'analyse du CV prend trop de temps. Vérifiez le terminal Flask avant de "
                    "réessayer : le CV peut avoir été enregistré malgré le délai dépassé.",
                    icon=":material/hourglass_empty:",
                )
            except Exception as e:
                st.error(f"Échec de l'analyse du CV : {e}", icon=":material/error:")

    cv = st.session_state.get("cv")
    if cv:
        st.success(f"CV enregistré : **{cv['full_name']}**", icon=":material/check_circle:")
        with st.expander("Aperçu du texte extrait"):
            st.text(cv["cv_preview"])

if not cv:
    st.caption("Commencez par déposer votre CV.")
    render_footer()
    st.stop()

# 2. Choix de l'offre
payload = {"cv_id": cv["id"]}
with st.container(border=True):
    st.subheader("2. Votre offre", icon=":material/work:")
    mode = st.segmented_control(
        "Source de l'offre",
        ["Offres recommandées", "Coller une offre"],
        default="Offres recommandées",
        required=True,
        key="offer_mode",
    )

    offer_ready = True
    if mode == "Offres recommandées":
        if "jobs" not in st.session_state or st.session_state.get("jobs_cv") != cv["id"]:
            try:
                res = api_post("/jobs/search-vector", json={"query": cv["cv_preview"], "top_k": 15})
                st.session_state.jobs = res.get("results", [])
            except Exception:
                try:
                    st.session_state.jobs = [
                        {**j, "job_id": j["id"], "competences": j.get("competences_necessaires", [])}
                        for j in api_get("/jobs", limit=50).get("jobs", [])
                    ]
                except Exception:
                    st.session_state.jobs = []
            st.session_state.jobs_cv = cv["id"]

        jobs = st.session_state.jobs
        if not jobs:
            st.info("Aucune offre en base. Choisissez « Coller une offre ».", icon=":material/inbox:")
            offer_ready = False
        else:
            selected = st.selectbox("Offre", jobs, format_func=job_label)
            with st.container(border=True):
                left, right = st.columns([5, 1.5], vertical_alignment="center")
                with left:
                    st.markdown(f"#### {selected.get('poste') or 'Poste non précisé'}")
                    meta = " · ".join(x for x in (selected.get("company"), selected.get("location")) if x)
                    st.caption(meta or "—")
                if "similarity" in selected:
                    right.caption("Proximité avec le CV")
                    right.markdown(f"### {round(selected['similarity'] * 100)} :gray[/100]")
                skills = [s for s in (selected.get("competences") or []) if s and s != "Non spécifié"]
                if skills:
                    st.markdown(badges(skills, "gray"))
                if selected.get("source_url"):
                    st.link_button("Voir l'annonce", selected["source_url"], icon=":material/open_in_new:")
            payload["job_id"] = selected["job_id"]
    else:
        col1, col2 = st.columns(2)
        poste = col1.text_input("Intitulé du poste", placeholder="Data Scientist")
        company = col2.text_input("Entreprise", placeholder="Acme")
        job_text = st.text_area("Texte de l'annonce", height=200)
        offer_ready = bool(job_text.strip())
        payload.update({"job_text": job_text, "poste": poste, "company": company})

if not offer_ready:
    render_footer()
    st.stop()

# 3. Génération
with st.container(border=True):
    st.subheader("3. Votre lettre", icon=":material/edit_note:")
    col1, col2 = st.columns(2)
    payload["tone"] = col1.segmented_control(
        "Ton", ["formel", "dynamique", "concis"], default="formel", required=True,
        format_func=str.capitalize,
    )
    payload["language"] = col2.segmented_control(
        "Langue", ["fr", "en"], default="fr", required=True,
        format_func=lambda x: {"fr": "Français", "en": "Anglais"}[x],
    )
    payload["extra_instructions"] = st.text_input(
        "Consignes personnelles (optionnel)", placeholder="Ex : insister sur mon stage en NLP, disponible en mars"
    )

    if st.button("Rédiger ma lettre", type="primary", icon=":material/edit:"):
        with st.spinner("Rédaction en cours par le modèle local (1 à 3 min sur CPU)..."):
            try:
                st.session_state.result = api_post("/cover-letters/generate", json=payload, timeout=TIMEOUT_LLM)
            except Exception as e:
                st.error(f"Échec de la génération : {e}", icon=":material/error:")

result = st.session_state.get("result")
if result:
    with st.container(border=True):
        st.subheader("Votre lettre de motivation", icon=":material/mail:")
        if result.get("matched_skills"):
            st.markdown("**Vous avez** " + badges(result["matched_skills"], "green"))
        if result.get("missing_skills"):
            st.markdown("**À renforcer** " + badges(result["missing_skills"], "orange"))
        st.caption(
            "Les compétences à renforcer ne sont pas revendiquées dans la lettre. "
            f"Modèle : {result['model']} · {result['generation_seconds']} s"
        )
        letter = st.text_area("Lettre (modifiable)", result["letter"], height=500)
        filename = f"lettre_motivation_{(result.get('company') or 'offre').replace(' ', '_')}"
        with st.container(horizontal=True):
            st.download_button(
                "Télécharger (.docx)",
                letter_to_docx(letter),
                file_name=f"{filename}.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                icon=":material/download:",
            )
            st.download_button("Télécharger (.txt)", letter, file_name=f"{filename}.txt", icon=":material/download:")

render_footer()

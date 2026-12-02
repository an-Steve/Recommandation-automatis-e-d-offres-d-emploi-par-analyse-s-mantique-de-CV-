"""
src/ui/jobmatch_theme.py
Identité visuelle « JobMatch » reprise de l'interface d'équipe (branche Steve_interface) :
en-tête avec marque et état de la base, styles des boutons et cartes, signature de l'équipe.
Version allégée : thème clair uniquement, interface en français.
"""

from typing import Callable, List

import streamlit as st

TEAM_MEMBERS = [
    "ANTON NELCON Steve",
    "LIMACHE Adrien",
    "MOULAI HACENE Rania",
    "ZAID Ibtissam",
    "ZHENG Caroline",
]

_CSS = """
:root, [data-testid="stAppViewContainer"], .stApp {
    --jm-surface: #F7F7F5;
    --jm-surface-elevated: #FFFFFF;
    --jm-hover: #F0F0EC;
    --jm-border: #E5E5E0;
    --jm-border-strong: #D0D0C8;
    --jm-text: #18181B;
    --jm-muted: #63666E;
    --jm-accent: #1F6F54;
    --jm-accent-hover: #185A44;
    --jm-shadow-sm: 0 1px 2px rgba(24, 24, 27, 0.08);
}
header[data-testid="stHeader"] { background: transparent !important; height: 2.2rem !important; }

.st-key-jm_topbar {
    border-bottom: 1px solid var(--jm-border);
    padding-bottom: 0.75rem;
    margin-bottom: 1.5rem;
}
.jm-brand-wrap { display: inline-flex; align-items: center; gap: 0.7rem; flex-wrap: wrap; }
.jm-brand {
    display: inline-flex; align-items: center; gap: 0.5rem;
    font-family: "Fraunces", Georgia, serif; font-size: 1.32rem; font-weight: 600;
    letter-spacing: -0.025em; color: var(--jm-text); line-height: 1.2; white-space: nowrap;
}
.jm-brand-dot { width: 8px; height: 8px; border-radius: 50%; background: var(--jm-accent); display: inline-block; }
.jm-status-pill {
    display: inline-flex; align-items: center; gap: 0.38rem;
    padding: 0.16rem 0.58rem; border-radius: 999px;
    font-size: 0.76rem; font-weight: 500; color: var(--jm-muted);
    background: var(--jm-surface); border: 1px solid var(--jm-border); white-space: nowrap;
}
.jm-status-dot { width: 6px; height: 6px; border-radius: 50%; display: inline-block; }
.jm-status-ok { background: var(--jm-accent); }
.jm-status-empty { background: #C27803; }
.jm-status-off { background: #C84B31; }

button[data-testid="stBaseButton-primary"] {
    background-color: var(--jm-accent) !important; color: #FFFFFF !important;
    border: 1px solid var(--jm-accent) !important; border-radius: 7px !important;
    font-weight: 500 !important; box-shadow: var(--jm-shadow-sm) !important;
}
button[data-testid="stBaseButton-primary"]:hover {
    background-color: var(--jm-accent-hover) !important; border-color: var(--jm-accent-hover) !important;
}
button[data-testid="stBaseButton-secondary"], [data-testid="stLinkButton"] a,
[data-testid="stDownloadButton"] button {
    background-color: var(--jm-surface-elevated) !important; color: var(--jm-text) !important;
    border: 1px solid var(--jm-border) !important; border-radius: 7px !important;
    font-weight: 500 !important; box-shadow: none !important;
}
button[data-testid="stBaseButton-secondary"]:hover, [data-testid="stLinkButton"] a:hover,
[data-testid="stDownloadButton"] button:hover {
    background-color: var(--jm-hover) !important; border-color: var(--jm-border-strong) !important;
}
button[data-testid="stBaseButton-segmented_controlActive"] {
    background-color: rgba(31, 111, 84, 0.08) !important; color: var(--jm-accent) !important;
    border: 1px solid var(--jm-accent) !important; font-weight: 600 !important;
}

h1 { font-size: 2.05rem !important; letter-spacing: -0.02em !important; margin-bottom: 0.35rem !important; }
[data-testid="stVerticalBlockBorderWrapper"] { border-radius: 10px !important; }
[data-testid="stFileUploaderDropzone"] {
    border-style: dashed !important; border-width: 1.5px !important; border-radius: 10px !important;
}
[data-testid="stFileUploaderDropzone"]:hover { border-color: var(--jm-accent) !important; }

.jm-footer {
    margin-top: 3.25rem; padding: 1.15rem 0 0.75rem 0; border-top: 1px solid var(--jm-border);
    display: flex; justify-content: center; align-items: center; text-align: center;
    font-size: clamp(0.66rem, 0.95vw, 0.76rem); color: var(--jm-muted); white-space: nowrap;
}
.jm-footer strong { color: var(--jm-text); font-weight: 600; margin-left: 0.25rem; }
.jm-footer-sep { margin: 0 0.32rem; opacity: 0.45; font-weight: 400; }
"""


def inject_theme_css() -> None:
    st.html(f"<style>{_CSS}</style>")


def badges(skills: List[str], color: str) -> str:
    """Pastilles de compétences en Markdown (vert = acquis, orange = à renforcer)."""
    clean = (s.replace("[", "(").replace("]", ")") for s in skills)
    return " ".join(f":{color}-badge[{s}]" for s in clean)


def _status_pill(health_fn: Callable[[], dict]) -> str:
    try:
        total = int(health_fn().get("database", {}).get("total_offres_sql") or 0)
        if total == 0:
            dot, label = "jm-status-empty", "Aucune offre en base"
        else:
            dot, label = "jm-status-ok", f"{total} offre{'s' if total > 1 else ''} en base"
    except Exception:
        dot, label = "jm-status-off", "Serveur hors ligne"
    return f'<span class="jm-status-pill"><span class="jm-status-dot {dot}"></span>{label}</span>'


def render_header(health_fn: Callable[[], dict]) -> None:
    with st.container(key="jm_topbar"):
        st.html(
            '<div class="jm-brand-wrap">'
            '<div class="jm-brand"><span class="jm-brand-dot"></span>JobMatch</div>'
            f"{_status_pill(health_fn)}"
            "</div>"
        )


def render_footer() -> None:
    joined = '<span class="jm-footer-sep">|</span>'.join(TEAM_MEMBERS)
    st.html(f'<div class="jm-footer">Réalisé par <strong>{joined}</strong></div>')

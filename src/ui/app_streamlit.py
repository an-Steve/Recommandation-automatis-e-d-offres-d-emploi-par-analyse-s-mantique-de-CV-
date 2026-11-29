"""
src/ui/app_streamlit.py
Point d'entrée de l'interface Streamlit : navigation par onglets entre les trois pages.

    1. Recommandations      dépose un CV, reçoit les offres expliquées
    2. Offres               parcourt et filtre les offres de la base (site, domaine, dates)
    3. Mise à jour          collecte de nouvelles offres pour un domaine

Lancement (backend Flask déjà démarré sur :5000) :
    cd src/ui
    streamlit run app_streamlit.py
"""

import streamlit as st

from i18n_theme import init_ui_state, inject_theme_css, render_footer, render_header, t

init_ui_state()

pages = [
    st.Page(
        "app_pages/recommandations.py",
        title=t("nav_recommendations"),
        icon=":material/person_search:",
        url_path="recommandations",
        default=True,
    ),
    st.Page(
        "app_pages/offres.py",
        title=t("nav_offers"),
        icon=":material/list_alt:",
        url_path="offres",
    ),
    st.Page(
        "app_pages/mise_a_jour.py",
        title=t("nav_update"),
        icon=":material/sync:",
        url_path="mise_a_jour",
    ),
]

navigation = st.navigation(pages, position="hidden")

# Le tableau des offres a besoin de toute la largeur ; les autres pages restent centrées pour la lecture.
st.set_page_config(
    page_title="JobMatch",
    page_icon=":material/work:",
    layout="wide" if navigation.url_path == "offres" else "centered",
)

inject_theme_css()
render_header(pages, navigation.url_path)
navigation.run()
render_footer()

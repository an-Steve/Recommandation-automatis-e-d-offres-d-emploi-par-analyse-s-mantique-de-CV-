"""
src/ui/app_streamlit.py
Point d'entrée de l'interface Streamlit : navigation entre les trois pages.

    1. Recommandations      dépose un CV, reçoit les offres expliquées
    2. Offres               parcourt et filtre les offres de la base (site, domaine, dates)
    3. Mise à jour          collecte de nouvelles offres pour un domaine

Lancement (backend Flask déjà démarré sur :5000) :
    cd src/ui
    streamlit run app_streamlit.py
"""

import streamlit as st

navigation = st.navigation(
    [
        st.Page("app_pages/recommandations.py", title="Recommandations", icon=":material/person_search:", default=True),
        st.Page("app_pages/offres.py", title="Offres", icon=":material/list_alt:"),
        st.Page("app_pages/mise_a_jour.py", title="Mise à jour", icon=":material/sync:"),
    ],
    position="top",
)
# Le tableau des offres a besoin de toute la largeur ; les autres pages restent centrées pour la lecture.
st.set_page_config(page_title="JobMatch", page_icon=":material/work:",
                   layout="wide" if navigation.url_path == "offres" else "centered")
navigation.run()

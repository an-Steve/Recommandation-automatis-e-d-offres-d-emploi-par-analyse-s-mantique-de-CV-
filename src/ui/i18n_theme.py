"""src/ui/i18n_theme.py — gestion du thème (clair/sombre), de la langue (FR/EN) et de la signature."""

from typing import Any, Dict

import streamlit as st

TEAM_NAMES = (
    "ANTON NELCON Steve   |   LIMACHE Adrien   |   MOULAI HACENE Rania"
    "   |   ZAID Ibtissam   |   ZHENG Caroline"
)

SECTOR_LABELS_EN: Dict[str, str] = {
    "it_data": "IT, Data, AI & Web",
    "sante_medical": "Healthcare, Medical & Pharmacy",
    "btp_construction": "Construction, Civil Engineering & Architecture",
    "commerce_marketing": "Sales, Retail & Marketing",
    "finance_gestion": "Finance, Accounting, Audit & Management",
    "industrie_ingenierie": "Industry, Engineering & Logistics",
    "rh_juridique": "Human Resources & Legal",
    "general_autre": "General Services & Multipurpose",
}

TRANSLATIONS: Dict[str, Dict[str, Any]] = {
    "fr": {
        # Navigation & controls
        "nav_recommendations": "Recommandations",
        "nav_offers": "Offres",
        "nav_update": "Mise à jour",
        "theme_light": ":material/light_mode: Clair",
        "theme_dark": ":material/dark_mode: Sombre",
        "lang_fr": "FR",
        "lang_en": "EN",
        "footer_prefix": "Réalisé par",
        # Shared / components
        "processing": "Traitement",
        "elapsed_suffix": "écoulées",
        "dont_leave_page": "Ne quittez pas cette page.",
        "longer_than_usual": "Cela prend plus de temps que d'habitude, mais le serveur travaille toujours. Ne quittez pas cette page.",
        "usual_duration": "Durée habituelle : environ {usual}. Ne quittez pas cette page.",
        # Page Recommandations
        "reco_title": "Trouvez les offres qui vous ressemblent",
        "reco_subtitle": (
            "Déposez votre CV. Nous le comparons au sens des offres collectées, "
            "et nous vous disons pourquoi chacune vous correspond, ou non."
        ),
        "reco_upload_label": "Votre CV",
        "reco_upload_help": "PDF ou DOCX, un seul fichier.",
        "reco_contracts_label": "Contrats souhaités",
        "reco_contracts_help": "Laissez vide pour ne pas filtrer.",
        "reco_place_label": "Lieu",
        "reco_place_placeholder": "Partout",
        "reco_place_help": "« France » regroupe tous les lieux en France. Laissez vide pour ne pas filtrer.",
        "reco_sites_label": "Sites",
        "reco_sites_help": "Laissez vide pour tous les sites.",
        "reco_topk_label": "Nombre d'offres",
        "reco_submit": "Analyser mon CV",
        "reco_warn_no_cv": "Ajoutez d'abord votre CV.",
        "reco_analyzing_title": "Analyse de votre CV",
        "reco_tips": [
            "Les compétences « à renforcer » sont celles de l'offre que votre CV ne mentionne pas.",
            "Votre CV n'est pas conservé en entier : seul votre profil est enregistré.",
            "L'affinité mesure la proximité de sens entre votre CV et l'offre, pas une chance d'embauche.",
            "Vous pourrez trier les résultats par pertinence ou par date de publication.",
        ],
        "reco_profile_heading": "Votre profil tel que nous l'avons compris",
        "reco_target_role": "Poste visé",
        "reco_degree": "Niveau d'études",
        "reco_experience": "Expérience",
        "reco_degree_unknown": "non détecté",
        "reco_degree_phd": "Doctorat",
        "reco_profile_caption": "Si une information est fausse, vérifiez la lisibilité de votre CV : l'analyse repose sur son texte.",
        "reco_offers_heading_one": "{n} offre pour vous",
        "reco_offers_heading_many": "{n} offres pour vous",
        "reco_no_offers": "Aucune offre ne correspond pour l'instant. Essayez d'élargir les contrats, les sites ou le lieu.",
        "reco_sort_label": "Trier par",
        "reco_sort_relevance": "Pertinence",
        "reco_sort_recent": "Plus récentes",
        "reco_affinity_note": "L'affinité compare le sens de votre CV et celui de l'offre. Ce n'est pas une probabilité d'embauche.",
        "reco_not_persisted": "Ces résultats n'ont pas pu être enregistrés côté serveur.",
        "reco_role_unknown": "Poste non précisé",
        "reco_published_on": "Publiée le {date}",
        "reco_published_unknown": "Date de publication non précisée",
        "reco_affinity": "Affinité",
        "reco_you_have": "Vous avez",
        "reco_to_strengthen": "À renforcer",
        "reco_why_offer": "Pourquoi cette offre",
        "reco_advice": "Conseil.",
        "reco_score_dense": "Sémantique",
        "reco_score_bm25": "Mots-clés",
        "reco_score_reranker": "Reranker",
        "reco_see_offer": "Voir l'offre",
        # Page Offres
        "offers_title": "Les offres de la base",
        "offers_subtitle": "Toutes les offres collectées, avec leur lieu, leur site d'origine et leurs dates. Les plus récentes d'abord.",
        "offers_total_caption": "{total} offres au total",
        "offers_all": "Tous",
        "offers_domain": "Domaine",
        "offers_place": "Lieu",
        "offers_place_placeholder": "Toute la France et l'étranger",
        "offers_place_help": (
            "« France » regroupe tous les lieux en France. Les offres dont le lieu est seulement "
            "« France » ne ressortent qu'avec ce choix, pas avec une région."
        ),
        "offers_site": "Site",
        "offers_site_help": "Aucun choix : tous les sites.",
        "offers_contract": "Contrat",
        "offers_contract_help": "Aucun choix : tous les contrats.",
        "offers_query": "Rechercher par sens (facultatif)",
        "offers_query_placeholder": "ex. data scientist NLP, conducteur de travaux…",
        "offers_query_help": "Ne garde que les offres proches de votre recherche. Ne porte que sur les offres déjà indexées.",
        "offers_filter_btn": "Filtrer",
        "offers_none": "Aucune offre ne correspond à ces filtres.",
        "offers_count_one": "{n} offre",
        "offers_count_many": "{n} offres",
        "offers_max_fetch_note": "Seules les {max_fetch} offres les plus récentes sont chargées : affinez avec les filtres.",
        "offers_table_alt": "Liste des offres d'emploi, une ligne par offre",
        "offers_col_role": "Poste",
        "offers_col_company": "Entreprise",
        "offers_col_location": "Lieu",
        "offers_col_contract": "Contrat",
        "offers_col_site": "Site",
        "offers_col_published": "Publiée le",
        "offers_col_added": "Ajoutée le",
        "offers_col_studies": "Études",
        "offers_col_experience": "Expérience",
        "offers_col_skills": "Compétences",
        "offers_col_link": "Annonce",
        "offers_open_link": "Ouvrir",
        "offers_prev": "Précédent",
        "offers_next": "Suivant",
        "offers_page_of": "Page {page} sur {pages}",
        # Page Mise à jour
        "update_title": "Mettre à jour la base",
        "update_subtitle": (
            "Collectez les offres récentes d'un domaine : elles sont ajoutées à la base, analysées puis indexées. "
            "Les offres déjà connues sont ignorées, vous pouvez donc relancer sans risque."
        ),
        "update_warning": (
            "La collecte dure de 2 à 10 minutes. Gardez cette page ouverte. Pendant ce temps, "
            "le serveur est occupé et l'analyse d'un CV sera plus lente."
        ),
        "update_domain": "Domaine",
        "update_all_domains": "Tous les domaines (très long)",
        "update_query": "Précision (facultatif)",
        "update_query_placeholder": "ex. data scientist",
        "update_query_help": "Remplace le mot-clé du domaine. Les offres restent classées dans le domaine choisi.",
        "update_sites": "Sites",
        "update_places": "Lieux (facultatif)",
        "update_places_placeholder": "France entière",
        "update_places_help": "Une collecte est lancée par lieu : la durée est multipliée d'autant.",
        "update_limit": "Offres par site",
        "update_date": "Date visée (facultatif)",
        "update_date_help": "Laissez vide pour les offres du jour.",
        "update_submit": "Lancer la collecte",
        "update_warn_no_site": "Choisissez au moins un site.",
        "update_running_title": "Collecte en cours",
        "update_stages": [
            (0.0, "Collecte sur les sites"),
            (0.5, "Déduplication et sauvegarde"),
            (0.7, "Extraction des compétences"),
            (0.9, "Indexation"),
        ],
        "update_tips": [
            "Vous pouvez relancer sans risque : les offres déjà connues sont ignorées.",
            "Certains sites bloquent parfois la collecte ; le rapport final le signalera.",
            "Les nouvelles offres apparaîtront en premier dans la page Offres.",
        ],
        "update_report_heading": "Résultat de la collecte",
        "update_stat_collected": "Collectées",
        "update_stat_new": "Nouvelles",
        "update_stat_dups": "Doublons ignorés",
        "update_stat_indexed": "Indexées",
        "update_table_site": "Site",
        "update_table_collected_offers": "Offres collectées",
        "update_table_per_site_alt": "Nombre d'offres collectées par site",
        "update_blocked_warn": "Aucune offre reçue de : {sites}. Le site a pu bloquer la collecte ; vous pouvez relancer plus tard.",
        "update_table_domain": "Domaine",
        "update_table_per_domain_alt": "Offres collectées et nouvelles par domaine",
        "update_nothing_collected": "Rien n'a été collecté. Essayez un autre mot-clé ou une autre date.",
        "update_see_offers": "Voir les offres",
        "year_singular": "an",
        "year_plural": "ans",
        # Nouveaux éléments simples
        "status_offers_zero": "Base vide",
        "status_offers_one": "{n} offre en base",
        "status_offers_many": "{n} offres en base",
        "status_offline": "Serveur hors ligne",
        "reco_empty_db_info": "Aucune offre n'est encore enregistrée dans la base. Lancez une première collecte pour obtenir des recommandations.",
        "reco_go_update": "Collecter des offres",
        "reco_filters_expander": "Filtres optionnels (contrat, lieu, sites)",
        "reco_reset": "Nouveau CV",
        "reco_export_csv": "Télécharger en CSV",
        "offers_stat_total": "Offres en base",
        "offers_stat_indexed": "Offres indexées",
        "offers_stat_sources": "Sites actifs",
        "offers_export_csv": "Exporter en CSV",
        "offers_empty_db_cta": "Lancer une première collecte",
        "update_advanced_expander": "Options avancées (mot-clé, lieux, date)",
        "update_estimate_caption": "Estimation indicative : ~{mins} min pour {limit} offres × {sites} site(s).",
        "cv_replace": "Remplacer",
        "cv_remove": "Supprimer",
        "cv_cancel_replace": "Annuler",
        "cv_pages_one": "1 page",
        "cv_pages_many": "{n} pages",
        "stage_reading_cv": "Lecture de votre CV...",
        "stage_extracting_skills": "Extraction des compétences...",
        "stage_comparing_offers": "Comparaison avec l'offre...",
        "stage_done": "Analyse terminée",
    },
    "en": {
        # Navigation & controls
        "nav_recommendations": "Recommendations",
        "nav_offers": "Jobs",
        "nav_update": "Update",
        "theme_light": ":material/light_mode: Light",
        "theme_dark": ":material/dark_mode: Dark",
        "lang_fr": "FR",
        "lang_en": "EN",
        "footer_prefix": "Created by",
        # Shared / components
        "processing": "Processing",
        "elapsed_suffix": "elapsed",
        "dont_leave_page": "Please stay on this page.",
        "longer_than_usual": "This is taking longer than usual, but the server is still working. Please stay on this page.",
        "usual_duration": "Typical duration: about {usual}. Please stay on this page.",
        # Page Recommandations
        "reco_title": "Find jobs that truly match you",
        "reco_subtitle": (
            "Upload your resume. We compare its semantic meaning with collected job postings, "
            "and explain why each offer matches your profile—or doesn't."
        ),
        "reco_upload_label": "Your resume",
        "reco_upload_help": "PDF or DOCX, single file.",
        "reco_contracts_label": "Desired contract types",
        "reco_contracts_help": "Leave empty for no filter.",
        "reco_place_label": "Location",
        "reco_place_placeholder": "Anywhere",
        "reco_place_help": "“France” includes all locations in France. Leave empty for no filter.",
        "reco_sites_label": "Job boards",
        "reco_sites_help": "Leave empty for all job boards.",
        "reco_topk_label": "Number of jobs",
        "reco_submit": "Analyze my resume",
        "reco_warn_no_cv": "Please upload your resume first.",
        "reco_analyzing_title": "Analyzing your resume",
        "reco_tips": [
            "“To strengthen” skills are those required by the job that are not mentioned in your resume.",
            "Your full resume is not stored: only your extracted profile is saved.",
            "Affinity measures semantic similarity between your resume and the job, not hiring probability.",
            "You can sort results by relevance or by publication date.",
        ],
        "reco_profile_heading": "Your profile as we understood it",
        "reco_target_role": "Target role",
        "reco_degree": "Education level",
        "reco_experience": "Experience",
        "reco_degree_unknown": "not detected",
        "reco_degree_phd": "PhD",
        "reco_profile_caption": "If something looks inaccurate, check your resume readability: analysis relies on extracted text.",
        "reco_offers_heading_one": "{n} job for you",
        "reco_offers_heading_many": "{n} jobs for you",
        "reco_no_offers": "No matching jobs found right now. Try broadening contracts, job boards, or locations.",
        "reco_sort_label": "Sort by",
        "reco_sort_relevance": "Relevance",
        "reco_sort_recent": "Most recent",
        "reco_affinity_note": "Affinity compares the meaning of your resume and the job posting. It is not a hiring probability.",
        "reco_not_persisted": "These results could not be saved on the server.",
        "reco_role_unknown": "Unspecified role",
        "reco_published_on": "Published on {date}",
        "reco_published_unknown": "Publication date not specified",
        "reco_affinity": "Affinity",
        "reco_you_have": "You have",
        "reco_to_strengthen": "To strengthen",
        "reco_why_offer": "Why this job",
        "reco_advice": "Tip.",
        "reco_score_dense": "Semantic",
        "reco_score_bm25": "Keywords",
        "reco_score_reranker": "Reranker",
        "reco_see_offer": "View job",
        # Page Offres
        "offers_title": "Job database",
        "offers_subtitle": "All collected job postings with location, source board, and dates. Most recent first.",
        "offers_total_caption": "{total} total jobs",
        "offers_all": "All",
        "offers_domain": "Sector",
        "offers_place": "Location",
        "offers_place_placeholder": "All of France and abroad",
        "offers_place_help": (
            "“France” groups all locations in France. Postings whose location is only “France” "
            "appear only with this choice, not under a specific region."
        ),
        "offers_site": "Job board",
        "offers_site_help": "None selected: all job boards.",
        "offers_contract": "Contract",
        "offers_contract_help": "None selected: all contract types.",
        "offers_query": "Semantic search (optional)",
        "offers_query_placeholder": "e.g. NLP data scientist, construction manager…",
        "offers_query_help": "Keeps only postings semantically close to your query. Applies only to indexed jobs.",
        "offers_filter_btn": "Filter",
        "offers_none": "No jobs match these filters.",
        "offers_count_one": "{n} job",
        "offers_count_many": "{n} jobs",
        "offers_max_fetch_note": "Only the {max_fetch} most recent jobs are loaded: refine with filters.",
        "offers_table_alt": "List of job postings, one row per job",
        "offers_col_role": "Role",
        "offers_col_company": "Company",
        "offers_col_location": "Location",
        "offers_col_contract": "Contract",
        "offers_col_site": "Source",
        "offers_col_published": "Published",
        "offers_col_added": "Added",
        "offers_col_studies": "Degree",
        "offers_col_experience": "Experience",
        "offers_col_skills": "Skills",
        "offers_col_link": "Listing",
        "offers_open_link": "Open",
        "offers_prev": "Previous",
        "offers_next": "Next",
        "offers_page_of": "Page {page} of {pages}",
        # Page Mise à jour
        "update_title": "Update job database",
        "update_subtitle": (
            "Collect recent job postings for a sector: they are added to the database, analyzed, and indexed. "
            "Known jobs are skipped automatically, so you can re-run safely."
        ),
        "update_warning": (
            "Collection takes 2 to 10 minutes. Keep this page open. During this time, "
            "the server is busy and resume analysis will be slower."
        ),
        "update_domain": "Sector",
        "update_all_domains": "All sectors (very long)",
        "update_query": "Keyword override (optional)",
        "update_query_placeholder": "e.g. data scientist",
        "update_query_help": "Replaces the default sector keyword. Jobs remain filed under the chosen sector.",
        "update_sites": "Job boards",
        "update_places": "Locations (optional)",
        "update_places_placeholder": "All of France",
        "update_places_help": "One collection runs per location: total duration scales accordingly.",
        "update_limit": "Jobs per board",
        "update_date": "Target date (optional)",
        "update_date_help": "Leave empty for today's postings.",
        "update_submit": "Start collection",
        "update_warn_no_site": "Choose at least one job board.",
        "update_running_title": "Collecting jobs",
        "update_stages": [
            (0.0, "Scraping job boards"),
            (0.5, "Deduplicating and saving"),
            (0.7, "Extracting skills"),
            (0.9, "Indexing vectors"),
        ],
        "update_tips": [
            "You can re-run safely: already known jobs are skipped.",
            "Some job boards occasionally block scraping; the final report will flag it.",
            "New jobs will appear first on the Jobs page.",
        ],
        "update_report_heading": "Collection report",
        "update_stat_collected": "Collected",
        "update_stat_new": "New",
        "update_stat_dups": "Duplicates skipped",
        "update_stat_indexed": "Indexed",
        "update_table_site": "Job board",
        "update_table_collected_offers": "Collected jobs",
        "update_table_per_site_alt": "Number of collected jobs per board",
        "update_blocked_warn": "No jobs received from: {sites}. The site may have blocked scraping; try again later.",
        "update_table_domain": "Sector",
        "update_table_per_domain_alt": "Collected and new jobs per sector",
        "update_nothing_collected": "Nothing was collected. Try another keyword or another date.",
        "update_see_offers": "View jobs",
        "year_singular": "yr",
        "year_plural": "yrs",
        # Simple enhancements
        "status_offers_zero": "Empty database",
        "status_offers_one": "{n} job in DB",
        "status_offers_many": "{n} jobs in DB",
        "status_offline": "Server offline",
        "reco_empty_db_info": "No job postings are saved in the database yet. Run a first collection to get recommendations.",
        "reco_go_update": "Collect jobs",
        "reco_filters_expander": "Optional filters (contract, location, job boards)",
        "reco_reset": "New resume",
        "reco_export_csv": "Download CSV",
        "offers_stat_total": "Jobs in database",
        "offers_stat_indexed": "Indexed jobs",
        "offers_stat_sources": "Active sources",
        "offers_export_csv": "Export CSV",
        "offers_empty_db_cta": "Run a first collection",
        "update_advanced_expander": "Advanced options (keyword, locations, date)",
        "update_estimate_caption": "Rough estimate: ~{mins} min for {limit} jobs × {sites} board(s).",
        "cv_replace": "Replace",
        "cv_remove": "Remove",
        "cv_cancel_replace": "Cancel",
        "cv_pages_one": "1 page",
        "cv_pages_many": "{n} pages",
        "stage_reading_cv": "Reading your resume...",
        "stage_extracting_skills": "Extracting skills...",
        "stage_comparing_offers": "Comparing with job postings...",
        "stage_done": "Analysis complete",
    },
}


def init_ui_state() -> None:
    """Initialise les préférences de thème et de langue dans la session."""
    st.session_state.setdefault("ui_theme", "light")
    st.session_state.setdefault("ui_lang", "fr")


def get_lang() -> str:
    init_ui_state()
    return st.session_state["ui_lang"]


def get_theme() -> str:
    init_ui_state()
    return st.session_state["ui_theme"]


def t(key: str, **kwargs: Any) -> Any:
    """Retourne le texte traduit pour la langue courante."""
    val = TRANSLATIONS.get(get_lang(), TRANSLATIONS["fr"]).get(key, TRANSLATIONS["fr"].get(key, key))
    if isinstance(val, str) and kwargs:
        return val.format(**kwargs)
    return val


def translate_sectors(sectors: Dict[str, str]) -> Dict[str, str]:
    """Traduit les libellés des secteurs quand l'interface est en anglais."""
    if get_lang() != "en":
        return sectors
    return {code: SECTOR_LABELS_EN.get(code, label) for code, label in sectors.items()}


def format_years(value: Any) -> str:
    years = float(value or 0)
    if not years:
        return "—"
    unit = t("year_plural") if years >= 2 else t("year_singular")
    return f"{years:g} {unit}"


def inject_theme_css() -> None:
    """Injecte le thème (clair ou sombre), le style des onglets, des boutons et de la signature."""
    dark = get_theme() == "dark"
    if dark:
        vars_css = """
        :root, [data-testid="stAppViewContainer"], .stApp {
            --background-color: #0E1117 !important;
            --secondary-background-color: #161B22 !important;
            --text-color: #EEF2F6 !important;
            --primary-color: #34B382 !important;
            --border-color: #2B313B !important;
            --jm-bg: #0E1117;
            --jm-surface: #161B22;
            --jm-surface-elevated: #242B35;
            --jm-hover: #1D232C;
            --jm-border: #2B313B;
            --jm-border-strong: #3B4350;
            --jm-text: #EEF2F6;
            --jm-muted: #96A0AE;
            --jm-accent: #34B382;
            --jm-accent-hover: #2B996F;
            --jm-accent-soft: rgba(52, 179, 130, 0.13);
            --jm-shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.35);
            color-scheme: dark !important;
        }
        """
        dark_overrides = """
        html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
            background-color: var(--jm-bg) !important;
            color: var(--jm-text) !important;
        }
        h1, h2, h3, h4, h5, h6, p, span, label, li, div {
            color: inherit;
        }
        [data-testid="stCaptionContainer"], .stCaption, small {
            color: var(--jm-muted) !important;
        }
        [data-testid="stVerticalBlockBorderWrapper"],
        [data-testid="stExpander"],
        [data-testid="stFileUploaderDropzone"] {
            background-color: var(--jm-surface) !important;
            border-color: var(--jm-border) !important;
            color: var(--jm-text) !important;
        }
        [data-testid="stExpander"] summary, [data-testid="stExpanderDetails"] {
            background-color: var(--jm-surface) !important;
            color: var(--jm-text) !important;
        }
        input, textarea,
        [data-baseweb="input"], [data-baseweb="base-input"],
        [data-baseweb="select"] > div,
        [data-testid="stTextInput"] input,
        [data-testid="stDateInput"] input {
            background-color: var(--jm-surface) !important;
            color: var(--jm-text) !important;
            border-color: var(--jm-border) !important;
        }
        input::placeholder, textarea::placeholder {
            color: var(--jm-muted) !important;
        }
        [data-baseweb="popover"], [data-baseweb="menu"], ul[role="listbox"] {
            background-color: var(--jm-surface) !important;
            color: var(--jm-text) !important;
            border: 1px solid var(--jm-border) !important;
        }
        [data-baseweb="menu"] li, ul[role="listbox"] li {
            background-color: var(--jm-surface) !important;
            color: var(--jm-text) !important;
        }
        [data-baseweb="menu"] li:hover, ul[role="listbox"] li:hover,
        ul[role="listbox"] li[aria-selected="true"] {
            background-color: var(--jm-hover) !important;
        }
        [data-testid="stAlert"] {
            background-color: var(--jm-surface) !important;
            border: 1px solid var(--jm-border) !important;
            color: var(--jm-text) !important;
        }
        [data-testid="stDataFrame"] {
            border: 1px solid var(--jm-border) !important;
            border-radius: 8px !important;
        }
        """
    else:
        vars_css = """
        :root, [data-testid="stAppViewContainer"], .stApp {
            --jm-bg: #FFFFFF;
            --jm-surface: #F7F7F5;
            --jm-surface-elevated: #FFFFFF;
            --jm-hover: #F0F0EC;
            --jm-border: #E5E5E0;
            --jm-border-strong: #D0D0C8;
            --jm-text: #18181B;
            --jm-muted: #63666E;
            --jm-accent: #1F6F54;
            --jm-accent-hover: #185A44;
            --jm-accent-soft: rgba(31, 111, 84, 0.08);
            --jm-shadow-sm: 0 1px 2px rgba(24, 24, 27, 0.08);
        }
        """
        dark_overrides = ""

    shared_css = """
        header[data-testid="stHeader"] {
            background: transparent !important;
            height: 2.2rem !important;
        }
        .block-container {
            padding-top: 1.5rem !important;
            padding-bottom: 2rem !important;
        }

        /* Barre supérieure : marque à gauche, sélecteurs compacts à droite */
        .st-key-jm_topbar {
            margin-bottom: 0.45rem;
        }
        .jm-brand {
            display: inline-flex;
            align-items: center;
            gap: 0.5rem;
            font-family: "Fraunces", Georgia, serif;
            font-size: 1.32rem;
            font-weight: 600;
            letter-spacing: -0.025em;
            color: var(--jm-text);
            line-height: 1.2;
            white-space: nowrap;
        }
        .jm-brand-dot {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: var(--jm-accent);
            display: inline-block;
        }

        /* Barre d'onglets (style onglets classiques avec indicateur inférieur) */
        .st-key-jm_tabs {
            border-bottom: 1px solid var(--jm-border);
            margin-bottom: 1.75rem;
            padding-bottom: 0 !important;
        }
        .st-key-jm_tabs [class*="st-key-jm_tab_"] button {
            background: transparent !important;
            border: none !important;
            border-bottom: 2px solid transparent !important;
            border-radius: 6px 6px 0 0 !important;
            padding: 0.45rem 0.9rem !important;
            margin-bottom: -1px !important;
            min-height: 2.3rem !important;
            color: var(--jm-muted) !important;
            font-size: 0.92rem !important;
            font-weight: 500 !important;
            box-shadow: none !important;
            transition: color 0.15s ease, background-color 0.15s ease, border-color 0.15s ease !important;
        }
        .st-key-jm_tabs [class*="st-key-jm_tab_"] button:hover {
            color: var(--jm-text) !important;
            background: var(--jm-hover) !important;
        }
        .st-key-jm_tabs [class*="st-key-jm_tab_active_"] button {
            color: var(--jm-accent) !important;
            font-weight: 600 !important;
            background: transparent !important;
            border-bottom: 2px solid var(--jm-accent) !important;
        }
        .st-key-jm_tabs [class*="st-key-jm_tab_active_"] button:hover {
            color: var(--jm-accent) !important;
            background: var(--jm-accent-soft) !important;
        }

        /* Boutons globaux sobres et soignés */
        button[kind="primary"],
        button[data-testid="stBaseButton-primary"],
        button[data-testid="stBaseButton-primaryFormSubmit"] {
            background-color: var(--jm-accent) !important;
            color: #FFFFFF !important;
            border: 1px solid var(--jm-accent) !important;
            border-radius: 7px !important;
            font-weight: 500 !important;
            padding: 0.48rem 1.15rem !important;
            letter-spacing: 0.005em !important;
            box-shadow: var(--jm-shadow-sm) !important;
            transition: background-color 0.15s ease, border-color 0.15s ease !important;
        }
        button[kind="primary"]:hover,
        button[data-testid="stBaseButton-primary"]:hover,
        button[data-testid="stBaseButton-primaryFormSubmit"]:hover {
            background-color: var(--jm-accent-hover) !important;
            border-color: var(--jm-accent-hover) !important;
        }

        button[kind="secondary"],
        button[data-testid="stBaseButton-secondary"],
        button[data-testid="stBaseButton-secondaryFormSubmit"],
        [data-testid="stLinkButton"] a {
            background-color: var(--jm-surface-elevated) !important;
            color: var(--jm-text) !important;
            border: 1px solid var(--jm-border) !important;
            border-radius: 7px !important;
            font-weight: 500 !important;
            box-shadow: none !important;
            transition: background-color 0.15s ease, border-color 0.15s ease, color 0.15s ease !important;
        }
        button[kind="secondary"]:hover,
        button[data-testid="stBaseButton-secondary"]:hover,
        button[data-testid="stBaseButton-secondaryFormSubmit"]:hover,
        [data-testid="stLinkButton"] a:hover {
            background-color: var(--jm-hover) !important;
            border-color: var(--jm-border-strong) !important;
        }

        /* Pills et contrôles segmentés dans les formulaires */
        button[data-testid="stBaseButton-pills"],
        button[data-testid="stBaseButton-segmented_control"] {
            background-color: var(--jm-surface) !important;
            color: var(--jm-text) !important;
            border: 1px solid var(--jm-border) !important;
            border-radius: 7px !important;
            font-weight: 450 !important;
            transition: background-color 0.15s ease, border-color 0.15s ease, color 0.15s ease !important;
        }
        button[data-testid="stBaseButton-pills"]:hover,
        button[data-testid="stBaseButton-segmented_control"]:hover {
            background-color: var(--jm-hover) !important;
            border-color: var(--jm-border-strong) !important;
        }
        button[data-testid="stBaseButton-pillsActive"],
        button[data-testid="stBaseButton-segmented_controlActive"] {
            background-color: var(--jm-accent-soft) !important;
            color: var(--jm-accent) !important;
            border: 1px solid var(--jm-accent) !important;
            border-radius: 7px !important;
            font-weight: 600 !important;
        }

        /* Sélecteurs compacts Thème & Langue (style segmented switch sobre) */
        .st-key-jm_controls [data-testid="stButtonGroup"] {
            background: var(--jm-surface) !important;
            border: 1px solid var(--jm-border) !important;
            border-radius: 8px !important;
            padding: 2px !important;
            gap: 2px !important;
        }
        .st-key-jm_controls button[data-testid="stBaseButton-segmented_control"],
        .st-key-jm_controls button[data-testid="stBaseButton-segmented_controlActive"] {
            border: none !important;
            border-radius: 6px !important;
            min-height: 1.85rem !important;
            padding: 0.16rem 0.65rem !important;
            font-size: 0.8rem !important;
            font-weight: 500 !important;
            transition: background-color 0.15s ease, color 0.15s ease, box-shadow 0.15s ease !important;
        }
        .st-key-jm_controls button[data-testid="stBaseButton-segmented_control"] {
            background: transparent !important;
            color: var(--jm-muted) !important;
            box-shadow: none !important;
        }
        .st-key-jm_controls button[data-testid="stBaseButton-segmented_control"]:hover {
            color: var(--jm-text) !important;
            background: var(--jm-hover) !important;
        }
        .st-key-jm_controls button[data-testid="stBaseButton-segmented_controlActive"] {
            background: var(--jm-surface-elevated) !important;
            color: var(--jm-text) !important;
            font-weight: 600 !important;
            box-shadow: var(--jm-shadow-sm) !important;
        }

        /* Typographie calme, cartes douces et zone de dépôt soignée */
        h1 {
            font-size: 2.05rem !important;
            letter-spacing: -0.02em !important;
            margin-bottom: 0.35rem !important;
        }
        [data-testid="stVerticalBlockBorderWrapper"] {
            border-radius: 10px !important;
        }
        [data-testid="stFileUploaderDropzone"] {
            border-style: dashed !important;
            border-width: 1.5px !important;
            border-radius: 10px !important;
            transition: border-color 0.15s ease, background-color 0.15s ease !important;
        }
        [data-testid="stFileUploaderDropzone"]:hover {
            border-color: var(--jm-accent) !important;
        }
        /* Quand l'aperçu PDF remplace la pastille, seul le label « Votre CV » + aide reste visible */
        .st-key-cv_upload_hidden [data-testid="stFileUploaderDropzone"],
        .st-key-cv_upload_hidden [data-testid="stFileUploaderFile"],
        .st-key-cv_upload_hidden [data-testid="stFileUploaderPagination"],
        .st-key-cv_upload_hidden section[data-testid="stFileUploaderDropzone"] {
            display: none !important;
        }
        .st-key-cv_upload_hidden {
            margin-bottom: -0.65rem !important;
        }
        /* Zone d'aperçu PDF (même style bordure pointillée, coins arrondis, fond gris clair) */
        .st-key-cv_pdf_box {
            border: 1.5px dashed var(--jm-border) !important;
            border-radius: 10px !important;
            background-color: var(--jm-surface) !important;
            padding: 0.75rem 0.9rem 0.85rem 0.9rem !important;
            margin-bottom: 0.85rem !important;
            width: 100% !important;
            box-sizing: border-box !important;
            overflow-x: hidden !important;
        }
        .st-key-cv_pdf_box iframe {
            display: block !important;
            width: 100% !important;
            border-radius: 6px !important;
        }
        .jm-pdf-meta {
            display: flex;
            align-items: center;
            gap: 0.5rem;
            flex-wrap: wrap;
            min-width: 0;
            line-height: 1.3;
        }
        .jm-pdf-name {
            font-size: 0.88rem;
            font-weight: 600;
            color: var(--jm-text);
            word-break: break-word;
        }
        .jm-pdf-size {
            font-size: 0.8rem;
            color: var(--jm-muted);
            white-space: nowrap;
        }
        @media (max-width: 640px) {
            .st-key-cv_pdf_box {
                padding: 0.6rem 0.65rem 0.7rem 0.65rem !important;
            }
            .st-key-cv_pdf_box iframe {
                height: 350px !important;
            }
        }
        .jm-brand-wrap {
            display: inline-flex;
            align-items: center;
            gap: 0.7rem;
            flex-wrap: wrap;
        }
        .jm-status-pill {
            display: inline-flex;
            align-items: center;
            gap: 0.38rem;
            padding: 0.16rem 0.58rem;
            border-radius: 999px;
            font-size: 0.76rem;
            font-weight: 500;
            color: var(--jm-muted);
            background: var(--jm-surface);
            border: 1px solid var(--jm-border);
            white-space: nowrap;
        }
        .jm-status-dot {
            width: 6px;
            height: 6px;
            border-radius: 50%;
            display: inline-block;
        }
        .jm-status-ok { background: var(--jm-accent); }
        .jm-status-empty { background: #C27803; }
        .jm-status-off { background: #C84B31; }
        .jm-score-track {
            width: 100%;
            height: 5px;
            border-radius: 999px;
            background: var(--jm-border);
            overflow: hidden;
            margin-top: 0.25rem;
        }
        .jm-score-fill {
            height: 100%;
            border-radius: 999px;
            background: var(--jm-accent);
        }

        /* Signature en bas de page (toujours sur une seule ligne) */
        .jm-footer {
            margin-top: 3.25rem;
            padding: 1.15rem 0 0.75rem 0;
            border-top: 1px solid var(--jm-border);
            display: flex;
            justify-content: center;
            align-items: center;
            text-align: center;
            font-size: clamp(0.66rem, 0.95vw, 0.76rem);
            color: var(--jm-muted);
            letter-spacing: 0;
            white-space: nowrap;
        }
        .jm-footer strong {
            color: var(--jm-text);
            font-weight: 600;
            margin-left: 0.25rem;
        }
        .jm-footer-sep {
            margin: 0 0.32rem;
            opacity: 0.45;
            font-weight: 400;
        }
    """
    st.markdown(f"<style>{vars_css}{dark_overrides}{shared_css}</style>", unsafe_allow_html=True)


def _sync_theme() -> None:
    if "_w_theme" in st.session_state and st.session_state["_w_theme"]:
        st.session_state["ui_theme"] = st.session_state["_w_theme"]


def _sync_lang() -> None:
    if "_w_lang" in st.session_state and st.session_state["_w_lang"]:
        st.session_state["ui_lang"] = st.session_state["_w_lang"]


def _status_badge_html() -> str:
    """Pastille discrète indiquant le nombre d'offres en base (ou l'état du serveur)."""
    try:
        import api_client

        total = int(api_client.health().get("database", {}).get("total_offres_sql") or 0)
        if total == 0:
            dot, label = "jm-status-empty", t("status_offers_zero")
        elif total == 1:
            dot, label = "jm-status-ok", t("status_offers_one", n=total)
        else:
            dot, label = "jm-status-ok", t("status_offers_many", n=total)
    except Exception:
        dot, label = "jm-status-off", t("status_offline")
    return f'<span class="jm-status-pill"><span class="jm-status-dot {dot}"></span>{label}</span>'


def render_header(pages: list[Any], active_url_path: str) -> None:
    """Affiche l'en-tête (marque + état + sélecteurs Clair/Sombre et FR/EN) puis la barre d'onglets."""
    init_ui_state()
    st.session_state["_w_theme"] = st.session_state["ui_theme"]
    st.session_state["_w_lang"] = st.session_state["ui_lang"]

    with st.container(
        horizontal=True,
        horizontal_alignment="distribute",
        vertical_alignment="center",
        gap="medium",
        key="jm_topbar",
    ):
        st.markdown(
            f'<div class="jm-brand-wrap">'
            f'<div class="jm-brand"><span class="jm-brand-dot"></span>JobMatch</div>'
            f'{_status_badge_html()}'
            f'</div>',
            unsafe_allow_html=True,
        )
        with st.container(
            horizontal=True,
            horizontal_alignment="right",
            vertical_alignment="center",
            gap="small",
            width="content",
            key="jm_controls",
        ):
            theme_labels = {"light": t("theme_light"), "dark": t("theme_dark")}
            lang_labels = {"fr": t("lang_fr"), "en": t("lang_en")}
            st.segmented_control(
                "Theme",
                options=["light", "dark"],
                required=True,
                label_visibility="collapsed",
                format_func=theme_labels.get,
                key="_w_theme",
                on_change=_sync_theme,
            )
            st.segmented_control(
                "Language",
                options=["fr", "en"],
                required=True,
                label_visibility="collapsed",
                format_func=lang_labels.get,
                key="_w_lang",
                on_change=_sync_lang,
            )

    with st.container(
        horizontal=True,
        vertical_alignment="bottom",
        gap="small",
        key="jm_tabs",
    ):
        for page in pages:
            is_active = page.url_path == active_url_path
            slug = page.url_path or "recommandations"
            tab_key = f"jm_tab_active_{slug}" if is_active else f"jm_tab_{slug}"
            if st.button(
                page.title,
                icon=page.icon,
                key=tab_key,
                type="tertiary",
                width="content",
            ):
                if not is_active:
                    st.switch_page(page)


def render_footer() -> None:
    """Affiche la signature de l'équipe sur une seule ligne en bas de chaque page."""
    prefix = t("footer_prefix")
    members = [
        "ANTON NELCON Steve",
        "LIMACHE Adrien",
        "MOULAI HACENE Rania",
        "ZAID Ibtissam",
        "ZHENG Caroline",
    ]
    joined = '<span class="jm-footer-sep">|</span>'.join(members)
    st.markdown(
        f'<div class="jm-footer">{prefix} <strong>{joined}</strong></div>',
        unsafe_allow_html=True,
    )

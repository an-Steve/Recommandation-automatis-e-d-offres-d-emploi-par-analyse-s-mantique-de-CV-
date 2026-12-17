"""
src/ui/api_client.py
Client HTTP de l'interface Streamlit pour l'API Flask. Aucune logique métier ici.

Variables d'environnement facultatives : JOBMATCH_API_URL (défaut http://127.0.0.1:5000/api),
JOBMATCH_ADMIN_TOKEN (jeton des routes de scraping, voir ADMIN_TOKEN du backend)
"""

import os
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, List, Optional, Tuple

import requests
import streamlit as st

API_URL = os.environ.get("JOBMATCH_API_URL", "http://127.0.0.1:5000/api").rstrip("/")
# Jeton des routes d'administration (scraping) : même valeur que ADMIN_TOKEN côté backend
ADMIN_TOKEN = os.environ.get("JOBMATCH_ADMIN_TOKEN") or os.environ.get("ADMIN_TOKEN", "")

DEFAULT_TIMEOUT_S = 30
RECOMMEND_TIMEOUT_S = 600   # le LLM local peut être lent
SCRAPE_TIMEOUT_S = 3600     # la collecte multi-sites dure de 2 à 10 minutes (plus pour « tous les domaines »)

# Utilisé seulement si GET /api/sectors est injoignable
FALLBACK_SECTORS = {
    "it_data": "Informatique, Data, IA & Web",
    "sante_medical": "Santé, Soins, Pharmacie & Médical",
    "btp_construction": "BTP, Bâtiment, Travaux & Architecture",
    "commerce_marketing": "Commerce, Vente & Marketing",
    "finance_gestion": "Finance, Comptabilité, Audit & Gestion",
    "industrie_ingenierie": "Industrie, Ingénierie & Logistique",
    "rh_juridique": "Ressources Humaines & Juridique",
    "general_autre": "Services Généraux & Polyvalent",
}
SOURCES = ["wttj", "hellowork", "indeed", "linkedin"]
SOURCE_LABEL = {"wttj": "Welcome to the Jungle", "hellowork": "HelloWork", "indeed": "Indeed", "linkedin": "LinkedIn"}


class ApiError(RuntimeError):
    """Erreur lisible, affichable telle quelle à l'utilisateur."""


# Une seule session HTTP réutilisée (connexions persistantes). Volontairement sans appel Streamlit :
# les requêtes longues tournent dans un thread (voir components.run_with_progress).
_SESSION = requests.Session()


def _call(method: str, path: str, timeout: int = DEFAULT_TIMEOUT_S, **kwargs: Any) -> Dict[str, Any]:
    try:
        response = _SESSION.request(method, f"{API_URL}{path}", timeout=timeout, **kwargs)
    except requests.ConnectionError:
        raise ApiError(f"Le serveur est injoignable ({API_URL}). Vérifiez que le backend Flask est lancé.")
    except requests.Timeout:
        raise ApiError("Le serveur met trop de temps à répondre.")
    if response.status_code not in (200, 202):  # 202 : tâche acceptée (recommandation asynchrone)
        try:
            detail = response.json().get("error", "")
        except ValueError:
            detail = ""
        raise ApiError(detail or f"Erreur du serveur ({response.status_code}).")
    return response.json()


# ------------------------------------------------------------------ recommandation
def recommend(filename: str, content: bytes, contracts: List[str], top_k: int,
              sources: Optional[List[str]] = None, regions: Optional[List[str]] = None) -> Dict[str, Any]:
    data: Dict[str, Any] = {"desired_contract_types": ",".join(contracts), "top_k": top_k}
    if sources:
        data["sources"] = ",".join(sources)
    if regions:
        data["regions"] = ",".join(regions)
    return _call("POST", "/recommend", RECOMMEND_TIMEOUT_S, files={"cv": (filename, content)}, data=data)


def recommend_async(filename: str, content: bytes, contracts: List[str], top_k: int,
                    sources: Optional[List[str]] = None, regions: Optional[List[str]] = None) -> str:
    """Lance l'analyse en arrière-plan et renvoie tout de suite l'identifiant de la tâche (suivi : recommend_job)."""
    data: Dict[str, Any] = {"desired_contract_types": ",".join(contracts), "top_k": top_k, "async": "true"}
    if sources:
        data["sources"] = ",".join(sources)
    if regions:
        data["regions"] = ",".join(regions)
    return _call("POST", "/recommend", files={"cv": (filename, content)}, data=data)["job_id"]


def recommend_job(job_id: str) -> Dict[str, Any]:
    """Avancement d'une analyse : {status, label, progress, elapsed_s, result}. Lève ApiError si elle a échoué."""
    job = _call("GET", f"/recommend/jobs/{job_id}")
    if job.get("status") == "error":
        raise ApiError(job.get("error") or "Échec du traitement du CV")
    return job


# ------------------------------------------------------------------------- offres
@st.cache_data(ttl=3600, show_spinner=False)
def sectors() -> Dict[str, str]:
    """{code: libellé}. Retombe sur la liste locale si l'API ne répond pas."""
    try:
        taxonomy = _call("GET", "/sectors").get("sectors", {})
        found = {code: cfg.get("label", code) for code, cfg in taxonomy.items()}
        return found or FALLBACK_SECTORS
    except ApiError:
        return FALLBACK_SECTORS


@st.cache_data(ttl=60, show_spinner=False)
def health() -> Dict[str, Any]:
    return _call("GET", "/health")


@st.cache_data(ttl=300, show_spinner=False)
def filter_options() -> Dict[str, Any]:
    """Choix de filtres avec leurs effectifs (GET /api/filters) : sites, contrats, lieux (France + régions)."""
    try:
        return _call("GET", "/filters")
    except ApiError:  # ancien serveur : on retombe sur des choix sans effectifs
        return {"sources": [{"value": s, "label": SOURCE_LABEL[s]} for s in SOURCES], "contracts": [],
                "regions": [{"value": "france", "label": "France"}]}


@st.cache_data(ttl=60, show_spinner=False)
def list_jobs(secteur: Optional[str], sources: Tuple[str, ...], contracts: Tuple[str, ...],
              regions: Tuple[str, ...], limit: int, offset: int) -> Dict[str, Any]:
    """Site, contrat et lieu acceptent plusieurs choix (envoyés séparés par des virgules) ; vide = tous."""
    params = {"limit": limit, "offset": offset}
    for key, value in (("secteur", secteur), ("source", ",".join(sources)),
                       ("contract", ",".join(contracts)), ("region", ",".join(regions))):
        if value:
            params[key] = value
    return _call("GET", "/jobs", params=params)


@st.cache_data(ttl=120, show_spinner=False)
def search_jobs(query: str, secteur: Optional[str], source: Optional[str], top_k: int = 100) -> List[Dict[str, Any]]:
    """Recherche sémantique : offres triées par proximité de sens avec la requête (champ `similarity`, 0 à 1).
    Ne porte que sur les offres déjà indexées dans ChromaDB."""
    body: Dict[str, Any] = {"query": query, "top_k": top_k}
    if secteur:
        body["secteur"] = secteur
    if source:
        body["source"] = source
    return _call("POST", "/jobs/search-vector", json=body).get("results", [])


@st.cache_data(ttl=300, show_spinner=False)
def job_detail(job_id: str) -> Dict[str, Any]:
    return _call("GET", f"/jobs/{job_id}")


@st.cache_data(ttl=600, show_spinner=False)
def published_dates(job_ids: Tuple[str, ...]) -> Dict[str, Optional[str]]:
    """{id: date de publication ISO ou None}. /api/recommend ne renvoie pas la date : on la lit dans la fiche
    de chaque offre (requêtes en parallèle, une défaillance isolée laisse simplement la date vide)."""
    def fetch(job_id: str) -> Optional[str]:
        try:
            return _call("GET", f"/jobs/{job_id}").get("date_posted")
        except ApiError:
            return None

    with ThreadPoolExecutor(max_workers=min(8, max(1, len(job_ids)))) as pool:
        return dict(zip(job_ids, pool.map(fetch, job_ids)))


# ------------------------------------------------------------- mise à jour de la base
def scrape_daily(secteur: str, sources: List[str], limit_per_source: int,
                 query: Optional[str], date: Optional[str], regions: Optional[List[str]] = None) -> Dict[str, Any]:
    """Collecte synchrone : peut durer plusieurs minutes. Sans appel Streamlit (exécutable dans un thread) ;
    l'appelant doit ensuite appeler clear_read_caches()."""
    body: Dict[str, Any] = {"secteur": secteur, "sources": sources, "limit_per_source": limit_per_source}
    if query:
        body["query"] = query
    if date:
        body["date"] = date
    if regions:  # une collecte par lieu : la durée est multipliée d'autant
        body["regions"] = regions
    headers = {"X-Admin-Token": ADMIN_TOKEN} if ADMIN_TOKEN else {}
    return _call("POST", "/jobs/scrape-daily", SCRAPE_TIMEOUT_S, json=body, headers=headers)


def clear_read_caches() -> None:
    """À appeler après une collecte réussie : les listes d'offres doivent être relues."""
    list_jobs.clear()
    search_jobs.clear()
    health.clear()
    published_dates.clear()
    filter_options.clear()

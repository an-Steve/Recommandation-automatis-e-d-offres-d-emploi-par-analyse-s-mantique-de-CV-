"""
src/scrapers/jobspy_scraper.py
Connecteur multi-plateformes utilisant python-jobspy (Indeed, LinkedIn, HelloWork).
Intègre :
- Normalisation robuste des types de contrats (simples et composites).
- Circuit Breaker anti-429 pour LinkedIn (cooldown 20 min dès qu'un HTTP 429 est détecté).
- Plafond spécifique LinkedIn (max 5 offres/requête) + jitter aléatoire pour éviter le ban IP.
"""

import logging
import random
import time
from typing import List, Dict, Any, Optional
import pandas as pd
from jobspy import scrape_jobs

from src.scrapers.base_scraper import BaseJobScraper

logger = logging.getLogger(__name__)


# Dictionnaire de correspondance des contrats anglo-saxons vers le droit français
CONTRACT_MAPPING = {
    "fulltime": "CDI",
    "parttime": "Temps partiel",
    "internship": "Stage",
    "contract": "CDD / Freelance",
    "temporary": "Intérim",
}


class _LinkedIn429Detector(logging.Handler):
    """Intercepte les logs internes de python-jobspy (jobspy.linkedin) pour détecter un HTTP 429."""

    def __init__(self) -> None:
        super().__init__(level=logging.WARNING)
        self.hit_429 = False

    def emit(self, record: logging.LogRecord) -> None:
        msg = record.getMessage().lower()
        if "429" in msg or "blocked" in msg or "too many requests" in msg:
            self.hit_429 = True


class JobSpyScraper(BaseJobScraper):
    """
    Scraper robuste exploitant python-jobspy pour agréger LinkedIn, Indeed et HelloWork,
    avec Circuit Breaker anti-429 sur LinkedIn.
    """

    _LINKEDIN_COOLDOWN_UNTIL: float = 0.0
    _LAST_LINKEDIN_CALL: float = 0.0
    LINKEDIN_COOLDOWN_SECONDS: int = 1200  # 20 minutes de pause après un 429
    LINKEDIN_MAX_LIMIT: int = 5            # Plafond strict pour LinkedIn
    LINKEDIN_JITTER_RANGE = (3.5, 7.0)     # Pause aléatoire entre requêtes LinkedIn

    def __init__(
        self,
        sites: Optional[List[str]] = None,
        country_indeed: str = "france",
    ):
        super().__init__(name="JobSpy")
        self.sites = sites or ["indeed", "linkedin"]
        self.country_indeed = country_indeed

    @classmethod
    def is_linkedin_in_cooldown(cls) -> bool:
        return time.time() < cls._LINKEDIN_COOLDOWN_UNTIL

    @classmethod
    def _trip_linkedin_circuit_breaker(cls, reason: str = "HTTP 429") -> None:
        cls._LINKEDIN_COOLDOWN_UNTIL = time.time() + cls.LINKEDIN_COOLDOWN_SECONDS
        logger.warning(
            f"🛑 Circuit Breaker LinkedIn activé ({reason}) : LinkedIn sera ignoré pendant "
            f"{cls.LINKEDIN_COOLDOWN_SECONDS // 60} min pour protéger le reste du pipeline."
        )

    def _normalize_contract_type(self, raw_type: Optional[str]) -> str:
        """
        Convertit les types de contrats JobSpy en termes français standard,
        en traitant de façon robuste les formes simples et composites (ex: 'Fulltime, contract').
        """
        if not raw_type or pd.isna(raw_type):
            return "Non spécifié"

        clean = str(raw_type).strip().lower()

        if clean in CONTRACT_MAPPING:
            return CONTRACT_MAPPING[clean]

        tokens = [t.strip() for t in clean.replace("/", ",").split(",") if t.strip()]

        if any(t in ["internship", "stage"] for t in tokens):
            return "Stage"
        if any(t in ["apprenticeship", "alternance", "apprentissage"] for t in tokens):
            return "Alternance"
        if any(t in ["contract", "freelance"] for t in tokens):
            if any(t in ["parttime", "temps partiel"] for t in tokens):
                return "CDD Temps partiel"
            return "CDD / Freelance"
        if any(t in ["temporary", "intérim", "interim"] for t in tokens):
            return "Intérim"
        if any(t in ["parttime", "temps partiel"] for t in tokens):
            return "Temps partiel"
        if any(t in ["fulltime", "permanent", "cdi"] for t in tokens):
            return "CDI"

        return clean.capitalize()

    def _scrape_subset(
        self,
        site_list: List[str],
        query: str,
        location: str,
        limit: int,
        hours_old: Optional[int],
        fetch_description: bool,
        **kwargs: Any,
    ) -> pd.DataFrame:
        try:
            df = scrape_jobs(
                site_name=site_list,
                search_term=query,
                location=location,
                country_indeed=self.country_indeed,
                results_wanted=limit,
                hours_old=hours_old,
                description_format="markdown",
                fetch_description=fetch_description,
                verbose=0,
                **kwargs,
            )
            return df if df is not None else pd.DataFrame()
        except Exception as e:
            if "linkedin" in [s.lower() for s in site_list] and "429" in str(e):
                self._trip_linkedin_circuit_breaker(str(e))
            else:
                logger.error(f"❌ Erreur lors de l'appel à scrape_jobs ({site_list}): {e}")
            return pd.DataFrame()

    def search_jobs(
        self,
        query: str,
        location: str = "France",
        limit: int = 15,
        hours_old: Optional[int] = 168,
        fetch_description: bool = True,
        **kwargs: Any,
    ) -> List[Dict[str, Any]]:
        """
        Récupère les offres d'emploi sur les plateformes configurées en isolant LinkedIn
        derrière un Circuit Breaker anti-429 + plafond (max 5) + jitter.
        """
        logger.info(
            f"🔍 Lancement scraping JobSpy | Sites={self.sites} | Query='{query}' | Location='{location}' | Limit={limit}"
        )

        non_linkedin = [s for s in self.sites if s.lower() != "linkedin"]
        wants_linkedin = any(s.lower() == "linkedin" for s in self.sites)

        frames: List[pd.DataFrame] = []

        # 1. Sources non-LinkedIn (ex: Indeed) : pleine vitesse, jamais bloquées par LinkedIn
        if non_linkedin:
            df_other = self._scrape_subset(
                non_linkedin, query, location, limit, hours_old, fetch_description, **kwargs
            )
            if not df_other.empty:
                frames.append(df_other)

        # 2. LinkedIn isolé avec Circuit Breaker + cap (max 5) + jitter aléatoire
        if wants_linkedin:
            if self.is_linkedin_in_cooldown():
                remaining_min = max(1, int((self._LINKEDIN_COOLDOWN_UNTIL - time.time()) // 60))
                logger.warning(
                    f"⏸️ LinkedIn ignoré (Circuit Breaker actif, reprise dans ~{remaining_min} min)."
                )
            else:
                if JobSpyScraper._LAST_LINKEDIN_CALL > 0:
                    delay = random.uniform(*self.LINKEDIN_JITTER_RANGE)
                    logger.debug(f"⏳ Jitter anti-429 LinkedIn : pause de {delay:.1f} s...")
                    time.sleep(delay)

                li_limit = min(limit, self.LINKEDIN_MAX_LIMIT)
                detector = _LinkedIn429Detector()
                li_logger = logging.getLogger("jobspy")
                li_logger.addHandler(detector)
                try:
                    JobSpyScraper._LAST_LINKEDIN_CALL = time.time()
                    df_li = self._scrape_subset(
                        ["linkedin"], query, location, li_limit, hours_old, fetch_description, **kwargs
                    )
                finally:
                    li_logger.removeHandler(detector)

                if detector.hit_429:
                    self._trip_linkedin_circuit_breaker("HTTP 429 détecté sur jobspy.linkedin")
                elif not df_li.empty:
                    frames.append(df_li)

        if not frames:
            logger.warning("⚠️ Aucune offre trouvée par JobSpy pour ces critères.")
            return []

        jobs_df = pd.concat(frames, ignore_index=True)

        results: List[Dict[str, Any]] = []
        for _, row in jobs_df.iterrows():
            title = str(row.get("title", "")).strip()
            description = str(row.get("description", "")).strip()

            if not title or len(description) < 30:
                continue

            company = str(row.get("company", "Entreprise confidentielle")).strip()
            job_location = str(row.get("location", location)).strip()
            contract_type = self._normalize_contract_type(row.get("job_type"))
            is_remote = bool(row.get("is_remote", False))
            job_url = str(row.get("job_url", "")).strip()
            site_source = str(row.get("site", "web")).strip()

            raw_item = {
                "source": site_source,
                "external_id": str(row.get("id", "")),
                "poste": title,
                "company": company,
                "location": job_location,
                "type_de_contrat": contract_type,
                "remote_policy": "Télétravail" if is_remote else "Sur site / Hybride",
                "description": description,
                "source_url": job_url,
                "date_posted": str(row.get("date_posted", "")),
            }
            results.append(raw_item)

        logger.info(f"✅ Scraping terminé avec succès : {len(results)} offres exploitables retenues.")
        return results

"""
src/parsers/profile_cache.py
Cache disque des profils candidats : un même CV (même texte Markdown, même modèle LLM) n'est analysé qu'une fois.
L'extraction du profil est l'étape LLM la plus coûteuse avant la recherche (40 à 80 s en local).

- Clé : SHA-256 du modèle LLM + du texte du CV. Changer de modèle ou de CV donne une nouvelle entrée.
- Seuls les profils où le LLM a bien lu des compétences sont gardés : un profil partiel (LLM en échec)
  ne doit pas rester figé au prochain essai.
- Le cache contient le profil extrait, pas les choix de l'utilisateur (contrats, sites, lieux) : ils sont
  appliqués après, comme avec un profil neuf.
"""

import hashlib
import logging
import os
from pathlib import Path
from typing import Optional

from src.parsers.profile_extractor import CandidateProfile

logger = logging.getLogger(__name__)

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DEFAULT_CACHE_DIR = ROOT_DIR / "data" / "processed" / "profiles"


class CachedProfileExtractor:
    """Enveloppe un extracteur de profil (même méthode `extract(markdown)`) avec un cache disque."""

    def __init__(self, extractor, cache_dir: Optional[Path] = DEFAULT_CACHE_DIR, model_tag: str = ""):
        self.extractor = extractor
        self.cache_dir = Path(cache_dir) if cache_dir else None
        self.model_tag = model_tag
        if self.cache_dir:
            self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _file(self, markdown: str) -> Optional[Path]:
        if not self.cache_dir:
            return None
        digest = hashlib.sha256(f"{self.model_tag}\n{markdown}".encode("utf-8")).hexdigest()[:32]
        return self.cache_dir / f"{digest}.json"

    def extract(self, markdown: str) -> CandidateProfile:
        cache_file = self._file(markdown)
        if cache_file is not None and cache_file.exists():
            try:
                profile = CandidateProfile.model_validate_json(cache_file.read_text(encoding="utf-8"))
                logger.info("Profil lu depuis le cache.")
                return profile
            except Exception as e:  # fichier corrompu ou ancien format : on le recalcule
                logger.warning(f"Cache de profil illisible ({e}) : recalcul.")

        profile = self.extractor.extract(markdown)
        if cache_file is not None and profile.competences:
            try:
                tmp = cache_file.with_suffix(".tmp")
                tmp.write_text(profile.model_dump_json(), encoding="utf-8")
                os.replace(tmp, cache_file)  # écriture atomique
            except OSError as e:
                logger.warning(f"Cache de profil non écrit ({e}).")
        return profile

    def __getattr__(self, name):  # le reste de l'interface (modèle, etc.) est celui de l'extracteur
        return getattr(self.extractor, name)

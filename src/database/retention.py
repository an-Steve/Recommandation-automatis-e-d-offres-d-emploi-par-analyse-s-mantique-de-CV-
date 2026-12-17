"""
src/database/retention.py
Durée de conservation et effacement des données personnelles des candidats (RGPD, art. 5-1-e et art. 17).

Données concernées : table `users` (nom, e-mail, compétences, texte du CV éventuel), `evaluations`
(recommandations), `lettres_motivation`, et le cache disque des profils extraits (data/processed/profiles).

- `delete_candidate(db, cv_id)`      : droit à l'effacement, appelé par DELETE /api/candidates/<cv_id>.
- `purge_expired(db, days)`          : supprime ce qui n'a pas été modifié depuis `days` jours.
- `purge_profile_cache(days)`        : même règle pour les fichiers du cache de profils.

Usage (tâche quotidienne, voir scripts/daily_scrape_cron.sh) :
    python -m src.database.retention            # durée : DATA_RETENTION_DAYS (30 jours par défaut)
"""

import logging
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, Optional

from sqlalchemy import or_

from src.config import settings
from src.database.sql_models import CVUser, Evaluation, LettreMotivation

logger = logging.getLogger(__name__)


def _delete_users(db, user_ids) -> Dict[str, int]:
    """Supprime explicitement les lignes liées (ne dépend pas du ON DELETE CASCADE de la base)."""
    user_ids = list(user_ids)
    if not user_ids:
        return {"candidats": 0, "evaluations": 0, "lettres": 0}
    evaluations = db.query(Evaluation).filter(Evaluation.user_id.in_(user_ids)).delete(synchronize_session=False)
    lettres = db.query(LettreMotivation).filter(LettreMotivation.cv_user_id.in_(user_ids)).delete(synchronize_session=False)
    candidats = db.query(CVUser).filter(CVUser.id.in_(user_ids)).delete(synchronize_session=False)
    db.commit()
    return {"candidats": candidats, "evaluations": evaluations, "lettres": lettres}


def delete_candidate(db, cv_id: str) -> bool:
    """Efface un candidat et tout ce qui le concerne. False s'il n'existe pas."""
    if db.get(CVUser, cv_id) is None:
        return False
    _delete_users(db, [cv_id])
    return True


def purge_expired(db, days: Optional[int] = None, now: Optional[datetime] = None) -> Dict[str, int]:
    """Supprime les candidats dont la dernière modification date de plus de `days` jours."""
    days = settings.DATA_RETENTION_DAYS if days is None else days
    cutoff = (now or datetime.now(timezone.utc)) - timedelta(days=days)
    last_change = CVUser.updated_at
    ids = [row[0] for row in db.query(CVUser.id).filter(
        or_(last_change < cutoff, (last_change.is_(None)) & (CVUser.created_at < cutoff))
    ).all()]
    counts = _delete_users(db, ids)
    logger.info(f"Purge RGPD (> {days} jours) : {counts}")
    return counts


def purge_profile_cache(days: Optional[int] = None, cache_dir: Optional[Path] = None) -> int:
    """Supprime les profils mis en cache depuis plus de `days` jours. Renvoie le nombre de fichiers supprimés."""
    from src.parsers.profile_cache import DEFAULT_CACHE_DIR
    days = settings.DATA_RETENTION_DAYS if days is None else days
    folder = Path(cache_dir or DEFAULT_CACHE_DIR)
    if not folder.exists():
        return 0
    limit = time.time() - days * 86400
    removed = 0
    for f in folder.glob("*.json"):
        if f.stat().st_mtime < limit:
            f.unlink(missing_ok=True)
            removed += 1
    return removed


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    from src.database.db_session import SessionLocal
    db = SessionLocal()
    try:
        counts = purge_expired(db)
    finally:
        db.close()
    counts["profils_en_cache"] = purge_profile_cache()
    print(f"Purge des données personnelles de plus de {settings.DATA_RETENTION_DAYS} jours : {counts}")


if __name__ == "__main__":
    main()

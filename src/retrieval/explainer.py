"""
src/retrieval/explainer.py
Explication de chaque recommandation : pourquoi cette offre convient au candidat, ce qui manque,
comment postuler.

Principe : les FAITS sont calculés par du code, le LLM ne fait que les mettre en phrases.
- compétences en commun / manquantes : comparaison exacte entre le CV et l'offre (aucune invention possible) ;
- écarts de diplôme et d'expérience : calculés ;
- score final (0-100) : logit du reranker étalé par une température, puis pénalités douces calculées
  (compétences manquantes, écart d'expérience ou de diplôme) : voir scoring.py ;
- justification et conseils : rédigés par le LLM à partir de ces seuls faits, avec un texte de repli
  généré sans LLM si Ollama est indisponible.

Chaque résultat reprend les noms de colonnes de la table `evaluations` (sql_models.Evaluation),
prêt à être enregistré.

Usage :
    python src/retrieval/explainer.py mon_cv.pdf [modèle Ollama]
"""

import sys
from pathlib import Path

# Résolution de la racine du projet pour exécution directe
ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import re
import logging
from typing import Any, Dict, List, Optional, Tuple

from pydantic import BaseModel

from src.parsers.profile_extractor import CandidateProfile
from src.retrieval.scoring import final_score
from src.utils.skill_text import fold, is_soft_skill, mentions, unique

logger = logging.getLogger(__name__)

SKILLS_LINE_RE = re.compile(r"\[COMPÉTENCES TECHNIQUES CLÉS\]\s*:\s*(.+)")
EXPERIENCE_RE = re.compile(r"Expérience minimale\s+([\d.]+)\s+an")
NO_SKILL = "non spécifié"

SYSTEM_PROMPT = (
    "Tu es un conseiller en recrutement. Tu écris en français, de façon claire et honnête, "
    "uniquement à partir des faits fournis. N'invente aucune compétence, aucun chiffre, aucune information. "
    'Réponds en JSON : {"justification": "...", "conseils": "..."}.'
)


class Explanation(BaseModel):
    justification: str = ""
    conseils: str = ""


def job_skills(document: str) -> List[str]:
    """Compétences listées dans le document canonique d'une offre."""
    match = SKILLS_LINE_RE.search(document)
    if not match:
        return []
    skills = [s.strip() for s in match.group(1).split(",") if s.strip()]
    return [] if [s.lower() for s in skills] == [NO_SKILL] else skills


def job_experience(document: str) -> float:
    """Années d'expérience minimales demandées par l'offre (0 si non précisé)."""
    match = EXPERIENCE_RE.search(document)
    return float(match.group(1)) if match else 0.0


def compare_skills(
    profile_skills: List[str], offer_skills: List[str], cv_text: Optional[str] = None
) -> Tuple[List[str], List[str]]:
    """(en commun, manquantes) : une compétence de l'offre est couverte si elle ou l'un de ses alias (« JS » et
    « JavaScript ») figure comme mot entier dans la liste de compétences du profil ou, quand il est fourni, dans le
    texte complet du CV (une compétence citée dans une expérience ou un projet ne doit pas être déclarée manquante).
    Les qualités comportementales (« rigueur »...) et les doublons de casse sont écartés des deux listes."""
    haystack = fold(" ; ".join([*profile_skills, cv_text or ""]))
    matched, missing = [], []
    for skill in unique(offer_skills):
        if is_soft_skill(skill):
            continue
        (matched if mentions(haystack, skill) else missing).append(skill)
    return matched, missing


class Explainer:
    """Ajoute à chaque offre recommandée les compétences en commun/manquantes, un score et un texte d'explication."""

    def __init__(self, client=None, model: Optional[str] = None):
        self._client = client
        self.model = model

    @property
    def client(self):
        return self._client

    def _facts(
        self, profile: CandidateProfile, offer: Dict[str, Any], matched: List[str], missing: List[str],
        full_cv: bool = False,
    ) -> List[str]:
        meta, doc = offer["metadata"], offer["document"]
        # Sans le texte du CV, on ne peut affirmer que l'absence dans la liste de compétences extraite
        missing_label = "que le CV ne mentionne pas" if full_cv else "absentes de la liste de compétences du candidat"
        facts = [
            f"Poste proposé : {meta.get('poste')} chez {meta.get('company')} ({meta.get('type_de_contrat')}, {meta.get('location')}).",
            f"Poste visé par le candidat : {profile.target_role or 'non précisé'}.",
            f"Compétences en commun : {', '.join(matched) or 'aucune'}.",
            f"Compétences demandées {missing_label} : {', '.join(missing) or 'aucune'}.",
        ]
        required_diploma = int(meta.get("niveau_etude_min") or 0)
        if required_diploma:
            if profile.parcours_academique > 0:
                ok = profile.parcours_academique >= required_diploma
                facts.append(f"Diplôme demandé Bac+{required_diploma} ; le candidat a Bac+{profile.parcours_academique} ({'suffisant' if ok else 'insuffisant'}).")
            else:  # 0 = niveau non détecté, ce n'est pas « aucun diplôme »
                facts.append(f"Diplôme demandé Bac+{required_diploma} ; le niveau d'études du candidat n'a pas pu être déterminé (ne pas conclure).")
        required_exp = job_experience(doc)
        if required_exp:
            if profile.total_experience_years > 0:
                facts.append(f"Expérience demandée : {required_exp:g} an(s) ; le candidat en a {profile.total_experience_years:g}.")
            else:  # 0 = non renseigné ou débutant : on ne tranche pas
                facts.append(f"Expérience demandée : {required_exp:g} an(s) ; l'expérience du candidat n'est pas renseignée (ne pas conclure).")
        return facts

    def _fallback(self, matched: List[str], missing: List[str]) -> Explanation:
        """Texte sans LLM, construit à partir des seuls faits."""
        text = f"Compétences en commun : {', '.join(matched)}." if matched else "Aucune compétence listée en commun."
        advice = f"Mettez en avant votre expérience et préparez-vous sur : {', '.join(missing)}." if missing else \
            "Votre CV couvre les compétences listées : mettez-les en avant dans votre candidature."
        return Explanation(justification=text, conseils=advice)

    def explain(self, profile: CandidateProfile, offer: Dict[str, Any], cv_text: Optional[str] = None) -> Dict[str, Any]:
        """Retourne une ligne au format de la table `evaluations` pour une offre du reranker.
        `cv_text` (Markdown du CV) est recommandé : sans lui, seules les compétences extraites sont comparées."""
        matched, missing = compare_skills(profile.competences, job_skills(offer["document"]), cv_text)
        facts = self._facts(profile, offer, matched, missing, full_cv=bool(cv_text))
        if self.client is None:
            explanation = self._fallback(matched, missing)
        else:
            try:
                explanation = self.client.generate_structured(
                    prompt="Faits :\n- " + "\n- ".join(facts) +
                           "\n\nÉcris 'justification' (2 phrases : pourquoi cette offre correspond ou non) "
                           "et 'conseils' (1 à 2 phrases pour postuler).",
                    schema=Explanation, system_prompt=SYSTEM_PROMPT, model=self.model,
                    num_ctx=2048, num_predict=300,
                )
                if not explanation.justification.strip():
                    raise ValueError("justification vide")
            except Exception as e:
                logger.warning(f"⚠️ Explication LLM indisponible ({e}) : texte de repli.")
                explanation = self._fallback(matched, missing)

        meta = offer["metadata"]
        score = final_score(
            offer, matched, missing,
            required_diploma=int(meta.get("niveau_etude_min") or 0), candidate_diploma=profile.parcours_academique,
            required_experience=job_experience(offer["document"]), candidate_experience=profile.total_experience_years,
        )
        return {
            "offre_id": offer["job_id"],
            "dense_score": offer.get("cosine_similarity"),
            "bm25_score": offer.get("bm25_score"),
            "reranker_score": offer.get("rerank_score"),
            "final_score": score,
            "matched_skills": matched,
            "missing_skills": missing,
            "justification": explanation.justification.strip(),
            "conseils_candidature": explanation.conseils.strip(),
        }

    def explain_all(
        self, profile: CandidateProfile, offers: List[Dict[str, Any]], cv_text: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        return [self.explain(profile, o, cv_text) for o in offers]


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

    if len(sys.argv) < 2:
        sys.exit("Usage : python src/retrieval/explainer.py <cv.pdf|cv.docx> [modèle Ollama]")

    from src.parsers.docling_parser import DoclingCVParser
    from src.parsers.profile_extractor import ProfileExtractor
    from src.retrieval.hybrid_retriever import HybridRetriever
    from src.retrieval.reranker import Reranker

    model = sys.argv[2] if len(sys.argv) > 2 else None
    cv_markdown = DoclingCVParser().parse(sys.argv[1])
    cv_profile = ProfileExtractor(model=model).extract(cv_markdown)
    top = Reranker().rerank(cv_profile, HybridRetriever().search(cv_profile, top_k=30), top_k=5)
    meta_by_id = {o["job_id"]: o["metadata"] for o in top}
    for row in Explainer(model=model).explain_all(cv_profile, top, cv_markdown):
        m = meta_by_id[row["offre_id"]]
        print(f"\n{row['final_score']}/100 | {m.get('poste')} - {m.get('company')}")
        print(f"  En commun : {', '.join(row['matched_skills']) or '-'} | Manquantes : {', '.join(row['missing_skills']) or '-'}")
        print(f"  {row['justification']}\n  Conseils : {row['conseils_candidature']}")

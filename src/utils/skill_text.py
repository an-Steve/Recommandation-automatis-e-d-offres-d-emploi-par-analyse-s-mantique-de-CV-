"""
src/utils/skill_text.py
Comparaison de compétences : alias (« JS » = « JavaScript »), qualités comportementales (soft skills) et
déduplication insensible à la casse et aux accents.

Sert à `Explainer.compare_skills` : une compétence de l'offre est couverte si le CV cite l'une de ses variantes ;
les qualités comportementales (« rigueur », « aisance relationnelle »...) ne sont ni « en commun » ni « manquantes »,
car un CV ne les démontre pas par des mots-clés et elles faussaient les listes et le score.
"""

import re
import unicodedata
from typing import Dict, Iterable, List

# Chaque groupe = formes équivalentes d'une même compétence (sans accent, en minuscules).
ALIAS_GROUPS: List[List[str]] = [
    ["js", "javascript", "java script"],
    ["ts", "typescript"],
    ["postgres", "postgresql", "psql"],
    ["scikit-learn", "scikit learn", "sklearn", "scikitlearn"],
    ["ml", "machine learning", "apprentissage automatique"],
    ["dl", "deep learning", "apprentissage profond"],
    ["nlp", "natural language processing", "traitement automatique du langage", "traitement du langage naturel"],
    ["ia", "intelligence artificielle"],
    ["k8s", "kubernetes"],
    ["gcp", "google cloud", "google cloud platform"],
    ["aws", "amazon web services"],
    ["power bi", "powerbi"],
    ["node", "node.js", "nodejs"],
    ["react", "react.js", "reactjs"],
    ["vue", "vue.js", "vuejs"],
    ["mongo", "mongodb"],
    ["hugging face", "huggingface", "hugging face transformers"],
    ["c#", "c sharp", "csharp"],
    ["ci/cd", "cicd", "ci cd"],
    ["excel", "microsoft excel", "ms excel"],
    ["ms office", "microsoft office", "pack office"],
    ["sql server", "mssql", "microsoft sql server"],
    ["gestion de projet", "project management"],
]

# Mots qui signalent une qualité comportementale (cherchés comme mots entiers, sans accent)
SOFT_SKILL_KEYWORDS: List[str] = [
    "rigueur", "autonomie", "aisance relationnelle", "relationnel", "relationnelle", "esprit de synthese",
    "esprit d'equipe", "esprit d'analyse", "esprit critique", "esprit d'initiative", "travail en equipe",
    "ecoute", "ecoute active", "empathie", "curiosite", "adaptabilite", "leadership", "creativite", "dynamisme",
    "polyvalence", "reactivite", "ponctualite", "diplomatie", "patience", "bienveillance", "persuasion",
    "proactivite", "motivation", "gestion du stress", "sens du service", "sens du contact", "sens de l'organisation",
    "sens des responsabilites", "sens commercial", "sens de la confidentialite", "confidentialite", "vigilance",
    "precision", "organisation", "savoir-etre", "soft skill",
]


def fold(text: str) -> str:
    """Minuscules sans accents : « Écoute Active » -> « ecoute active »."""
    nfkd = unicodedata.normalize("NFKD", text or "")
    return "".join(c for c in nfkd if not unicodedata.combining(c)).lower().strip()


_GROUP_OF: Dict[str, List[str]] = {form: group for group in ALIAS_GROUPS for form in group}
_SOFT_RE = re.compile(r"(?<!\w)(?:" + "|".join(re.escape(k) for k in sorted(SOFT_SKILL_KEYWORDS, key=len, reverse=True)) + r")(?!\w)")


def variants(skill: str) -> List[str]:
    """Formes équivalentes de `skill` (lui-même compris), sans accent et en minuscules."""
    key = fold(skill)
    return list(_GROUP_OF.get(key, [key]))


def is_soft_skill(skill: str) -> bool:
    return bool(_SOFT_RE.search(fold(skill)))


def mentions(text: str, skill: str) -> bool:
    """`skill` ou l'un de ses alias figure comme mot entier dans `text` (texte déjà passé par `fold`)."""
    return any(re.search(rf"(?<!\w){re.escape(v)}(?!\w)", text) for v in variants(skill))


def unique(skills: Iterable[str]) -> List[str]:
    """Supprime les doublons à la casse ou à l'accent près, en gardant la première forme rencontrée."""
    seen, out = set(), []
    for skill in skills:
        key = fold(skill)
        if key and key not in seen:
            seen.add(key)
            out.append(skill)
    return out

"""
src/utils/job_filters.py
Filtres à choix multiples sur les offres : site, type de contrat, lieu (France entière ou une ou plusieurs régions).
Mêmes règles pour la liste des offres (SQL) et pour les recommandations (métadonnées Chroma).

Le lieu est un texte libre selon le site : « Paris, Île-de-France, France », « Paris, A8, France » (A8 = code de région
d'Indeed), « Toulouse, France » ou juste « France ». La région est déduite, dans l'ordre : d'un nom ou code de région
présent dans le texte, d'un code postal ou département (« 75008 », « (92) »), puis de la ville si elle figure dans les
villes connues ci-dessous. Une offre dont la région ne peut pas être déterminée n'est pas rattachée à une région :
elle ne sort que pour le choix « France ».
"""

import re
import unicodedata
from typing import Any, Dict, Iterable, List, Optional, Sequence

# ---------------------------------------------------------------------------
# Utilitaires
# ---------------------------------------------------------------------------

def normalize(text: Any) -> str:
    """Minuscules, sans accents, « st »/« ste » développés, tirets et apostrophes en espaces."""
    text = unicodedata.normalize("NFKD", str(text or "")).encode("ascii", "ignore").decode().lower()
    text = re.sub(r"[-'’]", " ", text)
    text = re.sub(r"\bst\b", "saint", text)
    text = re.sub(r"\bste\b", "sainte", text)
    return re.sub(r"\s+", " ", text).strip()


def split_multi(values: Optional[Iterable[str]]) -> List[str]:
    """['CDI,Stage', 'cdi', ''] -> ['CDI', 'Stage'] : valeurs répétées ou séparées par des virgules, sans doublon."""
    seen, out = set(), []
    for value in values or []:
        for item in str(value).split(","):
            item = item.strip()
            if item and item.lower() not in seen:
                seen.add(item.lower())
                out.append(item)
    return out


# ---------------------------------------------------------------------------
# Sites
# ---------------------------------------------------------------------------

SOURCES = {"wttj": "Welcome to the Jungle", "hellowork": "HelloWork", "indeed": "Indeed", "linkedin": "LinkedIn",
           "adzuna": "Adzuna"}


def parse_sources(values: Optional[Iterable[str]]) -> List[str]:
    """Sites choisis, en minuscules. Lève ValueError pour un site inconnu."""
    sources = [s.lower() for s in split_multi(values)]
    unknown = [s for s in sources if s not in SOURCES]
    if unknown:
        raise ValueError(f"Site inconnu : {', '.join(unknown)} (attendu : {', '.join(SOURCES)})")
    return sources


# ---------------------------------------------------------------------------
# Contrats
# ---------------------------------------------------------------------------

# choix proposé -> mots qui le reconnaissent dans le contrat enregistré. En base, « CDD / Freelance » est une seule
# valeur : choisir CDD ou Freelance doit la trouver.
CONTRACT_KEYWORDS: Dict[str, List[str]] = {
    "CDI": ["cdi"],
    "CDD": ["cdd"],
    "Freelance": ["freelance"],
    "Stage": ["stage"],
    "Alternance": ["alternance", "apprentissage"],
    "Temps partiel": ["temps partiel"],
    "Non spécifié": ["non specifie"],
}


def contract_keywords(choices: Optional[Iterable[str]]) -> List[str]:
    """Mots à chercher dans le contrat enregistré. Un choix inconnu est cherché tel quel."""
    by_name = {normalize(name): words for name, words in CONTRACT_KEYWORDS.items()}
    words: List[str] = []
    for choice in split_multi(choices):
        words.extend(by_name.get(normalize(choice), [normalize(choice)]))
    return words


def contract_matches(stored_contract: Any, choices: Optional[Iterable[str]]) -> bool:
    """Vrai si aucun choix, ou si le contrat enregistré correspond à l'un d'eux."""
    words = contract_keywords(choices)
    if not words:
        return True
    stored = normalize(stored_contract)
    return any(w in stored for w in words)


# ---------------------------------------------------------------------------
# Régions
# ---------------------------------------------------------------------------

FRANCE = "france"


def _region(label, names, codes, departments, cities):
    return {"label": label, "names": names, "codes": codes, "departments": departments, "cities": cities}


REGIONS: Dict[str, Dict[str, Any]] = {
    "ile-de-france": _region(
        "Île-de-France", ["ile de france", "greater paris", "paris region"], ["a8"],
        ["75", "77", "78", "91", "92", "93", "94", "95"],
        ["paris", "boulogne billancourt", "nanterre", "courbevoie", "puteaux", "la defense", "issy les moulineaux",
         "levallois perret", "neuilly sur seine", "clichy", "clichy sous bois", "montreuil", "saint denis",
         "saint ouen", "aubervilliers", "pantin", "vincennes", "creteil", "vitry sur seine", "ivry sur seine",
         "villejuif", "montrouge", "malakoff", "vanves", "gennevilliers", "colombes", "bois colombes", "asnieres sur seine",
         "rueil malmaison", "suresnes", "saint cloud", "versailles", "velizy villacoublay", "massy", "evry",
         "courcouronnes", "saint quentin en yvelines", "guyancourt", "montigny le bretonneux", "cergy", "pontoise",
         "argenteuil", "sarcelles", "roissy en france", "louvres", "champs sur marne", "marne la vallee",
         "noisy le grand", "torcy", "melun", "meaux", "fontainebleau", "palaiseau", "orsay", "gif sur yvette",
         "les ulis", "antony", "chatillon", "fontenay sous bois", "rosny sous bois", "bobigny", "le bourget",
         "le plessis robinson", "chateaufort", "saint maur des fosses", "maisons alfort", "alfortville", "arcueil", "gentilly", "le kremlin bicetre",
         "charenton le pont", "rungis", "orly", "wissous", "villepinte", "tremblay en france", "poissy", "mantes la jolie"]),
    "auvergne-rhone-alpes": _region(
        "Auvergne-Rhône-Alpes", ["auvergne rhone alpes"], ["ara"],
        ["01", "03", "07", "15", "26", "38", "42", "43", "63", "69", "73", "74"],
        ["lyon", "villeurbanne", "venissieux", "bron", "vaulx en velin", "saint priest", "decines charpieu", "grenoble",
         "saint etienne", "clermont ferrand", "annecy", "chambery", "valence", "bourg en bresse", "vienne", "feyzin",
         "saint martin d heres", "meylan", "echirolles", "annemasse", "thonon les bains", "aurillac", "le puy en velay",
         "roanne", "montelimar", "ecully", "caluire et cuire", "villefontaine", "charbonnieres les bains"]),
    "bourgogne-franche-comte": _region(
        "Bourgogne-Franche-Comté", ["bourgogne franche comte"], ["bfc"],
        ["21", "25", "39", "58", "70", "71", "89", "90"],
        ["dijon", "besancon", "belfort", "montbeliard", "chalon sur saone", "auxerre", "nevers", "macon", "dole",
         "marsannay la cote", "chenove", "quetigny", "sens"]),
    "bretagne": _region(
        "Bretagne", ["bretagne", "brittany", "greater brest"], ["a2"], ["22", "29", "35", "56"],
        ["rennes", "brest", "quimper", "lorient", "vannes", "saint brieuc", "saint malo", "lannion", "saint gregoire",
         "guipavas", "belz", "quiberon", "fougeres", "cesson sevigne", "betton", "vitre", "morlaix", "ploemeur"]),
    "centre-val-de-loire": _region(
        "Centre-Val de Loire", ["centre val de loire"], ["cvl"], ["18", "28", "36", "37", "41", "45"],
        ["tours", "orleans", "bourges", "chartres", "blois", "chateauroux", "joue les tours", "vineuil", "olivet",
         "saint jean de braye", "dreux", "montargis"]),
    "corse": _region("Corse", ["corse", "corsica"], [], ["2a", "2b", "20"], ["ajaccio", "bastia", "porto vecchio"]),
    "grand-est": _region(
        "Grand Est", ["grand est"], ["ge"], ["08", "10", "51", "52", "54", "55", "57", "67", "68", "88"],
        ["strasbourg", "reims", "metz", "nancy", "mulhouse", "colmar", "troyes", "charleville mezieres", "epinal",
         "luneville", "illkirch graffenstaden", "schiltigheim", "haguenau", "thionville", "vandoeuvre les nancy",
         "chalons en champagne", "bischheim", "mundolsheim", "saint andre les vergers"]),
    "hauts-de-france": _region(
        "Hauts-de-France", ["hauts de france"], ["hdf"], ["02", "59", "60", "62", "80"],
        ["lille", "amiens", "roubaix", "tourcoing", "dunkerque", "villeneuve d ascq", "lambersart", "valenciennes",
         "arras", "calais", "boulogne sur mer", "beauvais", "compiegne", "lens", "douai", "marcq en baroeul",
         "boves", "saint quentin", "creil", "senlis", "gravelines", "croix", "lestrem", "wasquehal", "roncq",
         "mouvaux", "seclin", "loos", "lomme", "haubourdin"]),
    "normandie": _region(
        "Normandie", ["normandie", "normandy"], ["n"], ["14", "27", "50", "61", "76"],
        ["rouen", "caen", "le havre", "cherbourg en cotentin", "evreux", "alencon", "saint lo", "dieppe", "lisieux",
         "l aigle", "gaillefontaine", "mondeville", "grand quevilly", "sotteville les rouen"]),
    "nouvelle-aquitaine": _region(
        "Nouvelle-Aquitaine", ["nouvelle aquitaine", "greater bordeaux"], ["na"],
        ["16", "17", "19", "23", "24", "33", "40", "47", "64", "79", "86", "87"],
        ["bordeaux", "limoges", "poitiers", "la rochelle", "pau", "bayonne", "angouleme", "merignac", "pessac",
         "mont de marsan", "niort", "brive la gaillarde", "perigueux", "agen", "blanquefort", "cognac", "la force",
         "biarritz", "talence", "begles", "lormont", "bruges", "lacaussade", "saint medard en jalles", "villenave d ornon",
         "le haillan"]),
    "occitanie": _region(
        "Occitanie", ["occitanie"], ["o"], ["09", "11", "12", "30", "31", "32", "34", "46", "48", "65", "66", "81", "82"],
        ["toulouse", "montpellier", "nimes", "perpignan", "beziers", "narbonne", "albi", "tarbes", "carcassonne",
         "castres", "montauban", "colomiers", "blagnac", "labege", "balma", "portet sur garonne", "cahors", "rodez",
         "ramonville saint agne", "tournefeuille", "juvignac", "lattes", "cournonterral"]),
    "pays-de-la-loire": _region(
        "Pays de la Loire", ["pays de la loire"], ["b5"], ["44", "49", "53", "72", "85"],
        ["nantes", "angers", "le mans", "saint nazaire", "la roche sur yon", "cholet", "laval", "saint herblain",
         "reze", "challans", "la chaize le vicomte", "carquefou", "orvault", "saumur", "les sables d olonne", "montreuil juigne"]),
    "provence-alpes-cote-d-azur": _region(
        "Provence-Alpes-Côte d'Azur", ["provence alpes cote d azur", "paca"], ["b8"],
        ["04", "05", "06", "13", "83", "84"],
        ["marseille", "nice", "toulon", "aix en provence", "avignon", "antibes", "cannes", "cagnes sur mer", "frejus",
         "sophia antipolis", "valbonne", "la ciotat", "aubagne", "vitrolles", "les milles", "gap", "cogolin",
         "grasse", "menton", "hyeres", "arles", "salon de provence", "peyrolles en provence", "digne les bains"]),
    "outre-mer": _region(
        "Outre-mer", ["martinique", "guadeloupe", "la reunion", "reunion", "guyane", "mayotte"], ["dtm"],
        ["971", "972", "973", "974", "976"],
        ["fort de france", "pointe a pitre", "cayenne", "sinnamary", "saint pierre", "le lamentin", "kourou"]),
}

NAME_TO_REGION = {n: key for key, r in REGIONS.items() for n in [normalize(r["label"]), *r["names"]]}
CODE_TO_REGION = {c: key for key, r in REGIONS.items() for c in r["codes"]}
DEPARTMENT_TO_REGION = {d: key for key, r in REGIONS.items() for d in r["departments"]}
CITY_TO_REGION = {normalize(c): key for key, r in REGIONS.items() for c in r["cities"]}

GREATER_AREAS = {n: key for n, key in NAME_TO_REGION.items() if n.startswith("greater ")}
POSTAL_RE =re.compile(r"(?<!\d)(\d{5})(?!\d)")
DEPARTMENT_RE = re.compile(r"\((\d{2,3}|2[ab])\)", re.IGNORECASE)


def region_of(location: Any) -> Optional[str]:
    """Clé de la région d'un lieu (« ile-de-france »...), ou None si elle ne peut pas être déterminée."""
    raw = str(location or "")
    parts = [normalize(p) for p in raw.split(",")]
    parts = [p for p in parts if p]
    for i, part in enumerate(parts):
        if part in NAME_TO_REGION:
            return NAME_TO_REGION[part]
        if i > 0 and part in CODE_TO_REGION:  # un code de région vient après la ville : « Paris, A8, France »
            return CODE_TO_REGION[part]
        for name, key in GREATER_AREAS.items():  # LinkedIn : « Greater Paris Metropolitan Region »
            if name in part:
                return key
    postal = POSTAL_RE.search(raw)
    if postal:
        code = postal.group(1)
        dept = code[:3] if code.startswith("97") else code[:2]
        if dept in DEPARTMENT_TO_REGION:
            return DEPARTMENT_TO_REGION[dept]
    paren = DEPARTMENT_RE.search(raw)
    if paren and paren.group(1).lower() in DEPARTMENT_TO_REGION:
        return DEPARTMENT_TO_REGION[paren.group(1).lower()]
    if parts:
        city = re.sub(r"\(.*?\)", "", parts[0]).strip()
        return CITY_TO_REGION.get(city)
    return None


def is_in_france(location: Any) -> bool:
    """Lieu en France : région reconnue, ou « France » dans le texte (« France », « Télétravail, France »)."""
    if region_of(location) is not None:
        return True
    return any(normalize(p) == "france" for p in str(location or "").split(","))


def parse_regions(values: Optional[Iterable[str]]) -> List[str]:
    """Choix de lieu : « France » et/ou des régions (clé « ile-de-france » ou nom « Île-de-France »).
    Lève ValueError pour un choix inconnu."""
    by_label = {normalize(r["label"]): key for key, r in REGIONS.items()}
    chosen, unknown = [], []
    for value in split_multi(values):
        norm = normalize(value)
        if norm == FRANCE:
            key = FRANCE
        else:
            key = next((k for k in REGIONS if normalize(k) == norm), None) or by_label.get(norm) or NAME_TO_REGION.get(norm)
        if key is None:
            unknown.append(value)
        elif key not in chosen:
            chosen.append(key)
    if unknown:
        raise ValueError(f"Lieu inconnu : {', '.join(unknown)} (attendu : {', '.join([FRANCE, *REGIONS])})")
    return chosen


def tag_location(location: Any, searched_label: str) -> str:
    """Rattache un lieu à la région dans laquelle l'offre a été cherchée, quand le lieu lui-même ne dit pas la région :
    « Ploufragan, France » cherché en Bretagne devient « Ploufragan, Bretagne, France » ; « France » devient
    « Bretagne, France ». Un lieu dont la région est déjà connue, ou une recherche sur toute la France, ne change pas."""
    location = str(location or "").strip()
    if normalize(searched_label) == FRANCE or region_of(location) is not None:
        return location
    parts = [p.strip() for p in location.split(",") if p.strip() and normalize(p) != FRANCE]
    return ", ".join([*parts, searched_label, "France"])


def location_matches(location: Any, regions: Optional[Sequence[str]]) -> bool:
    """Vrai si aucun choix, ou si le lieu correspond à l'un d'eux. « france » accepte tout lieu en France."""
    if not regions:
        return True
    if FRANCE in regions and is_in_france(location):
        return True
    return region_of(location) in regions


def region_options() -> List[Dict[str, str]]:
    """Choix proposés à l'utilisateur : France, puis les régions."""
    return [{"value": FRANCE, "label": "France"}] + [{"value": k, "label": r["label"]} for k, r in REGIONS.items()]


# ---------------------------------------------------------------------------
# Application à une liste d'offres (métadonnées Chroma : source, type_de_contrat, location)
# ---------------------------------------------------------------------------

def metadata_matches(metadata: Dict[str, Any], sources=None, contracts=None, regions=None) -> bool:
    if sources and str(metadata.get("source", "")).lower() not in sources:
        return False
    if not contract_matches(metadata.get("type_de_contrat"), contracts):
        return False
    return location_matches(metadata.get("location"), regions)

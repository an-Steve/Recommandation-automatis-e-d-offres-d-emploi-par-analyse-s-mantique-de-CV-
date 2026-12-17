"""
src/agents/cover_letter.py
Agent de rédaction de lettres de motivation personnalisées à partir du CV inséré et d'une offre d'emploi.

Principe (RAG "CV + Offre" ancré, anti-hallucination, 100 % local sans Ollama) :
1. Le texte du CV (extrait par docling_parser) et l'offre (PostgreSQL ou texte libre) forment le contexte.
2. Les compétences communes CV/offre sont calculées de façon déterministe et injectées dans le prompt.
3. Le SLM local (Qwen/Qwen2.5-0.5B-Instruct via Transformers) rédige UNIQUEMENT le corps de la lettre
   à partir des faits du CV.
4. L'en-tête (coordonnées, date, objet) et la signature sont assemblés en Python : aucune
   coordonnée inventée par le modèle.
"""

import logging
import os
import re
import threading
import time
from datetime import date
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from src.config import settings

logger = logging.getLogger(__name__)

MAX_CV_CHARS = 2800
MAX_OFFER_CHARS = 1400
# Taille de la fenêtre d'entrée et de la réponse (250-350 mots ≈ 450-600 tokens, sinon la lettre est coupée).
LLM_NUM_CTX = 4096
LLM_NUM_PREDICT = 700
MISSING_INFO_MARKERS = ("non spécifié dans l'annonce", "non spécifié")

TONES = {
    "formel": "professionnel, sobre et respectueux des codes classiques de la lettre de motivation française",
    "dynamique": "professionnel mais enthousiaste et énergique, avec des phrases percutantes",
    "concis": "professionnel et très synthétique (3 paragraphes courts maximum)",
}

LANGUAGES = {"fr": "français", "en": "anglais"}

TONES_EN = {
    "formel": "professional, sober and following the conventions of a classic cover letter",
    "dynamique": "professional but enthusiastic and energetic, with punchy sentences",
    "concis": "professional and very concise (3 short paragraphs maximum)",
}

# Consignes intégralement en anglais : avec une consigne française, les petits modèles ignorent la langue demandée.
_EN_SYSTEM_PROMPT = (
    "You are an expert recruitment advisor who writes tailored cover letters.\n"
    "STRICT RULES:\n"
    "1. The letter MUST be written entirely in ENGLISH. The CV and the job offer may be in French: "
    "translate the facts into English, never copy French sentences.\n"
    "2. Use ONLY facts present in the CV (degrees, experiences, projects, skills). "
    "Do NOT invent any experience, company, date, figure or skill absent from the CV.\n"
    "3. Explicitly link the candidate's background to the missions and skills of the job offer.\n"
    "4. If a required skill is missing from the CV, do not claim to master it: "
    "highlight learning ability and related skills instead.\n"
    "5. Tone: {tone}.\n"
    "6. Structure: opening (motivation for the company and the role), background and skills related "
    "to the offer (concrete examples from the CV), added value for the company, conclusion asking "
    "for an interview, closing formula.\n"
    "7. About 250 to 350 words. No Markdown, no headings, no bullet points, "
    "no placeholders in square brackets (such as [insert source]).\n"
    "8. Start directly with \"Dear Hiring Manager,\" and end with the closing formula. "
    "Do NOT write contact details, date, subject line or signature: they are added automatically."
)

_MONTHS_FR = [
    "janvier", "février", "mars", "avril", "mai", "juin",
    "juillet", "août", "septembre", "octobre", "novembre", "décembre",
]


class LocalQwenClient:
    """
    Client SLM 100 % local basé sur Hugging Face Transformers (Qwen/Qwen2.5-0.5B-Instruct).
    Aucun serveur externe (zéro Ollama). Réutilise le cache pipeline de MatchExplainer
    lorsque le modèle est identique afin d'éviter toute duplication en RAM.
    """

    _PIPELINES: Dict[str, Any] = {}
    # Une seule lettre générée à la fois : deux générations simultanées se partageraient les mêmes cœurs
    # et seraient chacune deux fois plus lentes (et la mémoire doublerait pendant le chargement).
    _GENERATION_LOCK = threading.Lock()
    _LOAD_LOCK = threading.Lock()

    def __init__(self, default_model: Optional[str] = None):
        self.default_model = default_model or settings.COVER_LETTER_MODEL_NAME

    @classmethod
    def _get_pipeline(cls, model_name: str):
        with cls._LOAD_LOCK:  # deux premières requêtes simultanées ne chargent pas le modèle deux fois
            if model_name not in cls._PIPELINES:
                cls._PIPELINES[model_name] = cls._load_pipeline(model_name)
            return cls._PIPELINES[model_name]

    @staticmethod
    def _cpu_threads() -> int:
        return max(1, min(settings.COVER_LETTER_CPU_THREADS, os.cpu_count() or 1))

    @classmethod
    def _load_pipeline(cls, model_name: str):
        # Réutilisation directe du pipeline déjà chargé par MatchExplainer si même modèle
        try:
            from src.matching.explainer import MatchExplainer
            if model_name == MatchExplainer._MODEL_NAME:
                return MatchExplainer._get_pipeline()
        except Exception:
            pass

        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer, pipeline
        from src.utils.hardware_profiler import get_hardware_profile

        hw = get_hardware_profile()

        logger.info(f"⏳ Chargement du SLM local pour lettres ({model_name}) | tier={hw.tier}, dtype={hw.torch_dtype_name}...")
        t0 = time.time()
        try:
            tokenizer = AutoTokenizer.from_pretrained(model_name, local_files_only=True)
            model = AutoModelForCausalLM.from_pretrained(
                model_name,
                dtype=hw.torch_dtype,
                low_cpu_mem_usage=True,
                local_files_only=True,
            )
        except Exception:
            tokenizer = AutoTokenizer.from_pretrained(model_name)
            model = AutoModelForCausalLM.from_pretrained(
                model_name,
                dtype=hw.torch_dtype,
                low_cpu_mem_usage=True,
            )
        initial_device = "cpu" if hw.offload_heavy_models else hw.device
        if initial_device != "cpu":
            model = model.to(initial_device)
        # Pas de quantification int8 : essayée (2 fois plus rapide), elle rendait le modèle de 0,5B incapable de
        # suivre la consigne (texte répétitif ou hors sujet), même en gardant la dernière couche en float32.
        pipe = pipeline(
            "text-generation",
            model=model,
            tokenizer=tokenizer,
            device=initial_device,
        )
        logger.info(f"✅ SLM local prêt en {(time.time() - t0):.2f} s (device initial={initial_device}).")
        return pipe

    def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.0,
        num_ctx: int = 2048,
        num_predict: int = 320,
        repeat_penalty: float = 1.1,
        **kwargs: Any,
    ) -> str:
        """Exécute une complétion de chat localement avec Qwen 2.5 (format ChatML, optimisé CPU)."""
        import torch

        target_model = model or self.default_model
        pipe = self._get_pipeline(target_model)
        tokenizer = pipe.tokenizer
        hf_model = pipe.model

        if hasattr(tokenizer, "apply_chat_template") and getattr(tokenizer, "chat_template", None):
            prompt = tokenizer.apply_chat_template(
                messages,
                tokenize=False,
                add_generation_prompt=True,
            )
        else:
            parts = []
            for m in messages:
                parts.append(f"<|im_start|>{m['role']}\n{m['content']}<|im_end|>")
            parts.append("<|im_start|>assistant\n")
            prompt = "\n".join(parts)

        inputs = tokenizer(prompt, return_tensors="pt", truncation=True, max_length=int(num_ctx))
        input_len = inputs["input_ids"].shape[1]

        gen_kwargs: Dict[str, Any] = {
            "max_new_tokens": int(num_predict),
            "repetition_penalty": float(repeat_penalty),
            "pad_token_id": tokenizer.eos_token_id,
            "eos_token_id": tokenizer.eos_token_id,
            "use_cache": True,
        }
        if temperature and temperature > 0.0:
            gen_kwargs["do_sample"] = True
            gen_kwargs["temperature"] = float(temperature)
            gen_kwargs["top_p"] = 0.9
        else:
            gen_kwargs["do_sample"] = False

        from src.utils.gpu_manager import GPUModelManager

        try:
            with GPUModelManager.exclusive_gpu_slot("llm_cover_letter", model=hf_model) as target_device:
                def _run_on(dev: str) -> str:
                    if dev == "cpu":
                        hf_model.to("cpu")
                    dev_inputs = {k: v.to(dev) for k, v in inputs.items()}
                    # Sur CPU, la génération (un token à la fois) est plus rapide avec peu de threads : avec
                    # tous les cœurs logiques (réglage laissé par le reranker), elle était 2 fois plus lente.
                    # Réglage global de PyTorch : on remet la valeur précédente après la génération.
                    previous_threads = torch.get_num_threads()
                    if dev == "cpu":
                        torch.set_num_threads(self._cpu_threads())
                    try:
                        with torch.inference_mode():
                            output_ids = hf_model.generate(**dev_inputs, **gen_kwargs)
                    finally:
                        torch.set_num_threads(previous_threads)
                    new_tokens = output_ids[0][input_len:]
                    return tokenizer.decode(new_tokens, skip_special_tokens=True).strip()

                with self._GENERATION_LOCK:
                    return GPUModelManager.run_with_cuda_fallback(
                        lambda: _run_on(target_device),
                        lambda: _run_on("cpu"),
                        task_name="llm_cover_letter",
                    )
        except Exception as e:
            logger.error(f"❌ Erreur lors de l'inférence locale {target_model} : {e}")
            raise RuntimeError(f"Échec de la génération locale ({target_model}) : {e}") from e


class JobContext(BaseModel):
    """Représentation minimale d'une offre ciblée (issue de la table offres ou saisie libre)."""
    poste: str = "le poste proposé"
    company: str = "votre entreprise"
    location: Optional[str] = None
    type_de_contrat: Optional[str] = None
    description: str = ""
    mission: str = ""
    competences: List[str] = Field(default_factory=list)

    @classmethod
    def from_offre(cls, offre: Any) -> "JobContext":
        return cls(
            poste=offre.poste or "le poste proposé",
            company=offre.company or "votre entreprise",
            location=offre.location,
            type_de_contrat=offre.type_de_contrat,
            description=offre.description or "",
            mission=offre.mission or "",
            competences=[c for c in (offre.competences_necessaires or []) if c and c != "Non spécifié"],
        )

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "JobContext":
        competences = data.get("competences") or data.get("competences_necessaires") or []
        if isinstance(competences, str):
            competences = [c.strip() for c in competences.split(",") if c.strip()]
        return cls(
            poste=(data.get("poste") or "").strip() or "le poste proposé",
            company=(data.get("company") or "").strip() or "votre entreprise",
            location=data.get("location"),
            type_de_contrat=data.get("type_de_contrat"),
            description=data.get("description") or data.get("job_text") or "",
            mission=data.get("mission") or "",
            competences=list(competences),
        )


class CoverLetterResult(BaseModel):
    letter: str = Field(description="Lettre complète (en-tête + corps + signature)")
    body: str = Field(description="Corps rédigé par le modèle")
    matched_skills: List[str] = Field(default_factory=list)
    missing_skills: List[str] = Field(default_factory=list)
    model: str
    tone: str
    language: str
    generation_seconds: float


def find_matched_skills(cv_text: str, competences: List[str]) -> List[str]:
    """Compétences de l'offre présentes verbatim dans le CV (insensible à la casse)."""
    lower_cv = cv_text.lower()
    matched = []
    for skill in competences:
        s = skill.strip()
        if len(s) < 2:
            continue
        pattern = r"(?<![\w])" + re.escape(s.lower()) + r"(?![\w])"
        if re.search(pattern, lower_cv) and s not in matched:
            matched.append(s)
    return matched


def _clean_offer_field(text: str) -> str:
    t = (text or "").strip()
    if t.lower() in MISSING_INFO_MARKERS:
        return ""
    return t


def format_date_fr(d: date) -> str:
    return f"{d.day} {_MONTHS_FR[d.month - 1]} {d.year}"


def build_messages(
    cv_text: str,
    job: JobContext,
    matched_skills: List[str],
    tone: str = "formel",
    language: str = "fr",
    extra_instructions: Optional[str] = None,
    missing_skills: Optional[List[str]] = None,
) -> List[Dict[str, str]]:
    """Construit le prompt système + utilisateur ancré sur le CV et l'offre."""
    en = language == "en"
    salutation = "Dear Hiring Manager," if en else "Madame, Monsieur,"

    if en:
        system_prompt = _EN_SYSTEM_PROMPT.format(tone=TONES_EN.get(tone, TONES_EN["formel"]))
    else:
        system_prompt = (
            "Tu es un conseiller en recrutement expert qui rédige des lettres de motivation sur mesure.\n"
            "RÈGLES STRICTES :\n"
            "1. Utilise EXCLUSIVEMENT les faits présents dans le CV (diplômes, expériences, projets, compétences). "
            "N'invente AUCUNE expérience, entreprise, date, chiffre ou compétence absente du CV.\n"
            "2. Relie explicitement le parcours du candidat aux missions et compétences de l'offre.\n"
            "3. Si une compétence demandée est absente du CV, ne prétends pas la maîtriser : "
            "mets plutôt en avant la capacité d'apprentissage et les compétences proches.\n"
            f"4. Ton : {TONES.get(tone, TONES['formel'])}. Langue de rédaction : français.\n"
            "5. Structure : accroche (motivation pour l'entreprise et le poste), "
            "parcours et compétences en lien avec l'offre (exemples concrets du CV), "
            "valeur ajoutée pour l'entreprise, conclusion avec demande d'entretien et formule de politesse.\n"
            "6. Environ 250 à 350 mots. Pas de Markdown, pas de titres, pas de listes à puces, "
            "pas de texte à compléter entre crochets (comme [nom du site]). "
            "Évite les accords de genre incertains (préfère « j'ai la conviction » à « je suis convaincu »).\n"
            f"7. Commence directement par « {salutation} » et termine par la formule de politesse. "
            "N'écris NI coordonnées, NI date, NI objet, NI signature : ils sont ajoutés automatiquement."
        )

    labels = {
        "role": "Job title" if en else "Poste",
        "company": "Company" if en else "Entreprise",
        "location": "Location" if en else "Lieu",
        "contract": "Contract type" if en else "Type de contrat",
        "skills": "Required skills" if en else "Compétences recherchées",
        "missions": "Missions",
        "description": "Description",
    }
    offer_lines = [f"{labels['role']} : {job.poste}", f"{labels['company']} : {job.company}"]
    if job.location:
        offer_lines.append(f"{labels['location']} : {job.location}")
    if job.type_de_contrat:
        offer_lines.append(f"{labels['contract']} : {job.type_de_contrat}")
    if job.competences:
        offer_lines.append(f"{labels['skills']} : {', '.join(job.competences)}")
    mission = _clean_offer_field(job.mission)
    if mission:
        offer_lines.append(f"{labels['missions']} :\n{mission}")
    description = _clean_offer_field(job.description)
    if description:
        offer_lines.append(f"{labels['description']} :\n{description}")
    offer_text = "\n".join(offer_lines)[:MAX_OFFER_CHARS]

    if en:
        headings = (
            "=== CANDIDATE CV ===",
            "=== JOB OFFER ===",
            "=== SKILLS SHARED BY CV AND OFFER (highlight first) ===",
            "=== OFFER SKILLS ABSENT FROM THE CV (FORBIDDEN to claim mastering or knowing them) ===",
            "=== CANDIDATE INSTRUCTIONS ===",
            "Now write the body of the cover letter, entirely in ENGLISH.",
        )
    else:
        headings = (
            "=== CV DU CANDIDAT ===",
            "=== OFFRE D'EMPLOI ===",
            "=== COMPÉTENCES COMMUNES CV / OFFRE (à valoriser en priorité) ===",
            "=== COMPÉTENCES DE L'OFFRE ABSENTES DU CV (INTERDIT de prétendre les maîtriser ou les connaître) ===",
            "=== CONSIGNES DU CANDIDAT ===",
            "Rédige maintenant le corps de la lettre de motivation.",
        )
    h_cv, h_offer, h_matched, h_missing, h_extra, final_instruction = headings

    user_parts = [f"{h_cv}\n{cv_text[:MAX_CV_CHARS]}", f"{h_offer}\n{offer_text}"]
    if matched_skills:
        user_parts.append(f"{h_matched}\n" + ", ".join(matched_skills))
    if missing_skills:
        user_parts.append(f"{h_missing}\n" + ", ".join(missing_skills))
    if extra_instructions:
        user_parts.append(f"{h_extra}\n{extra_instructions.strip()[:500]}")
    user_parts.append(final_instruction)

    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": "\n\n".join(user_parts)},
    ]


_PREAMBLE_RE = re.compile(r"(?i)^(voici|here is|here's|bien sûr|certainly|sure)\b[^\n]*:\s*\n+")
_SALUTATION_RE = re.compile(r"(?i)(madame,?\s*monsieur|dear\s+[^\n,]+|bonjour)")
# Trous à compléter laissés par le modèle, avec la préposition qui les introduit (« as advertised on [insert source] »).
_PLACEHOLDER_RE = re.compile(
    r"(?i),?\s*(?:as advertised (?:on|in)|tel(?:le)? que (?:publiée?|paru) sur|(?:on|in|sur|via)\s)?\s*\[[^\]\n]{1,60}\]"
)


def clean_llm_body(raw: str) -> str:
    """Retire préambules, blocs Markdown, trous entre crochets et en-têtes parasites ajoutés par le modèle."""
    text = raw.strip()
    text = re.sub(r"```[a-zA-Z]*", "", text)
    text = text.replace("**", "").replace("__", "")
    text = _PREAMBLE_RE.sub("", text)
    text = _PLACEHOLDER_RE.sub("", text)
    text = re.sub(r"[ \t]+([.,;:])", r"\1", text)
    salutation = _SALUTATION_RE.search(text)
    if salutation and salutation.start() < 400:
        text = text[salutation.start():]
    text = re.sub(r"\n{3,}", "\n\n", text)
    return _drop_unfinished_sentence(text.strip())


CLOSING_LINE_MAX_CHARS = 40  # « Cordialement, », « Bien à vous, », « Best regards, »...


def _drop_unfinished_sentence(text: str) -> str:
    """Si la réponse du modèle s'arrête en pleine phrase (limite de tokens), retire cette dernière phrase incomplète.
    Une formule de politesse finale (ligne courte terminée par une virgule), éventuellement suivie de la signature,
    est une fin normale : on la garde."""
    if not text or not text.strip():
        return text
    stripped = text.rstrip()
    # La première ligne (« Madame, Monsieur, ») n'est pas une formule de fin
    last_lines = [l.strip() for l in stripped.split("\n") if l.strip()][1:][-2:]
    has_closing = any(l.endswith(",") and len(l) <= CLOSING_LINE_MAX_CHARS for l in last_lines)
    if stripped[-1] in ".!?…»\")" or has_closing:
        return text
    cut = max(text.rfind(c) for c in (".", "!", "?", "…"))
    return text[:cut + 1].rstrip() if cut > len(text) // 2 else text


def assemble_letter(
    body: str,
    job: JobContext,
    candidate_name: Optional[str] = None,
    email: Optional[str] = None,
    phone: Optional[str] = None,
    language: str = "fr",
    today: Optional[date] = None,
) -> str:
    """Ajoute l'en-tête (coordonnées, date, objet) et la signature de façon déterministe."""
    today = today or date.today()
    name = (candidate_name or "").strip()
    if name.lower() == "candidat":
        name = ""
    header = [line for line in (name, email, phone) if line]

    if language == "en":
        date_line = today.strftime("%B %d, %Y")
        subject = f"Subject: Application for the {job.poste} position"
    else:
        date_line = f"Le {format_date_fr(today)}"
        subject = f"Objet : Candidature au poste de {job.poste}"

    recipient = [job.company] + ([job.location] if job.location else [])
    blocks = []
    if header:
        blocks.append("\n".join(header))
    blocks.append("\n".join(recipient))
    blocks.append(date_line)
    blocks.append(subject)
    lines = body.rstrip().splitlines()
    if name and lines and lines[-1].strip().lower() == name.lower():
        body = "\n".join(lines[:-1]).rstrip()
    blocks.append(body)
    if name:
        blocks.append(name)
    return "\n\n".join(blocks)


class CoverLetterGenerator:
    """Génère une lettre de motivation ancrée sur le CV inséré via le SLM local Qwen 2.5 (sans Ollama)."""

    def __init__(self, client: Optional[Any] = None, model: Optional[str] = None):
        self.model = model or settings.COVER_LETTER_MODEL_NAME
        self.client = client or LocalQwenClient(default_model=self.model)

    def generate(
        self,
        cv_text: str,
        job: JobContext,
        candidate_name: Optional[str] = None,
        email: Optional[str] = None,
        phone: Optional[str] = None,
        tone: str = "formel",
        language: str = "fr",
        extra_instructions: Optional[str] = None,
        temperature: float = 0.4,
    ) -> CoverLetterResult:
        if not cv_text or not cv_text.strip():
            raise ValueError("Le texte du CV est vide : impossible de rédiger la lettre.")
        tone = tone if tone in TONES else "formel"
        language = language if language in LANGUAGES else "fr"

        matched = find_matched_skills(cv_text, job.competences)
        missing = [s for s in job.competences if s not in matched]
        messages = build_messages(cv_text, job, matched, tone, language, extra_instructions, missing)

        start = time.perf_counter()
        raw = self.client.chat(
            messages=messages,
            model=self.model,
            temperature=temperature,
            num_ctx=LLM_NUM_CTX,
            num_predict=LLM_NUM_PREDICT,
            repeat_penalty=1.1,
        )
        elapsed = round(time.perf_counter() - start, 2)

        body = clean_llm_body(raw)
        if not body:
            raise RuntimeError("Le modèle n'a généré aucun contenu pour la lettre de motivation.")

        letter = assemble_letter(body, job, candidate_name, email, phone, language)
        logger.info(f"✉️ Lettre générée pour '{job.poste}' chez '{job.company}' en {elapsed}s ({self.model}).")
        return CoverLetterResult(
            letter=letter,
            body=body,
            matched_skills=matched,
            missing_skills=missing,
            model=self.model,
            tone=tone,
            language=language,
            generation_seconds=elapsed,
        )

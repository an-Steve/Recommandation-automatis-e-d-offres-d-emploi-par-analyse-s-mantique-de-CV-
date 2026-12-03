"""
src/matching/explainer.py
Module d'Explicabilité IA et Audit de Recrutement par SLM Conversationnel Local (Phase 3 - Étape 4).
Utilise Qwen/Qwen2.5-0.5B-Instruct en local (100% hors-ligne, zéro serveur externe, zéro template en dur).
Génère pour chaque offre :
1. Un diagnostic d'adéquation rédigé par le modèle.
2. Un pitch d'entretien sur-mesure pour le candidat.
3. Des conseils de formation pédagogiques pour combler les Skill Gaps.
"""

import logging
import os
import time
from typing import Dict, Any, List, Optional
import torch

from src.matching.schemas import JobRecommendation, RecommendationResult
from src.config import settings
from src.parsers.candidate_profile import CandidateProfile
from src.utils.hardware_profiler import get_hardware_profile
from src.utils.gpu_manager import GPUModelManager

logger = logging.getLogger(__name__)


class MatchExplainer:
    """
    Générateur d'audit et d'explicabilité RH piloté par un SLM conversationnel local (Qwen 2.5).
    S'adapte automatiquement au matériel (CUDA BF16/FP16 + swapping VRAM, MPS, ou CPU).
    """
    _PIPELINE = None
    _MODEL_NAME = settings.EXPLANATION_MODEL_NAME

    @classmethod
    def _get_pipeline(cls):
        """Initialise et met en cache le tokenizer + modèle Qwen (partagé avec LocalQwenClient)."""
        if cls._PIPELINE is None:
            from transformers import pipeline, AutoTokenizer, AutoModelForCausalLM

            hw = get_hardware_profile()
            if hw.device == "cpu":
                torch.set_num_threads(max(1, hw.cpu_cores))

            logger.info(
                f"⏳ Chargement du SLM conversationnel local ({cls._MODEL_NAME}) | tier={hw.tier}, dtype={hw.torch_dtype_name}..."
            )
            t0 = time.time()

            try:
                tokenizer = AutoTokenizer.from_pretrained(cls._MODEL_NAME, local_files_only=True)
                model = AutoModelForCausalLM.from_pretrained(
                    cls._MODEL_NAME,
                    dtype=hw.torch_dtype,
                    low_cpu_mem_usage=True,
                    local_files_only=True,
                )
            except Exception:
                tokenizer = AutoTokenizer.from_pretrained(cls._MODEL_NAME)
                model = AutoModelForCausalLM.from_pretrained(
                    cls._MODEL_NAME,
                    dtype=hw.torch_dtype,
                    low_cpu_mem_usage=True,
                )

            initial_device = "cpu" if hw.offload_heavy_models else hw.device
            if initial_device != "cpu":
                model = model.to(initial_device)

            cls._PIPELINE = pipeline(
                "text-generation",
                model=model,
                tokenizer=tokenizer,
                device=initial_device,
            )
            logger.info(
                f"✅ SLM conversationnel prêt en {(time.time() - t0):.2f} s (device initial={initial_device}, swap={hw.offload_heavy_models})."
            )
        return cls._PIPELINE

    @classmethod
    def generate_llm_explanation(
        cls,
        candidate: CandidateProfile,
        rec: JobRecommendation,
        max_tokens: int = 120
    ) -> str:
        """
        Génère une analyse RH conversationnelle personnalisée via Qwen 2.5 0.5B.
        
        Args:
            candidate: Profil du candidat.
            rec: Recommandation d'offre avec scores et compétences.
            max_tokens: Nombre maximal de tokens générés.
            
        Returns:
            Texte d'analyse rédigé en langage naturel par le modèle.
        """
        pipe = cls._get_pipeline()

        matched_str = ", ".join(rec.matched_skills) if rec.matched_skills else "Compétences transverses transférables"
        missing_str = ", ".join(rec.missing_skills[:5]) if rec.missing_skills else "Aucune lacune majeure"

        prompt = (
            f"<|im_start|>system\n"
            f"Tu es un expert RH bienveillant. Analyse la compatibilité de ce profil et rédige une évaluation courte et percutante en 3 points : 1. Diagnostic de matching, 2. Pitch pour l'entretien, 3. Recommandation pour combler les lacunes.<|im_end|>\n"
            f"<|im_start|>user\n"
            f"Candidat : {candidate.nom}\n"
            f"Poste visé : {candidate.poste_cible or candidate.domaine_cible or 'Non spécifié'}\n"
            f"Offre : {rec.poste} chez {rec.company} ({rec.type_de_contrat})\n"
            f"Score d'adéquation : {rec.match_percentage:.1f}%\n"
            f"Compétences validées : {matched_str}\n"
            f"Compétences manquantes (Skill Gaps) : {missing_str}\n"
            f"Rédige ton analyse RH.<|im_end|>\n"
            f"<|im_start|>assistant\n"
        )

        tokenizer = pipe.tokenizer
        hf_model = pipe.model
        inputs = tokenizer(prompt, return_tensors="pt", truncation=True, max_length=2048)
        input_len = inputs["input_ids"].shape[1]

        t0 = time.time()
        with GPUModelManager.exclusive_gpu_slot("llm_explainer", model=hf_model) as target_device:
            def _run_on(dev: str) -> str:
                if dev == "cpu":
                    hf_model.to("cpu")
                dev_inputs = {k: v.to(dev) for k, v in inputs.items()}
                with torch.inference_mode():
                    out_ids = hf_model.generate(
                        **dev_inputs,
                        max_new_tokens=max_tokens,
                        do_sample=False,
                        pad_token_id=tokenizer.eos_token_id,
                        eos_token_id=tokenizer.eos_token_id,
                        use_cache=True,
                    )
                return tokenizer.decode(out_ids[0][input_len:], skip_special_tokens=True).strip()

            generated_text = GPUModelManager.run_with_cuda_fallback(
                lambda: _run_on(target_device),
                lambda: _run_on("cpu"),
                task_name="llm_explainer",
            )
        gen_time = time.time() - t0

        logger.debug(f"⚡ Explication LLM générée en {gen_time:.2f} s ({len(generated_text)} caractères).")
        return generated_text

    @classmethod
    def generate_full_report(
        cls,
        result: RecommendationResult,
        candidate: CandidateProfile,
        generate_llm_top_n: int = 1
    ) -> str:
        """
        Génère un rapport d'audit exhaustif en Markdown combinant métriques mathématiques
        et synthèses conversationnelles rédigées par le LLM.
        """
        lines = [
            f"# 🎯 Rapport d'Audit & Recommandation d'Emploi pour {result.candidate_name}",
            f"> **Poste ciblé** : {result.poste_cible or 'Indifférent'} | **Contrat** : {result.type_contrat_cible or 'Tous'} | **Secteur** : {result.secteur_cible or 'Tous'}",
            f"> **Offres éligibles analysées** : {result.total_eligible_offers} | **Temps de matching** : {result.execution_latency_ms:.1f} ms",
            "",
            "---",
            ""
        ]

        if not result.recommendations:
            lines.append("⚠️ **Aucune offre compatible trouvée.**")
            return "\n".join(lines)

        for rec in result.recommendations:
            lines.append(f"## [{rec.rank}] {rec.poste} — **{rec.company}** (Score : {rec.match_percentage:.1f}%)")
            lines.append(f"📍 **Lieu** : {rec.location} | 📝 **Contrat** : {rec.type_de_contrat} | 🏢 **Secteur** : {rec.secteur}")
            if rec.source_url:
                lines.append(f"🔗 [Lien vers l'annonce originale]({rec.source_url})")
            lines.append("")

            # Métriques Factuelles
            lines.append("### 📊 Décomposition Algorithmique :")
            lines.append(f"- **Similarité Sémantique (Dense 768d)** : `{rec.channel_scores.get('dense_cosine', 0.0):.4f}`")
            lines.append(f"- **Score Lexical (bm25s)** : `{rec.channel_scores.get('sparse_bm25', 0.0):.2f}`")
            lines.append(f"- **Attention Croisée (FlashRank ONNX)** : `{rec.channel_scores.get('cross_encoder_score', 0.0):.4f}`")
            lines.append(f"- **Taux de Couverture des Compétences** : `{rec.skill_coverage_rate * 100:.1f}%`")
            lines.append("")

            # Compétences
            lines.append(f"✅ **Forces validées** : {', '.join(f'`{s}`' for s in rec.matched_skills) if rec.matched_skills else '*Compétences transverses*'}")
            lines.append(f"⚠️ **Skill Gaps** : {', '.join(f'`{s}`' for s in rec.missing_skills) if rec.missing_skills else '*Aucune lacune majeure*'}")
            lines.append("")

            # Analyse Conversationnelle rédigée par le SLM Local
            if rec.rank <= generate_llm_top_n:
                lines.append("### 🤖 Évaluation RH Rédigée par le LLM Local (Qwen 2.5) :")
                llm_text = cls.generate_llm_explanation(candidate, rec, max_tokens=100)
                lines.append(f"> {llm_text.replace(chr(10), chr(10) + '> ')}")
                lines.append("")

            lines.append("---")
            lines.append("")

        return "\n".join(lines)

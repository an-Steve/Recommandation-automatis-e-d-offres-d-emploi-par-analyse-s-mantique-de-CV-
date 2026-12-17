"""
tests/test_cover_letter.py
Tests unitaires de l'extraction du CV et de l'agent de lettre de motivation (SLM local Qwen 2.5 simulé).
Lancement : pytest tests/test_cover_letter.py -v
"""

import io
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.agents.cover_letter import (
    CoverLetterGenerator,
    JobContext,
    LocalQwenClient,
    assemble_letter,
    build_messages,
    clean_llm_body,
    find_matched_skills,
)
from src.config import settings
from src.parsers.docling_parser import CVParsingError, extract_basic_profile, extract_cv_text

CV_TEXT = (
    "Ibtissam Zaid\n"
    "ibtissam.zaid@example.com | 06 12 34 56 78\n"
    "Master 2 Intelligence Artificielle - Université de Bourgogne\n"
    "Compétences : Python, PyTorch, SQL, Docker, NLP\n"
    "Stage Data Scientist chez DataLab : classification de textes avec PyTorch."
)


class FakeSLM:
    def __init__(self, output: str):
        self.output = output
        self.messages = None

    def chat(self, messages, **kwargs):
        self.messages = messages
        return self.output


class TestCVParsing(unittest.TestCase):
    def test_extract_txt_and_profile(self):
        text = extract_cv_text(CV_TEXT.encode("utf-8"), "cv.txt")
        profile = extract_basic_profile(text)
        self.assertEqual(profile.full_name, "Ibtissam Zaid")
        self.assertEqual(profile.email, "ibtissam.zaid@example.com")
        self.assertEqual(profile.phone, "06 12 34 56 78")
        self.assertEqual(profile.parcours_academique, 5)

    def test_profile_detects_letter_spaced_name(self):
        profile = extract_basic_profile("06 12 34 56 78\na@b.fr\nFrance\nI b t i s s a m Z A I D\nAlternance IA")
        self.assertEqual(profile.full_name, "Ibtissam ZAID")

    def test_extract_docx(self):
        from docx import Document

        doc = Document()
        for line in CV_TEXT.splitlines():
            doc.add_paragraph(line)
        buf = io.BytesIO()
        doc.save(buf)
        text = extract_cv_text(buf.getvalue(), "cv.docx", use_docling=False)
        self.assertIn("PyTorch", text)

    def test_rejects_unsupported_and_empty(self):
        with self.assertRaises(CVParsingError):
            extract_cv_text(b"data", "cv.png")
        with self.assertRaises(CVParsingError):
            extract_cv_text(b"   ", "cv.txt")


class TestCoverLetter(unittest.TestCase):
    def setUp(self):
        self.job = JobContext(
            poste="Data Scientist NLP",
            company="Acme IA",
            location="Dijon",
            description="Non spécifié dans l'annonce",
            competences=["Python", "PyTorch", "Kubernetes", "R"],
        )

    def test_default_generator_uses_local_qwen_not_ollama(self):
        gen = CoverLetterGenerator()
        self.assertIsInstance(gen.client, LocalQwenClient)
        self.assertEqual(gen.model, settings.COVER_LETTER_MODEL_NAME)
        self.assertIn("Qwen2.5", gen.model)

    def test_matched_skills_are_verbatim_and_word_bounded(self):
        # "R" ne doit pas matcher à l'intérieur d'autres mots
        self.assertEqual(find_matched_skills(CV_TEXT, self.job.competences), ["Python", "PyTorch"])

    def test_prompt_contains_cv_offer_and_skips_placeholder(self):
        messages = build_messages(CV_TEXT, self.job, ["Python"], missing_skills=["Kubernetes"])
        user = messages[1]["content"]
        self.assertIn("Stage Data Scientist chez DataLab", user)
        self.assertIn("Acme IA", user)
        self.assertNotIn("Non spécifié dans l'annonce", user)
        self.assertIn("N'invente AUCUNE", messages[0]["content"])
        self.assertIn("ABSENTES DU CV (INTERDIT de prétendre les maîtriser ou les connaître) ===\nKubernetes", user)

    def test_english_prompt_is_fully_in_english(self):
        messages = build_messages(CV_TEXT, self.job, ["Python"], language="en", missing_skills=["Kubernetes"])
        system, user = messages[0]["content"], messages[1]["content"]
        self.assertIn("entirely in ENGLISH", system)
        self.assertIn("Dear Hiring Manager,", system)
        self.assertNotIn("RÈGLES", system)
        self.assertIn("=== JOB OFFER ===", user)
        self.assertTrue(user.endswith("entirely in ENGLISH."))
        self.assertNotIn("COMPÉTENCES", user)

    def test_clean_llm_body_removes_bracket_placeholders(self):
        raw = "Dear Hiring Manager,\n\nI apply for the role at Acme, as advertised on [insert source]. I like [Company Name] work."
        self.assertEqual(clean_llm_body(raw), "Dear Hiring Manager,\n\nI apply for the role at Acme. I like work.")

    def test_clean_llm_body_strips_preamble_and_markdown(self):
        raw = "Voici votre lettre :\n\n**Madame, Monsieur,**\n\nJe postule.\n\nCordialement."
        self.assertEqual(clean_llm_body(raw), "Madame, Monsieur,\n\nJe postule.\n\nCordialement.")

    def test_assemble_letter_header_and_signature(self):
        letter = assemble_letter(
            "Madame, Monsieur,\n\nCorps.",
            self.job,
            "Ibtissam Zaid",
            "a@b.fr",
            None,
            today=date(2026, 12, 2),
        )
        self.assertTrue(letter.startswith("Ibtissam Zaid\na@b.fr"))
        self.assertIn("Le 2 décembre 2026", letter)
        self.assertIn("Objet : Candidature au poste de Data Scientist NLP", letter)
        self.assertTrue(letter.endswith("Ibtissam Zaid"))

    def test_generate_with_mocked_slm(self):
        fake = FakeSLM("Madame, Monsieur,\n\nMon stage chez DataLab...\n\nCordialement,\nIbtissam Zaid")
        result = CoverLetterGenerator(client=fake, model="Qwen/Qwen2.5-0.5B-Instruct").generate(
            CV_TEXT, self.job, candidate_name="Ibtissam Zaid", tone="inconnu"
        )
        self.assertEqual(result.tone, "formel")
        self.assertEqual(result.matched_skills, ["Python", "PyTorch"])
        self.assertEqual(result.missing_skills, ["Kubernetes", "R"])
        self.assertIn("Mon stage chez DataLab", result.letter)
        self.assertTrue(result.letter.endswith("Cordialement,\n\nIbtissam Zaid"))
        self.assertEqual(result.model, "Qwen/Qwen2.5-0.5B-Instruct")

    def test_closing_formula_is_not_treated_as_truncated_sentence(self):
        body = "Madame, Monsieur,\n\nMon stage chez DataLab m'a formée au NLP...\n\nCordialement,"
        self.assertTrue(clean_llm_body(body).endswith("Cordialement,"))

    def test_truncated_last_sentence_is_dropped(self):
        body = ("Madame, Monsieur,\n\nJe souhaite rejoindre votre équipe Data. J'ai mené trois projets NLP. "
                "Je serais ravie de")
        self.assertTrue(clean_llm_body(body).endswith("trois projets NLP."))

    def test_generate_rejects_empty_cv(self):
        with self.assertRaises(ValueError):
            CoverLetterGenerator(client=FakeSLM("x"), model="m").generate("  ", self.job)


class TestLocalQwenPerformance(unittest.TestCase):
    """Réglages de vitesse sur CPU (sans charger le modèle)."""

    def test_cpu_threads_are_bounded(self):
        from unittest import mock
        with mock.patch.object(settings, "COVER_LETTER_CPU_THREADS", 4), \
                mock.patch("src.agents.cover_letter.os.cpu_count", return_value=16):
            self.assertEqual(LocalQwenClient._cpu_threads(), 4)   # pas les 16 cœurs logiques
        with mock.patch.object(settings, "COVER_LETTER_CPU_THREADS", 4), \
                mock.patch("src.agents.cover_letter.os.cpu_count", return_value=2):
            self.assertEqual(LocalQwenClient._cpu_threads(), 2)   # VM Azure à 2 vCPU

    def test_model_is_loaded_once_and_shared(self):
        from unittest import mock
        LocalQwenClient._PIPELINES.pop("modele-test", None)
        with mock.patch.object(LocalQwenClient, "_load_pipeline", return_value="pipe") as load:
            self.assertEqual(LocalQwenClient._get_pipeline("modele-test"), "pipe")
            self.assertEqual(LocalQwenClient._get_pipeline("modele-test"), "pipe")
        self.assertEqual(load.call_count, 1)
        LocalQwenClient._PIPELINES.pop("modele-test", None)


if __name__ == "__main__":
    unittest.main()

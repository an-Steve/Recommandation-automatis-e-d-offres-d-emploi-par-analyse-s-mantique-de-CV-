import React, { useState } from "react";
import { motion } from "framer-motion";
import { 
  Building2, 
  MapPin, 
  CheckCircle2, 
  AlertTriangle, 
  ExternalLink, 
  Sparkles, 
  ChevronDown, 
  ChevronUp, 
  Layers, 
  Loader2 
} from "lucide-react";
import { api } from "../services/api";

export default function JobCard({ recommendation, candidate, index }) {
  const [isExpanded, setIsExpanded] = useState(false);
  const [llmExplanation, setLlmExplanation] = useState(null);
  const [isGeneratingLlm, setIsGeneratingLlm] = useState(false);

  const rec = recommendation;
  const matchPct = rec.match_percentage;

  // Code couleur de pertinence
  const getScoreColor = (score) => {
    if (score >= 70) return "text-emerald-700 bg-emerald-50 border-emerald-200";
    if (score >= 50) return "text-blue-700 bg-blue-50 border-blue-200";
    if (score >= 35) return "text-amber-700 bg-amber-50 border-amber-200";
    return "text-zinc-700 bg-zinc-50 border-zinc-200";
  };

  const handleFetchExplanation = async () => {
    if (llmExplanation) {
      setIsExpanded(!isExpanded);
      return;
    }

    setIsExpanded(true);
    setIsGeneratingLlm(true);
    try {
      const res = await api.explainMatch(candidate, rec);
      if (res && res.explanation) {
        setLlmExplanation(res.explanation);
      }
    } catch (err) {
      console.error("Erreur lors de la génération de l'audit LLM :", err);
      setLlmExplanation("Impossible de générer l'audit conversationnel pour le moment.");
    } finally {
      setIsGeneratingLlm(false);
    }
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 15 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3, delay: index * 0.08 }}
      className="bg-white rounded-2xl border border-zinc-200/80 p-6 shadow-sm hover:shadow-md transition-all duration-200 flex flex-col gap-4"
    >
      {/* En-tête : Titre, Entreprise et Score de matching */}
      <div className="flex items-start justify-between gap-4">
        <div className="flex-1">
          <div className="flex items-center gap-2 mb-1.5 flex-wrap">
            <span className="w-5 h-5 rounded-full bg-zinc-900 text-white text-[11px] font-bold flex items-center justify-center">
              {rec.rank}
            </span>
            <span className="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-zinc-100 text-zinc-700 border border-zinc-200">
              {rec.type_de_contrat}
            </span>
            <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-zinc-50 text-zinc-500 border border-zinc-200">
              {rec.secteur}
            </span>
          </div>

          <h3 className="text-base font-semibold text-zinc-900 tracking-tight leading-snug">
            {rec.poste}
          </h3>

          <div className="flex items-center gap-3 text-xs text-zinc-500 mt-1.5 flex-wrap">
            <span className="flex items-center gap-1 font-medium text-zinc-700">
              <Building2 className="w-3.5 h-3.5 text-zinc-400" />
              {rec.company}
            </span>
            <span className="flex items-center gap-1">
              <MapPin className="w-3.5 h-3.5 text-zinc-400" />
              {rec.location}
            </span>
          </div>
        </div>

        {/* Badge de Score Global */}
        <div
          className={`flex flex-col items-center justify-center px-4 py-2 rounded-xl border font-bold text-center shrink-0 ${getScoreColor(
            matchPct
          )}`}
        >
          <div className="text-lg leading-none">{matchPct.toFixed(1)}%</div>
          <div className="text-[10px] uppercase font-semibold tracking-wider mt-1 opacity-80">Match</div>
        </div>
      </div>

      {/* Décomposition Algorithmique des Rangs */}
      <div className="grid grid-cols-3 gap-2 p-2.5 rounded-xl bg-zinc-50 border border-zinc-100 text-xs">
        <div className="flex flex-col items-center text-center">
          <span className="text-[10px] text-zinc-400 font-medium uppercase">Dense 768d</span>
          <span className="font-semibold text-zinc-800">
            {rec.channel_scores?.dense_cosine ? (rec.channel_scores.dense_cosine * 100).toFixed(0) + "%" : "N/A"}
          </span>
        </div>
        <div className="flex flex-col items-center text-center border-x border-zinc-200/60">
          <span className="text-[10px] text-zinc-400 font-medium uppercase">Lexical BM25</span>
          <span className="font-semibold text-zinc-800">
            {rec.channel_scores?.sparse_bm25 ? rec.channel_scores.sparse_bm25.toFixed(1) : "0.0"}
          </span>
        </div>
        <div className="flex flex-col items-center text-center">
          <span className="text-[10px] text-zinc-400 font-medium uppercase">Attention FlashRank</span>
          <span className="font-semibold text-zinc-800">
            {rec.channel_scores?.cross_encoder_score
              ? (rec.channel_scores.cross_encoder_score * 100).toFixed(0) + "%"
              : "N/A"}
          </span>
        </div>
      </div>

      {/* Section Compétences : Forces & Skill Gaps */}
      <div className="flex flex-col gap-2 pt-1 border-t border-zinc-100">
        {/* Forces (Compétences validées) */}
        <div>
          <div className="text-[11px] font-semibold text-emerald-700 flex items-center gap-1.5 mb-1.5">
            <CheckCircle2 className="w-3.5 h-3.5" />
            <span>Forces validées ({rec.matched_skills?.length || 0})</span>
          </div>
          <div className="flex flex-wrap gap-1">
            {rec.matched_skills && rec.matched_skills.length > 0 ? (
              rec.matched_skills.map((s, idx) => (
                <span
                  key={idx}
                  className="px-2 py-0.5 rounded-md bg-emerald-50 border border-emerald-200 text-emerald-800 text-[11px] font-medium"
                >
                  {s}
                </span>
              ))
            ) : (
              <span className="text-xs text-zinc-400 italic">Compétences transverses transférables</span>
            )}
          </div>
        </div>

        {/* Skill Gaps (Compétences manquantes à acquérir) */}
        {rec.missing_skills && rec.missing_skills.length > 0 && (
          <div className="mt-1">
            <div className="text-[11px] font-semibold text-amber-700 flex items-center gap-1.5 mb-1.5">
              <AlertTriangle className="w-3.5 h-3.5" />
              <span>Skill Gaps à combler ({rec.missing_skills.length})</span>
            </div>
            <div className="flex flex-wrap gap-1">
              {rec.missing_skills.slice(0, 6).map((s, idx) => (
                <span
                  key={idx}
                  className="px-2 py-0.5 rounded-md bg-amber-50 border border-amber-200 text-amber-800 text-[11px] font-medium"
                >
                  {s}
                </span>
              ))}
              {rec.missing_skills.length > 6 && (
                <span className="px-1.5 py-0.5 text-[10px] text-zinc-400 self-center">
                  +{rec.missing_skills.length - 6} autre(s)
                </span>
              )}
            </div>
          </div>
        )}
      </div>

      {/* Boutons d'Action & Explicabilité RH */}
      <div className="flex items-center justify-between pt-2 border-t border-zinc-100">
        <button
          onClick={handleFetchExplanation}
          disabled={isGeneratingLlm}
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-blue-600 hover:text-blue-700 transition-colors cursor-pointer"
        >
          {isGeneratingLlm ? (
            <>
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
              <span>Rédaction de l'audit RH (SLM Qwen 2.5)...</span>
            </>
          ) : (
            <>
              <Sparkles className="w-3.5 h-3.5" />
              <span>{isExpanded ? "Masquer l'audit RH" : "Audit RH & Pitch (SLM Local)"}</span>
              {isExpanded ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
            </>
          )}
        </button>

        {rec.source_url && (
          <a
            href={rec.source_url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1 text-xs font-medium text-zinc-500 hover:text-zinc-900 transition-colors"
          >
            <span>Voir l'offre</span>
            <ExternalLink className="w-3 h-3" />
          </a>
        )}
      </div>

      {/* Volet Déroulant d'Explicabilité Conversationnelle */}
      {isExpanded && (
        <motion.div
          initial={{ opacity: 0, height: 0 }}
          animate={{ opacity: 1, height: "auto" }}
          exit={{ opacity: 0, height: 0 }}
          className="p-4 rounded-xl bg-zinc-900 text-zinc-100 text-xs leading-relaxed mt-1 flex flex-col gap-2"
        >
          <div className="flex items-center gap-2 font-semibold text-emerald-400">
            <Sparkles className="w-3.5 h-3.5" />
            <span>Synthèse de Décision RH Rédigée par l'IA (Qwen 2.5 0.5B Local) :</span>
          </div>

          {isGeneratingLlm ? (
            <div className="flex items-center gap-2 text-zinc-400 py-3">
              <Loader2 className="w-4 h-4 animate-spin text-blue-400" />
              <span>Inférence CPU du modèle de langue en cours...</span>
            </div>
          ) : (
            <p className="whitespace-pre-line text-zinc-300 font-sans">
              {llmExplanation}
            </p>
          )}
        </motion.div>
      )}
    </motion.div>
  );
}

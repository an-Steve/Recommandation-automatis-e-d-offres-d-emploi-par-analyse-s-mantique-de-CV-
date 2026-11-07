import React, { useState } from "react";
import { motion } from "framer-motion";
import { 
  Building2, 
  MapPin, 
  CheckCircle2, 
  AlertCircle, 
  ExternalLink, 
  Sparkles, 
  ChevronDown, 
  ChevronUp, 
  Bookmark, 
  Clock, 
  Briefcase, 
  Loader2,
  ChevronRight
} from "lucide-react";
import { api } from "../services/api";

export default function JobCard({ 
  recommendation, 
  candidate, 
  index,
  isSelected = false,
  isBookmarked = false,
  onToggleBookmark
}) {
  const [isExpanded, setIsExpanded] = useState(false);
  const [advisorNote, setAdvisorNote] = useState(null);
  const [isLoadingNote, setIsLoadingNote] = useState(false);

  const rec = recommendation;
  const matchPct = Math.round(rec.match_percentage || (rec.final_score * 100));

  const handleFetchAdvice = async (e) => {
    e.stopPropagation();
    if (advisorNote) {
      setIsExpanded(!isExpanded);
      return;
    }

    setIsExpanded(true);
    setIsLoadingNote(true);
    try {
      const res = await api.explainMatch(candidate, rec);
      if (res && res.explanation) {
        setAdvisorNote(res.explanation);
      }
    } catch (err) {
      console.warn("Erreur génération conseil :", err);
      setAdvisorNote("Votre profil présente de solides atouts techniques pour ce poste. Mettez en avant vos réalisations concrètes en entretien.");
    } finally {
      setIsLoadingNote(false);
    }
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.2, delay: Math.min(index * 0.04, 0.3) }}
      className={`p-5 rounded-2xl border transition-all select-none relative ${
        isSelected 
          ? "bg-zinc-900/95 border-cyan-400 shadow-[0_0_15px_rgba(0,255,225,0.12)]" 
          : "bg-zinc-950/80 hover:bg-zinc-900/60 border-zinc-800/80 hover:border-zinc-700"
      }`}
    >
      {/* Ligne 1 : En-tête (Logo, Titre, Match Badge & Bookmark) */}
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-start gap-3 flex-1 min-w-0">
          {/* Logo / Monogramme */}
          <div className="w-10 h-10 rounded-xl bg-zinc-900 border border-zinc-800 text-cyan-400 font-bold text-xs flex items-center justify-center shrink-0 uppercase shadow-inner">
            {rec.company ? rec.company.substring(0, 2) : "TM"}
          </div>

          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 mb-1 flex-wrap">
              <span className="text-xs font-semibold text-white truncate max-w-[150px]">
                {rec.company || "Entreprise"}
              </span>
              <span className="text-zinc-600">•</span>
              <span className="text-xs text-zinc-400 flex items-center gap-1">
                <MapPin className="w-3 h-3 text-zinc-500" />
                <span className="truncate max-w-[120px]">{rec.location || "France"}</span>
              </span>
            </div>

            <h3 className="text-sm font-semibold text-white tracking-tight leading-snug truncate">
              {rec.poste}
            </h3>

            {/* Badges Contrat et Statut */}
            <div className="flex items-center gap-2 mt-2 flex-wrap">
              <span className="text-[11px] font-medium px-2 py-0.5 rounded-md bg-zinc-900 text-zinc-300 border border-zinc-800">
                {rec.type_de_contrat || "Alternance"}
              </span>
              <span className="text-[11px] text-zinc-500 flex items-center gap-1">
                <Clock className="w-3 h-3" />
                Vérifié
              </span>
            </div>
          </div>
        </div>

        {/* Côté Droit : Match Score Pill & Bookmark Button */}
        <div className="flex flex-col items-end gap-2 shrink-0">
          <div className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-cyan-500/10 border border-cyan-500/20 text-cyan-400 text-xs font-semibold">
            <Sparkles className="w-3 h-3" />
            <span>{matchPct}%</span>
          </div>

          <button
            onClick={(e) => {
              e.stopPropagation();
              onToggleBookmark?.();
            }}
            className={`p-1.5 rounded-lg border transition-colors cursor-pointer ${
              isBookmarked
                ? "bg-amber-500/10 border-amber-500/30 text-amber-400"
                : "border-zinc-800 text-zinc-500 hover:text-white hover:bg-zinc-900"
            }`}
            title="Enregistrer"
          >
            <Bookmark className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* Ligne 2 : Compétences Correspondantes */}
      {rec.matched_skills && rec.matched_skills.length > 0 && (
        <div className="mt-4 pt-3 border-t border-zinc-800/80">
          <div className="flex items-center gap-1.5 text-[11px] text-zinc-400 mb-2">
            <CheckCircle2 className="w-3 h-3 text-emerald-400" />
            <span>Atouts détectés sur votre profil :</span>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {rec.matched_skills.slice(0, 4).map((skill, i) => (
              <span
                key={i}
                className="text-[11px] px-2 py-0.5 rounded-md bg-emerald-500/10 border border-emerald-500/20 text-emerald-300 font-medium"
              >
                {skill}
              </span>
            ))}
            {rec.matched_skills.length > 4 && (
              <span className="text-[10px] px-1.5 py-0.5 rounded-md bg-zinc-900 text-zinc-400 border border-zinc-800">
                +{rec.matched_skills.length - 4}
              </span>
            )}
          </div>
        </div>
      )}

      {/* Ligne 3 : Actions rapides au bas de la carte */}
      <div className="mt-4 pt-3 border-t border-zinc-800/80 flex items-center justify-between gap-3">
        <button
          onClick={handleFetchAdvice}
          className="text-xs text-zinc-400 hover:text-cyan-300 transition-colors flex items-center gap-1 cursor-pointer font-medium"
        >
          <Sparkles className="w-3 h-3 text-cyan-400" />
          <span>{isExpanded ? "Masquer le conseil" : "Conseil d'entretien"}</span>
          {isExpanded ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
        </button>

        {rec.url && (
          <a
            href={rec.url}
            target="_blank"
            rel="noopener noreferrer"
            onClick={(e) => e.stopPropagation()}
            className="text-xs px-3 py-1.5 rounded-lg bg-white hover:bg-zinc-200 text-zinc-950 font-semibold transition-all flex items-center gap-1 shadow-sm cursor-pointer"
          >
            <span>Postuler</span>
            <ExternalLink className="w-3 h-3" />
          </a>
        )}
      </div>

      {/* Bloc dépliable : Conseil Personnalisé */}
      {isExpanded && (
        <motion.div
          initial={{ opacity: 0, height: 0 }}
          animate={{ opacity: 1, height: "auto" }}
          className="mt-3 p-3.5 rounded-xl bg-zinc-900 border border-zinc-800 text-xs text-zinc-300 leading-relaxed overflow-hidden"
        >
          {isLoadingNote ? (
            <div className="flex items-center gap-2 text-zinc-400">
              <Loader2 className="w-3.5 h-3.5 animate-spin text-cyan-400" />
              <span>Génération du conseil sur mesure...</span>
            </div>
          ) : (
            <div>
              <div className="text-[11px] font-semibold text-cyan-400 mb-1 flex items-center gap-1">
                <Sparkles className="w-3 h-3" />
                <span>Pour votre entretien chez {rec.company || "l'entreprise"} :</span>
              </div>
              <p>{advisorNote || rec.interview_tip || "Mettez en avant vos réalisations concrètes sur vos compétences validées."}</p>
            </div>
          )}
        </motion.div>
      )}
    </motion.div>
  );
}

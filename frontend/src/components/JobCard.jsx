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
  Share2,
  Clock,
  Briefcase,
  Loader2
} from "lucide-react";
import { api } from "../services/api";

export default function JobCard({ recommendation, candidate, index }) {
  const [isExpanded, setIsExpanded] = useState(false);
  const [advisorNote, setAdvisorNote] = useState(null);
  const [isLoadingNote, setIsLoadingNote] = useState(false);
  const [isBookmarked, setIsBookmarked] = useState(false);

  const rec = recommendation;
  const matchPct = Math.round(rec.match_percentage || (rec.final_score * 100));

  // Couleur du score de compatibilité
  const getBadgeStyle = (score) => {
    if (score >= 75) return "bg-emerald-50 text-emerald-700 border-emerald-200";
    if (score >= 50) return "bg-blue-50 text-blue-700 border-blue-200";
    return "bg-zinc-100 text-zinc-700 border-zinc-200";
  };

  const handleFetchAdvice = async () => {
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
      console.error("Erreur lors de la génération du conseil :", err);
      setAdvisorNote("Votre profil présente de solides atouts techniques pour ce poste. Mettez en avant vos réalisations concrètes en entretien.");
    } finally {
      setIsLoadingNote(false);
    }
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25, delay: index * 0.05 }}
      className="bg-white rounded-xl border border-zinc-200 p-5 shadow-xs hover:border-zinc-300 hover:shadow-sm transition-all"
    >
      {/* Ligne 1 : En-tête de l'offre (Entreprise, Titre, Match Badge) */}
      <div className="flex items-start justify-between gap-4">
        <div className="flex items-start gap-3.5 flex-1 min-w-0">
          {/* Logo / Initiale Entreprise */}
          <div className="w-11 h-11 rounded-lg bg-zinc-900 text-white font-bold text-sm flex items-center justify-center shrink-0 uppercase shadow-2xs">
            {rec.company ? rec.company.substring(0, 2) : "EM"}
          </div>

          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 mb-1 flex-wrap">
              <span className="text-xs font-semibold text-zinc-900">{rec.company || "Entreprise"}</span>
              <span className="text-zinc-300">•</span>
              <span className="text-xs text-zinc-500 flex items-center gap-1">
                <MapPin className="w-3 h-3 text-zinc-400" />
                {rec.location || "Île-de-France"}
              </span>
            </div>

            <h3 className="text-base font-bold text-zinc-950 tracking-tight leading-snug truncate">
              {rec.poste}
            </h3>

            {/* Badges Contrat et Modalité */}
            <div className="flex items-center gap-2 mt-2 flex-wrap">
              <span className="text-[11px] font-semibold px-2.5 py-0.5 rounded-md bg-zinc-100 text-zinc-700 border border-zinc-200/80">
                {rec.type_de_contrat || "Alternance"}
              </span>
              {rec.secteur && (
                <span className="text-[11px] font-medium px-2 py-0.5 rounded-md bg-zinc-50 text-zinc-600 border border-zinc-200/60">
                  {rec.secteur}
                </span>
              )}
              <span className="text-[11px] text-zinc-400 flex items-center gap-1">
                <Clock className="w-3 h-3" />
                Publiée récemment
              </span>
            </div>
          </div>
        </div>

        {/* Badge Score de Compatibilité */}
        <div className="flex flex-col items-end shrink-0">
          <div className={`px-3 py-1 rounded-full border text-xs font-bold flex items-center gap-1.5 ${getBadgeStyle(matchPct)}`}>
            <span>{matchPct}% de correspondance</span>
          </div>
          <button
            onClick={() => setIsBookmarked(!isBookmarked)}
            className={`mt-2 p-1.5 rounded-lg text-zinc-400 hover:text-zinc-700 hover:bg-zinc-100 transition-colors cursor-pointer ${
              isBookmarked ? "text-amber-500 hover:text-amber-600" : ""
            }`}
            title={isBookmarked ? "Offre sauvegardée" : "Sauvegarder cette offre"}
          >
            <Bookmark className={`w-4 h-4 ${isBookmarked ? "fill-amber-500 text-amber-500" : ""}`} />
          </button>
        </div>
      </div>

      {/* Ligne 2 : Analyse des Compétences (Atouts & Compétences recommandées) */}
      <div className="mt-4 pt-3.5 border-t border-zinc-100 space-y-2.5">
        {/* Atouts validés */}
        <div>
          <div className="text-[11px] font-semibold text-zinc-700 flex items-center gap-1.5 mb-1.5">
            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
            <span>Vos points forts pour ce poste :</span>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {rec.matched_skills && rec.matched_skills.length > 0 ? (
              rec.matched_skills.map((skill, i) => (
                <span
                  key={i}
                  className="px-2 py-0.5 rounded bg-emerald-50 text-emerald-800 border border-emerald-200/60 text-[11px] font-medium"
                >
                  {skill}
                </span>
              ))
            ) : (
              <span className="text-xs text-zinc-400 italic">Compétences transférables</span>
            )}
          </div>
        </div>

        {/* Compétences additionnelles à mettre en avant */}
        {rec.missing_skills && rec.missing_skills.length > 0 && (
          <div>
            <div className="text-[11px] font-semibold text-zinc-700 flex items-center gap-1.5 mb-1.5">
              <AlertCircle className="w-3.5 h-3.5 text-amber-600" />
              <span>Compétences à valoriser en entretien :</span>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {rec.missing_skills.slice(0, 5).map((skill, i) => (
                <span
                  key={i}
                  className="px-2 py-0.5 rounded bg-amber-50 text-amber-800 border border-amber-200/60 text-[11px] font-medium"
                >
                  {skill}
                </span>
              ))}
              {rec.missing_skills.length > 5 && (
                <span className="text-[10px] text-zinc-400 self-center">
                  +{rec.missing_skills.length - 5} autres
                </span>
              )}
            </div>
          </div>
        )}
      </div>

      {/* Ligne 3 : Barre d'action utilisateur (Postuler, Conseils personnalisés) */}
      <div className="mt-4 pt-3 border-t border-zinc-100 flex items-center justify-between gap-3">
        <button
          onClick={handleFetchAdvice}
          disabled={isLoadingNote}
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-zinc-700 hover:text-zinc-950 transition-colors cursor-pointer"
        >
          {isLoadingNote ? (
            <>
              <Loader2 className="w-3.5 h-3.5 animate-spin text-zinc-500" />
              <span>Préparation de vos conseils...</span>
            </>
          ) : (
            <>
              <Sparkles className="w-3.5 h-3.5 text-emerald-600" />
              <span>{isExpanded ? "Masquer les conseils" : "Conseils pour votre candidature"}</span>
              {isExpanded ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
            </>
          )}
        </button>

        {rec.source_url ? (
          <a
            href={rec.source_url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 py-1.5 px-3 rounded-lg bg-zinc-900 hover:bg-zinc-800 text-white text-xs font-semibold transition-colors cursor-pointer"
          >
            <span>Postuler à l'offre</span>
            <ExternalLink className="w-3 h-3" />
          </a>
        ) : (
          <button className="py-1.5 px-3 rounded-lg bg-zinc-900 hover:bg-zinc-800 text-white text-xs font-semibold transition-colors">
            Postuler
          </button>
        )}
      </div>

      {/* Volet Conseils Personnalisés */}
      {isExpanded && (
        <motion.div
          initial={{ opacity: 0, height: 0 }}
          animate={{ opacity: 1, height: "auto" }}
          className="mt-3 p-3.5 rounded-lg bg-zinc-50 border border-zinc-200 text-xs text-zinc-700 leading-relaxed"
        >
          <div className="font-semibold text-zinc-900 mb-1 flex items-center gap-1.5">
            <Sparkles className="w-3.5 h-3.5 text-emerald-600" />
            <span>Synthèse & Recommandations pour votre entretien :</span>
          </div>
          {isLoadingNote ? (
            <div className="py-2 text-zinc-400 flex items-center gap-2">
              <Loader2 className="w-3 h-3 animate-spin" />
              <span>Analyse des points de contact en cours...</span>
            </div>
          ) : (
            <p className="whitespace-pre-line text-zinc-600">
              {advisorNote}
            </p>
          )}
        </motion.div>
      )}
    </motion.div>
  );
}

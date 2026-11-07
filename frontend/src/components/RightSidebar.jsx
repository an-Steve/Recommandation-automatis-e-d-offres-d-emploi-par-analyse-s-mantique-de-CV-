import React, { useState, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { 
  Building2, 
  MapPin, 
  ExternalLink, 
  Bookmark, 
  CheckCircle2, 
  Sparkles, 
  Briefcase, 
  Calendar, 
  ShieldCheck, 
  Share2, 
  ChevronRight, 
  X, 
  FileText, 
  Target, 
  Award,
  Loader2,
  ThumbsUp,
  Play,
  ArrowRight,
  Cpu
} from "lucide-react";
import { toast } from "sonner";
import { api } from "../services/api";

export default function RightSidebar({
  selectedOffer,
  onClose,
  candidate,
  isBookmarked,
  onToggleBookmark,
  onLaunchMatching,
  isMatchingLoading = false,
  hasMatched = false,
  recommendationsCount = 0
}) {
  const [advice, setAdvice] = useState(null);
  const [isLoadingAdvice, setIsLoadingAdvice] = useState(false);
  const [activeTab, setActiveTab] = useState("overview"); // 'overview' | 'advice' | 'company'

  useEffect(() => {
    setAdvice(null);
    if (selectedOffer && candidate) {
      fetchAdvice();
    }
  }, [selectedOffer?.id, selectedOffer?.poste]);

  const fetchAdvice = async () => {
    if (!selectedOffer || !candidate) return;
    setIsLoadingAdvice(true);
    try {
      const res = await api.explainMatch(candidate, selectedOffer);
      if (res && res.explanation) {
        setAdvice(res.explanation);
      }
    } catch (err) {
      console.warn("Notice conseil :", err);
      setAdvice("Votre bagage technique correspond aux attentes du poste. Mettez en avant vos réalisations concrètes en entretien.");
    } finally {
      setIsLoadingAdvice(false);
    }
  };

  const handleShare = () => {
    if (navigator.clipboard && selectedOffer) {
      navigator.clipboard.writeText(selectedOffer.url || window.location.href);
      toast.success("Lien de l'offre copié dans le presse-papier !");
    }
  };

  // 1. ÉTAT QUAND AUCUNE OFFRE N'EST SÉLECTIONNÉE : BOUTON DE LANCEMENT DU TRAITEMENT MATCHING
  if (!selectedOffer) {
    return (
      <aside className="w-80 lg:w-96 bg-zinc-950 border-l border-zinc-800/80 flex flex-col shrink-0 select-none overflow-y-auto">
        {/* Header */}
        <div className="p-4 border-b border-zinc-800/80 flex items-center justify-between sticky top-0 bg-zinc-950/95 backdrop-blur-md z-10">
          <div className="flex items-center gap-2">
            <Cpu className="w-4 h-4 text-cyan-400" />
            <h2 className="text-xs font-semibold uppercase tracking-wider text-zinc-300">
              Traitement Matching
            </h2>
          </div>
          <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-cyan-500/10 text-cyan-400 border border-cyan-500/20">
            {candidate ? "Prêt" : "En attente"}
          </span>
        </div>

        {/* Corps principal : Lancement du matching */}
        <div className="p-6 flex-1 flex flex-col justify-between">
          <div className="space-y-6">
            {candidate ? (
              <>
                {/* Carte Statut CV Prêt */}
                <div className="p-4 rounded-2xl bg-zinc-900/70 border border-zinc-800/80 space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold text-white flex items-center gap-1.5">
                      <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                      <span>CV Analysé & Prêt</span>
                    </span>
                    <span className="text-[10px] font-mono text-cyan-400 bg-cyan-500/10 px-2 py-0.5 rounded-full border border-cyan-500/20">
                      829 Offres
                    </span>
                  </div>

                  <div className="text-xs space-y-1 text-zinc-300">
                    <div><strong className="text-white">{candidate.name || "Candidat"}</strong></div>
                    <div className="text-zinc-400">{candidate.target_contract || "Alternance"} • {candidate.target_role || "Data & IA"}</div>
                    <div className="text-[11px] text-zinc-500 pt-1">
                      {candidate.skills?.length || 0} compétences détectées
                    </div>
                  </div>
                </div>

                {/* Bouton de Lancement du Traitement Matching */}
                <div className="space-y-2">
                  <button
                    onClick={onLaunchMatching}
                    disabled={isMatchingLoading}
                    className="w-full py-3.5 px-4 rounded-xl bg-gradient-to-r from-cyan-400 to-teal-300 hover:from-cyan-300 hover:to-teal-200 text-zinc-950 font-bold text-xs transition-all flex items-center justify-center gap-2 shadow-[0_0_20px_rgba(0,255,225,0.25)] hover:shadow-[0_0_25px_rgba(0,255,225,0.4)] cursor-pointer disabled:opacity-60 disabled:cursor-not-allowed"
                  >
                    {isMatchingLoading ? (
                      <>
                        <Loader2 className="w-4 h-4 animate-spin text-zinc-950" />
                        <span>Calcul du matching en cours...</span>
                      </>
                    ) : (
                      <>
                        <Play className="w-3.5 h-3.5 fill-current" />
                        <span>{hasMatched ? "Relancer le matching" : "Lancer le traitement matching"}</span>
                      </>
                    )}
                  </button>

                  <p className="text-[11px] text-zinc-500 text-center">
                    Filtrage strict contrat • Recherche vectorielle & sémantique
                  </p>
                </div>

                {/* Explication du Pipeline */}
                <div className="p-3.5 rounded-xl bg-zinc-900/40 border border-zinc-800/60 space-y-2 text-xs">
                  <div className="text-[11px] font-semibold text-zinc-400 uppercase tracking-wider">
                    Pipeline d'Adéquation
                  </div>
                  <ul className="space-y-1.5 text-zinc-400 text-[11px]">
                    <li className="flex items-center gap-2">
                      <span className="w-1.5 h-1.5 rounded-full bg-cyan-400" />
                      <span>Filtre strict sur le type de contrat</span>
                    </li>
                    <li className="flex items-center gap-2">
                      <span className="w-1.5 h-1.5 rounded-full bg-cyan-400" />
                      <span>Calcul de similarité vectorielle</span>
                    </li>
                    <li className="flex items-center gap-2">
                      <span className="w-1.5 h-1.5 rounded-full bg-cyan-400" />
                      <span>Classement par ordre de compatibilité réelle</span>
                    </li>
                  </ul>
                </div>
              </>
            ) : (
              /* En attente de CV */
              <div className="text-center py-10 space-y-3">
                <div className="w-14 h-14 rounded-2xl bg-zinc-900 border border-zinc-800 text-zinc-500 flex items-center justify-center mx-auto">
                  <FileText className="w-7 h-7" />
                </div>
                <h3 className="text-sm font-semibold text-white">
                  En attente de votre CV
                </h3>
                <p className="text-xs text-zinc-400 leading-relaxed max-w-[220px] mx-auto">
                  Importez votre CV au format PDF dans l'espace central. Ses données seront automatiquement visualisées avant de lancer le matching.
                </p>
              </div>
            )}
          </div>

          {hasMatched && recommendationsCount > 0 && (
            <div className="p-3.5 rounded-xl bg-cyan-500/10 border border-cyan-500/20 text-xs text-cyan-300 text-center">
              <span className="font-semibold">{recommendationsCount} opportunités</span> identifiées. Cliquez sur une offre pour l'inspecter.
            </div>
          )}
        </div>
      </aside>
    );
  }

  // 2. ÉTAT QUAND UNE OFFRE EST SÉLECTIONNÉE : DÉTAIL COMPLET DE L'OFFRE
  const matchPct = Math.round(selectedOffer.match_percentage || (selectedOffer.final_score * 100));

  return (
    <aside className="w-80 lg:w-96 bg-zinc-950 border-l border-zinc-800/80 flex flex-col shrink-0 select-none overflow-y-auto">
      {/* Header de l'Inspecteur */}
      <div className="p-4 border-b border-zinc-800/80 flex items-center justify-between sticky top-0 bg-zinc-950/95 backdrop-blur-md z-10">
        <div className="flex items-center gap-2">
          <span className="text-[10px] font-semibold uppercase tracking-wider text-cyan-400">
            Détail Opportunité
          </span>
        </div>
        <div className="flex items-center gap-1.5">
          <button
            onClick={() => {
              onToggleBookmark(selectedOffer.id);
              toast.success(isBookmarked ? "Offre retirée des favoris" : "Offre ajoutée aux favoris !");
            }}
            className={`p-1.5 rounded-lg border transition-colors cursor-pointer ${
              isBookmarked 
                ? "bg-amber-500/10 border-amber-500/30 text-amber-400" 
                : "border-zinc-800 text-zinc-400 hover:text-white hover:bg-zinc-900"
            }`}
            title="Sauvegarder l'offre"
          >
            <Bookmark className="w-4 h-4" />
          </button>

          <button
            onClick={handleShare}
            className="p-1.5 rounded-lg border border-zinc-800 text-zinc-400 hover:text-white hover:bg-zinc-900 transition-colors cursor-pointer"
            title="Partager le lien"
          >
            <Share2 className="w-4 h-4" />
          </button>

          {onClose && (
            <button
              onClick={onClose}
              className="p-1.5 rounded-lg border border-zinc-800 text-zinc-400 hover:text-white hover:bg-zinc-900 transition-colors cursor-pointer ml-1"
              title="Fermer l'inspecteur"
            >
              <X className="w-4 h-4" />
            </button>
          )}
        </div>
      </div>

      {/* Main Content Area */}
      <div className="p-5 flex-1 space-y-6">
        {/* Titre & Entreprise */}
        <div>
          <div className="flex items-start justify-between gap-3 mb-2">
            <div className="w-10 h-10 rounded-xl bg-zinc-900 border border-zinc-800 flex items-center justify-center font-bold text-sm text-cyan-400 shrink-0">
              {selectedOffer.company ? selectedOffer.company.charAt(0).toUpperCase() : "E"}
            </div>
            <div className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-cyan-500/10 border border-cyan-500/20 text-cyan-400 text-xs font-semibold">
              <Sparkles className="w-3 h-3" />
              <span>{matchPct}% Affinité</span>
            </div>
          </div>

          <h2 className="text-base font-semibold text-white leading-tight mb-1">
            {selectedOffer.poste}
          </h2>
          <div className="text-xs text-zinc-400 flex items-center gap-2">
            <span className="font-medium text-zinc-300">{selectedOffer.company}</span>
            <span>•</span>
            <span className="flex items-center gap-1">
              <MapPin className="w-3 h-3 text-zinc-500" />
              {selectedOffer.location || "France"}
            </span>
          </div>
        </div>

        {/* Jauge d'Affinité */}
        <div className="p-3.5 rounded-xl bg-zinc-900/60 border border-zinc-800/80">
          <div className="flex items-center justify-between text-xs mb-2">
            <span className="text-zinc-400 font-medium">Niveau d'Adéquation</span>
            <span className="font-bold text-cyan-400">{matchPct}%</span>
          </div>
          <div className="w-full h-2 rounded-full bg-zinc-800 overflow-hidden">
            <motion.div 
              initial={{ width: 0 }}
              animate={{ width: `${matchPct}%` }}
              transition={{ duration: 0.6, ease: "easeOut" }}
              className={`h-full rounded-full ${
                matchPct >= 80 ? "bg-gradient-to-r from-emerald-500 to-cyan-400" :
                matchPct >= 60 ? "bg-cyan-400" : "bg-zinc-500"
              }`}
            />
          </div>
          <div className="mt-2 text-[11px] text-zinc-400">
            {matchPct >= 80 && "Profil hautement compatible avec les exigences techniques du recruteur."}
            {matchPct >= 60 && matchPct < 80 && "Bonne adéquation globale avec des atouts clés valorisables."}
            {matchPct < 60 && "Correspondance partielle sur certains critères clés."}
          </div>
        </div>

        {/* Métadonnées Contrat & Modalités */}
        <div className="grid grid-cols-2 gap-2 text-xs">
          <div className="p-2.5 rounded-lg bg-zinc-900/40 border border-zinc-800/60">
            <div className="text-[10px] text-zinc-500 uppercase tracking-wider mb-0.5">Contrat</div>
            <div className="font-semibold text-white truncate">{selectedOffer.type_de_contrat || "Non précisé"}</div>
          </div>
          <div className="p-2.5 rounded-lg bg-zinc-900/40 border border-zinc-800/60">
            <div className="text-[10px] text-zinc-500 uppercase tracking-wider mb-0.5">Lieu</div>
            <div className="font-semibold text-white truncate">{selectedOffer.location || "France"}</div>
          </div>
        </div>

        {/* Onglets de contenu */}
        <div className="flex items-center gap-1 p-1 bg-zinc-900 rounded-lg border border-zinc-800">
          {[
            { id: "overview", label: "Compétences" },
            { id: "advice", label: "Conseil Entretien" },
            { id: "company", label: "Description" }
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex-1 py-1.5 text-xs font-medium rounded-md transition-all cursor-pointer ${
                activeTab === tab.id
                  ? "bg-zinc-800 text-white shadow-2xs font-semibold"
                  : "text-zinc-400 hover:text-white"
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {/* Contenu de l'onglet actif */}
        {activeTab === "overview" && (
          <div className="space-y-4">
            <div>
              <div className="text-xs font-semibold text-white mb-2 flex items-center gap-1.5">
                <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
                <span>Compétences Validées sur votre CV</span>
              </div>
              {selectedOffer.matched_skills && selectedOffer.matched_skills.length > 0 ? (
                <div className="flex flex-wrap gap-1.5">
                  {selectedOffer.matched_skills.map((skill, i) => (
                    <span 
                      key={i}
                      className="px-2.5 py-1 rounded-md bg-emerald-500/10 border border-emerald-500/20 text-emerald-300 text-xs font-medium"
                    >
                      {skill}
                    </span>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-zinc-500 italic">
                  Analyse des compétences transversales en cours.
                </p>
              )}
            </div>

            {selectedOffer.key_strengths && selectedOffer.key_strengths.length > 0 && (
              <div className="pt-3 border-t border-zinc-800/80">
                <div className="text-xs font-semibold text-white mb-2 flex items-center gap-1.5">
                  <Award className="w-3.5 h-3.5 text-cyan-400" />
                  <span>Points Forts Différenciateurs</span>
                </div>
                <ul className="space-y-1.5">
                  {selectedOffer.key_strengths.map((str, i) => (
                    <li key={i} className="text-xs text-zinc-300 flex items-start gap-2">
                      <span className="w-1.5 h-1.5 rounded-full bg-cyan-400 mt-1.5 shrink-0" />
                      <span>{str}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}

        {activeTab === "advice" && (
          <div className="space-y-3">
            <div className="text-xs font-semibold text-white flex items-center gap-1.5">
              <Sparkles className="w-3.5 h-3.5 text-cyan-400" />
              <span>Préparation & Conseils Clés</span>
            </div>

            {isLoadingAdvice ? (
              <div className="p-4 rounded-xl bg-zinc-900/60 border border-zinc-800/80 flex items-center justify-center gap-2 text-xs text-zinc-400">
                <Loader2 className="w-4 h-4 animate-spin text-cyan-400" />
                <span>Génération des conseils personnalisés...</span>
              </div>
            ) : (
              <div className="p-3.5 rounded-xl bg-zinc-900/80 border border-zinc-800 text-xs text-zinc-300 leading-relaxed">
                <p className="mb-2">
                  {advice || selectedOffer.interview_tip || "Mettez en avant vos réalisations concrètes et votre maîtrise des outils cités dans l'annonce."}
                </p>
                <div className="mt-3 pt-2.5 border-t border-zinc-800 text-[11px] text-zinc-500 flex items-center gap-1.5">
                  <ThumbsUp className="w-3 h-3 text-cyan-400" />
                  <span>Recommandation basée sur vos compétences validées</span>
                </div>
              </div>
            )}
          </div>
        )}

        {activeTab === "company" && (
          <div className="space-y-3">
            <div className="text-xs font-semibold text-white flex items-center gap-1.5">
              <Building2 className="w-3.5 h-3.5 text-zinc-400" />
              <span>Détails de l'Offre & Missions</span>
            </div>
            <div className="p-3.5 rounded-xl bg-zinc-900/60 border border-zinc-800 text-xs text-zinc-400 leading-relaxed max-h-56 overflow-y-auto">
              {selectedOffer.description ? (
                <p className="whitespace-pre-line">{selectedOffer.description}</p>
              ) : (
                <p className="italic">
                  Consultez la fiche complète sur la plateforme de l'entreprise via le bouton de candidature ci-dessous.
                </p>
              )}
            </div>
          </div>
        )}
      </div>

      {/* CTA Footer Fixé au bas */}
      <div className="p-4 border-t border-zinc-800/80 bg-zinc-950/95 sticky bottom-0 z-10 space-y-2">
        {selectedOffer.url ? (
          <a
            href={selectedOffer.url}
            target="_blank"
            rel="noopener noreferrer"
            className="w-full py-3 px-4 rounded-xl bg-white hover:bg-zinc-200 text-zinc-950 font-semibold text-xs transition-all flex items-center justify-center gap-2 cursor-pointer shadow-md"
          >
            <span>Postuler sur le site recruteur</span>
            <ExternalLink className="w-3.5 h-3.5" />
          </a>
        ) : (
          <button
            onClick={() => toast.info("Lien direct non disponible pour cette offre archivée.")}
            className="w-full py-3 px-4 rounded-xl bg-zinc-800 text-zinc-400 font-semibold text-xs flex items-center justify-center gap-2 cursor-not-allowed"
          >
            <span>Lien direct indisponible</span>
          </button>
        )}

        <button
          onClick={() => {
            onToggleBookmark(selectedOffer.id);
            toast.success(isBookmarked ? "Offre retirée des favoris" : "Offre enregistrée dans vos candidatures");
          }}
          className="w-full py-2 px-3 rounded-lg border border-zinc-800 hover:bg-zinc-900 text-zinc-400 hover:text-white font-medium text-xs transition-colors flex items-center justify-center gap-1.5 cursor-pointer"
        >
          <Bookmark className="w-3.5 h-3.5" />
          <span>{isBookmarked ? "Retirer des favoris" : "Ajouter à ma sélection"}</span>
        </button>
      </div>
    </aside>
  );
}

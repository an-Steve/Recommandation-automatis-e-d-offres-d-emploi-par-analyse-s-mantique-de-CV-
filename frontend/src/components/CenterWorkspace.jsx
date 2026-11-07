import React, { useState } from "react";
import { 
  Search, 
  UploadCloud, 
  Filter, 
  Sparkles, 
  Bookmark, 
  CheckCircle2, 
  AlertCircle, 
  Loader2, 
  X, 
  SlidersHorizontal,
  ChevronRight,
  Briefcase,
  Play,
  FileText,
  ChevronDown,
  ChevronUp
} from "lucide-react";
import KpiMetrics from "./KpiMetrics";
import DropZone3D from "./DropZone3D";
import JobCard from "./JobCard";
import ParsedCvVisualizer from "./ParsedCvVisualizer";
import { toast } from "sonner";

export default function CenterWorkspace({
  currentCandidate,
  recommendations = [],
  matchMeta,
  isLoading,
  loadingStep,
  error,
  searchQuery,
  onSearchChange,
  contractFilter,
  onContractFilterChange,
  onUploadFile,
  onLaunchMatching,
  isMatchingLoading = false,
  hasMatched = false,
  selectedOffer,
  onSelectOffer,
  bookmarks = [],
  onToggleBookmark,
  currentUser
}) {
  const [showDropZone, setShowDropZone] = useState(!currentCandidate);
  const [showCvVisualizer, setShowCvVisualizer] = useState(true);
  const [onlyBookmarks, setOnlyBookmarks] = useState(false);

  // Filtrage combiné : Recherche texte + Type de contrat + Favoris
  const filteredOffers = recommendations.filter((rec) => {
    const matchSearch = searchQuery === "" || 
      rec.poste.toLowerCase().includes(searchQuery.toLowerCase()) ||
      rec.company.toLowerCase().includes(searchQuery.toLowerCase()) ||
      (rec.location && rec.location.toLowerCase().includes(searchQuery.toLowerCase())) ||
      (rec.matched_skills && rec.matched_skills.some(s => s.toLowerCase().includes(searchQuery.toLowerCase())));

    const matchContract = contractFilter === "Tous" || 
      (rec.type_de_contrat && rec.type_de_contrat.toLowerCase().includes(contractFilter.toLowerCase()));

    const matchBookmark = !onlyBookmarks || bookmarks.includes(rec.id);

    return matchSearch && matchContract && matchBookmark;
  });

  return (
    <div className="flex-1 flex flex-col min-w-0 bg-black text-zinc-100 overflow-y-auto">
      {/* Top Action Bar (Sticky Header) */}
      <header className="sticky top-0 z-30 bg-black/90 backdrop-blur-md border-b border-zinc-800/80 px-6 py-3.5 flex items-center justify-between gap-4">
        {/* Breadcrumbs & Status */}
        <div className="flex items-center gap-2 text-xs truncate">
          <span className="text-zinc-500 font-medium">TalentMatch</span>
          <span className="text-zinc-700">/</span>
          <span className="text-zinc-400 font-medium">Workspace</span>
          <span className="text-zinc-700">/</span>
          <span className="text-white font-semibold truncate max-w-[220px]">
            {selectedOffer ? selectedOffer.poste : hasMatched ? "Opportunités Recommandées" : "Analyse du CV"}
          </span>
        </div>

        {/* Action Buttons */}
        <div className="flex items-center gap-2.5">
          {currentCandidate && (
            <button
              onClick={() => setShowCvVisualizer(!showCvVisualizer)}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all cursor-pointer flex items-center gap-1.5 border ${
                showCvVisualizer 
                  ? "bg-cyan-500/10 border-cyan-500/30 text-cyan-300"
                  : "bg-zinc-900 hover:bg-zinc-800 border-zinc-800 text-zinc-400 hover:text-white"
              }`}
            >
              <FileText className="w-3.5 h-3.5 text-cyan-400" />
              <span>{showCvVisualizer ? "Masquer le CV extrait" : "Voir le CV extrait"}</span>
              {showCvVisualizer ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
            </button>
          )}

          <button
            onClick={() => setShowDropZone(!showDropZone)}
            className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all cursor-pointer flex items-center gap-1.5 border ${
              showDropZone 
                ? "bg-zinc-800 border-zinc-700 text-white"
                : "bg-zinc-900 hover:bg-zinc-800 border-zinc-800 text-zinc-300 hover:text-white"
            }`}
          >
            <UploadCloud className="w-3.5 h-3.5 text-cyan-400" />
            <span>{showDropZone ? "Fermer l'import" : "Importer un nouveau CV"}</span>
          </button>
        </div>
      </header>

      {/* Main Workspace Body */}
      <main className="p-6 max-w-6xl w-full mx-auto space-y-6">
        
        {/* Banner de bienvenue */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-xl sm:text-2xl font-medium tracking-tight text-white flex items-center gap-2">
              <span>Bonjour {currentUser?.name ? currentUser.name.split(" ")[0] : "à vous"}</span>
              {currentCandidate && (
                <span className="text-xs px-2.5 py-0.5 rounded-full bg-cyan-500/10 border border-cyan-500/20 text-cyan-400 font-mono">
                  {currentCandidate.name || "CV Actif"}
                </span>
              )}
            </h1>
            <p className="text-xs text-zinc-400 mt-1">
              {hasMatched 
                ? `${filteredOffers.length} opportunités identifiées selon vos compétences et critères stricts de contrat.`
                : "Déposez votre CV PDF ci-dessous pour visualiser vos données extraites puis lancer le matching."}
            </p>
          </div>

          {/* Bouton rapide de matching si le CV est déjà extrait mais non encore matché */}
          {currentCandidate && !hasMatched && (
            <button
              onClick={onLaunchMatching}
              disabled={isMatchingLoading}
              className="px-5 py-2.5 rounded-xl bg-gradient-to-r from-cyan-400 to-teal-300 hover:from-cyan-300 hover:to-teal-200 text-zinc-950 font-bold text-xs transition-all flex items-center justify-center gap-2 shadow-[0_0_20px_rgba(0,255,225,0.25)] hover:shadow-[0_0_25px_rgba(0,255,225,0.4)] cursor-pointer disabled:opacity-60 disabled:cursor-not-allowed shrink-0"
            >
              {isMatchingLoading ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin text-zinc-950" />
                  <span>Calcul en cours...</span>
                </>
              ) : (
                <>
                  <Play className="w-3.5 h-3.5 fill-current" />
                  <span>Lancer le traitement matching</span>
                </>
              )}
            </button>
          )}
        </div>

        {/* Zone de Dépôt de CV (DropZone) */}
        {(showDropZone || !currentCandidate) && (
          <div className="p-4 rounded-2xl bg-zinc-950 border border-cyan-500/30 shadow-xl transition-all">
            <div className="flex items-center justify-between mb-3">
              <span className="text-xs font-semibold text-white flex items-center gap-1.5">
                <UploadCloud className="w-4 h-4 text-cyan-400" />
                <span>Déposer votre CV au format PDF</span>
              </span>
              {currentCandidate && (
                <button
                  onClick={() => setShowDropZone(false)}
                  className="text-zinc-500 hover:text-white p-1"
                >
                  <X className="w-4 h-4" />
                </button>
              )}
            </div>
            <DropZone3D
              onUploadFile={async (file) => {
                await onUploadFile(file);
                setShowDropZone(false);
                setShowCvVisualizer(true);
              }}
              isLoading={isLoading}
              loadingStep={loadingStep}
            />
          </div>
        )}

        {/* Éléments listés pas à pas une fois le CV déposé (ParsedCvVisualizer) */}
        {currentCandidate && showCvVisualizer && (
          <ParsedCvVisualizer
            candidate={currentCandidate}
            onLaunchMatching={onLaunchMatching}
            isMatchingLoading={isMatchingLoading}
            hasMatched={hasMatched}
            recommendationsCount={recommendations.length}
          />
        )}

        {/* Section Résultats du Matching (KPIs + Offres) */}
        {hasMatched && (
          <>
            {/* KPI Metrics Cards */}
            <KpiMetrics
              currentCandidate={currentCandidate}
              recommendations={recommendations}
              matchMeta={matchMeta}
            />

            {/* Barre de Recherche & Filtres Rapides */}
            <div className="p-3 rounded-2xl bg-zinc-950 border border-zinc-800/80 shadow-md flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3">
              {/* Recherche textuelle */}
              <div className="relative flex-1">
                <Search className="w-4 h-4 text-zinc-500 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => onSearchChange(e.target.value)}
                  placeholder="Rechercher par poste, entreprise, compétences (ex: NLP, PyTorch, Paris)..."
                  className="w-full pl-9 pr-8 py-2 bg-zinc-900/80 text-xs text-white placeholder-zinc-500 rounded-xl border border-zinc-800 focus:outline-none focus:border-cyan-400 transition-colors font-medium"
                />
                {searchQuery && (
                  <button
                    onClick={() => onSearchChange("")}
                    className="absolute right-2.5 top-1/2 -translate-y-1/2 text-zinc-500 hover:text-white"
                  >
                    <X className="w-3.5 h-3.5" />
                  </button>
                )}
              </div>

              {/* Filtres de contrat */}
              <div className="flex items-center gap-1 bg-zinc-900 p-1 rounded-xl shrink-0 border border-zinc-800">
                {["Tous", "Alternance", "Stage", "CDI"].map((type) => (
                  <button
                    key={type}
                    onClick={() => onContractFilterChange(type)}
                    className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all cursor-pointer ${
                      contractFilter === type
                        ? "bg-white text-zinc-950 font-semibold shadow-sm"
                        : "text-zinc-400 hover:text-white"
                    }`}
                  >
                    {type}
                  </button>
                ))}

                {/* Toggle Favoris */}
                <button
                  onClick={() => setOnlyBookmarks(!onlyBookmarks)}
                  className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all cursor-pointer flex items-center gap-1.5 ${
                    onlyBookmarks
                      ? "bg-amber-500 text-zinc-950 font-semibold shadow-sm"
                      : "text-zinc-400 hover:text-white"
                  }`}
                >
                  <Bookmark className="w-3 h-3" />
                  <span>Favoris ({bookmarks.length})</span>
                </button>
              </div>
            </div>

            {/* Message d'erreur éventuel */}
            {error && (
              <div className="p-3.5 rounded-xl bg-red-950/30 border border-red-800/60 text-xs text-red-300 flex items-center gap-2">
                <AlertCircle className="w-4 h-4 shrink-0" />
                <span>{error}</span>
              </div>
            )}

            {/* État de chargement du matching */}
            {isMatchingLoading && (
              <div className="p-12 rounded-2xl bg-zinc-950 border border-zinc-800 flex flex-col items-center justify-center text-center gap-3">
                <Loader2 className="w-8 h-8 animate-spin text-cyan-400" />
                <div className="text-sm font-semibold text-white">Calcul du matching en cours...</div>
                <div className="text-xs text-zinc-400">Recherche vectorielle ChromaDB, filtres stricts de contrat et re-ranking...</div>
              </div>
            )}

            {/* Grille des Offres d'Emploi */}
            {!isMatchingLoading && filteredOffers.length > 0 && (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {filteredOffers.map((rec, index) => {
                  const isSelected = selectedOffer?.id === rec.id;
                  const isMarked = bookmarks.includes(rec.id);
                  return (
                    <div
                      key={rec.id || index}
                      onClick={() => onSelectOffer(rec)}
                      className={`cursor-pointer transition-all rounded-2xl overflow-hidden ${
                        isSelected ? "ring-2 ring-cyan-400 shadow-[0_0_15px_rgba(0,255,225,0.15)]" : ""
                      }`}
                    >
                      <JobCard
                        recommendation={rec}
                        candidate={currentCandidate}
                        index={index}
                        isSelected={isSelected}
                        isBookmarked={isMarked}
                        onToggleBookmark={() => onToggleBookmark(rec.id)}
                      />
                    </div>
                  );
                })}
              </div>
            )}

            {/* État vide si aucune offre ne correspond aux filtres */}
            {!isMatchingLoading && filteredOffers.length === 0 && (
              <div className="p-12 rounded-2xl bg-zinc-950 border border-zinc-800 flex flex-col items-center justify-center text-center gap-3">
                <div className="w-12 h-12 rounded-2xl bg-zinc-900 border border-zinc-800 flex items-center justify-center text-zinc-500 mb-1">
                  <Briefcase className="w-6 h-6" />
                </div>
                <h3 className="text-sm font-semibold text-white">Aucune opportunité trouvée</h3>
                <p className="text-xs text-zinc-400 max-w-sm">
                  Aucune offre ne correspond à vos filtres actuels.
                </p>
                <button
                  onClick={() => {
                    onSearchChange("");
                    onContractFilterChange("Tous");
                    setOnlyBookmarks(false);
                  }}
                  className="mt-2 px-4 py-2 rounded-xl bg-zinc-900 hover:bg-zinc-800 border border-zinc-800 text-xs font-medium text-white transition-colors cursor-pointer"
                >
                  Réinitialiser les filtres
                </button>
              </div>
            )}
          </>
        )}
      </main>
    </div>
  );
}

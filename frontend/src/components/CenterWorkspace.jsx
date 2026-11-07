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
  Briefcase
} from "lucide-react";
import KpiMetrics from "./KpiMetrics";
import DropZone3D from "./DropZone3D";
import JobCard from "./JobCard";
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
  selectedOffer,
  onSelectOffer,
  bookmarks = [],
  onToggleBookmark,
  currentUser
}) {
  const [showDropZone, setShowDropZone] = useState(false);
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
      {/* Top Action Bar (Inspiré de retouch center-workspace sticky header) */}
      <header className="sticky top-0 z-30 bg-black/90 backdrop-blur-md border-b border-zinc-800/80 px-6 py-3.5 flex items-center justify-between gap-4">
        {/* Breadcrumbs & Status */}
        <div className="flex items-center gap-2 text-xs truncate">
          <span className="text-zinc-500 font-medium">TalentMatch</span>
          <span className="text-zinc-700">/</span>
          <span className="text-zinc-400 font-medium">Workspace</span>
          <span className="text-zinc-700">/</span>
          <span className="text-white font-semibold truncate max-w-[200px]">
            {selectedOffer ? selectedOffer.poste : "Mes Opportunités"}
          </span>
        </div>

        {/* Action Buttons */}
        <div className="flex items-center gap-2.5">
          <button
            onClick={() => setShowDropZone(!showDropZone)}
            className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all cursor-pointer flex items-center gap-1.5 border ${
              showDropZone 
                ? "bg-cyan-500/10 border-cyan-500/30 text-cyan-300"
                : "bg-zinc-900 hover:bg-zinc-800 border-zinc-800 text-zinc-300 hover:text-white"
            }`}
          >
            <UploadCloud className="w-3.5 h-3.5 text-cyan-400" />
            <span>{showDropZone ? "Fermer l'import CV" : "Importer un nouveau CV"}</span>
          </button>
        </div>
      </header>

      {/* Main Workspace Body */}
      <main className="p-6 max-w-6xl w-full mx-auto space-y-6">
        {/* Banner de bienvenue personnalisée */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-xl sm:text-2xl font-medium tracking-tight text-white flex items-center gap-2">
              <span>Bonjour {currentUser?.name ? currentUser.name.split(" ")[0] : "à vous"}</span>
              <span className="text-xs px-2.5 py-0.5 rounded-full bg-cyan-500/10 border border-cyan-500/20 text-cyan-400 font-mono">
                {filteredOffers.length} opportunités sélectionnées
              </span>
            </h1>
            <p className="text-xs text-zinc-400 mt-1">
              Les offres sont classées automatiquement par adéquation technique et respect strict de vos critères de contrat.
            </p>
          </div>
        </div>

        {/* Collapsible DropZone */}
        {showDropZone && (
          <div className="p-4 rounded-2xl bg-zinc-950 border border-cyan-500/30 shadow-xl transition-all">
            <div className="flex items-center justify-between mb-3">
              <span className="text-xs font-semibold text-white flex items-center gap-1.5">
                <UploadCloud className="w-4 h-4 text-cyan-400" />
                <span>Import de CV au format PDF</span>
              </span>
              <button
                onClick={() => setShowDropZone(false)}
                className="text-zinc-500 hover:text-white p-1"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <DropZone3D
              onUploadFile={async (file) => {
                await onUploadFile(file);
                setShowDropZone(false);
                toast.success("CV importé et analysé avec succès !");
              }}
              isLoading={isLoading}
              loadingStep={loadingStep}
            />
          </div>
        )}

        {/* KPI Metrics Cards (DA Enrolment) */}
        <KpiMetrics
          currentCandidate={currentCandidate}
          recommendations={recommendations}
          matchMeta={matchMeta}
        />

        {/* Barre de Recherche & Filtres Rapides (Inspiré de retouch control bar) */}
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

          {/* Filtres de contrat en pilules */}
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

        {/* État de chargement */}
        {isLoading && (
          <div className="p-12 rounded-2xl bg-zinc-950 border border-zinc-800 flex flex-col items-center justify-center text-center gap-3">
            <Loader2 className="w-8 h-8 animate-spin text-cyan-400" />
            <div className="text-sm font-semibold text-white">Analyse en cours...</div>
            <div className="text-xs text-zinc-400">{loadingStep || "Recherche et classement des meilleures offres adaptées à votre profil..."}</div>
          </div>
        )}

        {/* Liste des Offres d'Emploi */}
        {!isLoading && filteredOffers.length > 0 && (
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

        {/* État vide si aucune offre ne correspond */}
        {!isLoading && filteredOffers.length === 0 && (
          <div className="p-12 rounded-2xl bg-zinc-950 border border-zinc-800 flex flex-col items-center justify-center text-center gap-3">
            <div className="w-12 h-12 rounded-2xl bg-zinc-900 border border-zinc-800 flex items-center justify-center text-zinc-500 mb-1">
              <Briefcase className="w-6 h-6" />
            </div>
            <h3 className="text-sm font-semibold text-white">Aucune opportunité trouvée</h3>
            <p className="text-xs text-zinc-400 max-w-sm">
              Aucune offre ne correspond à vos filtres actuels. Essayez de réinitialiser la recherche ou de sélectionner un autre type de contrat.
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
      </main>
    </div>
  );
}

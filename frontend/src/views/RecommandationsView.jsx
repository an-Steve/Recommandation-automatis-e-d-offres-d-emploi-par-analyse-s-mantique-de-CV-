import React, { useState, useEffect, useRef } from "react";
import { 
  FileText, Upload, Sparkles, MapPin, Building, Briefcase, 
  ChevronDown, ChevronUp, ExternalLink, Lightbulb, CheckCircle2, 
  AlertCircle, ArrowUpDown, Clock, Filter, Loader2
} from "lucide-react";
import { api } from "../services/api";
import { toast } from "sonner";

const CONTRACT_OPTIONS = ["CDI", "CDD", "Stage", "Alternance", "Freelance"];
const TOP_K_CHOICES = [3, 5, 10];
const DEGREE_LABEL = { 0: "Non détecté", 2: "Bac+2", 3: "Bac+3", 4: "Bac+4", 5: "Bac+5", 8: "Doctorat" };

const TIPS = [
  "Votre CV n'est pas conservé en entier : seul votre profil structuré est analysé.",
  "L'affinité mesure la proximité sémantique et documentaire entre votre CV et l'offre.",
  "Les compétences « À renforcer » sont les exigences clés de l'offre que votre CV ne mentionne pas.",
  "Le moteur analyse les missions, le diplôme requis et les années d'expérience cumulées."
];

export default function RecommandationsView({ onDemoSelect }) {
  const [file, setFile] = useState(null);
  const [contracts, setContracts] = useState([]);
  const [selectedRegions, setSelectedRegions] = useState([]);
  const [selectedSites, setSelectedSites] = useState([]);
  const [topK, setTopK] = useState(5);
  
  const [filterOptions, setFilterOptions] = useState({ sources: [], regions: [] });
  const [isLoading, setIsLoading] = useState(false);
  const [jobProgress, setJobProgress] = useState(0);
  const [jobStageLabel, setJobStageLabel] = useState("");
  const [currentTipIndex, setCurrentTipIndex] = useState(0);
  
  const [result, setResult] = useState(null);
  const [sortBy, setSortBy] = useState("relevance"); // 'relevance' | 'recent'
  const [openAccordions, setOpenAccordions] = useState({});

  const fileInputRef = useRef(null);

  // Charger les options de filtres depuis l'API
  useEffect(() => {
    async function loadOptions() {
      try {
        const res = await api.getFilterOptions();
        if (res) {
          setFilterOptions({
            sources: res.sources || [
              { value: "wttj", label: "Welcome to the Jungle" },
              { value: "hellowork", label: "HelloWork" },
              { value: "indeed", label: "Indeed" },
              { value: "linkedin", label: "LinkedIn" }
            ],
            regions: res.regions || [{ value: "france", label: "France entière" }]
          });
        }
      } catch (e) {
        console.warn("Options de filtres par défaut utilisées.");
      }
    }
    loadOptions();
  }, []);

  // Rotation des conseils pendant le chargement
  useEffect(() => {
    let interval;
    if (isLoading) {
      interval = setInterval(() => {
        setCurrentTipIndex((prev) => (prev + 1) % TIPS.length);
      }, 4000);
    }
    return () => clearInterval(interval);
  }, [isLoading]);

  const toggleContract = (c) => {
    setContracts((prev) => prev.includes(c) ? prev.filter((x) => x !== c) : [...prev, c]);
  };

  const toggleSite = (s) => {
    setSelectedSites((prev) => prev.includes(s) ? prev.filter((x) => x !== s) : [...prev, s]);
  };

  const toggleAccordion = (id) => {
    setOpenAccordions((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      setFile(e.target.files[0]);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!file) {
      toast.error("Veuillez sélectionner votre CV (PDF ou DOCX).");
      return;
    }

    setIsLoading(true);
    setJobProgress(0.05);
    setJobStageLabel("Démarrage du graphe LangGraph...");

    try {
      // 1. Lancement du job asynchrone
      let jobRes;
      try {
        jobRes = await api.recommendAsync({
          file,
          contracts,
          top_k: topK,
          sources: selectedSites,
          regions: selectedRegions
        });
      } catch (err) {
        // Repli direct synchrone si async non supporté
        const syncRes = await api.recommendSync({
          file,
          contracts,
          top_k: topK,
          sources: selectedSites,
          regions: selectedRegions
        });
        setResult(syncRes);
        setIsLoading(false);
        toast.success("Recommandations calculées avec succès !");
        return;
      }

      if (jobRes && jobRes.job_id) {
        const jobId = jobRes.job_id;
        // Polling de l'avancement du graphe
        const pollInterval = setInterval(async () => {
          try {
            const jobStatus = await api.getRecommendJob(jobId);
            if (jobStatus.status === "running") {
              setJobProgress(jobStatus.progress || 0.2);
              setJobStageLabel(jobStatus.label || "Analyse en cours...");
            } else if (jobStatus.status === "done") {
              clearInterval(pollInterval);
              setJobProgress(1.0);
              setResult(jobStatus.result);
              setIsLoading(false);
              toast.success("Analyse terminée avec succès !");
            } else if (jobStatus.status === "error") {
              clearInterval(pollInterval);
              setIsLoading(false);
              toast.error(jobStatus.error || "Erreur lors du traitement.");
            }
          } catch (pollErr) {
            clearInterval(pollInterval);
            setIsLoading(false);
            toast.error("Erreur de suivi du traitement.");
          }
        }, 800);
      }
    } catch (err) {
      console.error(err);
      setIsLoading(false);
      toast.error("Échec de l'analyse du CV.");
    }
  };

  // Tri des offres
  const displayedOffers = React.useMemo(() => {
    if (!result || !result.recommendations) return [];
    const list = [...result.recommendations];
    if (sortBy === "recent") {
      return list.sort((a, b) => (b.date_posted || "").localeCompare(a.date_posted || ""));
    }
    return list.sort((a, b) => (b.final_score || 0) - (a.final_score || 0));
  }, [result, sortBy]);

  return (
    <div className="max-w-4xl mx-auto px-4 py-8 text-neutral-200">
      {/* En-tête */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold tracking-tight text-white mb-2 flex items-center gap-2">
          <span>Trouvez les offres qui vous ressemblent</span>
        </h1>
        <p className="text-neutral-400 text-base">
          Déposez votre CV. Nous le comparons au sens des offres collectées et nous vous disons pourquoi chacune vous correspond, ou non.
        </p>
      </div>

      {/* Formulaire de configuration & Upload */}
      <form onSubmit={handleSubmit} className="bg-neutral-900/60 border border-neutral-800 rounded-2xl p-6 mb-8 backdrop-blur-md shadow-xl">
        {/* Upload Dropzone */}
        <div className="mb-6">
          <label className="block text-sm font-semibold text-neutral-300 mb-2">
            Votre CV <span className="text-xs text-neutral-500 font-normal">(PDF ou DOCX, un seul fichier)</span>
          </label>
          <div 
            onClick={() => fileInputRef.current?.click()}
            className="border-2 border-dashed border-neutral-700 hover:border-neutral-500 transition-colors rounded-xl p-6 text-center cursor-pointer bg-neutral-950/40 group"
          >
            <input 
              type="file" 
              ref={fileInputRef} 
              onChange={handleFileChange} 
              accept=".pdf,.docx" 
              className="hidden" 
            />
            <div className="flex flex-col items-center justify-center gap-2">
              <div className="w-12 h-12 rounded-full bg-neutral-800 flex items-center justify-center text-neutral-400 group-hover:text-white transition-colors">
                <Upload className="w-5 h-5" />
              </div>
              {file ? (
                <div>
                  <p className="text-sm font-medium text-emerald-400 flex items-center gap-1.5 justify-center">
                    <CheckCircle2 className="w-4 h-4" /> {file.name}
                  </p>
                  <p className="text-xs text-neutral-500 mt-0.5">{(file.size / 1024).toFixed(0)} Ko • Cliquez pour remplacer</p>
                </div>
              ) : (
                <div>
                  <p className="text-sm font-medium text-neutral-300">Glissez-déposez votre CV ici, ou <span className="text-indigo-400 underline underline-offset-2">parcourez</span></p>
                  <p className="text-xs text-neutral-500 mt-1">Formats acceptés : PDF, DOCX</p>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Filtres : Contrats */}
        <div className="mb-6">
          <label className="block text-sm font-medium text-neutral-300 mb-2">
            Contrats souhaités <span className="text-xs text-neutral-500 font-normal">(Laissez vide pour ne pas filtrer)</span>
          </label>
          <div className="flex flex-wrap gap-2">
            {CONTRACT_OPTIONS.map((c) => {
              const active = contracts.includes(c);
              return (
                <button
                  type="button"
                  key={c}
                  onClick={() => toggleContract(c)}
                  className={`px-3 py-1.5 text-xs font-medium rounded-full transition-all border ${
                    active 
                      ? "bg-white text-neutral-900 border-white shadow-sm" 
                      : "bg-neutral-800/80 text-neutral-400 border-neutral-700/60 hover:border-neutral-600 hover:text-neutral-200"
                  }`}
                >
                  {c}
                </button>
              );
            })}
          </div>
        </div>

        {/* Filtres : Lieux & Régions */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-6">
          <div>
            <label className="block text-sm font-medium text-neutral-300 mb-2">
              Lieu <span className="text-xs text-neutral-500 font-normal">(France entière ou région)</span>
            </label>
            <select
              value={selectedRegions[0] || ""}
              onChange={(e) => setSelectedRegions(e.target.value ? [e.target.value] : [])}
              className="w-full bg-neutral-950/70 border border-neutral-700 rounded-xl px-3.5 py-2.5 text-xs text-neutral-200 focus:outline-none focus:border-neutral-500"
            >
              <option value="">Partout (France et étranger)</option>
              {filterOptions.regions.map((r) => (
                <option key={r.value} value={r.value}>
                  {r.label} {r.count ? `(${r.count})` : ""}
                </option>
              ))}
            </select>
          </div>

          {/* Nombre d'offres (Top-K) */}
          <div>
            <label className="block text-sm font-medium text-neutral-300 mb-2">
              Nombre d'offres recommandées
            </label>
            <div className="flex bg-neutral-950/70 p-1 border border-neutral-700 rounded-xl">
              {TOP_K_CHOICES.map((k) => (
                <button
                  type="button"
                  key={k}
                  onClick={() => setTopK(k)}
                  className={`flex-1 py-1.5 text-xs font-semibold rounded-lg transition-all ${
                    topK === k ? "bg-neutral-800 text-white shadow" : "text-neutral-400 hover:text-neutral-200"
                  }`}
                >
                  {k} offres
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Filtres : Sites sources */}
        <div className="mb-6">
          <label className="block text-sm font-medium text-neutral-300 mb-2">
            Sites sources <span className="text-xs text-neutral-500 font-normal">(Laissez vide pour tous les sites)</span>
          </label>
          <div className="flex flex-wrap gap-2">
            {filterOptions.sources.map((s) => {
              const active = selectedSites.includes(s.value);
              return (
                <button
                  type="button"
                  key={s.value}
                  onClick={() => toggleSite(s.value)}
                  className={`px-3 py-1.5 text-xs font-medium rounded-full transition-all border ${
                    active 
                      ? "bg-neutral-200 text-neutral-900 border-neutral-200 font-semibold" 
                      : "bg-neutral-800/80 text-neutral-400 border-neutral-700/60 hover:text-neutral-200"
                  }`}
                >
                  {s.label} {s.count ? `· ${s.count}` : ""}
                </button>
              );
            })}
          </div>
        </div>

        {/* Bouton de soumission */}
        <div className="flex items-center justify-between pt-2">
          <div className="text-xs text-neutral-500">
            {file ? `Prêt pour l'analyse` : `Sélectionnez un CV pour démarrer`}
          </div>
          <button
            type="submit"
            disabled={isLoading || !file}
            className="px-6 py-2.5 rounded-xl text-xs font-semibold bg-white text-neutral-900 hover:bg-neutral-200 transition-all shadow-md hover:shadow-lg disabled:opacity-40 disabled:cursor-not-allowed flex items-center gap-2"
          >
            {isLoading ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin text-neutral-900" />
                <span>Analyse en cours...</span>
              </>
            ) : (
              <>
                <Sparkles className="w-4 h-4 text-neutral-900" />
                <span>Analyser mon CV</span>
              </>
            )}
          </button>
        </div>
      </form>

      {/* Barre de progression asynchrone LangGraph */}
      {isLoading && (
        <div className="bg-neutral-900/80 border border-neutral-800 rounded-2xl p-6 mb-8 backdrop-blur-md animate-fadeIn">
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2.5">
              <div className="w-2.5 h-2.5 rounded-full bg-emerald-400 animate-pulse" />
              <span className="text-sm font-semibold text-white">{jobStageLabel}</span>
            </div>
            <span className="text-xs font-mono text-neutral-400">{(jobProgress * 100).toFixed(0)}%</span>
          </div>

          <div className="w-full bg-neutral-800 h-2 rounded-full overflow-hidden mb-4">
            <div 
              className="bg-emerald-400 h-full transition-all duration-300 ease-out" 
              style={{ width: `${Math.min(100, Math.max(5, jobProgress * 100))}%` }} 
            />
          </div>

          <div className="bg-neutral-950/60 border border-neutral-800/80 rounded-xl p-3 flex items-start gap-2.5 text-xs text-neutral-400">
            <Lightbulb className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
            <p className="italic">{TIPS[currentTipIndex]}</p>
          </div>
        </div>
      )}

      {/* Résultats de Recommandations */}
      {result && (
        <div className="space-y-6 animate-fadeIn">
          {/* Encadré Profil tel que compris */}
          {result.profile && (
            <div className="bg-neutral-900/70 border border-neutral-800 rounded-2xl p-6">
              <h3 className="text-sm font-semibold text-neutral-300 mb-4 uppercase tracking-wider text-xs">
                Votre profil tel que nous l'avons compris
              </h3>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-4">
                <div className="bg-neutral-950/60 p-3.5 rounded-xl border border-neutral-800/60">
                  <span className="text-[11px] text-neutral-500 block">Poste visé</span>
                  <span className="text-sm font-bold text-white truncate block">
                    {result.profile.target_role || result.profile.poste_cible || "Non précisé"}
                  </span>
                </div>
                <div className="bg-neutral-950/60 p-3.5 rounded-xl border border-neutral-800/60">
                  <span className="text-[11px] text-neutral-500 block">Niveau d'études</span>
                  <span className="text-sm font-bold text-white block">
                    {DEGREE_LABEL[result.profile.parcours_academique || result.profile.niveau_etude_max || 0]}
                  </span>
                </div>
                <div className="bg-neutral-950/60 p-3.5 rounded-xl border border-neutral-800/60">
                  <span className="text-[11px] text-neutral-500 block">Expérience</span>
                  <span className="text-sm font-bold text-white block">
                    {result.profile.total_experience_years || result.profile.annees_experience_totale 
                      ? `${result.profile.total_experience_years || result.profile.annees_experience_totale} an(s)` 
                      : "Non précisée"}
                  </span>
                </div>
              </div>

              {/* Compétences détectées */}
              {(result.profile.competences || result.profile.competences_totales || []).length > 0 && (
                <div className="mb-3">
                  <span className="text-[11px] text-neutral-500 block mb-1.5">Compétences extraites</span>
                  <div className="flex flex-wrap gap-1.5">
                    {(result.profile.competences || result.profile.competences_totales || []).map((skill, idx) => (
                      <span key={idx} className="px-2.5 py-1 text-[11px] rounded-lg bg-neutral-800 text-neutral-300 border border-neutral-700/60">
                        {skill}
                      </span>
                    ))}
                  </div>
                </div>
              )}
              <p className="text-[11px] text-neutral-500 italic mt-2">
                Si une information est inexacte, vérifiez la lisibilité de votre CV : l'analyse repose strictement sur son texte.
              </p>
            </div>
          )}

          {/* En-tête de la liste des offres & tri */}
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pt-4 border-t border-neutral-800">
            <div>
              <h2 className="text-xl font-bold text-white">
                {displayedOffers.length} offre{displayedOffers.length > 1 ? "s" : ""} pour vous
              </h2>
              <p className="text-xs text-neutral-500 mt-0.5">
                L'affinité compare le sens de votre CV et celui de l'offre. Ce n'est pas une probabilité d'embauche.
              </p>
            </div>

            <div className="flex items-center gap-1.5 bg-neutral-900 border border-neutral-800 p-1 rounded-xl text-xs">
              <span className="text-neutral-500 px-2 flex items-center gap-1">
                <ArrowUpDown className="w-3.5 h-3.5" /> Trier :
              </span>
              <button
                type="button"
                onClick={() => setSortBy("relevance")}
                className={`px-2.5 py-1 rounded-lg font-medium transition-all ${
                  sortBy === "relevance" ? "bg-white text-neutral-900 shadow-sm" : "text-neutral-400 hover:text-white"
                }`}
              >
                Pertinence
              </button>
              <button
                type="button"
                onClick={() => setSortBy("recent")}
                className={`px-2.5 py-1 rounded-lg font-medium transition-all ${
                  sortBy === "recent" ? "bg-white text-neutral-900 shadow-sm" : "text-neutral-400 hover:text-white"
                }`}
              >
                Plus récentes
              </button>
            </div>
          </div>

          {/* Liste des Cartes d'offres */}
          <div className="space-y-4">
            {displayedOffers.map((item, index) => {
              const offer = item.metadata || item;
              const evalData = item.evaluation || item;
              const score = evalData.final_score ?? evalData.score ?? 0;
              const isOpen = openAccordions[index];

              return (
                <div 
                  key={index} 
                  className="bg-neutral-900/60 border border-neutral-800 hover:border-neutral-700/80 rounded-2xl p-6 transition-all backdrop-blur-sm"
                >
                  <div className="flex items-start justify-between gap-4 mb-4">
                    <div>
                      <h4 className="text-base font-semibold text-white mb-1">
                        {index + 1}. {offer.poste || "Poste non précisé"}
                      </h4>
                      <div className="flex flex-wrap items-center gap-2 text-xs text-neutral-400">
                        {offer.company && (
                          <span className="flex items-center gap-1">
                            <Building className="w-3.5 h-3.5 text-neutral-500" />
                            {offer.company}
                          </span>
                        )}
                        {offer.location && (
                          <span className="flex items-center gap-1">
                            <MapPin className="w-3.5 h-3.5 text-neutral-500" />
                            {offer.location}
                          </span>
                        )}
                        {offer.type_de_contrat && (
                          <span className="flex items-center gap-1">
                            <Briefcase className="w-3.5 h-3.5 text-neutral-500" />
                            {offer.type_de_contrat}
                          </span>
                        )}
                        {offer.date_posted && (
                          <span className="text-neutral-500">
                            • Publiée le {new Date(offer.date_posted).toLocaleDateString("fr-FR")}
                          </span>
                        )}
                      </div>
                    </div>

                    {/* Badge Affinité */}
                    <div className="text-right shrink-0 bg-neutral-950/80 border border-neutral-800 rounded-xl px-3 py-1.5">
                      <span className="text-[10px] text-neutral-500 uppercase tracking-wider block">Affinité</span>
                      <span className="text-lg font-bold text-white">
                        {score} <span className="text-xs text-neutral-500 font-normal">/100</span>
                      </span>
                    </div>
                  </div>

                  {/* Badges Vous avez / À renforcer */}
                  <div className="space-y-2 mb-4">
                    {evalData.matched_skills && evalData.matched_skills.length > 0 && (
                      <div className="flex items-center gap-2 flex-wrap">
                        <span className="text-xs font-semibold text-emerald-400 shrink-0">Vous avez :</span>
                        {evalData.matched_skills.map((s, idx) => (
                          <span key={idx} className="px-2 py-0.5 text-[11px] rounded-md bg-emerald-950/50 text-emerald-300 border border-emerald-800/40">
                            {s}
                          </span>
                        ))}
                      </div>
                    )}
                    {evalData.missing_skills && evalData.missing_skills.length > 0 && (
                      <div className="flex items-center gap-2 flex-wrap">
                        <span className="text-xs font-semibold text-amber-400 shrink-0">À renforcer :</span>
                        {evalData.missing_skills.map((s, idx) => (
                          <span key={idx} className="px-2 py-0.5 text-[11px] rounded-md bg-amber-950/50 text-amber-300 border border-amber-800/40">
                            {s}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>

                  {/* Accordéon Déroulant "Pourquoi cette offre" */}
                  <div className="border-t border-neutral-800/80 pt-3">
                    <button
                      type="button"
                      onClick={() => toggleAccordion(index)}
                      className="w-full flex items-center justify-between text-xs font-medium text-neutral-400 hover:text-white transition-colors"
                    >
                      <span>Pourquoi cette offre</span>
                      {isOpen ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                    </button>

                    {isOpen && (
                      <div className="mt-3 bg-neutral-950/60 rounded-xl p-4 border border-neutral-800/80 text-xs text-neutral-300 space-y-3 animate-fadeIn">
                        {evalData.justification && (
                          <p className="leading-relaxed">{evalData.justification}</p>
                        )}
                        {evalData.conseils_candidature && (
                          <div className="flex items-start gap-2 bg-neutral-900/60 p-2.5 rounded-lg border border-neutral-800">
                            <Lightbulb className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
                            <p className="text-neutral-200">
                              <span className="font-semibold text-amber-300">Conseil : </span>
                              {evalData.conseils_candidature}
                            </p>
                          </div>
                        )}
                        {evalData.scores && (
                          <div className="text-[11px] text-neutral-500 pt-1 border-t border-neutral-800/60">
                            Scores détaillés : Sémantique {evalData.scores.dense?.toFixed(2) ?? "—"} • Mots-clés {evalData.scores.bm25?.toFixed(2) ?? "—"} • Reranker {evalData.scores.reranker?.toFixed(2) ?? "—"}
                          </div>
                        )}
                      </div>
                    )}
                  </div>

                  {/* Lien externe vers l'annonce */}
                  {offer.source_url && (
                    <div className="mt-4 pt-3 border-t border-neutral-800/60 flex justify-end">
                      <a
                        href={offer.source_url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-neutral-800 hover:bg-neutral-700 text-neutral-200 hover:text-white transition-all"
                      >
                        <span>Voir l'offre</span>
                        <ExternalLink className="w-3.5 h-3.5" />
                      </a>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}

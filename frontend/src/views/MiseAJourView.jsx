import React, { useState, useEffect } from "react";
import { 
  RefreshCw, Globe, CheckCircle2, AlertTriangle, 
  Database, Sparkles, ArrowRight, Loader2, Info
} from "lucide-react";
import { api } from "../services/api";
import { toast } from "sonner";

const LIMIT_OPTIONS = [10, 20, 30, 50];
const ALL_SOURCES = ["wttj", "hellowork", "indeed", "linkedin"];
const SOURCE_LABELS = {
  wttj: "Welcome to the Jungle",
  hellowork: "HelloWork",
  indeed: "Indeed",
  linkedin: "LinkedIn"
};

const STAGES = [
  { threshold: 0.0, label: "Collecte en direct sur les sites d'emploi..." },
  { threshold: 0.5, label: "Déduplication multi-campus & sauvegarde SQL..." },
  { threshold: 0.7, label: "Extraction des compétences clés..." },
  { threshold: 0.9, label: "Vectorisation dense & indexation ChromaDB..." }
];

export default function MiseAJourView({ onNavigateToOffres }) {
  const [sectors, setSectors] = useState({});
  const [filterOptions, setFilterOptions] = useState({ regions: [] });

  // Champs de configuration du scraping
  const [selectedSector, setSelectedSector] = useState("it_data");
  const [queryPrecision, setQueryPrecision] = useState("");
  const [selectedSources, setSelectedSources] = useState(ALL_SOURCES);
  const [selectedRegions, setSelectedRegions] = useState([]);
  const [limitPerSource, setLimitPerSource] = useState(20);
  const [targetDate, setTargetDate] = useState("");

  const [isLoading, setIsLoading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [currentStageLabel, setCurrentStageLabel] = useState("");
  const [report, setReport] = useState(null);

  // Chargement des secteurs et options
  useEffect(() => {
    async function loadConfig() {
      try {
        const [secRes, filRes] = await Promise.allSettled([
          api.getSectors(),
          api.getFilterOptions()
        ]);
        if (secRes.status === "fulfilled" && secRes.value?.sectors) {
          const dict = {};
          Object.entries(secRes.value.sectors).forEach(([k, v]) => {
            dict[k] = v.label || k;
          });
          setSectors(dict);
        }
        if (filRes.status === "fulfilled" && filRes.value?.regions) {
          setFilterOptions({ regions: filRes.value.regions });
        }
      } catch (e) {
        console.warn("Erreur chargement secteurs scraping :", e);
      }
    }
    loadConfig();
  }, []);

  const toggleSource = (s) => {
    setSelectedSources((prev) => 
      prev.includes(s) ? prev.filter((x) => x !== s) : [...prev, s]
    );
  };

  const handleLaunchScrape = async (e) => {
    e.preventDefault();
    if (selectedSources.length === 0) {
      toast.error("Veuillez sélectionner au moins un site source.");
      return;
    }

    setIsLoading(true);
    setProgress(0.1);
    setCurrentStageLabel(STAGES[0].label);
    setReport(null);

    // Simulation de progression fluide pendant l'appel HTTP long
    const progressTimer = setInterval(() => {
      setProgress((prev) => {
        if (prev < 0.45) {
          setCurrentStageLabel(STAGES[0].label);
          return prev + 0.02;
        } else if (prev < 0.65) {
          setCurrentStageLabel(STAGES[1].label);
          return prev + 0.015;
        } else if (prev < 0.85) {
          setCurrentStageLabel(STAGES[2].label);
          return prev + 0.01;
        } else if (prev < 0.95) {
          setCurrentStageLabel(STAGES[3].label);
          return prev + 0.005;
        }
        return prev;
      });
    }, 1500);

    try {
      const data = await api.scrapeDaily({
        secteur: selectedSector,
        sources: selectedSources,
        limit_per_source: limitPerSource,
        query: queryPrecision.trim() || undefined,
        date: targetDate || undefined,
        regions: selectedRegions.length > 0 ? selectedRegions : undefined
      });

      clearInterval(progressTimer);
      setProgress(1.0);
      setCurrentStageLabel("Collecte et indexation terminées !");
      setReport(data);
      toast.success("Collecte des offres effectuée avec succès !");
    } catch (err) {
      clearInterval(progressTimer);
      console.error(err);
      toast.error("Échec de la collecte. Vérifiez la connexion ou les quotas.");
    } finally {
      setIsLoading(false);
    }
  };

  const stats = report?.statistiques_globales || report?.statistiques || {};

  return (
    <div className="max-w-4xl mx-auto px-4 py-8 text-neutral-200">
      {/* En-tête */}
      <div className="mb-6">
        <h1 className="text-3xl font-bold tracking-tight text-white mb-2 flex items-center gap-2">
          <span>Mettre à jour la base</span>
        </h1>
        <p className="text-neutral-400 text-sm">
          Collectez les offres récentes d'un domaine : elles sont ajoutées à la base, analysées puis indexées. Les offres déjà connues sont ignorées, vous pouvez donc relancer sans risque.
        </p>

        <div className="mt-4 bg-amber-950/30 border border-amber-800/40 rounded-xl p-3.5 flex items-start gap-3 text-xs text-amber-200/90">
          <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
          <p>
            La collecte dure de 2 à 10 minutes selon le nombre de sites. Gardez cette page ouverte. Pendant ce temps, le serveur traite les requêtes d'extraction et de vectorisation.
          </p>
        </div>
      </div>

      {/* Formulaire de Scraping */}
      <form onSubmit={handleLaunchScrape} className="bg-neutral-900/60 border border-neutral-800 rounded-2xl p-6 mb-8 backdrop-blur-md">
        {/* Domaine */}
        <div className="mb-5">
          <label className="block text-xs font-semibold text-neutral-300 mb-1.5">Domaine cible</label>
          <select
            value={selectedSector}
            onChange={(e) => setSelectedSector(e.target.value)}
            className="w-full bg-neutral-950/70 border border-neutral-700 rounded-xl px-3.5 py-2.5 text-xs text-neutral-200 focus:outline-none focus:border-neutral-500"
          >
            <option value="all">Tous les domaines (très long)</option>
            {Object.entries(sectors).map(([k, label]) => (
              <option key={k} value={k}>{label}</option>
            ))}
          </select>
        </div>

        {/* Précision / Mots-clés */}
        <div className="mb-5">
          <label className="block text-xs font-semibold text-neutral-300 mb-1.5">
            Précision <span className="font-normal text-neutral-500">(Facultatif — ex: data scientist NLP)</span>
          </label>
          <input
            type="text"
            value={queryPrecision}
            onChange={(e) => setQueryPrecision(e.target.value)}
            placeholder="ex. data engineer, architecte cloud, infirmière..."
            className="w-full bg-neutral-950/70 border border-neutral-700 rounded-xl px-3.5 py-2 text-xs text-neutral-200 placeholder:text-neutral-500 focus:outline-none focus:border-neutral-500"
          />
        </div>

        {/* Sites sources */}
        <div className="mb-5">
          <label className="block text-xs font-semibold text-neutral-300 mb-1.5">Sites à collecter</label>
          <div className="flex flex-wrap gap-2">
            {ALL_SOURCES.map((s) => {
              const active = selectedSources.includes(s);
              return (
                <button
                  type="button"
                  key={s}
                  onClick={() => toggleSource(s)}
                  className={`px-3.5 py-1.5 text-xs font-medium rounded-full border transition-all ${
                    active 
                      ? "bg-white text-neutral-900 border-white shadow-sm font-semibold" 
                      : "bg-neutral-800/80 text-neutral-400 border-neutral-700/60 hover:text-white"
                  }`}
                >
                  {SOURCE_LABELS[s]}
                </button>
              );
            })}
          </div>
        </div>

        {/* Lieux & Offres par site */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-5">
          <div>
            <label className="block text-xs font-semibold text-neutral-300 mb-1.5">
              Lieux <span className="font-normal text-neutral-500">(Facultatif)</span>
            </label>
            <select
              value={selectedRegions[0] || ""}
              onChange={(e) => setSelectedRegions(e.target.value ? [e.target.value] : [])}
              className="w-full bg-neutral-950/70 border border-neutral-700 rounded-xl px-3.5 py-2 text-xs text-neutral-200 focus:outline-none focus:border-neutral-500"
            >
              <option value="">France entière</option>
              {filterOptions.regions.map((r) => (
                <option key={r.value} value={r.value}>{r.label}</option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-neutral-300 mb-1.5">Offres par site</label>
            <div className="flex bg-neutral-950/70 p-1 border border-neutral-700 rounded-xl">
              {LIMIT_OPTIONS.map((lim) => (
                <button
                  type="button"
                  key={lim}
                  onClick={() => setLimitPerSource(lim)}
                  className={`flex-1 py-1.5 text-xs font-semibold rounded-lg transition-all ${
                    limitPerSource === lim ? "bg-neutral-800 text-white shadow" : "text-neutral-400 hover:text-neutral-200"
                  }`}
                >
                  {lim}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Date visée */}
        <div className="mb-6">
          <label className="block text-xs font-semibold text-neutral-300 mb-1.5">
            Date visée <span className="font-normal text-neutral-500">(Laissez vide pour les offres du jour)</span>
          </label>
          <input
            type="date"
            value={targetDate}
            onChange={(e) => setTargetDate(e.target.value)}
            className="w-full md:w-1/2 bg-neutral-950/70 border border-neutral-700 rounded-xl px-3.5 py-2 text-xs text-neutral-200 focus:outline-none focus:border-neutral-500"
          />
        </div>

        {/* Bouton de lancement */}
        <div className="flex justify-end pt-2 border-t border-neutral-800">
          <button
            type="submit"
            disabled={isLoading || selectedSources.length === 0}
            className="px-6 py-2.5 rounded-xl text-xs font-semibold bg-white text-neutral-900 hover:bg-neutral-200 transition-all shadow-md disabled:opacity-40 disabled:cursor-not-allowed flex items-center gap-2"
          >
            {isLoading ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin text-neutral-900" />
                <span>Collecte en cours...</span>
              </>
            ) : (
              <>
                <RefreshCw className="w-4 h-4 text-neutral-900" />
                <span>Lancer la collecte</span>
              </>
            )}
          </button>
        </div>
      </form>

      {/* Barre de Progression */}
      {isLoading && (
        <div className="bg-neutral-900/80 border border-neutral-800 rounded-2xl p-6 mb-8 backdrop-blur-md animate-fadeIn">
          <div className="flex items-center justify-between mb-3">
            <span className="text-sm font-semibold text-white flex items-center gap-2">
              <RefreshCw className="w-4 h-4 animate-spin text-indigo-400" />
              {currentStageLabel}
            </span>
            <span className="text-xs font-mono text-neutral-400">{(progress * 100).toFixed(0)}%</span>
          </div>

          <div className="w-full bg-neutral-800 h-2 rounded-full overflow-hidden mb-3">
            <div 
              className="bg-indigo-400 h-full transition-all duration-500 ease-out" 
              style={{ width: `${Math.min(100, Math.max(5, progress * 100))}%` }} 
            />
          </div>
          <p className="text-xs text-neutral-500 italic">
            Les offres déjà connues sont automatiquement ignorées pour éviter les doublons.
          </p>
        </div>
      )}

      {/* Rapport Statistique Final */}
      {report && (
        <div className="bg-neutral-900/70 border border-neutral-800 rounded-2xl p-6 animate-fadeIn space-y-6">
          <h3 className="text-base font-bold text-white flex items-center gap-2">
            <CheckCircle2 className="w-5 h-5 text-emerald-400" />
            Résultat de la collecte
          </h3>

          {/* 4 Compteurs Clés */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="bg-neutral-950/70 p-4 rounded-xl border border-neutral-800/80">
              <span className="text-[11px] text-neutral-500 block uppercase tracking-wider">Collectées</span>
              <span className="text-2xl font-bold text-white block mt-1">
                {stats.total_collecte_brute ?? 0}
              </span>
            </div>
            <div className="bg-neutral-950/70 p-4 rounded-xl border border-neutral-800/80">
              <span className="text-[11px] text-neutral-500 block uppercase tracking-wider">Nouvelles SQL</span>
              <span className="text-2xl font-bold text-emerald-400 block mt-1">
                {stats.nouvelles_offres_sql ?? 0}
              </span>
            </div>
            <div className="bg-neutral-950/70 p-4 rounded-xl border border-neutral-800/80">
              <span className="text-[11px] text-neutral-500 block uppercase tracking-wider">Doublons ignorés</span>
              <span className="text-2xl font-bold text-neutral-400 block mt-1">
                {stats.doublons_ignores ?? 0}
              </span>
            </div>
            <div className="bg-neutral-950/70 p-4 rounded-xl border border-neutral-800/80">
              <span className="text-[11px] text-neutral-500 block uppercase tracking-wider">Indexées ChromaDB</span>
              <span className="text-2xl font-bold text-indigo-400 block mt-1">
                {stats.vecteurs_indexes_chroma ?? 0}
              </span>
            </div>
          </div>

          {/* Bouton vers la page Offres */}
          <div className="pt-2 flex justify-end">
            <button
              type="button"
              onClick={onNavigateToOffres}
              className="px-5 py-2.5 rounded-xl text-xs font-semibold bg-neutral-800 hover:bg-neutral-700 text-white transition-all flex items-center gap-2"
            >
              <span>Voir les offres collectées</span>
              <ArrowRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

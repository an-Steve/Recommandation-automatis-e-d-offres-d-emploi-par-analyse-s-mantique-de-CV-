import React, { useState, useEffect } from "react";
import { 
  Briefcase, Search, Filter, MapPin, Building, Calendar, 
  ExternalLink, ChevronLeft, ChevronRight, Loader2, Sparkles 
} from "lucide-react";
import { api } from "../services/api";
import { toast } from "sonner";

const CONTRACT_OPTIONS = ["CDI", "CDD", "Stage", "Alternance", "Freelance"];
const SOURCE_LABELS = {
  wttj: "Welcome to the Jungle",
  hellowork: "HelloWork",
  indeed: "Indeed",
  linkedin: "LinkedIn",
  adzuna: "Adzuna"
};
const PAGE_SIZE = 20;

export default function OffresView() {
  const [jobs, setJobs] = useState([]);
  const [totalJobs, setTotalJobs] = useState(0);
  const [statsSources, setStatsSources] = useState({});
  const [sectors, setSectors] = useState({});
  const [filterOptions, setFilterOptions] = useState({ sources: [], regions: [] });

  // États des filtres
  const [selectedSector, setSelectedSector] = useState("all");
  const [selectedRegion, setSelectedRegion] = useState("all");
  const [selectedSites, setSelectedSites] = useState([]);
  const [selectedContracts, setSelectedContracts] = useState([]);
  const [semanticQuery, setSemanticQuery] = useState("");

  const [page, setPage] = useState(0);
  const [isLoading, setIsLoading] = useState(false);

  // Chargement des métadonnées (statuts, secteurs, filtres)
  useEffect(() => {
    async function loadMeta() {
      try {
        const [healthRes, sectorsRes, filtersRes] = await Promise.allSettled([
          api.getHealth(),
          api.getSectors(),
          api.getFilterOptions()
        ]);

        if (healthRes.status === "fulfilled" && healthRes.value?.database) {
          setTotalJobs(healthRes.value.database.total_offres_sql || 0);
          setStatsSources(healthRes.value.database.repartition_sources || {});
        }
        if (sectorsRes.status === "fulfilled" && sectorsRes.value?.sectors) {
          const dict = {};
          Object.entries(sectorsRes.value.sectors).forEach(([k, v]) => {
            dict[k] = v.label || k;
          });
          setSectors(dict);
        }
        if (filtersRes.status === "fulfilled" && filtersRes.value) {
          setFilterOptions({
            sources: filtersRes.value.sources || [],
            regions: filtersRes.value.regions || []
          });
        }
      } catch (err) {
        console.warn("Erreur chargement métadonnées :", err);
      }
    }
    loadMeta();
  }, []);

  // Chargement des offres (liste filtrée ou recherche vectorielle)
  const fetchJobs = async (targetPage = 0) => {
    setIsLoading(true);
    try {
      if (semanticQuery.trim()) {
        // Recherche sémantique vectorielle
        const res = await api.searchVectorJobs({
          query: semanticQuery.trim(),
          secteur: selectedSector !== "all" ? selectedSector : undefined,
          source: selectedSites.length === 1 ? selectedSites[0] : undefined,
          top_k: 100
        });
        const results = res.results || res || [];
        setJobs(results);
        setTotalJobs(results.length);
        setPage(0);
      } else {
        // Liste classique SQL avec pagination
        const params = {
          limit: PAGE_SIZE,
          offset: targetPage * PAGE_SIZE,
          secteur: selectedSector !== "all" ? selectedSector : undefined,
          source: selectedSites.length > 0 ? selectedSites.join(",") : undefined,
          contract: selectedContracts.length > 0 ? selectedContracts.join(",") : undefined,
          region: selectedRegion !== "all" ? selectedRegion : undefined
        };
        const data = await api.listJobs(params);
        if (data) {
          setJobs(data.jobs || []);
          setTotalJobs(data.total || 0);
          setPage(targetPage);
        }
      }
    } catch (err) {
      console.error(err);
      toast.error("Erreur lors de la récupération des offres.");
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchJobs(0);
  }, [selectedSector, selectedRegion, selectedSites, selectedContracts]);

  const handleFilterSubmit = (e) => {
    e.preventDefault();
    fetchJobs(0);
  };

  const toggleSite = (s) => {
    setSelectedSites((prev) => prev.includes(s) ? prev.filter((x) => x !== s) : [...prev, s]);
  };

  const toggleContract = (c) => {
    setSelectedContracts((prev) => prev.includes(c) ? prev.filter((x) => x !== c) : [...prev, c]);
  };

  const totalPages = Math.max(1, Math.ceil(totalJobs / PAGE_SIZE));

  return (
    <div className="max-w-6xl mx-auto px-4 py-8 text-neutral-200">
      {/* En-tête */}
      <div className="mb-6">
        <h1 className="text-3xl font-bold tracking-tight text-white mb-2">Les offres de la base</h1>
        <p className="text-neutral-400 text-sm">
          Toutes les offres collectées, avec leur lieu, leur site d'origine et leurs dates. Les plus récentes d'abord.
        </p>

        {/* Compteur global & répartition */}
        <div className="mt-3 flex flex-wrap items-center gap-2 text-xs text-neutral-500 bg-neutral-900/60 border border-neutral-800/80 px-4 py-2.5 rounded-xl">
          <span className="font-semibold text-white">{totalJobs} offres au total</span>
          <span>•</span>
          {Object.entries(statsSources).map(([src, count], idx) => (
            <span key={src} className="flex items-center gap-1">
              <span className="text-neutral-400">{SOURCE_LABELS[src] || src} :</span>
              <span className="font-medium text-neutral-200">{count}</span>
              {idx < Object.entries(statsSources).length - 1 && <span className="ml-1 text-neutral-600">·</span>}
            </span>
          ))}
        </div>
      </div>

      {/* Barre de Filtres */}
      <form onSubmit={handleFilterSubmit} className="bg-neutral-900/60 border border-neutral-800 rounded-2xl p-5 mb-6 backdrop-blur-md">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
          {/* Domaine */}
          <div>
            <label className="block text-xs font-semibold text-neutral-300 mb-1.5">Domaine d'activité</label>
            <select
              value={selectedSector}
              onChange={(e) => setSelectedSector(e.target.value)}
              className="w-full bg-neutral-950/70 border border-neutral-700 rounded-xl px-3 py-2 text-xs text-neutral-200 focus:outline-none focus:border-neutral-500"
            >
              <option value="all">Tous les domaines</option>
              {Object.entries(sectors).map(([k, label]) => (
                <option key={k} value={k}>{label}</option>
              ))}
            </select>
          </div>

          {/* Lieu */}
          <div>
            <label className="block text-xs font-semibold text-neutral-300 mb-1.5">Lieu</label>
            <select
              value={selectedRegion}
              onChange={(e) => setSelectedRegion(e.target.value)}
              className="w-full bg-neutral-950/70 border border-neutral-700 rounded-xl px-3 py-2 text-xs text-neutral-200 focus:outline-none focus:border-neutral-500"
            >
              <option value="all">Toute la France et l'étranger</option>
              {filterOptions.regions.map((r) => (
                <option key={r.value} value={r.value}>
                  {r.label} {r.count ? `(${r.count})` : ""}
                </option>
              ))}
            </select>
          </div>
        </div>

        {/* Sites */}
        <div className="mb-4">
          <label className="block text-xs font-semibold text-neutral-300 mb-1.5">
            Sites sources <span className="font-normal text-neutral-500">(Laissez vide pour tous)</span>
          </label>
          <div className="flex flex-wrap gap-1.5">
            {filterOptions.sources.map((s) => {
              const active = selectedSites.includes(s.value);
              return (
                <button
                  type="button"
                  key={s.value}
                  onClick={() => toggleSite(s.value)}
                  className={`px-3 py-1 text-xs rounded-full border transition-all ${
                    active 
                      ? "bg-white text-neutral-900 border-white font-semibold" 
                      : "bg-neutral-800/80 text-neutral-400 border-neutral-700/60 hover:text-white"
                  }`}
                >
                  {s.label} {s.count ? `· ${s.count}` : ""}
                </button>
              );
            })}
          </div>
        </div>

        {/* Contrats */}
        <div className="mb-4">
          <label className="block text-xs font-semibold text-neutral-300 mb-1.5">Type de contrat</label>
          <div className="flex flex-wrap gap-1.5">
            {CONTRACT_OPTIONS.map((c) => {
              const active = selectedContracts.includes(c);
              return (
                <button
                  type="button"
                  key={c}
                  onClick={() => toggleContract(c)}
                  className={`px-3 py-1 text-xs rounded-full border transition-all ${
                    active 
                      ? "bg-white text-neutral-900 border-white font-semibold" 
                      : "bg-neutral-800/80 text-neutral-400 border-neutral-700/60 hover:text-white"
                  }`}
                >
                  {c}
                </button>
              );
            })}
          </div>
        </div>

        {/* Recherche Sémantique par Sens */}
        <div className="flex flex-col sm:flex-row items-center gap-3 pt-2 border-t border-neutral-800">
          <div className="relative flex-1 w-full">
            <Search className="w-4 h-4 text-neutral-500 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={semanticQuery}
              onChange={(e) => setSemanticQuery(e.target.value)}
              placeholder="Rechercher par sens (ex: data scientist NLP, conducteur de travaux...)"
              className="w-full bg-neutral-950/70 border border-neutral-700 rounded-xl pl-9 pr-3 py-2 text-xs text-neutral-200 placeholder:text-neutral-500 focus:outline-none focus:border-neutral-500"
            />
          </div>
          <button
            type="submit"
            disabled={isLoading}
            className="w-full sm:w-auto px-5 py-2 rounded-xl text-xs font-semibold bg-neutral-200 hover:bg-white text-neutral-900 transition-all flex items-center justify-center gap-1.5 shrink-0"
          >
            {isLoading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Filter className="w-3.5 h-3.5" />}
            <span>Filtrer</span>
          </button>
        </div>
      </form>

      {/* Tableau des offres */}
      <div className="bg-neutral-900/60 border border-neutral-800 rounded-2xl overflow-hidden backdrop-blur-md">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="border-b border-neutral-800 bg-neutral-950/60 text-neutral-400 font-semibold uppercase tracking-wider text-[10px]">
                <th className="py-3 px-4">Poste</th>
                <th className="py-3 px-3">Entreprise</th>
                <th className="py-3 px-3">Lieu</th>
                <th className="py-3 px-2">Contrat</th>
                <th className="py-3 px-2">Site</th>
                <th className="py-3 px-3">Publiée le</th>
                <th className="py-3 px-2">Études</th>
                <th className="py-3 px-2">Expérience</th>
                <th className="py-3 px-4">Compétences</th>
                <th className="py-3 px-3 text-right">Annonce</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-neutral-800/60 text-neutral-300">
              {isLoading ? (
                <tr>
                  <td colSpan={10} className="py-12 text-center text-neutral-500">
                    <Loader2 className="w-6 h-6 animate-spin mx-auto mb-2 text-neutral-400" />
                    Chargement des offres...
                  </td>
                </tr>
              ) : jobs.length === 0 ? (
                <tr>
                  <td colSpan={10} className="py-12 text-center text-neutral-500">
                    Aucune offre ne correspond à ces critères.
                  </td>
                </tr>
              ) : (
                jobs.map((job, idx) => (
                  <tr key={job.id || idx} className="hover:bg-neutral-800/40 transition-colors">
                    <td className="py-3 px-4 font-medium text-white max-w-[220px] truncate" title={job.poste}>
                      {job.poste || "Poste non précisé"}
                    </td>
                    <td className="py-3 px-3 max-w-[130px] truncate text-neutral-400" title={job.company}>
                      {job.company || "—"}
                    </td>
                    <td className="py-3 px-3 max-w-[120px] truncate text-neutral-400" title={job.location}>
                      {job.location || "—"}
                    </td>
                    <td className="py-3 px-2 whitespace-nowrap">
                      {job.type_de_contrat ? (
                        <span className="px-2 py-0.5 rounded-md bg-neutral-800 text-[11px] text-neutral-300 border border-neutral-700/60">
                          {job.type_de_contrat}
                        </span>
                      ) : "—"}
                    </td>
                    <td className="py-3 px-2 whitespace-nowrap text-neutral-400">
                      {SOURCE_LABELS[job.source] || job.source || "—"}
                    </td>
                    <td className="py-3 px-3 whitespace-nowrap text-neutral-400 text-[11px]">
                      {job.date_posted ? new Date(job.date_posted).toLocaleDateString("fr-FR") : "—"}
                    </td>
                    <td className="py-3 px-2 whitespace-nowrap text-neutral-400">
                      {job.niveau_etude_min ? `Bac+${job.niveau_etude_min}` : "—"}
                    </td>
                    <td className="py-3 px-2 whitespace-nowrap text-neutral-400">
                      {job.min_experience_years ? `${job.min_experience_years} an(s)` : "—"}
                    </td>
                    <td className="py-3 px-4 max-w-[220px]">
                      <div className="flex flex-wrap gap-1 max-h-12 overflow-hidden">
                        {(job.competences_necessaires || []).slice(0, 3).map((c, i) => (
                          <span key={i} className="px-1.5 py-0.5 rounded bg-neutral-800 text-[10px] text-neutral-300 truncate max-w-[90px]">
                            {c}
                          </span>
                        ))}
                        {(job.competences_necessaires || []).length > 3 && (
                          <span className="text-[10px] text-neutral-500 self-center">
                            +{job.competences_necessaires.length - 3}
                          </span>
                        )}
                      </div>
                    </td>
                    <td className="py-3 px-3 text-right whitespace-nowrap">
                      {job.source_url ? (
                        <a
                          href={job.source_url}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 text-xs text-indigo-400 hover:text-indigo-300 font-medium"
                        >
                          Ouvrir <ExternalLink className="w-3 h-3" />
                        </a>
                      ) : (
                        <span className="text-neutral-600">—</span>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        {!semanticQuery && totalJobs > PAGE_SIZE && (
          <div className="flex items-center justify-between px-4 py-3 bg-neutral-950/40 border-t border-neutral-800 text-xs text-neutral-400">
            <div>
              Page <span className="font-semibold text-white">{page + 1}</span> sur <span className="font-semibold text-white">{totalPages}</span>
            </div>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => fetchJobs(page - 1)}
                disabled={page === 0 || isLoading}
                className="px-3 py-1.5 rounded-lg border border-neutral-800 bg-neutral-900 hover:bg-neutral-800 text-neutral-300 disabled:opacity-40 disabled:cursor-not-allowed flex items-center gap-1 transition-all"
              >
                <ChevronLeft className="w-3.5 h-3.5" /> Précédent
              </button>
              <button
                type="button"
                onClick={() => fetchJobs(page + 1)}
                disabled={page + 1 >= totalPages || isLoading}
                className="px-3 py-1.5 rounded-lg border border-neutral-800 bg-neutral-900 hover:bg-neutral-800 text-neutral-300 disabled:opacity-40 disabled:cursor-not-allowed flex items-center gap-1 transition-all"
              >
                Suivant <ChevronRight className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

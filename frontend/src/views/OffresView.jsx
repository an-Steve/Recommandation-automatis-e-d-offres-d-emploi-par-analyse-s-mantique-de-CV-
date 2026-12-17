import React, { useState, useEffect } from "react";
import { Filter, ExternalLink, ChevronLeft, ChevronRight, Search, X } from "lucide-react";
import { api } from "../services/api";
import CustomSelect from "../components/CustomSelect";

const SOURCE_LABEL = {
  wttj: "Welcome to the Jungle",
  hellowork: "HelloWork",
  indeed: "Indeed",
  linkedin: "LinkedIn",
  adzuna: "Adzuna"
};
const PAGE_SIZE = 25;
const ALL = "Tous";

export default function OffresView() {
  const [jobs, setJobs] = useState([]);
  const [totalJobs, setTotalJobs] = useState(0);
  const [totalBase, setTotalBase] = useState(0);
  const [sectors, setSectors] = useState({});
  const [filterOptions, setFilterOptions] = useState({ sources: [], contracts: [], regions: [] });

  // États du formulaire
  const [sectorChoice, setSectorChoice] = useState(ALL);
  const [placeChoice, setPlaceChoice] = useState([]);
  const [sourceChoice, setSourceChoice] = useState([]);
  const [contractChoice, setContractChoice] = useState([]);
  const [searchQuery, setSearchQuery] = useState("");
  const [keywordFilter, setKeywordFilter] = useState("");

  const filteredJobs = React.useMemo(() => {
    const q = keywordFilter.trim().toLowerCase();
    if (!q) return jobs;
    return jobs.filter(
      (j) =>
        (j.poste || "").toLowerCase().includes(q) ||
        (j.company || "").toLowerCase().includes(q) ||
        (j.location || "").toLowerCase().includes(q)
    );
  }, [jobs, keywordFilter]);

  const [page, setPage] = useState(0);
  const [isLoading, setIsLoading] = useState(false);

  useEffect(() => {
    async function loadMeta() {
      try {
        const [healthRes, secRes, filRes] = await Promise.allSettled([
          api.getHealth(),
          api.getSectors(),
          api.getFilterOptions()
        ]);

        if (healthRes.status === "fulfilled" && healthRes.value?.database) {
          setTotalJobs(healthRes.value.database.total_offres_sql || 0);
          setTotalBase(healthRes.value.database.total_offres_sql || 0);
        }
        if (secRes.status === "fulfilled" && secRes.value?.sectors) {
          const dict = {};
          Object.entries(secRes.value.sectors).forEach(([k, v]) => {
            dict[k] = v.label || k;
          });
          setSectors(dict);
        }
        if (filRes.status === "fulfilled" && filRes.value) {
          setFilterOptions({
            sources: filRes.value.sources || [],
            contracts: filRes.value.contracts || [],
            regions: filRes.value.regions || []
          });
        }
      } catch {
        // fallback
      }
    }
    loadMeta();
  }, []);

  const fetchJobs = async (targetPage = 0) => {
    setIsLoading(true);
    try {
      if (searchQuery.trim()) {
        const res = await api.searchVectorJobs({
          query: searchQuery.trim(),
          secteur: sectorChoice !== ALL ? sectorChoice : undefined,
          source: sourceChoice.length === 1 ? sourceChoice[0] : undefined,
          top_k: 100
        });
        const list = res.results || res || [];
        setJobs(list);
        setTotalJobs(list.length);
        setPage(0);
      } else {
        const params = {
          limit: PAGE_SIZE,
          offset: targetPage * PAGE_SIZE,
          secteur: sectorChoice !== ALL ? sectorChoice : undefined,
          source: sourceChoice.length > 0 ? sourceChoice.join(",") : undefined,
          contract: contractChoice.length > 0 ? contractChoice.join(",") : undefined,
          region: placeChoice.length > 0 ? placeChoice.join(",") : undefined
        };
        const data = await api.listJobs(params);
        if (data) {
          setJobs(data.jobs || []);
          setTotalJobs(data.total || 0);
          setPage(targetPage);
        }
      }
    } catch {
      // fallback
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchJobs(0);
  }, [sectorChoice, placeChoice, sourceChoice, contractChoice]);

  // Les nombres affichés à côté des lieux, sites et contrats sont recalculés à chaque changement de filtre
  useEffect(() => {
    let cancelled = false;
    api.getFilterOptions({
      secteur: sectorChoice !== ALL ? sectorChoice : undefined,
      source: sourceChoice.join(","),
      contract: contractChoice.join(","),
      region: placeChoice.join(",")
    })
      .then((res) => {
        if (cancelled || !res) return;
        setFilterOptions({
          sources: res.sources || [],
          contracts: res.contracts || [],
          regions: res.regions || []
        });
        if (typeof res.total_base === "number") setTotalBase(res.total_base);
      })
      .catch(() => {});
    return () => { cancelled = true; };
  }, [sectorChoice, placeChoice, sourceChoice, contractChoice]);

  const handleSubmit = (e) => {
    e.preventDefault();
    fetchJobs(0);
  };

  const toggleSource = (s) => {
    setSourceChoice((prev) => prev.includes(s) ? prev.filter((x) => x !== s) : [...prev, s]);
  };

  const toggleContract = (c) => {
    setContractChoice((prev) => prev.includes(c) ? prev.filter((x) => x !== c) : [...prev, c]);
  };

  const formatDate = (iso) => {
    if (!iso) return "—";
    try {
      const [year, month, day] = iso.slice(0, 10).split("-");
      return `${day}/${month}/${year}`;
    } catch {
      return "—";
    }
  };

  const degreeLabel = (val) => val ? `Bac+${val}` : "—";
  const yearsLabel = (val) => {
    const y = parseFloat(val || 0);
    return y ? `${y} an${y >= 2 ? "s" : ""}` : "—";
  };

  const totalPages = Math.max(1, Math.ceil(totalJobs / PAGE_SIZE));

  return (
    <div className="max-w-6xl mx-auto px-4 text-[#1A1A1A]">
      {/* En-tête */}
      <div className="mb-4">
        <h1 className="inline-block text-2xl font-bold tracking-tight text-[#1A1A1A] mb-1 font-serif border-b-2 border-[#1F6F54] pb-1">
          Les offres de la base
        </h1>
        <p className="text-[#555555] text-sm">
          Toutes les offres collectées, avec leur lieu, leur site d'origine et leurs dates. Les plus récentes d'abord.
        </p>

        {/* Compteur global */}
        <p className="text-xs text-[#777777] mt-1">
          {totalJobs} offre{totalJobs > 1 ? "s" : ""} correspondent aux filtres
          {totalBase ? ` sur ${totalBase} dans la base` : ""}
        </p>
      </div>

      {/* Formulaire des filtres */}
      <form onSubmit={handleSubmit} className="border border-[#E4E4E0] rounded-lg p-4 bg-white mb-6 space-y-4 shadow-sm">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold text-[#1A1A1A] mb-1">Domaine</label>
            <CustomSelect
              value={sectorChoice}
              onChange={setSectorChoice}
              buttonClassName="rounded-md px-2.5"
              options={[
                { value: ALL, label: "Tous" },
                ...Object.entries(sectors).map(([k, label]) => ({ value: k, label }))
              ]}
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-[#1A1A1A] mb-1">Lieu</label>
            <CustomSelect
              value={placeChoice[0] || ""}
              onChange={(val) => setPlaceChoice(val ? [val] : [])}
              buttonClassName="rounded-md px-2.5"
              options={[
                { value: "", label: "Toute la France et l'étranger" },
                ...filterOptions.regions
              ]}
            />
          </div>
        </div>

        {/* Sites */}
        <div>
          <div className="flex items-center justify-between mb-1">
            <label className="text-xs font-semibold text-[#1A1A1A]">Site</label>
            <span className="text-[11px] text-[#777777]">Aucun choix : tous les sites.</span>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {filterOptions.sources.map((s) => {
              const active = sourceChoice.includes(s.value);
              return (
                <button
                  type="button"
                  key={s.value}
                  onClick={() => toggleSource(s.value)}
                  className={`px-3 py-1 rounded-full text-xs transition-all border ${
                    active 
                      ? "bg-[#1F6F54] text-white border-[#1F6F54] font-medium" 
                      : "bg-[#F6F6F4] text-[#444444] border-[#E4E4E0] hover:border-[#CCCCCC]"
                  }`}
                >
                  {s.label} · {s.count ?? 0}
                </button>
              );
            })}
          </div>
        </div>

        {/* Contrats */}
        <div>
          <div className="flex items-center justify-between mb-1">
            <label className="text-xs font-semibold text-[#1A1A1A]">Contrat</label>
            <span className="text-[11px] text-[#777777]">Aucun choix : tous les contrats.</span>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {filterOptions.contracts.map((c) => {
              const active = contractChoice.includes(c.value);
              return (
                <button
                  type="button"
                  key={c.value}
                  onClick={() => toggleContract(c.value)}
                  className={`px-3 py-1 rounded-full text-xs transition-all border ${
                    active 
                      ? "bg-[#1F6F54] text-white border-[#1F6F54] font-medium" 
                      : "bg-[#F6F6F4] text-[#444444] border-[#E4E4E0] hover:border-[#CCCCCC]"
                  }`}
                >
                  {c.value} · {c.count ?? 0}
                </button>
              );
            })}
          </div>
        </div>

        {/* Recherche par sens */}
        <div>
          <label className="block text-xs font-semibold text-[#1A1A1A] mb-1">
            Rechercher par sens (facultatif)
          </label>
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="ex. data scientist NLP, conducteur de travaux…"
            className="w-full bg-[#F6F6F4] border border-[#E4E4E0] rounded-md px-3 py-1.5 text-xs text-[#1A1A1A] focus:outline-none focus:border-[#1F6F54]"
          />
          <p className="text-[11px] text-[#777777] mt-1">
            Ne garde que les offres proches de votre recherche. Ne porte que sur les offres déjà indexées.
          </p>
        </div>

        <div>
          <button
            type="submit"
            className="px-4 py-1.5 rounded-md text-xs font-medium bg-[#1F6F54] hover:bg-[#185943] text-white transition-colors flex items-center gap-1.5"
          >
            <Filter className="w-3.5 h-3.5" />
            <span>Filtrer</span>
          </button>
        </div>
      </form>

      {/* Tableau des offres (Streamlit dataframe style) */}
      <div className="border border-[#E4E4E0] rounded-lg overflow-hidden bg-white shadow-sm mb-4">
        <div className="p-3 border-b border-[#E4E4E0] flex flex-wrap items-center justify-between gap-3">
          <div className="text-xs font-semibold text-[#1A1A1A]">
            {keywordFilter.trim()
              ? `${filteredJobs.length} sur ${jobs.length} affichées (${totalJobs} au total)`
              : `${totalJobs} offre${totalJobs > 1 ? "s" : ""}`}
          </div>

          <div className="relative w-full sm:w-72">
            <Search className="w-3.5 h-3.5 text-[#777777] absolute left-2.5 top-1/2 -translate-y-1/2 pointer-events-none" />
            <input
              type="text"
              value={keywordFilter}
              onChange={(e) => setKeywordFilter(e.target.value)}
              placeholder="Filtrer par poste, entreprise ou lieu..."
              className="w-full bg-[#F6F6F4] border border-[#E4E4E0] rounded-md pl-8 pr-7 py-1.5 text-xs text-[#1A1A1A] focus:outline-none focus:border-[#1F6F54]"
            />
            {keywordFilter && (
              <button
                type="button"
                onClick={() => setKeywordFilter("")}
                title="Effacer la recherche"
                className="absolute right-2 top-1/2 -translate-y-1/2 text-[#777777] hover:text-[#1A1A1A] cursor-pointer"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            )}
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="bg-[#F6F6F4] border-b border-[#E4E4E0] text-[#555555] font-semibold">
                <th className="py-2.5 px-3">Poste</th>
                <th className="py-2.5 px-3">Entreprise</th>
                <th className="py-2.5 px-3">Lieu</th>
                <th className="py-2.5 px-2">Contrat</th>
                <th className="py-2.5 px-2">Site</th>
                <th className="py-2.5 px-2">Publiée le</th>
                <th className="py-2.5 px-2">Études</th>
                <th className="py-2.5 px-2">Expérience</th>
                <th className="py-2.5 px-3">Compétences</th>
                <th className="py-2.5 px-2 text-right">Annonce</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E4E4E0]">
              {isLoading ? (
                <tr>
                  <td colSpan={10} className="py-8 text-center text-xs text-[#777777]">
                    Chargement…
                  </td>
                </tr>
              ) : filteredJobs.length === 0 ? (
                <tr>
                  <td colSpan={10} className="py-8 text-center text-xs text-[#777777]">
                    Aucune offre ne correspond à ces filtres.
                  </td>
                </tr>
              ) : (
                filteredJobs.map((j, i) => (
                  <tr key={j.id || i} className="hover:bg-[#F6F6F4]/60 transition-colors">
                    <td className="py-2.5 px-3 font-medium text-[#1A1A1A] max-w-[200px] truncate" title={j.poste}>
                      {j.poste || "—"}
                    </td>
                    <td className="py-2.5 px-3 text-[#555555] max-w-[130px] truncate" title={j.company}>
                      {j.company || "—"}
                    </td>
                    <td className="py-2.5 px-3 text-[#555555] max-w-[120px] truncate" title={j.location}>
                      {j.location || "—"}
                    </td>
                    <td className="py-2.5 px-2 text-[#555555] whitespace-nowrap">
                      {j.type_de_contrat || "—"}
                    </td>
                    <td className="py-2.5 px-2 text-[#555555] whitespace-nowrap">
                      {SOURCE_LABEL[j.source] || j.source || "—"}
                    </td>
                    <td className="py-2.5 px-2 text-[#777777] whitespace-nowrap">
                      {formatDate(j.date_posted)}
                    </td>
                    <td className="py-2.5 px-2 text-[#555555] whitespace-nowrap">
                      {degreeLabel(j.niveau_etude_min)}
                    </td>
                    <td className="py-2.5 px-2 text-[#555555] whitespace-nowrap">
                      {yearsLabel(j.min_experience_years)}
                    </td>
                    <td className="py-2.5 px-3 text-[#555555] max-w-[180px]">
                      <div className="flex flex-wrap gap-1">
                        {(j.competences_necessaires || []).slice(0, 3).map((c, idx) => (
                          <span key={idx} className="px-1.5 py-0.5 rounded bg-[#F6F6F4] text-[10px] text-[#444444] border border-[#E4E4E0]">
                            {c}
                          </span>
                        ))}
                      </div>
                    </td>
                    <td className="py-2.5 px-2 text-right whitespace-nowrap">
                      {j.source_url ? (
                        <a
                          href={j.source_url}
                          target="_blank"
                          rel="noreferrer"
                          className="text-[#1F6F54] hover:underline font-medium inline-flex items-center gap-0.5"
                        >
                          Ouvrir <ExternalLink className="w-3 h-3" />
                        </a>
                      ) : "—"}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        {!searchQuery && totalJobs > PAGE_SIZE && (
          <div className="flex items-center justify-between p-3 border-t border-[#E4E4E0] bg-[#F6F6F4] text-xs text-[#555555]">
            <button
              type="button"
              onClick={() => fetchJobs(page - 1)}
              disabled={page === 0 || isLoading}
              className="px-3 py-1 rounded border border-[#E4E4E0] bg-white hover:bg-[#F6F6F4] disabled:opacity-40 flex items-center gap-1"
            >
              <ChevronLeft className="w-3.5 h-3.5" /> Précédent
            </button>

            <span>Page {page + 1} sur {totalPages}</span>

            <button
              type="button"
              onClick={() => fetchJobs(page + 1)}
              disabled={page + 1 >= totalPages || isLoading}
              className="px-3 py-1 rounded border border-[#E4E4E0] bg-white hover:bg-[#F6F6F4] disabled:opacity-40 flex items-center gap-1"
            >
              Suivant <ChevronRight className="w-3.5 h-3.5" />
            </button>
          </div>
        )}
      </div>
    </div>
  );
}

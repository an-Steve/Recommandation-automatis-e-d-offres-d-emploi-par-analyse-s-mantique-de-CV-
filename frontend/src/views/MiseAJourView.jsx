import React, { useState, useEffect } from "react";
import { RefreshCw, AlertTriangle, Lightbulb, ArrowRight, ListFilter, Clock } from "lucide-react";
import { api } from "../services/api";
import SiteLogo from "../components/SiteLogo";
import CustomSelect from "../components/CustomSelect";

const ALL = "all";
const LIMIT_CHOICES = [10, 20, 30, 50];
const SOURCES = ["wttj", "hellowork", "indeed", "linkedin"];
const SOURCE_LABEL = {
  wttj: "Welcome to the Jungle",
  hellowork: "HelloWork",
  indeed: "Indeed",
  linkedin: "LinkedIn"
};

const STAGES = [
  { threshold: 0.0, text: "Collecte sur les sites" },
  { threshold: 0.5, text: "Déduplication et sauvegarde" },
  { threshold: 0.7, text: "Extraction des compétences" },
  { threshold: 0.9, text: "Indexation" }
];

const TIPS = [
  "Vous pouvez relancer sans risque : les offres déjà connues sont ignorées.",
  "Certains sites bloquent parfois la collecte ; le rapport final le signalera.",
  "Les nouvelles offres apparaîtront en premier dans la page Offres."
];

export default function MiseAJourView({ onNavigateToOffres }) {
  const [sectors, setSectors] = useState({});
  const [filterOptions, setFilterOptions] = useState({ regions: [] });

  const [domain, setDomain] = useState("it_data");
  const [query, setQuery] = useState("");
  const [sources, setSources] = useState(SOURCES);
  const [selectedRegions, setSelectedRegions] = useState([]);
  const [limit, setLimit] = useState(20);
  const [day, setDay] = useState("");

  const [isLoading, setIsLoading] = useState(false);
  const [elapsed, setElapsed] = useState(0);
  const [currentStageText, setCurrentStageText] = useState("Collecte sur les sites");
  const [progressVal, setProgressVal] = useState(0);
  const [tipIndex, setTipIndex] = useState(0);

  const [report, setReport] = useState(null);
  const [errorMessage, setErrorMessage] = useState(null);

  useEffect(() => {
    async function loadData() {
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
        // fallback
      }
    }
    loadData();
  }, []);

  useEffect(() => {
    let timer;
    if (isLoading) {
      timer = setInterval(() => {
        setElapsed((s) => s + 1);
      }, 1000);
    } else {
      setElapsed(0);
    }
    return () => clearInterval(timer);
  }, [isLoading]);

  useEffect(() => {
    let tipTimer;
    if (isLoading) {
      tipTimer = setInterval(() => {
        setTipIndex((idx) => (idx + 1) % TIPS.length);
      }, 12000);
    }
    return () => clearInterval(tipTimer);
  }, [isLoading]);

  const toggleSource = (s) => {
    setSources((prev) => prev.includes(s) ? prev.filter((x) => x !== s) : [...prev, s]);
  };

  const handleLaunch = async (e) => {
    e.preventDefault();
    if (sources.length === 0) {
      setErrorMessage("Choisissez au moins un site.");
      return;
    }

    setErrorMessage(null);
    setIsLoading(true);
    setProgressVal(0.05);
    setCurrentStageText(STAGES[0].text);
    setReport(null);

    const typical_s = 48 * limit;
    const progressInterval = setInterval(() => {
      setElapsed((el) => {
        const p = Math.min(0.95, 1 - Math.exp(-el / typical_s));
        setProgressVal(p);
        const stage = [...STAGES].reverse().find((st) => el >= st.threshold * typical_s) || STAGES[0];
        setCurrentStageText(stage.text);
        return el;
      });
    }, 1000);

    try {
      const data = await api.scrapeDaily({
        secteur: domain,
        sources: sources,
        limit_per_source: limit,
        query: query.trim() || undefined,
        date: day || undefined,
        regions: selectedRegions.length > 0 ? selectedRegions : undefined
      });

      clearInterval(progressInterval);
      setProgressVal(1.0);
      setReport(data);
    } catch (err) {
      clearInterval(progressInterval);
      setErrorMessage("Erreur lors de la collecte. Veuillez vérifier le serveur.");
    } finally {
      setIsLoading(false);
    }
  };

  const formatClock = (seconds) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}:${secs < 10 ? "0" : ""}${secs}`;
  };

  const stats = report?.statistiques_globales || report?.statistiques || {};
  const perSource = stats.par_plateforme || {};

  return (
    <div className="max-w-3xl mx-auto px-4 text-[#1A1A1A]">
      {/* En-tête */}
      <div className="mb-5">
        <h1 className="inline-block text-2xl font-bold tracking-tight text-[#1A1A1A] mb-2 font-serif border-b-2 border-[#1F6F54] pb-1">
          Mettre à jour la base
        </h1>
        <p className="text-[#555555] text-sm leading-relaxed mb-4">
          Collectez les offres récentes d'un domaine : elles sont ajoutées à la base, analysées puis indexées. Les offres déjà connues sont ignorées, vous pouvez donc relancer sans risque.
        </p>

        {/* Avertissement style Streamlit st.warning */}
        <div className="p-3.5 rounded-lg bg-[#FFF8E6] border border-[#FFE8A3] text-[#7A5B00] text-xs flex items-start gap-2.5">
          <AlertTriangle className="w-4 h-4 text-[#C28C00] shrink-0 mt-0.5" />
          <p className="leading-relaxed">
            La collecte dure de 2 à 10 minutes. Gardez cette page ouverte. Pendant ce temps, le serveur est occupé et l'analyse d'un CV sera plus lente.
          </p>
        </div>
      </div>

      {errorMessage && (
        <div className="mb-4 p-3 rounded-lg bg-[#FDF4ED] border border-[#F4D6BF] text-[#B5651D] text-xs">
          {errorMessage}
        </div>
      )}

      {/* Formulaire de collecte */}
      <form onSubmit={handleLaunch} className="mb-8 space-y-4">
        {/* Domaine */}
        <div>
          <label className="block text-xs font-semibold text-[#1A1A1A] mb-1">Domaine</label>
          <CustomSelect
            value={domain}
            onChange={setDomain}
            options={[
              { value: ALL, label: "Tous les domaines (très long)" },
              ...Object.entries(sectors).map(([k, label]) => ({ value: k, label }))
            ]}
          />
        </div>

        {/* Précision */}
        <div>
          <label className="block text-xs font-semibold text-[#1A1A1A] mb-1">
            Précision (facultatif)
          </label>
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="ex. data scientist"
            className="w-full bg-[#F6F6F4] border border-[#E4E4E0] rounded-lg px-3 py-1.5 text-xs text-[#1A1A1A] focus:outline-none focus:border-[#1F6F54]"
          />
          <p className="text-[11px] text-[#777777] mt-1">
            Remplace le mot-clé du domaine. Les offres restent classées dans le domaine choisi.
          </p>
        </div>

        {/* Sites */}
        <div>
          <label className="block text-xs font-semibold text-[#1A1A1A] mb-1.5">Sites</label>
          <div className="flex flex-wrap gap-1.5">
            {SOURCES.map((s) => {
              const active = sources.includes(s);
              return (
                <button
                  type="button"
                  key={s}
                  onClick={() => toggleSource(s)}
                  className={`px-3 py-1 rounded-full text-xs transition-all border ${
                    active 
                      ? "bg-[#1F6F54] text-white border-[#1F6F54] font-medium" 
                      : "bg-[#F6F6F4] text-[#444444] border-[#E4E4E0] hover:border-[#CCCCCC]"
                  }`}
                >
                  {SOURCE_LABEL[s]}
                </button>
              );
            })}
          </div>
        </div>

        {/* Lieux */}
        <div>
          <label className="block text-xs font-semibold text-[#1A1A1A] mb-1">
            Lieux (facultatif)
          </label>
          <CustomSelect
            value={selectedRegions[0] || ""}
            onChange={(val) => setSelectedRegions(val ? [val] : [])}
            options={[
              { value: "", label: "France entière" },
              ...filterOptions.regions.map((r) => ({ value: r.value, label: r.label }))
            ]}
          />
          <p className="text-[11px] text-[#777777] mt-1">
            Une collecte est lancée par lieu : la durée est multipliée d'autant.
          </p>
        </div>

        {/* Offres par site & Date visée */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold text-[#1A1A1A] mb-1.5">
              Offres par site
            </label>
            <div className="flex bg-[#F6F6F4] border border-[#E4E4E0] rounded-lg p-0.5">
              {LIMIT_CHOICES.map((lim) => (
                <button
                  type="button"
                  key={lim}
                  onClick={() => setLimit(lim)}
                  className={`flex-1 py-1 text-xs rounded-md font-medium transition-all ${
                    limit === lim ? "bg-white text-[#1A1A1A] shadow-sm font-semibold" : "text-[#555555] hover:text-[#1A1A1A]"
                  }`}
                >
                  {lim}
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-[#1A1A1A] mb-1">
              Date visée (facultatif)
            </label>
            <input
              type="date"
              value={day}
              onChange={(e) => setDay(e.target.value)}
              className="w-full bg-[#F6F6F4] border border-[#E4E4E0] rounded-lg px-3 py-1.5 text-xs text-[#1A1A1A] focus:outline-none focus:border-[#1F6F54]"
            />
            <p className="text-[11px] text-[#777777] mt-1">
              Laissez vide pour les offres du jour.
            </p>
          </div>
        </div>

        {/* Bouton de soumission */}
        <div className="pt-2">
          <button
            type="submit"
            disabled={isLoading}
            className="w-full sm:w-auto px-5 py-2 rounded-lg text-xs font-medium bg-[#1F6F54] hover:bg-[#185943] text-white transition-colors flex items-center justify-center gap-1.5 shadow-sm disabled:opacity-50"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            <span>Lancer la collecte</span>
          </button>
        </div>
      </form>

      {/* Progression */}
      {isLoading && (
        <div className="border border-[#E4E4E0] rounded-lg p-5 mb-8 bg-white shadow-sm space-y-3">
          <div className="font-semibold text-sm text-[#1A1A1A]">Collecte en cours</div>

          <div className="w-full bg-[#E4E4E0] h-2 rounded-full overflow-hidden">
            <div 
              className="bg-[#1F6F54] h-full transition-all duration-300" 
              style={{ width: `${Math.min(100, Math.max(5, progressVal * 100))}%` }} 
            />
          </div>

          <div className="flex items-center justify-between gap-3 text-xs text-[#555555]">
            <span>{currentStageText}…</span>
            <span className="inline-flex items-center gap-1.5 rounded-full bg-[#1F6F54]/10 border border-[#1F6F54]/20 px-2.5 py-1 font-medium text-[#1F6F54] tabular-nums shrink-0">
              <Clock className="w-3.5 h-3.5 text-[#1F6F54]" />
              <span>{formatClock(elapsed)} écoulées</span>
            </span>
          </div>

          <div className="text-[11px] text-[#777777]">
            Durée habituelle : environ {Math.round(48 * limit / 60)} min. Ne quittez pas cette page.
          </div>

          <div className="pt-2 border-t border-[#E4E4E0] flex items-start gap-1.5 text-xs text-[#555555]">
            <Lightbulb className="w-4 h-4 text-[#B5651D] shrink-0 mt-0.5" />
            <span>{TIPS[tipIndex]}</span>
          </div>
        </div>
      )}

      {/* Rapport statistique */}
      {report && (
        <div className="border border-[#E4E4E0] rounded-lg p-5 bg-[#F6F6F4] space-y-4">
          <h5 className="font-semibold text-sm text-[#1A1A1A] font-serif">
            Résultat de la collecte
          </h5>

          {/* 4 Compteurs Streamlit */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div className="bg-white p-3 rounded-lg border border-[#E4E4E0]">
              <span className="text-[11px] text-[#777777] block">Collectées</span>
              <span className="text-xl font-bold text-[#1A1A1A] block mt-0.5">
                {stats.total_collecte_brute ?? 0}
              </span>
            </div>
            <div className="bg-white p-3 rounded-lg border border-[#E4E4E0]">
              <span className="text-[11px] text-[#777777] block">Nouvelles</span>
              <span className="text-xl font-bold text-[#1F6F54] block mt-0.5">
                {stats.nouvelles_offres_sql ?? 0}
              </span>
            </div>
            <div className="bg-white p-3 rounded-lg border border-[#E4E4E0]">
              <span className="text-[11px] text-[#777777] block">Doublons ignorés</span>
              <span className="text-xl font-bold text-[#777777] block mt-0.5">
                {stats.doublons_ignores ?? 0}
              </span>
            </div>
            <div className="bg-white p-3 rounded-lg border border-[#E4E4E0]">
              <span className="text-[11px] text-[#777777] block">Indexées</span>
              <span className="text-xl font-bold text-[#1A1A1A] block mt-0.5">
                {stats.vecteurs_indexes_chroma ?? 0}
              </span>
            </div>
          </div>

          {/* Tableau par site */}
          {Object.keys(perSource).length > 0 && (
            <div className="border border-[#E4E4E0] rounded-lg bg-white overflow-hidden text-xs">
              <table className="w-full text-left">
                <thead className="bg-[#F6F6F4] border-b border-[#E4E4E0] text-[#555555]">
                  <tr>
                    <th className="py-2 px-3">Site</th>
                    <th className="py-2 px-3 text-right">Offres collectées</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E4E4E0]">
                  {Object.entries(perSource).map(([s, n]) => (
                    <tr key={s}>
                      <td className="py-2 px-3">
                        <div className="flex items-center gap-2">
                          <SiteLogo site={s} />
                          <span>{SOURCE_LABEL[s] || s}</span>
                        </div>
                      </td>
                      <td className="py-2 px-3 text-right font-medium">{n}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {/* Bouton de lien vers la page Offres */}
          <div className="pt-2">
            <button
              type="button"
              onClick={onNavigateToOffres}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium border border-[#E4E4E0] hover:bg-white text-[#1A1A1A] transition-colors"
            >
              <ListFilter className="w-3.5 h-3.5 text-[#555555]" />
              <span>Voir les offres</span>
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

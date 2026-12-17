import React, { useState, useEffect, useRef } from "react";
import { 
  Upload, Search, ChevronDown, ChevronUp, ExternalLink, 
  Lightbulb, Check, AlertCircle, Mail, Copy, Download, X, Loader2
} from "lucide-react";
import { api } from "../services/api";
import { buildLetterPdf } from "../utils/letterPdf";

const CONTRACTS = ["CDI", "CDD", "Stage", "Alternance", "Freelance"];
const TOP_K_CHOICES = [3, 5, 10];
const DEGREE_LABEL = { 0: "non détecté", 2: "Bac+2", 3: "Bac+3", 4: "Bac+4", 5: "Bac+5", 8: "Doctorat" };

const TIPS = [
  "Votre CV n'est pas conservé en entier : seul votre profil est enregistré.",
  "L'affinité mesure la proximité de sens entre votre CV et l'offre, pas une chance d'embauche.",
  "Les compétences « à renforcer » sont celles de l'offre que votre CV ne mentionne pas.",
  "Vous pourrez trier les résultats par pertinence ou par date de publication."
];

export default function RecommandationsView() {
  const [file, setFile] = useState(null);
  const [isDragging, setIsDragging] = useState(false);
  const [contracts, setContracts] = useState([]);
  const [selectedRegions, setSelectedRegions] = useState([]);
  const [selectedSites, setSelectedSites] = useState([]);
  const [topK, setTopK] = useState(5);

  const [filterOptions, setFilterOptions] = useState({
    sources: [
      { value: "wttj", label: "Welcome to the Jungle" },
      { value: "hellowork", label: "HelloWork" },
      { value: "indeed", label: "Indeed" },
      { value: "linkedin", label: "LinkedIn" }
    ],
    regions: [{ value: "france", label: "France" }]
  });

  const [isLoading, setIsLoading] = useState(false);
  const [jobProgress, setJobProgress] = useState(0);
  const [jobStageLabel, setJobStageLabel] = useState("");
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const [tipIndex, setTipIndex] = useState(0);
  const [errorMessage, setErrorMessage] = useState(null);

  const [result, setResult] = useState(null);
  const [sortChoice, setSortChoice] = useState("Pertinence");
  const [openExpanders, setOpenExpanders] = useState({});

  // État pour la rédaction de lettre de motivation
  const [uploadedCvId, setUploadedCvId] = useState(null);
  const [letterModalOffer, setLetterModalOffer] = useState(null);
  const [letterTone, setLetterTone] = useState("formel");
  const [letterLang, setLetterLang] = useState("fr");
  const [letterExtra, setLetterExtra] = useState("");
  const [letterLoading, setLetterLoading] = useState(false);
  const [letterError, setLetterError] = useState(null);
  const [letterText, setLetterText] = useState("");
  const [letterCopied, setLetterCopied] = useState(false);

  const fileInputRef = useRef(null);
  const [deletingData, setDeletingData] = useState(false);
  const [dataDeleted, setDataDeleted] = useState(false);

  // Droit à l'effacement : supprime le dossier créé par l'analyse et, s'il existe, celui de la lettre
  const handleDeleteMyData = async () => {
    const ids = [result?.cv_user_id, uploadedCvId].filter(Boolean);
    if (ids.length === 0) return;
    if (!window.confirm("Supprimer définitivement votre profil, vos recommandations et vos lettres de nos serveurs ?")) return;
    setDeletingData(true);
    try {
      for (const id of [...new Set(ids)]) {
        try {
          await api.deleteMyData(id);
        } catch (err) {
          if (err?.response?.status !== 404) throw err; // 404 : déjà supprimé ou jamais enregistré
        }
      }
      setDataDeleted(true);
      setUploadedCvId(null);
    } catch {
      setErrorMessage("La suppression a échoué. Réessayez dans quelques instants.");
    } finally {
      setDeletingData(false);
    }
  };

  useEffect(() => {
    setUploadedCvId(null);
    setDataDeleted(false);
  }, [file]);

  // Les nombres d'offres à côté des lieux et des sites sont recalculés à chaque changement de contrat, de lieu ou de site
  useEffect(() => {
    let cancelled = false;
    async function loadFilters() {
      try {
        const res = await api.getFilterOptions({
          source: selectedSites.join(","),
          contract: contracts.join(","),
          region: selectedRegions.join(",")
        });
        if (res && !cancelled) {
          setFilterOptions({
            sources: res.sources || [],
            regions: res.regions || [{ value: "france", label: "France" }]
          });
        }
      } catch {
        // fallback silencieux
      }
    }
    loadFilters();
    return () => { cancelled = true; };
  }, [contracts, selectedRegions, selectedSites]);

  // Chronomètre et rotation des astuces
  useEffect(() => {
    let timer;
    if (isLoading) {
      timer = setInterval(() => {
        setElapsedSeconds((s) => s + 1);
      }, 1000);
    } else {
      setElapsedSeconds(0);
    }
    return () => clearInterval(timer);
  }, [isLoading]);

  useEffect(() => {
    let tipTimer;
    if (isLoading) {
      tipTimer = setInterval(() => {
        setTipIndex((idx) => (idx + 1) % TIPS.length);
      }, 6000);
    }
    return () => clearInterval(tipTimer);
  }, [isLoading]);

  const toggleContract = (c) => {
    setContracts((prev) => prev.includes(c) ? prev.filter((x) => x !== c) : [...prev, c]);
  };

  const toggleSite = (s) => {
    setSelectedSites((prev) => prev.includes(s) ? prev.filter((x) => x !== s) : [...prev, s]);
  };

  const toggleExpander = (idx) => {
    setOpenExpanders((prev) => ({ ...prev, [idx]: !prev[idx] }));
  };

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      setFile(e.target.files[0]);
      setErrorMessage(null);
    }
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (!isDragging) setIsDragging(true);
  };

  const handleDragLeave = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
    const dropped = e.dataTransfer?.files?.[0];
    if (!dropped) return;
    const lower = dropped.name.toLowerCase();
    if (!lower.endsWith(".pdf") && !lower.endsWith(".docx")) {
      setErrorMessage("Format non supporté. Déposez un fichier PDF ou DOCX.");
      return;
    }
    setFile(dropped);
    setErrorMessage(null);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!file) {
      setErrorMessage("Ajoutez d'abord votre CV.");
      return;
    }

    setErrorMessage(null);
    setIsLoading(true);
    setJobProgress(0.05);
    setJobStageLabel("Lecture de votre CV");

    try {
      let jobRes;
      try {
        jobRes = await api.recommendAsync({
          file,
          contracts,
          top_k: topK,
          sources: selectedSites,
          regions: selectedRegions
        });
      } catch {
        // Repli synchrone direct
        const syncRes = await api.recommendSync({
          file,
          contracts,
          top_k: topK,
          sources: selectedSites,
          regions: selectedRegions
        });
        setResult(syncRes);
        setIsLoading(false);
        return;
      }

      if (jobRes && jobRes.job_id) {
        const jobId = jobRes.job_id;
        const interval = setInterval(async () => {
          try {
            const job = await api.getRecommendJob(jobId);
            if (job.status === "running") {
              setJobProgress(job.progress || 0.2);
              setJobStageLabel(job.label || "Traitement");
            } else if (job.status === "done") {
              clearInterval(interval);
              setJobProgress(1.0);
              setResult(job.result);
              setIsLoading(false);
            } else if (job.status === "error") {
              clearInterval(interval);
              setIsLoading(false);
              setErrorMessage(job.error || "Échec du traitement du CV.");
            }
          } catch {
            clearInterval(interval);
            setIsLoading(false);
            setErrorMessage("Erreur de communication avec le serveur.");
          }
        }, 800);
      }
    } catch {
      setIsLoading(false);
      setErrorMessage("Échec du traitement du CV.");
    }
  };

  const formatClock = (seconds) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}:${secs < 10 ? "0" : ""}${secs}`;
  };

  const formatDate = (iso) => {
    if (!iso) return null;
    try {
      const [year, month, day] = iso.slice(0, 10).split("-");
      return `${day}/${month}/${year}`;
    } catch {
      return null;
    }
  };

  // Liste triée des offres
  const recommendations = React.useMemo(() => {
    if (!result || !result.recommendations) return [];
    const list = [...result.recommendations];
    if (sortChoice === "Plus récentes") {
      return list.sort((a, b) => {
        const dateA = a.date_posted || "";
        const dateB = b.date_posted || "";
        if (dateA !== dateB) return dateB.localeCompare(dateA);
        return (b.final_score || 0) - (a.final_score || 0);
      });
    }
    return list.sort((a, b) => (b.final_score || 0) - (a.final_score || 0));
  }, [result, sortChoice]);

  const profile = result?.profile;

  const openLetterModal = (offer, evalData) => {
    setLetterModalOffer({ offer, evalData });
    setLetterError(null);
    setLetterText("");
    setLetterCopied(false);
    setLetterExtra("");
  };

  const handleGenerateLetter = async () => {
    if (!letterModalOffer) return;
    setLetterLoading(true);
    setLetterError(null);
    setLetterCopied(false);

    try {
      let cvId = uploadedCvId;
      let fallbackCvText = null;

      if (!cvId && file) {
        try {
          const uploaded = await api.uploadCandidateCv(file);
          if (uploaded?.id) {
            cvId = uploaded.id;
            setUploadedCvId(uploaded.id);
          }
        } catch {
          // Si PostgreSQL est indisponible, on bascule sur le résumé du profil
          fallbackCvText = [
            profile?.full_name || profile?.nom || "",
            profile?.target_role || profile?.poste_cible || "",
            (profile?.competences || profile?.competences_totales || []).join(", "),
            profile?.raw_markdown || ""
          ].filter(Boolean).join("\n");
        }
      }

      const { offer, evalData } = letterModalOffer;
      const skills = [
        ...(evalData?.matched_skills || []),
        ...(evalData?.missing_skills || []),
      ];

      const payload = {
        cv_id: cvId || undefined,
        cv_text: !cvId ? (fallbackCvText || profile?.raw_markdown || "") : undefined,
        job_id: offer.offre_id || offer.id || undefined,
        job: {
          poste: offer.poste || "Poste proposé",
          company: offer.company || "Entreprise",
          location: offer.location || undefined,
          type_de_contrat: offer.type_de_contrat || undefined,
          description: offer.description || evalData?.justification || "",
          mission: offer.mission || "",
          competences: skills,
        },
        tone: letterTone,
        language: letterLang,
        extra_instructions: letterExtra.trim() || undefined,
      };

      const res = await api.generateCoverLetter(payload);
      setLetterText(res.letter || "");
    } catch (err) {
      setLetterError(err?.response?.data?.error || "Impossible de rédiger la lettre pour le moment.");
    } finally {
      setLetterLoading(false);
    }
  };

  const handleCopyLetter = async () => {
    if (!letterText) return;
    try {
      await navigator.clipboard.writeText(letterText);
      setLetterCopied(true);
      setTimeout(() => setLetterCopied(false), 2000);
    } catch {
      // ignore
    }
  };

  const saveLetterFile = (blob, extension) => {
    const poste = (letterModalOffer.offer.poste || "candidature")
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "_")
      .slice(0, 40);
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `lettre_motivation_${poste}.${extension}`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleDownloadLetter = () => {
    if (!letterText || !letterModalOffer) return;
    saveLetterFile(new Blob([letterText], { type: "text/plain;charset=utf-8" }), "txt");
  };

  const handleDownloadLetterPdf = () => {
    if (!letterText || !letterModalOffer) return;
    saveLetterFile(buildLetterPdf(letterText), "pdf");
  };

  return (
    <div className="max-w-3xl mx-auto px-4 text-[#1A1A1A]">
      {/* Titre & Description principale */}
      <div className="mb-6">
        <h1 className="text-2xl font-bold tracking-tight text-[#1A1A1A] mb-2 font-serif">
          Trouvez les offres qui vous ressemblent
        </h1>
        <p className="text-[#555555] text-sm leading-relaxed">
          Déposez votre CV. Nous le comparons au sens des offres collectées, et nous vous disons pourquoi chacune vous correspond, ou non.
        </p>
        <p className="text-[#777777] text-xs mt-2">
          Votre CV est analysé sur notre serveur, sans service d'IA externe, et ses données sont effacées sous 30 jours
          (ou immédiatement, à votre demande). Détails : « Confidentialité » en bas de page.
        </p>
      </div>

      {/* Message d'avertissement / erreur */}
      {errorMessage && (
        <div className="mb-6 p-3.5 rounded-lg bg-[#FDF4ED] border border-[#F4D6BF] text-[#B5651D] text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{errorMessage}</span>
        </div>
      )}

      {/* Formulaire de recherche */}
      <form onSubmit={handleSubmit} className="mb-8 space-y-5">
        {/* Champ Votre CV */}
        <div>
          <label className="block text-xs font-semibold text-[#1A1A1A] mb-1">
            Votre CV
          </label>
          <div 
            onClick={() => fileInputRef.current?.click()}
            onDragOver={handleDragOver}
            onDragEnter={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={handleDrop}
            className={`border transition-colors rounded-lg p-5 text-center cursor-pointer ${
              isDragging
                ? "border-[#1F6F54] bg-[#E8F4F0]"
                : "border-[#E4E4E0] hover:border-[#1F6F54] bg-[#F6F6F4]"
            }`}
          >
            <input 
              type="file" 
              ref={fileInputRef} 
              onChange={handleFileChange} 
              accept=".pdf,.docx" 
              className="hidden" 
            />
            <div className="flex flex-col items-center justify-center gap-1.5">
              <Upload className="w-5 h-5 text-[#555555]" />
              {file ? (
                <div className="text-xs">
                  <span className="font-semibold text-[#1F6F54]">{file.name}</span>
                  <span className="text-[#777777] ml-2">({(file.size / 1024).toFixed(0)} Ko)</span>
                </div>
              ) : (
                <div className="text-xs text-[#555555]">
                  <span className="underline font-medium text-[#1F6F54]">Choisissez un fichier</span> ou glissez-le ici
                  <p className="text-[11px] text-[#777777] mt-0.5">PDF ou DOCX, un seul fichier.</p>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Contrats souhaités */}
        <div>
          <div className="flex items-center justify-between mb-1.5">
            <label className="text-xs font-semibold text-[#1A1A1A]">Contrats souhaités</label>
            <span className="text-[11px] text-[#777777]">Laissez vide pour ne pas filtrer.</span>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {CONTRACTS.map((c) => {
              const active = contracts.includes(c);
              return (
                <button
                  type="button"
                  key={c}
                  onClick={() => toggleContract(c)}
                  className={`px-3 py-1 rounded-full text-xs transition-all border ${
                    active 
                      ? "bg-[#1F6F54] text-white border-[#1F6F54] font-medium" 
                      : "bg-[#F6F6F4] text-[#444444] border-[#E4E4E0] hover:border-[#CCCCCC]"
                  }`}
                >
                  {c}
                </button>
              );
            })}
          </div>
        </div>

        {/* Lieu & Nombre d'offres */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <div className="flex items-center justify-between mb-1.5">
              <label className="text-xs font-semibold text-[#1A1A1A]">Lieu</label>
              <span className="text-[11px] text-[#777777]">« France » regroupe tout.</span>
            </div>
            <select
              value={selectedRegions[0] || ""}
              onChange={(e) => setSelectedRegions(e.target.value ? [e.target.value] : [])}
              className="w-full bg-[#F6F6F4] border border-[#E4E4E0] rounded-lg px-3 py-1.5 text-xs text-[#1A1A1A] focus:outline-none focus:border-[#1F6F54]"
            >
              <option value="">Partout</option>
              {filterOptions.regions.map((r) => (
                <option key={r.value} value={r.value}>
                  {r.label} ({r.count ?? 0})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-[#1A1A1A] mb-1.5">
              Nombre d'offres
            </label>
            <div className="flex bg-[#F6F6F4] border border-[#E4E4E0] rounded-lg p-0.5">
              {TOP_K_CHOICES.map((k) => (
                <button
                  type="button"
                  key={k}
                  onClick={() => setTopK(k)}
                  className={`flex-1 py-1 text-xs rounded-md font-medium transition-all ${
                    topK === k ? "bg-white text-[#1A1A1A] shadow-sm font-semibold" : "text-[#555555] hover:text-[#1A1A1A]"
                  }`}
                >
                  {k}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Sites */}
        <div>
          <div className="flex items-center justify-between mb-1.5">
            <label className="text-xs font-semibold text-[#1A1A1A]">Sites</label>
            <span className="text-[11px] text-[#777777]">Laissez vide pour tous les sites.</span>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {filterOptions.sources.map((s) => {
              const active = selectedSites.includes(s.value);
              return (
                <button
                  type="button"
                  key={s.value}
                  onClick={() => toggleSite(s.value)}
                  className={`px-3 py-1 rounded-full text-xs transition-all border ${
                    active 
                      ? "bg-[#1F6F54] text-white border-[#1F6F54] font-medium" 
                      : "bg-[#F6F6F4] text-[#444444] border-[#E4E4E0] hover:border-[#CCCCCC]"
                  }`}
                >
                  {s.label}{typeof s.count === "number" ? ` · ${s.count}` : ""}
                </button>
              );
            })}
          </div>
        </div>

        {/* Bouton Analyser mon CV */}
        <div className="pt-2">
          <button
            type="submit"
            disabled={isLoading}
            className="w-full sm:w-auto px-5 py-2 rounded-lg text-xs font-medium bg-[#1F6F54] hover:bg-[#185943] text-white transition-colors flex items-center justify-center gap-1.5 shadow-sm disabled:opacity-50"
          >
            <Search className="w-3.5 h-3.5" />
            <span>Analyser mon CV</span>
          </button>
        </div>
      </form>

      {/* Bloc de progression en direct */}
      {isLoading && (
        <div className="border border-[#E4E4E0] rounded-lg p-5 mb-8 bg-white shadow-sm space-y-3">
          <div className="font-semibold text-sm text-[#1A1A1A]">Analyse de votre CV</div>
          
          <div className="w-full bg-[#E4E4E0] h-2 rounded-full overflow-hidden">
            <div 
              className="bg-[#1F6F54] h-full transition-all duration-300" 
              style={{ width: `${Math.min(100, Math.max(5, jobProgress * 100))}%` }} 
            />
          </div>

          <div className="flex items-center justify-between text-xs text-[#555555]">
            <span>{jobStageLabel}…</span>
            <span>{formatClock(elapsedSeconds)} écoulées</span>
          </div>

          <div className="text-[11px] text-[#777777]">Ne quittez pas cette page.</div>

          <div className="pt-2 border-t border-[#E4E4E0] flex items-start gap-1.5 text-xs text-[#555555]">
            <Lightbulb className="w-4 h-4 text-[#B5651D] shrink-0 mt-0.5" />
            <span>{TIPS[tipIndex]}</span>
          </div>
        </div>
      )}

      {/* Résultats */}
      {result && (
        <div className="space-y-6">
          {/* Effacement des données (RGPD) */}
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-[#555555] border border-[#E4E4E0] rounded-lg px-4 py-2">
            {dataDeleted ? (
              <span>Vos données ont été supprimées de nos serveurs. Les résultats restent affichés sur cette page seulement.</span>
            ) : (
              <>
                <span>Votre profil et vos recommandations sont conservés 30 jours au plus.</span>
                <button
                  type="button"
                  onClick={handleDeleteMyData}
                  disabled={deletingData}
                  className="underline text-[#B42318] hover:text-[#7A1A12] disabled:opacity-50"
                >
                  {deletingData ? "Suppression…" : "Supprimer mes données"}
                </button>
              </>
            )}
          </div>
          {/* Bloc Votre Profil */}
          {profile && (
            <div className="border border-[#E4E4E0] rounded-lg p-5 bg-[#F6F6F4]">
              <h5 className="font-semibold text-sm text-[#1A1A1A] mb-3 font-serif">
                Votre profil tel que nous l'avons compris
              </h5>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 mb-3">
                <div>
                  <span className="text-[11px] text-[#777777] block">Poste visé</span>
                  <span className="text-xs font-bold text-[#1A1A1A] block">
                    {profile.target_role || profile.poste_cible || "—"}
                  </span>
                </div>
                <div>
                  <span className="text-[11px] text-[#777777] block">Niveau d'études</span>
                  <span className="text-xs font-bold text-[#1A1A1A] block">
                    {DEGREE_LABEL[profile.parcours_academique || profile.niveau_etude_max || 0] || `Bac+${profile.parcours_academique}`}
                  </span>
                </div>
                <div>
                  <span className="text-[11px] text-[#777777] block">Expérience</span>
                  <span className="text-xs font-bold text-[#1A1A1A] block">
                    {profile.total_experience_years || profile.annees_experience_totale 
                      ? `${profile.total_experience_years || profile.annees_experience_totale} an(s)` 
                      : "—"}
                  </span>
                </div>
              </div>

              {/* Badges gris de compétences */}
              {(profile.competences || profile.competences_totales || []).length > 0 && (
                <div className="flex flex-wrap gap-1.5 pt-2 border-t border-[#E4E4E0]">
                  {(profile.competences || profile.competences_totales || []).map((s, idx) => (
                    <span key={idx} className="px-2 py-0.5 rounded bg-[#E4E4E0] text-[11px] text-[#333333]">
                      {s}
                    </span>
                  ))}
                </div>
              )}

              <p className="text-[11px] text-[#777777] mt-3">
                Si une information est fausse, vérifiez la lisibilité de votre CV : l'analyse repose sur son texte.
              </p>
            </div>
          )}

          {/* En-tête des résultats & Tri */}
          <div>
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-1">
              <h3 className="text-lg font-bold text-[#1A1A1A] font-serif">
                {recommendations.length} offre{recommendations.length > 1 ? "s" : ""} pour vous
              </h3>

              <div className="flex items-center gap-1 text-xs">
                <span className="text-[#777777]">Trier par :</span>
                {["Pertinence", "Plus récentes"].map((sortOption) => (
                  <button
                    type="button"
                    key={sortOption}
                    onClick={() => setSortChoice(sortOption)}
                    className={`px-2.5 py-1 rounded-md text-xs font-medium border ${
                      sortChoice === sortOption 
                        ? "bg-[#1F6F54] text-white border-[#1F6F54]" 
                        : "bg-[#F6F6F4] text-[#444444] border-[#E4E4E0]"
                    }`}
                  >
                    {sortOption}
                  </button>
                ))}
              </div>
            </div>
            <p className="text-[11px] text-[#777777]">
              L'affinité compare le sens de votre CV et celui de l'offre. Ce n'est pas une probabilité d'embauche.
            </p>
          </div>

          {/* Liste des Cartes d'Offres */}
          <div className="space-y-4">
            {recommendations.map((item, idx) => {
              const offer = item.metadata || item;
              const evalData = item.evaluation || item;
              const score = evalData.final_score ?? evalData.score ?? 0;
              const isExpanded = openExpanders[idx];

              const metaItems = [
                offer.company,
                offer.location,
                offer.type_de_contrat,
                offer.date_posted ? `Publiée le ${formatDate(offer.date_posted)}` : null
              ].filter(Boolean);

              return (
                <div key={idx} className="border border-[#E4E4E0] rounded-lg p-5 bg-white space-y-3">
                  {/* Ligne Titre & Affinité */}
                  <div className="flex items-start justify-between gap-4">
                    <div>
                      <h4 className="font-semibold text-sm text-[#1A1A1A] font-serif">
                        {idx + 1}. {offer.poste || "Poste non précisé"}
                      </h4>
                      <div className="text-xs text-[#777777] mt-0.5">
                        {metaItems.join(" · ") || "—"}
                      </div>
                    </div>

                    <div className="text-right shrink-0">
                      <div className="text-[11px] text-[#777777]">Affinité</div>
                      <div className="text-lg font-bold text-[#1A1A1A] leading-tight">
                        {score} <span className="text-xs text-[#777777] font-normal">/100</span>
                      </div>
                    </div>
                  </div>

                  {/* Badges Vous avez / À renforcer */}
                  {evalData.matched_skills && evalData.matched_skills.length > 0 && (
                    <div className="text-xs">
                      <span className="font-semibold text-[#1A1A1A] mr-1.5">Vous avez</span>
                      <span className="inline-flex flex-wrap gap-1">
                        {evalData.matched_skills.map((s, i) => (
                          <span key={i} className="px-2 py-0.5 rounded text-[11px] bg-[#E8F4F0] text-[#1F6F54] border border-[#C6E4DA]">
                            {s}
                          </span>
                        ))}
                      </span>
                    </div>
                  )}

                  {evalData.missing_skills && evalData.missing_skills.length > 0 && (
                    <div className="text-xs">
                      <span className="font-semibold text-[#1A1A1A] mr-1.5">À renforcer</span>
                      <span className="inline-flex flex-wrap gap-1">
                        {evalData.missing_skills.map((s, i) => (
                          <span key={i} className="px-2 py-0.5 rounded text-[11px] bg-[#FDF4ED] text-[#B5651D] border border-[#F4D6BF]">
                            {s}
                          </span>
                        ))}
                      </span>
                    </div>
                  )}

                  {/* Expander Pourquoi cette offre */}
                  <div className="pt-2 border-t border-[#E4E4E0]">
                    <button
                      type="button"
                      onClick={() => toggleExpander(idx)}
                      className="flex items-center gap-1 text-xs text-[#555555] hover:text-[#1A1A1A] font-medium"
                    >
                      {isExpanded ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
                      <span>Pourquoi cette offre</span>
                    </button>

                    {isExpanded && (
                      <div className="mt-2.5 p-3 rounded-lg bg-[#F6F6F4] text-xs space-y-2 border border-[#E4E4E0]">
                        {evalData.justification && (
                          <p className="text-[#333333] leading-relaxed">{evalData.justification}</p>
                        )}
                        {evalData.conseils_candidature && (
                          <div className="flex items-start gap-1.5 text-[#1A1A1A]">
                            <Lightbulb className="w-3.5 h-3.5 text-[#B5651D] shrink-0 mt-0.5" />
                            <p><strong>Conseil.</strong> {evalData.conseils_candidature}</p>
                          </div>
                        )}
                        {evalData.scores && (
                          <div className="text-[11px] text-[#777777] pt-1 border-t border-[#E4E4E0]">
                            Sémantique {evalData.scores.dense?.toFixed(2) ?? "—"} · Mots-clés {evalData.scores.bm25?.toFixed(2) ?? "—"} · Reranker {evalData.scores.reranker?.toFixed(2) ?? "—"}
                          </div>
                        )}
                      </div>
                    )}
                  </div>

                  {/* Actions : Voir l'offre & Rédiger une lettre */}
                  <div className="pt-1 flex flex-wrap items-center gap-2">
                    {offer.source_url && (
                      <a
                        href={offer.source_url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium border border-[#E4E4E0] hover:bg-[#F6F6F4] text-[#1A1A1A] transition-colors"
                      >
                        <span>Voir l'offre</span>
                        <ExternalLink className="w-3 h-3 text-[#777777]" />
                      </a>
                    )}
                    <button
                      type="button"
                      onClick={() => openLetterModal(offer, evalData)}
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium border border-[#C6E4DA] bg-[#E8F4F0] hover:bg-[#D9EDE6] text-[#1F6F54] transition-colors"
                    >
                      <Mail className="w-3 h-3" />
                      <span>Rédiger une lettre</span>
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Modale de rédaction de lettre de motivation */}
      {letterModalOffer && (
        <div className="fixed inset-0 z-50 bg-black/40 flex items-center justify-center p-4">
          <div className="bg-white border border-[#E4E4E0] rounded-lg max-w-2xl w-full max-h-[90vh] flex flex-col shadow-lg">
            <div className="flex items-start justify-between gap-4 p-5 border-b border-[#E4E4E0]">
              <div>
                <h3 className="text-base font-bold text-[#1A1A1A] font-serif">
                  Lettre de motivation
                </h3>
                <p className="text-xs text-[#777777] mt-0.5">
                  {letterModalOffer.offer.poste || "Poste"} · {letterModalOffer.offer.company || "Entreprise"}
                </p>
              </div>
              <button
                type="button"
                onClick={() => setLetterModalOffer(null)}
                className="p-1 rounded hover:bg-[#F6F6F4] text-[#555555]"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="p-5 overflow-y-auto space-y-4">
              {/* Options Ton & Langue */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-[#1A1A1A] mb-1">Ton</label>
                  <div className="flex bg-[#F6F6F4] border border-[#E4E4E0] rounded-lg p-0.5">
                    {[
                      { value: "formel", label: "Formel" },
                      { value: "dynamique", label: "Dynamique" },
                      { value: "concis", label: "Concis" },
                    ].map((t) => (
                      <button
                        type="button"
                        key={t.value}
                        onClick={() => setLetterTone(t.value)}
                        className={`flex-1 py-1 text-xs rounded-md font-medium transition-all ${
                          letterTone === t.value
                            ? "bg-white text-[#1A1A1A] shadow-sm font-semibold"
                            : "text-[#555555] hover:text-[#1A1A1A]"
                        }`}
                      >
                        {t.label}
                      </button>
                    ))}
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-[#1A1A1A] mb-1">Langue</label>
                  <div className="flex bg-[#F6F6F4] border border-[#E4E4E0] rounded-lg p-0.5">
                    {[
                      { value: "fr", label: "Français" },
                      { value: "en", label: "Anglais" },
                    ].map((l) => (
                      <button
                        type="button"
                        key={l.value}
                        onClick={() => setLetterLang(l.value)}
                        className={`flex-1 py-1 text-xs rounded-md font-medium transition-all ${
                          letterLang === l.value
                            ? "bg-white text-[#1A1A1A] shadow-sm font-semibold"
                            : "text-[#555555] hover:text-[#1A1A1A]"
                        }`}
                      >
                        {l.label}
                      </button>
                    ))}
                  </div>
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-[#1A1A1A] mb-1">
                  Précisions souhaitées <span className="font-normal text-[#777777]">(optionnel)</span>
                </label>
                <input
                  type="text"
                  value={letterExtra}
                  onChange={(e) => setLetterExtra(e.target.value)}
                  placeholder="Ex. : disponible dès septembre, insister sur mon stage en NLP…"
                  className="w-full bg-[#F6F6F4] border border-[#E4E4E0] rounded-lg px-3 py-1.5 text-xs text-[#1A1A1A] focus:outline-none focus:border-[#1F6F54]"
                />
              </div>

              <button
                type="button"
                onClick={handleGenerateLetter}
                disabled={letterLoading}
                className="px-4 py-2 rounded-lg text-xs font-medium bg-[#1F6F54] hover:bg-[#185943] text-white transition-colors inline-flex items-center gap-1.5 disabled:opacity-50"
              >
                {letterLoading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Mail className="w-3.5 h-3.5" />}
                <span>{letterLoading ? "Rédaction en cours…" : letterText ? "Régénérer la lettre" : "Rédiger la lettre"}</span>
              </button>

              {letterError && (
                <div className="p-3 rounded-lg bg-[#FDF4ED] border border-[#F4D6BF] text-xs text-[#B5651D] flex items-start gap-2">
                  <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
                  <span>{letterError}</span>
                </div>
              )}

              {letterText && (
                <div className="space-y-2 pt-2 border-t border-[#E4E4E0]">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold text-[#1A1A1A]">Votre lettre (modifiable)</span>
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        onClick={handleCopyLetter}
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md text-xs border border-[#E4E4E0] hover:bg-[#F6F6F4] text-[#1A1A1A]"
                      >
                        {letterCopied ? <Check className="w-3 h-3 text-[#1F6F54]" /> : <Copy className="w-3 h-3 text-[#555555]" />}
                        <span>{letterCopied ? "Copié" : "Copier"}</span>
                      </button>
                      <button
                        type="button"
                        onClick={handleDownloadLetterPdf}
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md text-xs border border-[#1F6F54] bg-[#1F6F54] hover:bg-[#185943] text-white"
                      >
                        <Download className="w-3 h-3" />
                        <span>Télécharger (.pdf)</span>
                      </button>
                      <button
                        type="button"
                        onClick={handleDownloadLetter}
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md text-xs border border-[#E4E4E0] hover:bg-[#F6F6F4] text-[#1A1A1A]"
                      >
                        <Download className="w-3 h-3 text-[#555555]" />
                        <span>.txt</span>
                      </button>
                    </div>
                  </div>
                  <textarea
                    rows={14}
                    value={letterText}
                    onChange={(e) => setLetterText(e.target.value)}
                    className="w-full bg-[#F6F6F4] border border-[#E4E4E0] rounded-lg p-3 text-xs text-[#1A1A1A] leading-relaxed focus:outline-none focus:border-[#1F6F54]"
                  />
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

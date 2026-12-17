import React, { useState, useEffect, useRef } from "react";
import { 
  Upload, Search, ChevronDown, ChevronUp, ExternalLink, 
  Lightbulb, Check, AlertCircle, FileText, Mail, Copy, Download, X, Loader2,
  Eye, EyeOff, Trash2, Bookmark, Clock
} from "lucide-react";
import { api } from "../services/api";
import { buildLetterPdf } from "../utils/letterPdf";
import SiteLogo from "../components/SiteLogo";
import PdfCanvasPreview from "../components/PdfCanvasPreview";
import CustomSelect from "../components/CustomSelect";
import ProfileSummaryCard from "../components/ProfileSummaryCard";
import { segmentedTabClass } from "../lib/utils";

const CONTRACTS = ["CDI", "CDD", "Stage", "Alternance", "Freelance"];
const TOP_K_CHOICES = [3, 5, 10];
const DEGREE_LABEL = { 0: "non détecté", 2: "Bac+2", 3: "Bac+3", 4: "Bac+4", 5: "Bac+5", 8: "Doctorat" };
const SAVED_OFFERS_KEY = "jobmatch_saved_offers";
const APPLIED_OFFERS_KEY = "jobmatch_applied_offers";

function getOfferKey(item) {
  const offer = item?.metadata || item || {};
  return String(
    offer.source_url ||
      offer.id ||
      item?.job_id ||
      `${offer.poste || ""}|${offer.company || ""}|${offer.location || ""}`
  );
}

const TIPS = [
  "Votre CV n'est pas conservé en entier : seul votre profil est enregistré.",
  "L'affinité mesure la proximité de sens entre votre CV et l'offre, pas une chance d'embauche.",
  "Les compétences « à renforcer » sont celles de l'offre que votre CV ne mentionne pas.",
  "Vous pourrez trier les résultats par pertinence ou par date de publication."
];

const CV_GENERAL_TIPS = [
  "Quantifiez vos réalisations avec des chiffres concrets (ex. : +25 % de performance, 3 projets livrés, équipe de 5 personnes).",
  "Adaptez le titre de votre CV et vos mots-clés à l'intitulé exact du poste visé pour passer les filtres ATS.",
  "Commencez chaque point d'expérience par un verbe d'action fort (Conçu, Déployé, Optimisé, Piloté).",
  "Privilégiez un CV clair et aéré sur 1 page (ou 2 maximum pour les profils seniors) avec des sections bien hiérarchisées.",
  "Mettez en avant vos projets concrets et résultats mesurables plutôt qu'une simple liste de tâches.",
  "Relisez attentivement l'orthographe et vérifiez la cohérence des dates avant chaque envoi."
];

function getCvImprovementTip(offer, evalData) {
  const missing = evalData?.missing_skills || [];
  const matched = evalData?.matched_skills || [];
  const poste = offer?.poste || "ce poste";

  if (missing.length > 0) {
    const topMissing = missing.slice(0, 4).join(", ");
    const suffix = missing.length > 4 ? ` (+${missing.length - 4} autres)` : "";
    return `Intégrez si vous les maîtrisez les mots-clés suivants dans vos expériences ou compétences : ${topMissing}${suffix}. Reprenez aussi les termes clés de « ${poste} » dans votre accroche.`;
  }

  if (matched.length > 0) {
    const topMatched = matched.slice(0, 3).join(", ");
    return `Votre CV couvre déjà les compétences clés (${topMatched}). Renforcez votre impact en chiffrant vos réalisations liées à ces compétences pour le poste de « ${poste} ».`;
  }

  return `Personnalisez votre titre de CV et ajoutez 2 à 3 réalisations chiffrées en lien direct avec les missions de « ${poste} ».`;
}

function getAffinityMeta(rawScore) {
  const value = Math.max(0, Math.min(100, Number(rawScore) || 0));
  if (value >= 70) {
    return {
      value,
      label: "Forte",
      textClass: "text-[#1F6F54]",
      barClass: "bg-[#1F6F54]",
      badgeClass: "bg-[#E8F4F0] text-[#1F6F54] border-[#C6E4DA]"
    };
  }
  if (value >= 40) {
    return {
      value,
      label: "Moyenne",
      textClass: "text-[#D97706]",
      barClass: "bg-[#F59E0B]",
      badgeClass: "bg-[#FEF3C7] text-[#B45309] border-[#FDE68A]"
    };
  }
  return {
    value,
    label: "Faible",
    textClass: "text-[#DC2626]",
    barClass: "bg-[#DC2626]",
    badgeClass: "bg-[#FEE2E2] text-[#B91C1C] border-[#FECACA]"
  };
}

export default function RecommandationsView() {
  const [file, setFile] = useState(null);
  const [cvPreviewUrl, setCvPreviewUrl] = useState(null);
  const [showCvPreview, setShowCvPreview] = useState(true);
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
  const [showSavedPanel, setShowSavedPanel] = useState(false);
  const [savedOffers, setSavedOffers] = useState(() => {
    try {
      const raw = localStorage.getItem(SAVED_OFFERS_KEY);
      return raw ? JSON.parse(raw) : [];
    } catch {
      return [];
    }
  });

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
  const [letterElapsedSeconds, setLetterElapsedSeconds] = useState(0);
  const [cvTipIndex, setCvTipIndex] = useState(0);

  const [appliedOfferKeys, setAppliedOfferKeys] = useState(() => {
    try {
      const raw = localStorage.getItem(APPLIED_OFFERS_KEY);
      const parsed = raw ? JSON.parse(raw) : [];
      return Array.isArray(parsed) ? parsed : [];
    } catch {
      return [];
    }
  });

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
    try {
      localStorage.setItem(SAVED_OFFERS_KEY, JSON.stringify(savedOffers));
    } catch {
      // ignore storage quota errors
    }
  }, [savedOffers]);

  useEffect(() => {
    try {
      localStorage.setItem(APPLIED_OFFERS_KEY, JSON.stringify(appliedOfferKeys));
    } catch {
      // ignore storage quota errors
    }
  }, [appliedOfferKeys]);

  const savedOfferKeys = new Set(savedOffers.map((o) => getOfferKey(o)));
  const appliedOfferSet = new Set(appliedOfferKeys);

  const toggleAppliedOffer = (item) => {
    const key = getOfferKey(item);
    setAppliedOfferKeys((prev) =>
      prev.includes(key) ? prev.filter((k) => k !== key) : [key, ...prev]
    );
  };

  const markOfferApplied = (item) => {
    const key = getOfferKey(item);
    setAppliedOfferKeys((prev) => (prev.includes(key) ? prev : [key, ...prev]));
  };

  const toggleSaveOffer = (item) => {
    const key = getOfferKey(item);
    setSavedOffers((prev) => {
      const exists = prev.some((o) => getOfferKey(o) === key);
      if (exists) {
        return prev.filter((o) => getOfferKey(o) !== key);
      }
      return [item, ...prev];
    });
  };

  useEffect(() => {
    if (!file) {
      setCvPreviewUrl(null);
      return;
    }
    const url = URL.createObjectURL(file);
    setCvPreviewUrl(url);
    setShowCvPreview(true);
    return () => URL.revokeObjectURL(url);
  }, [file]);

  const isPdfFile = Boolean(
    file && (file.type === "application/pdf" || file.name.toLowerCase().endsWith(".pdf"))
  );

  const handleClearFile = (e) => {
    e.stopPropagation();
    setFile(null);
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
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

  const handleSubmit = (e) => {
    e.preventDefault();
    runRecommendation(null);
  };

  const runRecommendation = async (overrides = null) => {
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
          regions: selectedRegions,
          overrides
        });
      } catch {
        // Repli synchrone direct
        const syncRes = await api.recommendSync({
          file,
          contracts,
          top_k: topK,
          sources: selectedSites,
          regions: selectedRegions,
          overrides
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

  useEffect(() => {
    if (!letterLoading) return;
    setLetterElapsedSeconds(0);
    const id = setInterval(() => {
      setLetterElapsedSeconds((s) => s + 1);
    }, 1000);
    return () => clearInterval(id);
  }, [letterLoading]);

  useEffect(() => {
    if (!isLoading) return;
    setCvTipIndex(0);
    const id = setInterval(() => {
      setCvTipIndex((idx) => (idx + 1) % CV_GENERAL_TIPS.length);
    }, 10000);
    return () => clearInterval(id);
  }, [isLoading]);

  const openLetterModal = (offer, evalData) => {
    setLetterModalOffer({ offer, evalData });
    setLetterError(null);
    setLetterText("");
    setLetterCopied(false);
    setLetterExtra("");
    setLetterElapsedSeconds(0);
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
        <h1 className="inline-block text-2xl font-bold tracking-tight text-[#1A1A1A] mb-3 font-serif border-b-2 border-[#1F6F54] pb-1">
          Trouvez les offres qui vous ressemblent
        </h1>
        <div className="rounded-xl bg-gradient-to-r from-[#1F6F54]/8 via-[#F6F9F7] to-white border border-[#1F6F54]/20 p-4 shadow-sm space-y-3">
          <p className="text-[#2D3531] text-sm leading-relaxed">
            Importez votre CV : notre <span className="font-semibold text-[#1F6F54]">analyse sémantique</span> le compare en profondeur aux offres collectées et vous explique clairement vos atouts, vos écarts et votre affinité pour chaque poste.
          </p>
          <div className="flex flex-wrap items-center gap-2 text-[11px] font-medium text-[#1F6F54]">
            {[
              {
                Icon: Upload,
                label: "1. Déposez votre CV",
                tooltip:
                  "Importez votre CV au format PDF (ou texte). Seul votre profil structuré est extrait, le document complet n'est pas conservé.",
              },
              {
                Icon: Search,
                label: "2. Analyse sémantique",
                tooltip:
                  "L'IA compare le sens réel de vos expériences et compétences avec chaque offre collectée, au-delà des simples mots-clés.",
              },
              {
                Icon: Check,
                label: "3. Pourquoi ça matche",
                tooltip:
                  "Découvrez votre score d'affinité, vos compétences validées, les points à renforcer et des conseils pour améliorer votre CV.",
              },
              {
                Icon: Mail,
                label: "4. Générer la lettre de motivation",
                tooltip:
                  "Créez en un clic une lettre de motivation personnalisée selon votre CV et l'offre choisie, en choisissant le ton et la langue.",
              },
            ].map(({ Icon, label, tooltip }) => (
              <div key={label} className="relative group">
                <span
                  tabIndex={0}
                  className="inline-flex items-center gap-1.5 rounded-full bg-white border border-[#1F6F54]/20 px-2.5 py-1 shadow-2xs cursor-help hover:border-[#1F6F54]/50 hover:bg-[#1F6F54]/5 transition-colors focus:outline-none focus:ring-2 focus:ring-[#1F6F54]/25"
                >
                  <Icon className="w-3 h-3" />
                  <span>{label}</span>
                </span>
                <div
                  role="tooltip"
                  className="pointer-events-none absolute left-0 sm:left-1/2 sm:-translate-x-1/2 top-full mt-2 w-64 z-30 rounded-lg bg-[#1A2E26] text-white text-[11px] font-normal leading-relaxed p-2.5 shadow-lg opacity-0 translate-y-1 group-hover:opacity-100 group-hover:translate-y-0 group-focus-within:opacity-100 group-focus-within:translate-y-0 transition-all duration-150"
                >
                  {tooltip}
                </div>
              </div>
            ))}
          </div>
        </div>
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
        <div className="space-y-3">
          <label className="block text-xs font-semibold text-[#1A1A1A] mb-1">
            Votre CV
          </label>
          <input 
            type="file" 
            ref={fileInputRef} 
            onChange={handleFileChange} 
            accept=".pdf,.docx" 
            className="hidden" 
          />

          {!file ? (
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
              <div className="flex flex-col items-center justify-center gap-1.5">
                <Upload className="w-5 h-5 text-[#555555]" />
                <div className="text-xs text-[#555555]">
                  <span className="underline font-medium text-[#1F6F54]">Choisissez un fichier</span> ou glissez-le ici
                  <p className="text-[11px] text-[#777777] mt-0.5">PDF ou DOCX, un seul fichier.</p>
                </div>
              </div>
            </div>
          ) : (
            <div className="border border-[#C6E4DA] bg-[#F2FBF7] rounded-lg p-4 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-3 min-w-0">
                  <div className="w-9 h-9 rounded-lg bg-[#1F6F54] text-white flex items-center justify-center shrink-0">
                    <FileText className="w-4 h-4" />
                  </div>
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-semibold text-[#1A1A1A] truncate">
                        {file.name}
                      </span>
                      <span className="px-1.5 py-0.5 rounded text-[10px] font-bold uppercase bg-[#E8F4F0] text-[#1F6F54] border border-[#C6E4DA] shrink-0">
                        {isPdfFile ? "PDF" : "DOCX"}
                      </span>
                    </div>
                    <div className="text-[11px] text-[#555555]">
                      {(file.size / 1024).toFixed(0)} Ko · Prêt pour l'analyse
                    </div>
                  </div>
                </div>

                <div className="flex items-center gap-1.5 flex-wrap">
                  {isPdfFile && cvPreviewUrl && (
                    <>
                      <button
                        type="button"
                        onClick={() => setShowCvPreview((prev) => !prev)}
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md text-xs font-medium bg-white border border-[#C6E4DA] text-[#1F6F54] hover:bg-[#E8F4F0] transition-colors cursor-pointer"
                      >
                        {showCvPreview ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                        <span>{showCvPreview ? "Masquer l'aperçu" : "Afficher l'aperçu"}</span>
                      </button>
                      <a
                        href={cvPreviewUrl}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md text-xs font-medium bg-white border border-[#E4E4E0] text-[#444444] hover:text-[#1A1A1A] transition-colors"
                      >
                        <ExternalLink className="w-3.5 h-3.5" />
                        <span>Ouvrir</span>
                      </a>
                    </>
                  )}
                  <button
                    type="button"
                    onClick={() => fileInputRef.current?.click()}
                    className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md text-xs font-medium bg-white border border-[#E4E4E0] text-[#444444] hover:text-[#1A1A1A] transition-colors cursor-pointer"
                  >
                    <Upload className="w-3.5 h-3.5" />
                    <span>Changer</span>
                  </button>
                  <button
                    type="button"
                    onClick={handleClearFile}
                    className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md text-xs font-medium bg-white border border-[#FECACA] text-[#B91C1C] hover:bg-[#FEE2E2] transition-colors cursor-pointer"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                    <span>Retirer</span>
                  </button>
                </div>
              </div>

              {isPdfFile && showCvPreview && (
                <PdfCanvasPreview file={file} />
              )}

              {!isPdfFile && (
                <p className="text-[11px] text-[#555555]">
                  L'aperçu intégré est disponible pour les fichiers PDF. Votre fichier DOCX sera tout de même analysé normalement.
                </p>
              )}
            </div>
          )}
        </div>

        {/* Contrats souhaités */}
        <div>
          <div className="flex items-baseline gap-2 mb-1.5">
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
                  className={`inline-flex items-center justify-center whitespace-nowrap px-3 py-1 rounded-full text-xs transition-all border cursor-pointer ${
                    active 
                      ? "bg-[#1F6F54] text-white border-[#1F6F54] font-medium hover:bg-[#185943]" 
                      : "bg-[#F6F6F4] text-[#444444] border-[#E4E4E0] hover:border-[#1F6F54] hover:bg-[#E8F4F0]/60 hover:text-[#1F6F54]"
                  }`}
                >
                  <span>{c}</span>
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
            <CustomSelect
              value={selectedRegions[0] || ""}
              onChange={(val) => setSelectedRegions(val ? [val] : [])}
              options={[
                { value: "", label: "Partout" },
                ...filterOptions.regions
              ]}
            />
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
                  className={`flex-1 py-1 ${segmentedTabClass(topK === k)}`}
                >
                  {k}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Sites */}
        <div>
          <div className="flex items-baseline gap-2 mb-1.5">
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
                  className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs transition-all border ${
                    active 
                      ? "bg-[#1F6F54] text-white border-[#1F6F54] font-medium" 
                      : "bg-[#F6F6F4] text-[#444444] border-[#E4E4E0] hover:border-[#CCCCCC]"
                  }`}
                >
                  <SiteLogo site={s.value} />
                  <span>{s.label}{typeof s.count === "number" ? ` · ${s.count}` : ""}</span>
                </button>
              );
            })}
          </div>
        </div>

        {/* Bouton Analyser mon CV */}
        <div className="pt-2 flex flex-wrap items-center gap-3">
          <button
            type="submit"
            disabled={isLoading}
            className="w-full sm:w-auto px-5 py-2 rounded-lg text-xs font-medium bg-[#1F6F54] hover:bg-[#185943] text-white transition-colors flex items-center justify-center gap-1.5 shadow-sm disabled:opacity-50 cursor-pointer"
          >
            <Search className="w-3.5 h-3.5" />
            <span>Analyser mon CV</span>
          </button>

          {savedOffers.length > 0 && (
            <button
              type="button"
              onClick={() => setShowSavedPanel((prev) => !prev)}
              className={`w-full sm:w-auto px-4 py-2 rounded-lg text-xs font-medium border transition-colors flex items-center justify-center gap-1.5 cursor-pointer ${
                showSavedPanel
                  ? "bg-[#E8F4F0] text-[#1F6F54] border-[#C6E4DA]"
                  : "bg-white text-[#444444] border-[#E4E4E0] hover:border-[#1F6F54] hover:text-[#1F6F54]"
              }`}
            >
              <Bookmark className={`w-3.5 h-3.5 ${showSavedPanel ? "fill-[#1F6F54]" : ""}`} />
              <span>Offres sauvegardées ({savedOffers.length})</span>
            </button>
          )}
        </div>
      </form>

      {/* Panneau des offres sauvegardées */}
      {showSavedPanel && (
        <div className="mb-8 border border-[#C6E4DA] rounded-lg p-5 bg-[#F2FBF7] space-y-3">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <Bookmark className="w-4 h-4 text-[#1F6F54] fill-[#1F6F54]" />
              <h3 className="font-semibold text-sm text-[#1A1A1A]">
                Offres sauvegardées ({savedOffers.length})
              </h3>
            </div>
            <button
              type="button"
              onClick={() => setShowSavedPanel(false)}
              className="text-xs text-[#555555] hover:text-[#1A1A1A] cursor-pointer"
            >
              Fermer
            </button>
          </div>

          {savedOffers.length === 0 ? (
            <p className="text-xs text-[#555555]">
              Aucune offre sauvegardée pour le moment.
            </p>
          ) : (
            <div className="space-y-2.5">
              {savedOffers.map((item) => {
                const offer = item.metadata || item;
                const evalData = item.evaluation || item;
                const score = evalData.final_score ?? evalData.score ?? 0;
                const affinity = getAffinityMeta(score);
                const key = getOfferKey(item);
                const metaItems = [
                  offer.company,
                  offer.location,
                  offer.type_de_contrat
                ].filter(Boolean);

                return (
                  <div
                    key={key}
                    className="border border-[#E4E4E0] rounded-lg p-3.5 bg-white flex flex-wrap items-center justify-between gap-3"
                  >
                    <div className="min-w-0 flex-1">
                      <div className="text-xs font-semibold text-[#1A1A1A] truncate">
                        {offer.poste || "Poste non précisé"}
                      </div>
                      <div className="text-[11px] text-[#777777] truncate">
                        {metaItems.join(" · ") || "—"}
                      </div>
                    </div>

                    <div className="flex items-center gap-2 shrink-0">
                      <span className={`px-2 py-0.5 rounded text-[11px] font-semibold border ${affinity.badgeClass}`}>
                        {affinity.value}/100
                      </span>
                      {offer.source_url && (
                        <a
                          href={offer.source_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md text-xs font-medium bg-[#1F6F54] text-white hover:bg-[#185943] transition-colors"
                        >
                          <span>Ouvrir</span>
                          <ExternalLink className="w-3 h-3" />
                        </a>
                      )}
                      <button
                        type="button"
                        onClick={() => toggleSaveOffer(item)}
                        title="Retirer des favoris"
                        className="inline-flex items-center gap-1 px-2 py-1 rounded-md text-xs font-medium border border-[#FECACA] text-[#B91C1C] hover:bg-[#FEE2E2] transition-colors cursor-pointer"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}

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

          <div className="flex items-center justify-between gap-3 text-xs text-[#555555]">
            <span>{jobStageLabel}…</span>
            <span className="inline-flex items-center gap-1.5 rounded-full bg-[#1F6F54]/10 border border-[#1F6F54]/20 px-2.5 py-1 font-medium text-[#1F6F54] tabular-nums shrink-0">
              <Clock className="w-3.5 h-3.5 text-[#1F6F54]" />
              <span>{formatClock(elapsedSeconds)} écoulées</span>
            </span>
          </div>

          <div className="text-[11px] text-[#777777]">Ne quittez pas cette page.</div>

          <div className="pt-2 border-t border-[#E4E4E0] flex items-start gap-1.5 text-xs text-[#555555]">
            <Lightbulb className="w-4 h-4 text-[#B5651D] shrink-0 mt-0.5" />
            <span>{TIPS[tipIndex]}</span>
          </div>

          <div className="flex items-start gap-2 rounded-lg bg-[#EFF6FF] border border-[#BFDBFE] px-3 py-2.5 text-xs text-[#1E3A8A]">
            <Lightbulb className="w-4 h-4 text-[#2563EB] shrink-0 mt-0.5" />
            <p className="leading-relaxed">
              <strong>Conseil CV :</strong> {CV_GENERAL_TIPS[cvTipIndex]}
            </p>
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
            <ProfileSummaryCard
              profile={profile}
              selectedContracts={contracts}
              isLoading={isLoading}
              onRerunWithOverrides={(ovr) => runRecommendation(ovr)}
            />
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
              const affinity = getAffinityMeta(score);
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

                    <div className="flex flex-wrap items-start justify-end gap-2 shrink-0">
                      <button
                        type="button"
                        onClick={() => toggleAppliedOffer(item)}
                        title={
                          appliedOfferSet.has(getOfferKey(item))
                            ? "Cliquer pour marquer comme non postulé"
                            : "Cliquer pour marquer comme déjà postulé"
                        }
                        className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium border transition-colors cursor-pointer ${
                          appliedOfferSet.has(getOfferKey(item))
                            ? "bg-[#EFF6FF] text-[#1D4ED8] border-[#BFDBFE] hover:bg-[#DBEAFE]"
                            : "bg-[#FDF2F4] text-[#881337] border-[#FECDD3] hover:bg-[#FCE7EB]"
                        }`}
                      >
                        {appliedOfferSet.has(getOfferKey(item)) && (
                          <Check className="w-3 h-3 text-[#1D4ED8]" />
                        )}
                        <span>
                          {appliedOfferSet.has(getOfferKey(item))
                            ? "Déjà postulé"
                            : "Pas encore postulé"}
                        </span>
                      </button>

                      <button
                        type="button"
                        onClick={() => toggleSaveOffer(item)}
                        title={savedOfferKeys.has(getOfferKey(item)) ? "Retirer des favoris" : "Sauvegarder l'offre"}
                        className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-md text-xs font-medium border transition-colors cursor-pointer ${
                          savedOfferKeys.has(getOfferKey(item))
                            ? "bg-[#E8F4F0] text-[#1F6F54] border-[#C6E4DA]"
                            : "bg-[#F6F6F4] text-[#555555] border-[#E4E4E0] hover:border-[#1F6F54] hover:text-[#1F6F54]"
                        }`}
                      >
                        <Bookmark
                          className={`w-3.5 h-3.5 ${
                            savedOfferKeys.has(getOfferKey(item)) ? "fill-[#1F6F54]" : ""
                          }`}
                        />
                        <span className="hidden sm:inline">
                          {savedOfferKeys.has(getOfferKey(item)) ? "Sauvegardée" : "Sauvegarder"}
                        </span>
                      </button>

                      <div className="text-right min-w-[120px] space-y-1">
                        <div className="flex items-center justify-end gap-1.5">
                          <span className="text-[11px] text-[#777777]">Affinité</span>
                          <span className={`px-1.5 py-0.5 rounded text-[10px] font-semibold border ${affinity.badgeClass}`}>
                            {affinity.label}
                          </span>
                        </div>
                        <div className={`text-lg font-bold leading-tight tabular-nums ${affinity.textClass}`}>
                          {affinity.value} <span className="text-xs text-[#777777] font-normal">/100</span>
                        </div>
                        <div className="w-full h-2 rounded-full bg-[#F0F0EC] overflow-hidden border border-[#E4E4E0]">
                          <div
                            className={`h-full rounded-full transition-all duration-500 ${affinity.barClass}`}
                            style={{ width: `${affinity.value}%` }}
                          />
                        </div>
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
                      <div className="mt-2.5 p-3 rounded-lg bg-[#F6F6F4] text-xs space-y-2.5 border border-[#E4E4E0]">
                        {evalData.justification && (
                          <p className="text-[#333333] leading-relaxed">{evalData.justification}</p>
                        )}
                        {evalData.conseils_candidature && (
                          <div className="flex items-start gap-1.5 text-[#1A1A1A]">
                            <Lightbulb className="w-3.5 h-3.5 text-[#B5651D] shrink-0 mt-0.5" />
                            <p><strong>Conseil.</strong> {evalData.conseils_candidature}</p>
                          </div>
                        )}
                        <div className="flex items-start gap-2 p-2.5 rounded-lg bg-[#EFF6FF] border border-[#BFDBFE] text-[#1E3A8A]">
                          <Lightbulb className="w-4 h-4 text-[#2563EB] shrink-0 mt-0.5" />
                          <p className="leading-relaxed">
                            <strong>Améliorer votre CV pour cette offre :</strong>{" "}
                            {getCvImprovementTip(offer, evalData)}
                          </p>
                        </div>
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
                        onClick={() => markOfferApplied(item)}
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
        <div className="fixed inset-0 z-50 bg-black/45 backdrop-blur-[2px] flex items-center justify-center p-4">
          <div className="bg-white border border-[#1F6F54]/20 rounded-xl max-w-2xl w-full max-h-[90vh] flex flex-col shadow-2xl overflow-hidden">
            <div className="flex items-start justify-between gap-4 px-5 py-4 bg-gradient-to-r from-[#1F6F54]/10 via-[#1F6F54]/5 to-white border-b border-[#1F6F54]/15">
              <div className="flex items-start gap-3">
                <div className="w-9 h-9 rounded-lg bg-[#1F6F54] text-white flex items-center justify-center shrink-0 shadow-sm shadow-[#1F6F54]/25 mt-0.5">
                  <Mail className="w-4 h-4" />
                </div>
                <div>
                  <h3 className="text-base font-bold text-[#1A1A1A] font-serif">
                    Lettre de motivation
                  </h3>
                  <div className="flex flex-wrap items-center gap-1.5 mt-1">
                    <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-medium bg-[#1F6F54]/10 text-[#1F6F54] border border-[#1F6F54]/20">
                      {letterModalOffer.offer.poste || "Poste"}
                    </span>
                    <span className="text-xs font-medium text-[#555555]">
                      {letterModalOffer.offer.company || "Entreprise"}
                    </span>
                  </div>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setLetterModalOffer(null)}
                className="p-1.5 rounded-lg text-[#555555] hover:bg-[#1F6F54]/10 hover:text-[#1F6F54] transition-colors cursor-pointer"
                aria-label="Fermer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="p-5 overflow-y-auto space-y-4">
              {/* Options Ton & Langue */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
                <div>
                  <label className="block text-xs font-semibold text-[#1A1A1A] mb-1.5">Ton</label>
                  <div className="flex gap-1 bg-[#F4F7F5] border border-[#1F6F54]/15 rounded-lg p-1">
                    {[
                      { value: "formel", label: "Formel" },
                      { value: "dynamique", label: "Dynamique" },
                      { value: "concis", label: "Concis" },
                    ].map((t) => (
                      <button
                        type="button"
                        key={t.value}
                        onClick={() => setLetterTone(t.value)}
                        className={`flex-1 py-1.5 text-xs rounded-md font-medium transition-all cursor-pointer ${
                          letterTone === t.value
                            ? "bg-[#1F6F54] text-white shadow-sm font-semibold"
                            : "text-[#4A5550] hover:text-[#1F6F54] hover:bg-white/70"
                        }`}
                      >
                        {t.label}
                      </button>
                    ))}
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-[#1A1A1A] mb-1.5">Langue</label>
                  <div className="flex gap-1 bg-[#F4F7F5] border border-[#1F6F54]/15 rounded-lg p-1">
                    {[
                      { value: "fr", label: "Français" },
                      { value: "en", label: "Anglais" },
                    ].map((l) => (
                      <button
                        type="button"
                        key={l.value}
                        onClick={() => setLetterLang(l.value)}
                        className={`flex-1 py-1.5 text-xs rounded-md font-medium transition-all cursor-pointer ${
                          letterLang === l.value
                            ? "bg-[#1F6F54] text-white shadow-sm font-semibold"
                            : "text-[#4A5550] hover:text-[#1F6F54] hover:bg-white/70"
                        }`}
                      >
                        {l.label}
                      </button>
                    ))}
                  </div>
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-[#1A1A1A] mb-1.5">
                  Précisions souhaitées <span className="font-normal text-[#777777]">(optionnel)</span>
                </label>
                <input
                  type="text"
                  value={letterExtra}
                  onChange={(e) => setLetterExtra(e.target.value)}
                  placeholder="Ex. : disponible dès septembre, insister sur mon stage en NLP…"
                  className="w-full bg-[#F9FBFA] border border-[#E4E4E0] rounded-lg px-3 py-2 text-xs text-[#1A1A1A] placeholder:text-[#888888] focus:outline-none focus:border-[#1F6F54] focus:ring-2 focus:ring-[#1F6F54]/15 transition-all"
                />
              </div>

              <div className="flex flex-wrap items-center gap-3">
                <button
                  type="button"
                  onClick={handleGenerateLetter}
                  disabled={letterLoading}
                  className="px-4 py-2.5 rounded-lg text-xs font-semibold bg-[#1F6F54] hover:bg-[#185943] text-white shadow-sm shadow-[#1F6F54]/20 transition-all inline-flex items-center gap-2 disabled:opacity-50 cursor-pointer"
                >
                  {letterLoading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Mail className="w-3.5 h-3.5" />}
                  <span>{letterLoading ? "Rédaction en cours…" : letterText ? "Régénérer la lettre" : "Rédiger la lettre"}</span>
                </button>
                {letterLoading && (
                  <span className="inline-flex items-center gap-1.5 rounded-full bg-[#1F6F54]/10 border border-[#1F6F54]/20 px-2.5 py-1 text-xs font-medium text-[#1F6F54] tabular-nums shrink-0">
                    <Clock className="w-3.5 h-3.5 text-[#1F6F54]" />
                    <span>{formatClock(letterElapsedSeconds)} écoulées</span>
                  </span>
                )}
              </div>

              {letterError && (
                <div className="p-3 rounded-lg bg-[#FDF4ED] border border-[#F4D6BF] text-xs text-[#B5651D] flex items-start gap-2">
                  <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
                  <span>{letterError}</span>
                </div>
              )}

              {letterText && (
                <div className="space-y-2.5 pt-3 border-t border-[#1F6F54]/15">
                  <div className="flex items-center justify-between">
                    <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#1A1A1A]">
                      <span className="w-2 h-2 rounded-full bg-[#1F6F54]" />
                      Votre lettre (modifiable)
                    </span>
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        onClick={handleCopyLetter}
                        className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-medium border border-[#E4E4E0] hover:border-[#1F6F54]/40 hover:bg-[#1F6F54]/5 hover:text-[#1F6F54] text-[#1A1A1A] transition-colors cursor-pointer"
                      >
                        {letterCopied ? <Check className="w-3 h-3 text-[#1F6F54]" /> : <Copy className="w-3 h-3" />}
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
                        className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-medium border border-[#E4E4E0] hover:border-[#1F6F54]/40 hover:bg-[#1F6F54]/5 hover:text-[#1F6F54] text-[#1A1A1A] transition-colors cursor-pointer"
                      >
                        <Download className="w-3 h-3" />
                        <span>Télécharger (.txt)</span>
                      </button>
                    </div>
                  </div>
                  <textarea
                    rows={14}
                    value={letterText}
                    onChange={(e) => setLetterText(e.target.value)}
                    className="w-full bg-[#F9FBFA] border border-[#E4E4E0] rounded-lg p-3.5 text-xs text-[#1A1A1A] leading-relaxed focus:outline-none focus:border-[#1F6F54] focus:ring-2 focus:ring-[#1F6F54]/15 transition-all"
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

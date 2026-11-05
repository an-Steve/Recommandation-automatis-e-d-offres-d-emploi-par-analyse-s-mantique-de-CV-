import React, { useState, useEffect } from "react";
import Sidebar from "./components/Sidebar";
import Navbar from "./components/Navbar";
import KpiMetrics from "./components/KpiMetrics";
import DropZone3D from "./components/DropZone3D";
import CandidateCard from "./components/CandidateCard";
import JobCard from "./components/JobCard";
import AuthModal from "./components/AuthModal";
import IntroScreen from "./views/IntroScreen";
import LandingPage from "./views/LandingPage";
import SettingsPage from "./views/SettingsPage";
import { api } from "./services/api";
import { Loader2, Sparkles, Filter, Clock, AlertCircle, ArrowRight, UserCheck } from "lucide-react";

export default function App() {
  // L'application s'ouvre sur l'écran d'introduction 3D Globe Mesh OriginKit
  const [activeTab, setActiveTab] = useState("intro"); // 'intro' | 'landing' | 'dashboard' | 'settings'
  const [isAuthOpen, setIsAuthOpen] = useState(false);
  const [currentUser, setCurrentUser] = useState({
    name: "Ahounou Evrard",
    email: "ahounou.evrard@master2-ia.fr",
    contract: "Alternance",
    candidateId: "cv_ahounou_evrard_1772658820",
    role: "Alternant M2 IA & Data Engineering"
  });

  const [candidates, setCandidates] = useState([]);
  const [currentCandidate, setCurrentCandidate] = useState(null);
  const [recommendations, setRecommendations] = useState([]);
  const [matchMeta, setMatchMeta] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [loadingStep, setLoadingStep] = useState("");
  const [error, setError] = useState(null);

  // Chargement de la liste des 66 candidats réels au démarrage
  useEffect(() => {
    async function fetchDatasetCandidates() {
      try {
        const res = await api.getCandidates();
        if (res && res.candidates) {
          setCandidates(res.candidates);
          // Si l'utilisateur par défaut existe dans le dataset, charger son profil et ses matches
          if (res.candidates.length > 0) {
            const defaultId = res.candidates[0].candidate_id;
            handleSelectCandidate(defaultId);
          }
        }
      } catch (err) {
        console.warn("Impossible de charger les candidats pré-parsés :", err);
      }
    }
    fetchDatasetCandidates();
  }, []);

  // Matching pour un candidat existant du dataset
  const handleSelectCandidate = async (candidateId) => {
    setIsLoading(true);
    setLoadingStep("Calcul du matching hybride (Filtres, ChromaDB, bm25s, FlashRank)...");
    setError(null);
    try {
      const res = await api.matchCandidate(candidateId, 5);
      if (res && res.status === "success") {
        setCurrentCandidate(res.candidate);
        setRecommendations(res.result.recommendations);
        setMatchMeta({
          total_eligible: res.result.total_eligible_offers,
          latency_ms: res.result.execution_latency_ms,
        });
      } else {
        setError(res?.message || "Erreur lors du calcul des recommandations.");
      }
    } catch (err) {
      console.error(err);
      setError("Erreur de connexion au serveur Backend Flask (http://127.0.0.1:5000).");
    } finally {
      setIsLoading(false);
    }
  };

  // Upload d'un nouveau CV PDF
  const handleUploadFile = async (file) => {
    setIsLoading(true);
    setLoadingStep("Extraction du PDF (Docling v2 + GLiNER Zero-Shot)...");
    setError(null);
    try {
      const res = await api.uploadAndMatch(file, 5);
      if (res && res.status === "success") {
        setCurrentCandidate(res.candidate);
        setRecommendations(res.result.recommendations);
        setMatchMeta({
          total_eligible: res.result.total_eligible_offers,
          latency_ms: res.result.execution_latency_ms,
        });
        // Met à jour le profil de session
        if (res.candidate?.name) {
          setCurrentUser((prev) => ({
            ...prev,
            name: res.candidate.name,
            contract: res.candidate.target_contract || prev?.contract || "Alternance"
          }));
        }
      } else {
        setError(res?.message || "Échec de l'analyse du document.");
      }
    } catch (err) {
      console.error(err);
      setError("Erreur lors de l'envoi du CV au serveur backend.");
    } finally {
      setIsLoading(false);
    }
  };

  // Callback de connexion réussie depuis l'AuthModal
  const handleLoginSuccess = (userObj) => {
    setCurrentUser(userObj);
    if (userObj.candidateId) {
      handleSelectCandidate(userObj.candidateId);
    }
    setActiveTab("dashboard");
  };

  const handleLogout = () => {
    setCurrentUser(null);
  };

  // 1. Écran d'Intro 3D Globe Mesh OriginKit plein écran
  if (activeTab === "intro") {
    return <IntroScreen onEnter={() => setActiveTab("landing")} />;
  }

  // 2. Application SaaS Catalyst complète (Sidebar + Header + Vues)
  return (
    <div className="min-h-screen bg-zinc-100 flex flex-row font-sans text-zinc-900 selection:bg-emerald-500/20 selection:text-emerald-900">
      {/* Sidebar Catalyst Analytics */}
      <Sidebar
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        currentUser={currentUser}
        onOpenAuth={() => setIsAuthOpen(true)}
        onLogout={handleLogout}
      />

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0 h-screen overflow-y-auto">
        <Navbar
          activeTab={activeTab}
          currentUser={currentUser}
          onOpenAuth={() => setIsAuthOpen(true)}
          onToggleSidebar={() => {}}
        />

        {/* View 1: Landing Page */}
        {activeTab === "landing" && (
          <LandingPage
            onGoToDashboard={() => setActiveTab("dashboard")}
            onOpenAuth={() => setIsAuthOpen(true)}
            onOpenIntro={() => setActiveTab("intro")}
          />
        )}

        {/* View 2: Catalyst Analytics Dashboard */}
        {activeTab === "dashboard" && (
          <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-6">
            {/* Catalyst Dashboard Header */}
            <div className="mb-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div>
                <h1 className="text-xl sm:text-2xl font-bold tracking-tight text-zinc-950 flex items-center gap-2">
                  <span>Dashboard Analytics & Matching</span>
                  {currentUser && (
                    <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800 border border-emerald-200">
                      Connecté : {currentUser.name}
                    </span>
                  )}
                </h1>
                <p className="text-xs text-zinc-500 mt-0.5">
                  Recommandations triées de la plus pertinente à la moins pertinente avec explicabilité SLM Qwen 2.5.
                </p>
              </div>

              <div className="flex items-center gap-2">
                <button
                  onClick={() => setIsAuthOpen(true)}
                  className="px-3 py-1.5 rounded-lg border border-zinc-200 bg-white hover:bg-zinc-50 text-xs font-semibold text-zinc-700 transition-colors shadow-2xs cursor-pointer"
                >
                  Changer de profil
                </button>
              </div>
            </div>

            {/* KPI Metric Cards */}
            <KpiMetrics
              currentCandidate={currentCandidate}
              recommendations={recommendations}
              matchMeta={matchMeta}
            />

            {/* Message d'erreur éventuel */}
            {error && (
              <div className="mb-6 p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-800 text-xs flex items-center gap-3">
                <AlertCircle className="w-4 h-4 text-rose-600 shrink-0" />
                <span>{error}</span>
              </div>
            )}

            {/* Grille principale en 2 Colonnes */}
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
              {/* Colonne Gauche : Upload 3D & Profil Candidat (5 colonnes) */}
              <div className="lg:col-span-5 flex flex-col gap-6">
                <div className="bg-white rounded-2xl border border-zinc-200 p-5 shadow-2xs">
                  <div className="flex items-center justify-between mb-3">
                    <h2 className="text-xs font-bold uppercase tracking-wider text-zinc-500">
                      1. Coffre-Fort CV 3D & Ingestion
                    </h2>
                    <span className="text-[10px] text-zinc-400 font-mono">Docling + GLiNER</span>
                  </div>
                  <DropZone3D
                    onFileSelect={handleUploadFile}
                    onCandidateSelect={handleSelectCandidate}
                    candidates={candidates}
                    isLoading={isLoading}
                  />
                </div>

                {/* Fiche Candidat Extraite */}
                {currentCandidate && (
                  <div>
                    <h2 className="text-xs font-bold uppercase tracking-wider text-zinc-500 mb-2 px-1">
                      2. Profil Candidat Normalisé
                    </h2>
                    <CandidateCard candidate={currentCandidate} />
                  </div>
                )}
              </div>

              {/* Colonne Droite : Offres Recommandées & Skill Gaps (7 colonnes) */}
              <div className="lg:col-span-7 flex flex-col gap-4">
                <div className="flex items-center justify-between px-1">
                  <div>
                    <h2 className="text-xs font-bold uppercase tracking-wider text-zinc-500">
                      3. Flux d'Offres Classées ({recommendations.length})
                    </h2>
                    <p className="text-[11px] text-zinc-400">Classées de la plus pertinente à la moins pertinente</p>
                  </div>

                  {matchMeta && (
                    <div className="flex items-center gap-3 text-xs text-zinc-500 font-medium">
                      <span className="flex items-center gap-1">
                        <Filter className="w-3.5 h-3.5 text-sky-600" />
                        {matchMeta.total_eligible} éligibles
                      </span>
                      <span className="flex items-center gap-1">
                        <Clock className="w-3.5 h-3.5 text-emerald-600" />
                        {matchMeta.latency_ms.toFixed(1)} ms
                      </span>
                    </div>
                  )}
                </div>

                {/* État de chargement animé */}
                {isLoading && (
                  <div className="bg-white rounded-2xl border border-zinc-200 p-12 shadow-2xs flex flex-col items-center justify-center text-center gap-4">
                    <div className="w-12 h-12 rounded-2xl bg-zinc-950 text-white flex items-center justify-center shadow-lg">
                      <Loader2 className="w-6 h-6 animate-spin text-emerald-400" />
                    </div>
                    <div>
                      <h3 className="text-sm font-semibold text-zinc-900">Calcul du matching en cours...</h3>
                      <p className="text-xs text-zinc-500 mt-1 max-w-sm">{loadingStep}</p>
                    </div>
                  </div>
                )}

                {/* Liste des Offres Recommandées */}
                {!isLoading && recommendations.length > 0 && (
                  <div className="flex flex-col gap-4">
                    {recommendations.map((rec, idx) => (
                      <JobCard
                        key={rec.job_id}
                        recommendation={rec}
                        candidate={currentCandidate}
                        index={idx}
                      />
                    ))}
                  </div>
                )}

                {/* État initial sans sélection */}
                {!isLoading && recommendations.length === 0 && (
                  <div className="bg-white rounded-2xl border border-zinc-200 p-12 shadow-2xs flex flex-col items-center justify-center text-center gap-4">
                    <div className="w-12 h-12 rounded-2xl bg-zinc-100 border border-zinc-200 text-zinc-400 flex items-center justify-center">
                      <Sparkles className="w-6 h-6 text-zinc-400" />
                    </div>
                    <div className="max-w-md">
                      <h3 className="text-sm font-semibold text-zinc-900">En attente d'un CV</h3>
                      <p className="text-xs text-zinc-500 mt-1 leading-relaxed">
                        Déposez un CV au format PDF à gauche ou sélectionnez l'un des 66 profils réels du dataset pour déclencher l'appariement hybride et découvrir les postes les plus compatibles avec analyse des <strong>Skill Gaps</strong>.
                      </p>
                    </div>
                  </div>
                )}
              </div>
            </div>
          </main>
        )}

        {/* View 3: Settings Page */}
        {activeTab === "settings" && (
          <SettingsPage
            currentUser={currentUser}
            onUpdateUser={(updated) => setCurrentUser(updated)}
          />
        )}
      </div>

      {/* Modal d'authentification / Inscription / Switch profil */}
      <AuthModal
        isOpen={isAuthOpen}
        onClose={() => setIsAuthOpen(false)}
        onLoginSuccess={handleLoginSuccess}
      />
    </div>
  );
}

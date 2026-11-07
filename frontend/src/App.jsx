import React, { useState, useEffect, useMemo } from "react";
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
import { Loader2, Search, Filter, AlertCircle, Sparkles, CheckCircle2 } from "lucide-react";

export default function App() {
  const [activeTab, setActiveTab] = useState("landing"); // 'landing' | 'dashboard' | 'settings'
  const [isAuthOpen, setIsAuthOpen] = useState(false);
  const [authInitialTab, setAuthInitialTab] = useState("login");
  const [authInitialEmail, setAuthInitialEmail] = useState("");
  const [currentUser, setCurrentUser] = useState(null);

  const [candidates, setCandidates] = useState([]);
  const [currentCandidate, setCurrentCandidate] = useState(null);
  const [recommendations, setRecommendations] = useState([]);
  const [matchMeta, setMatchMeta] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [loadingStep, setLoadingStep] = useState("");
  const [error, setError] = useState(null);

  // Filtres utilisateur en direct sur le Dashboard
  const [searchQuery, setSearchQuery] = useState("");
  const [contractFilter, setContractFilter] = useState("Tous");

  // Chargement des candidats pré-enregistrés au démarrage
  useEffect(() => {
    async function fetchDatasetCandidates() {
      try {
        const res = await api.getCandidates();
        if (res && res.candidates) {
          setCandidates(res.candidates);
          if (res.candidates.length > 0) {
            handleSelectCandidate(res.candidates[0].candidate_id);
          }
        }
      } catch (err) {
        console.warn("Chargement initial des profils :", err);
      }
    }
    fetchDatasetCandidates();
  }, []);

  // Sélection d'un profil existant
  const handleSelectCandidate = async (candidateId) => {
    setIsLoading(true);
    setLoadingStep("Sélection des meilleures opportunités adaptées à votre profil...");
    setError(null);
    try {
      const res = await api.matchCandidate(candidateId, 8);
      if (res && res.status === "success") {
        setCurrentCandidate(res.candidate);
        setRecommendations(res.result.recommendations);
        setMatchMeta({
          total_eligible: res.result.total_eligible_offers,
          latency_ms: res.result.execution_latency_ms,
        });
      } else {
        setError(res?.message || "Impossible de charger les recommandations.");
      }
    } catch (err) {
      console.error(err);
      setError("Erreur de connexion au serveur.");
    } finally {
      setIsLoading(false);
    }
  };

  // Upload d'un nouveau CV
  const handleUploadFile = async (file) => {
    setIsLoading(true);
    setLoadingStep("Analyse de votre CV et recherche d'offres correspondantes...");
    setError(null);
    try {
      const res = await api.uploadAndMatch(file, 8);
      if (res && res.status === "success") {
        setCurrentCandidate(res.candidate);
        setRecommendations(res.result.recommendations);
        setMatchMeta({
          total_eligible: res.result.total_eligible_offers,
          latency_ms: res.result.execution_latency_ms,
        });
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
      setError("Erreur lors de l'envoi du document.");
    } finally {
      setIsLoading(false);
    }
  };

  const handleLoginSuccess = (userObj) => {
    setCurrentUser(userObj);
    if (userObj.candidateId) {
      handleSelectCandidate(userObj.candidateId);
    }
    setActiveTab("dashboard");
  };

  const handleOpenAuth = (tab = "login", email = "") => {
    setAuthInitialTab(tab);
    setAuthInitialEmail(email);
    setIsAuthOpen(true);
  };

  const handleLogout = () => {
    setCurrentUser(null);
  };

  // Filtrage côté client pour la recherche instantanée de l'utilisateur
  const filteredRecommendations = useMemo(() => {
    return recommendations.filter((rec) => {
      const matchQuery = searchQuery === "" || 
        rec.poste.toLowerCase().includes(searchQuery.toLowerCase()) ||
        rec.company.toLowerCase().includes(searchQuery.toLowerCase()) ||
        (rec.location && rec.location.toLowerCase().includes(searchQuery.toLowerCase())) ||
        (rec.matched_skills && rec.matched_skills.some(s => s.toLowerCase().includes(searchQuery.toLowerCase())));

      const matchContract = contractFilter === "Tous" || 
        (rec.type_de_contrat && rec.type_de_contrat.toLowerCase().includes(contractFilter.toLowerCase()));

      return matchQuery && matchContract;
    });
  }, [recommendations, searchQuery, contractFilter]);

  // 1. Page d'Accueil Principale (Framer Enrolment DA avec Options Connexion / Déconnexion)
  if (activeTab === "landing") {
    return (
      <>
        <LandingPage
          currentUser={currentUser}
          onGoToDashboard={() => setActiveTab("dashboard")}
          onOpenAuth={handleOpenAuth}
          onLogout={handleLogout}
        />
        <AuthModal
          isOpen={isAuthOpen}
          initialTab={authInitialTab}
          initialEmail={authInitialEmail}
          onClose={() => setIsAuthOpen(false)}
          onLoginSuccess={handleLoginSuccess}
        />
      </>
    );
  }

  // 2. Application SaaS
  return (
    <div className="min-h-screen bg-zinc-100 flex flex-row font-sans text-zinc-900 selection:bg-emerald-500/20 selection:text-emerald-900">
      {/* Sidebar Catalyst */}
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

        {/* View 2: Dashboard SaaS Recrutement */}
        {activeTab === "dashboard" && (
          <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-6">
            {/* Header d'Accueil Personnalisé */}
            <div className="mb-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div>
                <h1 className="text-xl sm:text-2xl font-bold tracking-tight text-zinc-950">
                  Bonjour {currentUser?.name ? currentUser.name.split(" ")[0] : "à vous"}, voici vos meilleures opportunités
                </h1>
                <p className="text-xs text-zinc-500 mt-1">
                  Les offres sont triées automatiquement de la plus compatible à la moins compatible avec votre profil.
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

            {/* KPI Cards (Valeur Utilisateur) */}
            <KpiMetrics
              currentCandidate={currentCandidate}
              recommendations={recommendations}
              matchMeta={matchMeta}
            />

            {/* Barre de Recherche et Filtres d'Offres */}
            <div className="mb-6 p-3 rounded-xl bg-white border border-zinc-200 shadow-2xs flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3">
              {/* Champ de recherche mot-clé */}
              <div className="relative flex-1">
                <Search className="w-4 h-4 text-zinc-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
                <input
                  type="text"
                  placeholder="Rechercher par poste, entreprise ou compétence (ex: Python, NLP, Paris)..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="w-full pl-9 pr-3 py-2 text-xs rounded-lg border border-zinc-200 focus:outline-hidden focus:ring-2 focus:ring-zinc-900 focus:border-transparent font-medium"
                />
              </div>

              {/* Filtres de contrat rapides */}
              <div className="flex items-center gap-1 bg-zinc-100 p-1 rounded-lg shrink-0">
                {["Tous", "Alternance", "Stage", "CDI"].map((c) => (
                  <button
                    key={c}
                    type="button"
                    onClick={() => setContractFilter(c)}
                    className={`px-3 py-1 rounded-md text-xs font-semibold transition-all cursor-pointer ${
                      contractFilter === c
                        ? "bg-white text-zinc-950 shadow-2xs"
                        : "text-zinc-500 hover:text-zinc-900"
                    }`}
                  >
                    {c}
                  </button>
                ))}
              </div>
            </div>

            {/* Message d'erreur éventuel */}
            {error && (
              <div className="mb-6 p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-800 text-xs flex items-center gap-3">
                <AlertCircle className="w-4 h-4 text-rose-600 shrink-0" />
                <span>{error}</span>
              </div>
            )}

            {/* Grille principale en 2 Colonnes */}
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
              {/* Colonne Gauche : Dépôt de CV & Profil Candidat (5 colonnes) */}
              <div className="lg:col-span-5 flex flex-col gap-5">
                <div className="bg-white rounded-xl border border-zinc-200 p-4 shadow-2xs">
                  <h2 className="text-xs font-bold uppercase tracking-wider text-zinc-500 mb-3">
                    Votre CV
                  </h2>
                  <DropZone3D
                    onFileSelect={handleUploadFile}
                    onCandidateSelect={handleSelectCandidate}
                    candidates={candidates}
                    isLoading={isLoading}
                  />
                </div>

                {/* Profil Candidat */}
                {currentCandidate && (
                  <div>
                    <h2 className="text-xs font-bold uppercase tracking-wider text-zinc-500 mb-2 px-1">
                      Votre Profil Enregistré
                    </h2>
                    <CandidateCard candidate={currentCandidate} />
                  </div>
                )}
              </div>

              {/* Colonne Droite : Liste des Offres d'Emploi (7 colonnes) */}
              <div className="lg:col-span-7 flex flex-col gap-3.5">
                <div className="flex items-center justify-between px-1">
                  <div>
                    <h2 className="text-xs font-bold uppercase tracking-wider text-zinc-500">
                      Offres Sélectionnées Pour Vous ({filteredRecommendations.length})
                    </h2>
                    <p className="text-[11px] text-zinc-400">Classées par score de compatibilité décroissant</p>
                  </div>
                </div>

                {/* État de chargement élégant */}
                {isLoading && (
                  <div className="bg-white rounded-xl border border-zinc-200 p-12 shadow-2xs flex flex-col items-center justify-center text-center gap-3">
                    <Loader2 className="w-6 h-6 animate-spin text-zinc-800" />
                    <div>
                      <h3 className="text-sm font-semibold text-zinc-900">Recherche en cours...</h3>
                      <p className="text-xs text-zinc-400 mt-0.5 max-w-sm">{loadingStep}</p>
                    </div>
                  </div>
                )}

                {/* Liste des Offres Recommandées */}
                {!isLoading && filteredRecommendations.length > 0 && (
                  <div className="flex flex-col gap-3">
                    {filteredRecommendations.map((rec, idx) => (
                      <JobCard
                        key={rec.job_id}
                        recommendation={rec}
                        candidate={currentCandidate}
                        index={idx}
                      />
                    ))}
                  </div>
                )}

                {/* État aucun résultat */}
                {!isLoading && recommendations.length > 0 && filteredRecommendations.length === 0 && (
                  <div className="bg-white rounded-xl border border-zinc-200 p-8 shadow-2xs text-center">
                    <p className="text-xs text-zinc-500">
                      Aucune offre ne correspond à vos filtres actuels ("{searchQuery}" - {contractFilter}).
                    </p>
                    <button
                      onClick={() => { setSearchQuery(""); setContractFilter("Tous"); }}
                      className="mt-2 text-xs font-semibold text-emerald-600 hover:underline cursor-pointer"
                    >
                      Réinitialiser les filtres
                    </button>
                  </div>
                )}

                {/* État initial sans sélection */}
                {!isLoading && recommendations.length === 0 && (
                  <div className="bg-white rounded-xl border border-zinc-200 p-10 shadow-2xs flex flex-col items-center justify-center text-center gap-3">
                    <p className="text-xs text-zinc-500 max-w-md">
                      Déposez un CV au format PDF à gauche pour découvrir immédiatement les opportunités qui correspondent à vos compétences.
                    </p>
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

      {/* Modal d'authentification */}
      <AuthModal
        isOpen={isAuthOpen}
        initialTab={authInitialTab}
        initialEmail={authInitialEmail}
        onClose={() => setIsAuthOpen(false)}
        onLoginSuccess={handleLoginSuccess}
      />
    </div>
  );
}

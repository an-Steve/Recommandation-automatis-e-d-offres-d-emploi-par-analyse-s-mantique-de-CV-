import React, { useState, useEffect, useMemo } from "react";
import LeftSidebar from "./components/LeftSidebar";
import CenterWorkspace from "./components/CenterWorkspace";
import RightSidebar from "./components/RightSidebar";
import AuthModal from "./components/AuthModal";
import LandingPage from "./views/LandingPage";
import SettingsPage from "./views/SettingsPage";
import { api } from "./services/api";
import { Toaster, toast } from "sonner";

export default function App() {
  const [activeTab, setActiveTab] = useState("landing"); // 'landing' | 'dashboard' | 'favorites' | 'settings'
  const [isAuthOpen, setIsAuthOpen] = useState(false);
  const [authInitialTab, setAuthInitialTab] = useState("login");
  const [authInitialEmail, setAuthInitialEmail] = useState("");
  const [currentUser, setCurrentUser] = useState(null);

  const [candidates, setCandidates] = useState([]);
  const [currentCandidate, setCurrentCandidate] = useState(null);
  const [recommendations, setRecommendations] = useState([]);
  const [selectedOffer, setSelectedOffer] = useState(null);
  const [bookmarks, setBookmarks] = useState([]);
  const [matchMeta, setMatchMeta] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [loadingStep, setLoadingStep] = useState("");
  const [error, setError] = useState(null);

  // Filtres utilisateur en direct sur le Workspace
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

  // Sélection d'un profil candidat existant
  const handleSelectCandidate = async (candidateId) => {
    setIsLoading(true);
    setLoadingStep("Sélection des meilleures opportunités adaptées à votre profil...");
    setError(null);
    try {
      const res = await api.matchCandidate(candidateId, 8);
      if (res && res.status === "success") {
        setCurrentCandidate(res.candidate);
        setRecommendations(res.result.recommendations);
        if (res.result.recommendations && res.result.recommendations.length > 0) {
          setSelectedOffer(res.result.recommendations[0]);
        }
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
        if (res.result.recommendations && res.result.recommendations.length > 0) {
          setSelectedOffer(res.result.recommendations[0]);
        }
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
        toast.success(`CV de ${res.candidate?.name || 'candidat'} analysé avec succès !`);
      } else {
        setError(res?.message || "Échec de l'analyse du document.");
        toast.error("Échec de l'analyse du document.");
      }
    } catch (err) {
      console.error(err);
      setError("Erreur lors de l'envoi du document.");
      toast.error("Erreur de connexion lors de l'envoi du CV.");
    } finally {
      setIsLoading(false);
    }
  };

  const handleToggleBookmark = (offerId) => {
    setBookmarks((prev) => {
      const exists = prev.includes(offerId);
      if (exists) {
        return prev.filter((id) => id !== offerId);
      } else {
        return [...prev, offerId];
      }
    });
  };

  const handleLoginSuccess = (userObj) => {
    setCurrentUser(userObj);
    if (userObj.candidateId) {
      handleSelectCandidate(userObj.candidateId);
    }
    setActiveTab("dashboard");
    toast.success(`Bienvenue, ${userObj.name || userObj.email} !`);
  };

  const handleOpenAuth = (tab = "login", email = "") => {
    setAuthInitialTab(tab);
    setAuthInitialEmail(email);
    setIsAuthOpen(true);
  };

  const handleLogout = () => {
    setCurrentUser(null);
    toast.info("Vous avez été déconnecté.");
  };

  // 1. Vue d'Accueil Principale (Framer Enrolment DA avec Canvas 3D & Options Auth)
  if (activeTab === "landing") {
    return (
      <>
        <Toaster position="top-right" theme="dark" richColors />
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

  // 2. Application SaaS Workspace (Architecture 3-Colonnes inspirée de retouch en DA Enrolment)
  return (
    <div className="h-screen w-screen overflow-hidden bg-black text-zinc-100 flex flex-row font-sans selection:bg-cyan-500/20 selection:text-cyan-300">
      <Toaster position="top-right" theme="dark" richColors />

      {/* Colonne 1 : Left Sidebar (Outils, Navigation, Filtres Rapides, Session) */}
      <LeftSidebar
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        currentUser={currentUser}
        contractFilter={contractFilter}
        onContractFilterChange={setContractFilter}
        candidates={candidates}
        currentCandidate={currentCandidate}
        onSelectCandidate={handleSelectCandidate}
        bookmarksCount={bookmarks.length}
        onOpenAuth={() => handleOpenAuth("login")}
        onLogout={handleLogout}
      />

      {/* Colonne 2 : Workspace Central ou Page de Réglages */}
      {activeTab === "settings" ? (
        <SettingsPage
          currentUser={currentUser}
          onUpdateUser={(updated) => setCurrentUser(updated)}
        />
      ) : (
        <CenterWorkspace
          currentCandidate={currentCandidate}
          recommendations={recommendations}
          matchMeta={matchMeta}
          isLoading={isLoading}
          loadingStep={loadingStep}
          error={error}
          searchQuery={searchQuery}
          onSearchChange={setSearchQuery}
          contractFilter={contractFilter}
          onContractFilterChange={setContractFilter}
          onUploadFile={handleUploadFile}
          selectedOffer={selectedOffer}
          onSelectOffer={setSelectedOffer}
          bookmarks={bookmarks}
          onToggleBookmark={handleToggleBookmark}
          currentUser={currentUser}
        />
      )}

      {/* Colonne 3 : Right Sidebar (Inspecteur Contextuel de l'Offre Sélectionnée) */}
      {activeTab !== "settings" && (
        <RightSidebar
          selectedOffer={selectedOffer}
          onClose={() => setSelectedOffer(null)}
          candidate={currentCandidate}
          isBookmarked={selectedOffer ? bookmarks.includes(selectedOffer.id) : false}
          onToggleBookmark={handleToggleBookmark}
        />
      )}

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

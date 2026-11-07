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

  const [currentCandidate, setCurrentCandidate] = useState(null);
  const [hasMatched, setHasMatched] = useState(false);
  const [recommendations, setRecommendations] = useState([]);
  const [selectedOffer, setSelectedOffer] = useState(null);
  const [bookmarks, setBookmarks] = useState([]);
  const [matchMeta, setMatchMeta] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isMatchingLoading, setIsMatchingLoading] = useState(false);
  const [loadingStep, setLoadingStep] = useState("");
  const [error, setError] = useState(null);

  // Filtres utilisateur en direct sur le Workspace
  const [searchQuery, setSearchQuery] = useState("");
  const [contractFilter, setContractFilter] = useState("Tous");

  // Upload et analyse pas-à-pas d'un CV
  const handleUploadFile = async (file) => {
    setIsLoading(true);
    setLoadingStep("Analyse et extraction structurée de votre CV...");
    setError(null);
    try {
      // 1. Tente l'extraction seule pour visualisation pas-à-pas
      let res;
      try {
        res = await api.parseCv(file);
      } catch (parseErr) {
        // Fallback sur uploadAndMatch si besoin
        res = await api.uploadAndMatch(file, 8);
      }

      if (res && (res.candidate || res.status === "success")) {
        const candidateProfile = res.candidate;
        setCurrentCandidate(candidateProfile);
        setHasMatched(false);
        setSelectedOffer(null);
        setRecommendations([]);

        if (candidateProfile?.name) {
          setCurrentUser((prev) => ({
            ...prev,
            name: candidateProfile.name,
            contract: candidateProfile.target_contract || prev?.contract || "Alternance"
          }));
        }
        toast.success(`CV de ${candidateProfile?.name || 'candidat'} extrait avec succès ! Vérifiez les éléments ci-dessous.`);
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

  // Lancement du traitement matching (action explicite demandée par l'utilisateur)
  const handleLaunchMatching = async () => {
    if (!currentCandidate) {
      toast.error("Veuillez d'abord déposer un CV.");
      return;
    }

    setIsMatchingLoading(true);
    setError(null);
    try {
      let res;
      if (currentCandidate.candidate_id) {
        res = await api.matchCandidate(currentCandidate.candidate_id, 8);
      } else {
        res = await api.matchProfile(currentCandidate, 8);
      }

      if (res && res.status === "success" && res.result?.recommendations) {
        setRecommendations(res.result.recommendations);
        if (res.result.recommendations.length > 0) {
          setSelectedOffer(res.result.recommendations[0]);
        }
        setMatchMeta({
          total_eligible: res.result.total_eligible_offers,
          latency_ms: res.result.execution_latency_ms,
        });
        setHasMatched(true);
        toast.success(`Matching calculé avec succès : ${res.result.recommendations.length} opportunités identifiées !`);
      } else {
        setError(res?.message || "Impossible de calculer les recommandations.");
        toast.error("Erreur lors du calcul du matching.");
      }
    } catch (err) {
      console.error(err);
      setError("Erreur lors du calcul du matching.");
      toast.error("Erreur de connexion lors du matching.");
    } finally {
      setIsMatchingLoading(false);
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

  const handleLoginSuccess = async (userObj) => {
    setCurrentUser(userObj);
    // Pour les comptes test, on charge directement le CV pour le faire visualiser avec le bouton de traitement
    const candidateId = userObj.candidateId || (userObj.email?.includes("ahounou") ? "cv_ahounouevrard" : userObj.email?.includes("rosa") ? "cv_rosaadrien" : null);
    if (candidateId) {
      try {
        const cRes = await api.getCandidate(candidateId);
        if (cRes && cRes.candidate) {
          setCurrentCandidate(cRes.candidate);
          setHasMatched(false);
          setRecommendations([]);
          setSelectedOffer(null);
        }
      } catch (e) {
        console.warn("Profil test non chargé :", e);
      }
    }
    setActiveTab("dashboard");
    toast.success(`Bienvenue, ${userObj.name || userObj.email} ! Votre profil est prêt pour le matching.`);
  };

  const handleGoToDashboard = async () => {
    // Si aucun profil n'est chargé, on précharge le profil test (Evrard Ahounou) pour visualiser directement son CV extrait
    if (!currentCandidate) {
      try {
        const cRes = await api.getCandidate("cv_ahounouevrard");
        if (cRes && cRes.candidate) {
          setCurrentCandidate(cRes.candidate);
          setHasMatched(false);
          setRecommendations([]);
          setSelectedOffer(null);
          if (!currentUser) {
            setCurrentUser({
              name: cRes.candidate.nom || "Evrard Ahounou",
              email: "evrard.ahounou@master2-ia.fr",
              contract: cRes.candidate.type_contrat_cible || "Alternance",
              role: cRes.candidate.poste_cible || "Alternance Systèmes, Réseaux & Data"
            });
          }
        }
      } catch (e) {
        console.warn("Préchargement profil test :", e);
      }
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
    setCurrentCandidate(null);
    setRecommendations([]);
    setSelectedOffer(null);
    setHasMatched(false);
    toast.info("Vous avez été déconnecté.");
  };

  // 1. Vue d'Accueil Principale (Framer Enrolment DA avec Canvas 3D & Options Auth)
  if (activeTab === "landing") {
    return (
      <>
        <Toaster position="top-right" theme="dark" richColors />
        <LandingPage
          currentUser={currentUser}
          onGoToDashboard={handleGoToDashboard}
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

  // 2. Application SaaS Workspace (Architecture 3-Colonnes en DA Enrolment)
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
          onLaunchMatching={handleLaunchMatching}
          isMatchingLoading={isMatchingLoading}
          hasMatched={hasMatched}
          selectedOffer={selectedOffer}
          onSelectOffer={setSelectedOffer}
          bookmarks={bookmarks}
          onToggleBookmark={handleToggleBookmark}
          currentUser={currentUser}
        />
      )}

      {/* Colonne 3 : Right Sidebar (Inspecteur d'Offre ou Centre de Lancement Matching) */}
      {activeTab !== "settings" && (
        <RightSidebar
          selectedOffer={selectedOffer}
          onClose={() => setSelectedOffer(null)}
          candidate={currentCandidate}
          isBookmarked={selectedOffer ? bookmarks.includes(selectedOffer.id) : false}
          onToggleBookmark={handleToggleBookmark}
          onLaunchMatching={handleLaunchMatching}
          isMatchingLoading={isMatchingLoading}
          hasMatched={hasMatched}
          recommendationsCount={recommendations.length}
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

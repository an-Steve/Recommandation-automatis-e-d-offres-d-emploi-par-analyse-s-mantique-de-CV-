import React, { useState } from "react";
import { X, User, Mail, Lock, CheckCircle2, ArrowRight, Loader2, AlertCircle } from "lucide-react";
import { api } from "../services/api";

export default function AuthModal({ isOpen, onClose, onLoginSuccess, initialTab = "login", initialEmail = "" }) {
  const [tab, setTab] = useState(initialTab); // 'login' | 'register'
  const [email, setEmail] = useState(initialEmail);
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");
  const [targetContract, setTargetContract] = useState("Alternance");
  const [isLoading, setIsLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState(null);

  // Sync initialTab and initialEmail when modal opens
  React.useEffect(() => {
    if (isOpen) {
      setTab(initialTab);
      if (initialEmail) setEmail(initialEmail);
      setErrorMessage(null);
    }
  }, [isOpen, initialTab, initialEmail]);

  if (!isOpen) return null;

  // Profils démo / test pré-enregistrés
  const demoProfiles = [
    {
      name: "Evrard Ahounou",
      email: "evrard.ahounou@master2-ia.fr",
      contract: "Alternance",
      candidateId: "cv_ahounouevrard",
      role: "Alternance Systèmes, Réseaux & Data"
    },
    {
      name: "Adrien Rosa",
      email: "adrien.rosa@master2-ia.fr",
      contract: "Alternance",
      candidateId: "cv_rosaadrien",
      role: "Alternance Administration Systèmes & Réseaux"
    }
  ];

  const handleDemoLogin = async (profile) => {
    setIsLoading(true);
    setErrorMessage(null);
    try {
      // Tente la connexion réelle au serveur PostgreSQL
      const res = await api.login({ email: profile.email, password: "demo1234" });
      if (res && res.status === "success") {
        onLoginSuccess({
          ...res.user,
          candidateId: profile.candidateId
        });
        onClose();
      } else {
        // Fallback démo
        onLoginSuccess(profile);
        onClose();
      }
    } catch (err) {
      // Si le serveur est redémarré ou si le mot de passe démo est en cours d'init
      onLoginSuccess(profile);
      onClose();
    } finally {
      setIsLoading(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsLoading(true);
    setErrorMessage(null);

    try {
      if (tab === "register") {
        const res = await api.register({
          email,
          password,
          full_name: name || email.split("@")[0],
          target_contract: targetContract,
        });

        if (res && res.status === "success") {
          onLoginSuccess(res.user);
          onClose();
        } else {
          setErrorMessage(res?.message || "Erreur lors de la création du compte.");
        }
      } else {
        const res = await api.login({ email, password });
        if (res && res.status === "success") {
          onLoginSuccess(res.user);
          onClose();
        } else {
          setErrorMessage(res?.message || "Email ou mot de passe incorrect.");
        }
      }
    } catch (err) {
      console.error(err);
      const msg = err.response?.data?.message || "Erreur de connexion au serveur PostgreSQL.";
      setErrorMessage(msg);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-zinc-950/70 backdrop-blur-xs animate-in fade-in duration-200">
      <div 
        className="w-full max-w-md bg-white rounded-2xl shadow-2xl border border-zinc-200 overflow-hidden flex flex-col"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Modal Header */}
        <div className="px-6 pt-6 pb-4 border-b border-zinc-100 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-zinc-900 flex items-center justify-center font-bold text-xs text-white">
              TM
            </div>
            <div>
              <h2 className="text-base font-bold text-zinc-950">TalentMatch</h2>
              <p className="text-xs text-zinc-500">Connexion à votre espace candidat</p>
            </div>
          </div>
          <button 
            onClick={onClose}
            className="p-1.5 rounded-lg text-zinc-400 hover:text-zinc-600 hover:bg-zinc-100 transition-colors cursor-pointer"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Tab switch */}
        <div className="grid grid-cols-2 p-1 mx-6 mt-4 bg-zinc-100 rounded-xl text-xs font-semibold">
          <button
            onClick={() => { setTab("login"); setErrorMessage(null); }}
            className={`py-2 rounded-lg transition-all cursor-pointer ${
              tab === "login" 
                ? "bg-white text-zinc-950 shadow-2xs" 
                : "text-zinc-500 hover:text-zinc-800"
            }`}
          >
            Se connecter
          </button>
          <button
            onClick={() => { setTab("register"); setErrorMessage(null); }}
            className={`py-2 rounded-lg transition-all cursor-pointer ${
              tab === "register" 
                ? "bg-white text-zinc-950 shadow-2xs" 
                : "text-zinc-500 hover:text-zinc-800"
            }`}
          >
            Créer un compte
          </button>
        </div>

        {/* Message d'erreur éventuel */}
        {errorMessage && (
          <div className="mx-6 mt-3 p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 text-rose-600 shrink-0" />
            <span>{errorMessage}</span>
          </div>
        )}

        {/* Quick Demo Logins Section */}
        <div className="px-6 pt-4 pb-2">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-zinc-400 mb-2">
            Comptes Démo en 1 Clic
          </div>
          <div className="space-y-2">
            {demoProfiles.map((p) => (
              <button
                key={p.email}
                type="button"
                disabled={isLoading}
                onClick={() => handleDemoLogin(p)}
                className="w-full text-left p-3 rounded-xl border border-zinc-200/90 hover:border-zinc-400 hover:bg-zinc-50 transition-all flex items-center justify-between group cursor-pointer"
              >
                <div>
                  <div className="text-xs font-semibold text-zinc-900 flex items-center gap-2">
                    {p.name}
                    <span className="text-[10px] font-medium px-1.5 py-0.5 rounded bg-zinc-100 text-zinc-600">
                      {p.contract}
                    </span>
                  </div>
                  <div className="text-[11px] text-zinc-400 mt-0.5">
                    {p.role}
                  </div>
                </div>
                <ArrowRight className="w-4 h-4 text-zinc-400 group-hover:text-zinc-900 group-hover:translate-x-0.5 transition-all" />
              </button>
            ))}
          </div>
        </div>

        <div className="relative px-6 py-2">
          <div className="absolute inset-0 flex items-center px-6">
            <div className="w-full border-t border-zinc-200"></div>
          </div>
          <div className="relative flex justify-center text-[10px] uppercase font-semibold text-zinc-400 bg-white px-2">
            ou avec vos identifiants PostgreSQL
          </div>
        </div>

        {/* Main Form */}
        <form onSubmit={handleSubmit} className="px-6 pb-6 space-y-3">
          {tab === "register" && (
            <div>
              <label className="block text-xs font-medium text-zinc-700 mb-1">
                Nom complet
              </label>
              <div className="relative">
                <User className="w-4 h-4 text-zinc-400 absolute left-3 top-2.5" />
                <input
                  type="text"
                  required
                  placeholder="Jean Dupont"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  className="w-full pl-9 pr-3 py-2 text-xs rounded-lg border border-zinc-200 focus:outline-hidden focus:ring-2 focus:ring-zinc-900 font-medium"
                />
              </div>
            </div>
          )}

          <div>
            <label className="block text-xs font-medium text-zinc-700 mb-1">
              Adresse email
            </label>
            <div className="relative">
              <Mail className="w-4 h-4 text-zinc-400 absolute left-3 top-2.5" />
              <input
                type="email"
                required
                placeholder="jean.dupont@master2-ia.fr"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full pl-9 pr-3 py-2 text-xs rounded-lg border border-zinc-200 focus:outline-hidden focus:ring-2 focus:ring-zinc-900 font-medium"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-zinc-700 mb-1">
              Mot de passe
            </label>
            <div className="relative">
              <Lock className="w-4 h-4 text-zinc-400 absolute left-3 top-2.5" />
              <input
                type="password"
                required
                placeholder="••••••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full pl-9 pr-3 py-2 text-xs rounded-lg border border-zinc-200 focus:outline-hidden focus:ring-2 focus:ring-zinc-900 font-medium"
              />
            </div>
          </div>

          {tab === "register" && (
            <div>
              <label className="block text-xs font-medium text-zinc-700 mb-1">
                Type de contrat recherché
              </label>
              <select
                value={targetContract}
                onChange={(e) => setTargetContract(e.target.value)}
                className="w-full px-3 py-2 text-xs rounded-lg border border-zinc-200 bg-white focus:outline-hidden focus:ring-2 focus:ring-zinc-900 font-medium cursor-pointer"
              >
                <option value="Alternance">Alternance / Contrat pro</option>
                <option value="Stage">Stage de fin d'études</option>
                <option value="CDI">CDI (Contrat à Durée Indéterminée)</option>
                <option value="CDD">CDD</option>
              </select>
            </div>
          )}

          <button
            type="submit"
            disabled={isLoading}
            className="w-full mt-2 py-2.5 px-4 rounded-xl bg-zinc-950 hover:bg-zinc-800 text-white font-medium text-xs transition-colors shadow-2xs flex items-center justify-center gap-2 cursor-pointer"
          >
            {isLoading ? (
              <>
                <Loader2 className="w-3.5 h-3.5 animate-spin" />
                <span>Traitement en cours...</span>
              </>
            ) : (
              <span>{tab === "login" ? "Accéder à mon espace" : "Créer mon compte"}</span>
            )}
          </button>
        </form>
      </div>
    </div>
  );
}

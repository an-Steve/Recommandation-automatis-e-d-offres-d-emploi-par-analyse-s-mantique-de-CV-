import React, { useState } from "react";
import { X, User, Mail, Lock, Sparkles, CheckCircle2, ShieldCheck, ArrowRight } from "lucide-react";

export default function AuthModal({ isOpen, onClose, onLoginSuccess }) {
  const [tab, setTab] = useState("login"); // 'login' | 'register'
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");
  const [targetContract, setTargetContract] = useState("Alternance");

  if (!isOpen) return null;

  // Profils démo pré-enregistrés
  const demoProfiles = [
    {
      name: "Ahounou Evrard",
      email: "ahounou.evrard@master2-ia.fr",
      contract: "Alternance",
      candidateId: "cv_ahounou_evrard_1772658820",
      role: "Alternant M2 IA & Data Engineering"
    },
    {
      name: "Sami Benali",
      email: "sami.benali@master2-ia.fr",
      contract: "CDI",
      candidateId: "cv_sami_benali_1772658821",
      role: "Data Scientist NLP / LLM"
    }
  ];

  const handleDemoLogin = (profile) => {
    const userObj = {
      name: profile.name,
      email: profile.email,
      contract: profile.contract,
      candidateId: profile.candidateId,
      role: profile.role
    };
    onLoginSuccess(userObj);
    onClose();
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    const userObj = {
      name: name || (tab === "login" ? email.split("@")[0] : "Candidat IA"),
      email: email || "user@master2-ia.fr",
      contract: targetContract,
      role: "Candidat IA / Data"
    };
    onLoginSuccess(userObj);
    onClose();
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-zinc-950/70 backdrop-blur-xs animate-in fade-in duration-200">
      <div 
        className="w-full max-w-md bg-white rounded-2xl shadow-2xl border border-zinc-200 overflow-hidden flex flex-col"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Modal Header */}
        <div className="px-6 pt-6 pb-4 border-b border-zinc-100 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-emerald-600">
              <Sparkles className="w-4 h-4" />
            </div>
            <div>
              <h2 className="text-base font-semibold text-zinc-900">Catalyst Recrutement</h2>
              <p className="text-xs text-zinc-500">Plateforme SaaS de matching IA</p>
            </div>
          </div>
          <button 
            onClick={onClose}
            className="p-1.5 rounded-lg text-zinc-400 hover:text-zinc-600 hover:bg-zinc-100 transition-colors"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Tab switch */}
        <div className="grid grid-cols-2 p-1.5 mx-6 mt-4 bg-zinc-100 rounded-xl text-xs font-semibold">
          <button
            onClick={() => setTab("login")}
            className={`py-2 rounded-lg transition-all ${
              tab === "login" 
                ? "bg-white text-zinc-900 shadow-xs" 
                : "text-zinc-500 hover:text-zinc-800"
            }`}
          >
            Se connecter
          </button>
          <button
            onClick={() => setTab("register")}
            className={`py-2 rounded-lg transition-all ${
              tab === "register" 
                ? "bg-white text-zinc-900 shadow-xs" 
                : "text-zinc-500 hover:text-zinc-800"
            }`}
          >
            Créer un compte
          </button>
        </div>

        {/* Quick Demo Logins Section */}
        <div className="px-6 pt-4 pb-2">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-zinc-400 mb-2">
            Comptes Démo Instantanés (M2 IA)
          </div>
          <div className="space-y-2">
            {demoProfiles.map((p) => (
              <button
                key={p.email}
                type="button"
                onClick={() => handleDemoLogin(p)}
                className="w-full text-left p-3 rounded-xl border border-zinc-200/90 hover:border-emerald-500 hover:bg-emerald-50/30 transition-all flex items-center justify-between group"
              >
                <div>
                  <div className="text-xs font-semibold text-zinc-900 group-hover:text-emerald-700 flex items-center gap-2">
                    {p.name}
                    <span className="text-[10px] font-medium px-1.5 py-0.5 rounded bg-zinc-100 text-zinc-600 group-hover:bg-emerald-100 group-hover:text-emerald-800">
                      {p.contract}
                    </span>
                  </div>
                  <div className="text-[11px] text-zinc-400 mt-0.5">
                    {p.role}
                  </div>
                </div>
                <ArrowRight className="w-4 h-4 text-zinc-400 group-hover:text-emerald-600 group-hover:translate-x-0.5 transition-all" />
              </button>
            ))}
          </div>
        </div>

        <div className="relative px-6 py-2">
          <div className="absolute inset-0 flex items-center px-6">
            <div className="w-full border-t border-zinc-200"></div>
          </div>
          <div className="relative flex justify-center text-[10px] uppercase font-semibold text-zinc-400 bg-white px-2">
            ou par formulaire
          </div>
        </div>

        {/* Main Form */}
        <form onSubmit={handleSubmit} className="px-6 pb-6 space-y-3.5">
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
                  className="w-full pl-9 pr-3 py-2 text-xs rounded-lg border border-zinc-200 focus:outline-hidden focus:ring-2 focus:ring-emerald-500 focus:border-transparent"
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
                className="w-full pl-9 pr-3 py-2 text-xs rounded-lg border border-zinc-200 focus:outline-hidden focus:ring-2 focus:ring-emerald-500 focus:border-transparent"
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
                className="w-full pl-9 pr-3 py-2 text-xs rounded-lg border border-zinc-200 focus:outline-hidden focus:ring-2 focus:ring-emerald-500 focus:border-transparent"
              />
            </div>
          </div>

          {tab === "register" && (
            <div>
              <label className="block text-xs font-medium text-zinc-700 mb-1">
                Type de contrat cible recherché
              </label>
              <select
                value={targetContract}
                onChange={(e) => setTargetContract(e.target.value)}
                className="w-full px-3 py-2 text-xs rounded-lg border border-zinc-200 bg-white focus:outline-hidden focus:ring-2 focus:ring-emerald-500"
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
            className="w-full mt-2 py-2.5 px-4 rounded-xl bg-zinc-950 hover:bg-zinc-800 text-white font-medium text-xs transition-colors shadow-sm flex items-center justify-center gap-2"
          >
            {tab === "login" ? "Accéder à mon espace" : "Créer mon profil candidat"}
          </button>
        </form>
      </div>
    </div>
  );
}

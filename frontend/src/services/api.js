import axios from "axios";

// URL de l'API configurable au build (Docker : VITE_API_BASE_URL=/api, proxifié par Nginx)
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:5000/api";

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
  timeout: 120000,
});

// Jeton d'administration (routes de scraping) : saisi une fois par l'utilisateur, gardé le temps de l'onglet.
const ADMIN_TOKEN_KEY = "jobmatch_admin_token";
export const adminToken = {
  get: () => sessionStorage.getItem(ADMIN_TOKEN_KEY) || "",
  set: (value) => sessionStorage.setItem(ADMIN_TOKEN_KEY, value || ""),
  clear: () => sessionStorage.removeItem(ADMIN_TOKEN_KEY),
};

export const api = {
  async getHealth() {
    const res = await apiClient.get("/health");
    return res.data;
  },

  // `selection` (facultatif) : { secteur, source, contract, region } -> les compteurs tiennent compte des autres filtres choisis.
  async getFilterOptions(selection = {}) {
    const params = {};
    Object.entries(selection).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== "") params[k] = v;
    });
    const res = await apiClient.get("/filters", { params });
    return res.data;
  },

  async getSectors() {
    const res = await apiClient.get("/sectors");
    return res.data;
  },

  async listJobs(params = {}) {
    const res = await apiClient.get("/jobs", { params });
    return res.data;
  },

  async searchVectorJobs({ query, secteur, source, top_k = 100 }) {
    const res = await apiClient.post("/jobs/search-vector", {
      query,
      secteur: secteur || undefined,
      source: source || undefined,
      top_k,
    });
    return res.data;
  },

  async recommendAsync({ file, contracts = [], top_k = 5, sources = [], regions = [], overrides = null }) {
    const formData = new FormData();
    formData.append("cv", file);
    formData.append("desired_contract_types", contracts.join(","));
    formData.append("top_k", top_k.toString());
    formData.append("async", "true");
    if (sources && sources.length > 0) formData.append("sources", sources.join(","));
    if (regions && regions.length > 0) formData.append("regions", regions.join(","));
    if (overrides?.domain) formData.append("override_domain", overrides.domain);
    if (overrides?.target_role) formData.append("override_target_role", overrides.target_role);
    if (Array.isArray(overrides?.competences) && overrides.competences.length > 0) {
      formData.append("override_competences", overrides.competences.join(","));
    }

    const res = await apiClient.post("/recommend", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    return res.data;
  },

  async getRecommendJob(jobId) {
    const res = await apiClient.get(`/recommend/jobs/${jobId}`);
    return res.data;
  },

  async recommendSync({ file, contracts = [], top_k = 5, sources = [], regions = [], overrides = null }) {
    const formData = new FormData();
    formData.append("cv", file);
    formData.append("desired_contract_types", contracts.join(","));
    formData.append("top_k", top_k.toString());
    if (sources && sources.length > 0) formData.append("sources", sources.join(","));
    if (regions && regions.length > 0) formData.append("regions", regions.join(","));
    if (overrides?.domain) formData.append("override_domain", overrides.domain);
    if (overrides?.target_role) formData.append("override_target_role", overrides.target_role);
    if (Array.isArray(overrides?.competences) && overrides.competences.length > 0) {
      formData.append("override_competences", overrides.competences.join(","));
    }

    const res = await apiClient.post("/recommend", formData, {
      headers: { "Content-Type": "multipart/form-data" },
      timeout: 180000,
    });
    return res.data;
  },

  // Sans limit_per_source ni date : plafond du serveur et collecte depuis la dernière mise à jour
  async scrapeDaily({ secteur, sources, limit_per_source, query, date, regions }) {
    const res = await apiClient.post("/jobs/scrape-daily", {
      secteur,
      sources,
      limit_per_source: limit_per_source || undefined,
      query: query || undefined,
      date: date || undefined,
      regions: regions || undefined,
    }, {
      timeout: 360000,
      headers: adminToken.get() ? { "X-Admin-Token": adminToken.get() } : {},
    });
    return res.data;
  },

  // --- Lettres de motivation ---
  async uploadCandidateCv(file) {
    const formData = new FormData();
    formData.append("file", file);
    const res = await apiClient.post("/candidates/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" },
      timeout: 120000,
    });
    return res.data;
  },

  async generateCoverLetter(payload) {
    const res = await apiClient.post("/cover-letters/generate", payload, {
      timeout: 600000,
    });
    return res.data;
  },

  // Droit à l'effacement (RGPD) : supprime profil, recommandations et lettres liés à ce CV
  async deleteMyData(cvId) {
    const res = await apiClient.delete(`/candidates/${encodeURIComponent(cvId)}`);
    return res.data;
  },
};

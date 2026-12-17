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

export const api = {
  // --- Authentification & Comptes Utilisateurs (Table `users` PostgreSQL) ---
  async register({ email, password, full_name, target_contract }) {
    const res = await apiClient.post("/auth/register", {
      email,
      password,
      full_name,
      target_contract,
    });
    return res.data;
  },

  async login({ email, password }) {
    const res = await apiClient.post("/auth/login", {
      email,
      password,
    });
    return res.data;
  },

  async getDemoUsers() {
    const res = await apiClient.get("/auth/demo-users");
    return res.data;
  },

  // --- Candidats & Profils ---
  async getCandidates() {
    const res = await apiClient.get("/candidates");
    return res.data;
  },

  async getCandidate(candidateId) {
    const res = await apiClient.get(`/candidates/${candidateId}`);
    return res.data;
  },

  async matchCandidate(candidateId, topK = 8) {
    const res = await apiClient.post(`/match/candidate/${candidateId}?top_k=${topK}`);
    return res.data;
  },

  async parseCv(file) {
    const formData = new FormData();
    formData.append("file", file);

    const res = await apiClient.post("/cv/parse", formData, {
      headers: {
        "Content-Type": "multipart/form-data",
      },
    });
    return res.data;
  },

  async matchProfile(candidate, topK = 8) {
    const res = await apiClient.post(`/match/profile?top_k=${topK}`, {
      candidate,
    });
    return res.data;
  },

  async uploadAndMatch(file, topK = 8) {
    const formData = new FormData();
    formData.append("file", file);

    const res = await apiClient.post(`/match/upload?top_k=${topK}`, formData, {
      headers: {
        "Content-Type": "multipart/form-data",
      },
    });
    return res.data;
  },

  async explainMatch(candidate, recommendation) {
    const res = await apiClient.post("/match/explain", {
      candidate,
      recommendation,
    });
    return res.data;
  },

  // --- Endpoints Streamlit & LangGraph StateGraph ---
  async getHealth() {
    const res = await apiClient.get("/health");
    return res.data;
  },

  async getFilterOptions() {
    const res = await apiClient.get("/filters");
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

  async scrapeDaily({ secteur, sources, limit_per_source = 20, query, date, regions }) {
    const res = await apiClient.post("/jobs/scrape-daily", {
      secteur,
      sources,
      limit_per_source,
      query: query || undefined,
      date: date || undefined,
      regions: regions || undefined,
    }, {
      timeout: 360000,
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

  async listCoverLetters(cvId) {
    const res = await apiClient.get(`/candidates/${cvId}/cover-letters`);
    return res.data;
  },
};

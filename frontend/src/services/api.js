import axios from "axios";

const API_BASE_URL = "http://127.0.0.1:5000/api";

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
};

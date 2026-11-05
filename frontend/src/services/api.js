import axios from "axios";

const API_BASE_URL = "http://127.0.0.1:5000/api";

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
  timeout: 120000, // 2 minutes max pour parsing Docling à froid
});

export const api = {
  // Liste des 66 candidats pré-parsés
  async getCandidates() {
    const res = await apiClient.get("/candidates");
    return res.data;
  },

  // Récupération des détails d'un candidat
  async getCandidate(candidateId) {
    const res = await apiClient.get(`/candidates/${candidateId}`);
    return res.data;
  },

  // Matching pour un candidat existant
  async matchCandidate(candidateId, topK = 5) {
    const res = await apiClient.post(`/match/candidate/${candidateId}?top_k=${topK}`);
    return res.data;
  },

  // Upload d'un nouveau CV PDF et matching
  async uploadAndMatch(file, topK = 5) {
    const formData = new FormData();
    formData.append("file", file);

    const res = await apiClient.post(`/match/upload?top_k=${topK}`, formData, {
      headers: {
        "Content-Type": "multipart/form-data",
      },
    });
    return res.data;
  },

  // Explication conversationnelle par le LLM local
  async explainMatch(candidate, recommendation) {
    const res = await apiClient.post("/match/explain", {
      candidate,
      recommendation,
    });
    return res.data;
  },
};

"""
src/api/recommend_jobs.py
Tâches de recommandation en arrière-plan (mode asynchrone de POST /api/recommend).

Une requête dure plusieurs minutes avec le LLM local : plutôt que de bloquer la connexion HTTP, le serveur
répond tout de suite avec un `job_id`, traite le CV dans un thread et expose l'avancement réel (nœud du graphe
LangGraph en cours). Les tâches vivent en mémoire (une heure) : un redémarrage du serveur les efface.
"""

import threading
import time
import uuid
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

MAX_JOBS = 50
JOB_TTL_S = 3600

# Étapes du graphe, dans l'ordre. progress = part du travail terminée une fois l'étape finie (d'après les
# durées mesurées : extraction ~15 %, reranking ~30 %, explications ~45 %).
STAGE_LABELS = {
    "parse": "Lecture de votre CV",
    "extract": "Extraction de votre profil",
    "retrieve": "Recherche des offres proches",
    "widen": "Élargissement de la recherche",
    "rerank": "Classement des offres",
    "explain": "Rédaction des explications",
    "validate": "Vérification des explications",
}
PROGRESS_AFTER = {"parse": 0.03, "extract": 0.18, "retrieve": 0.24, "widen": 0.24, "rerank": 0.54,
                  "explain": 0.97, "validate": 0.99}
NEXT_STAGE = {"parse": "extract", "extract": "retrieve", "retrieve": "rerank", "widen": "retrieve",
              "rerank": "explain", "explain": "validate"}


@dataclass
class RecommendJob:
    id: str
    status: str = "queued"          # queued | running | done | error
    stage: Optional[str] = None     # étape en cours (clé de STAGE_LABELS)
    progress: float = 0.0
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    error_status: int = 500         # code HTTP qu'aurait renvoyé la version synchrone (422 : CV illisible)
    created: float = field(default_factory=time.time)

    def to_dict(self) -> Dict[str, Any]:
        done = self.status in ("done", "error")
        return {
            "job_id": self.id, "status": self.status, "stage": self.stage,
            "label": STAGE_LABELS.get(self.stage or "", "En attente de traitement" if self.status == "queued" else ""),
            "progress": 1.0 if self.status == "done" else round(self.progress, 3),
            "elapsed_s": round(time.time() - self.created, 1),
            "result": self.result, "error": self.error, "error_status": self.error_status if done and self.error else None,
        }


class JobStore:
    """Tâches en mémoire, bornées en nombre et en durée de vie."""

    def __init__(self, max_jobs: int = MAX_JOBS, ttl_s: float = JOB_TTL_S):
        self._jobs: "OrderedDict[str, RecommendJob]" = OrderedDict()
        self._lock = threading.Lock()
        self.max_jobs, self.ttl_s = max_jobs, ttl_s
        # Un seul traitement à la fois : le pipeline sérialise déjà les appels, les autres tâches restent « queued »
        self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="recommend-job")

    def create(self) -> RecommendJob:
        job = RecommendJob(id=uuid.uuid4().hex[:16])
        with self._lock:
            self._purge()
            self._jobs[job.id] = job
        return job

    def get(self, job_id: str) -> Optional[RecommendJob]:
        with self._lock:
            return self._jobs.get(job_id)

    def update(self, job: RecommendJob, **fields: Any) -> None:
        with self._lock:
            for key, value in fields.items():
                setattr(job, key, value)

    def _purge(self) -> None:
        now = time.time()
        for job_id in [i for i, j in self._jobs.items() if now - j.created > self.ttl_s and j.status in ("done", "error")]:
            del self._jobs[job_id]
        while len(self._jobs) >= self.max_jobs:  # les plus anciennes d'abord, jamais une tâche en cours
            oldest = next((i for i, j in self._jobs.items() if j.status in ("done", "error")), None)
            if oldest is None:
                break
            del self._jobs[oldest]

    def advance(self, job: RecommendJob, finished_node: str) -> None:
        """Appelé après chaque nœud du graphe : avance la barre et annonce l'étape suivante."""
        self.update(job, status="running", stage=NEXT_STAGE.get(finished_node, finished_node),
                    progress=max(job.progress, PROGRESS_AFTER.get(finished_node, job.progress)))

"""
src/utils/gpu_manager.py
Gestionnaire centralisé et thread-safe de la VRAM (verrou exclusif,
swapping RAM <-> VRAM et fallback automatique anti-OOM vers CPU).
"""
from __future__ import annotations

import gc
import logging
import threading
from contextlib import contextmanager, nullcontext
from typing import Any, Callable, Dict, Generator, Optional, TypeVar

import torch

from src.utils.hardware_profiler import get_hardware_profile

logger = logging.getLogger(__name__)
T = TypeVar("T")


class GPUModelManager:
    """
    Orchestre l'accès au GPU pour éviter les collisions VRAM (OOM) sous Gunicorn
    multi-threads (--workers 1 --threads 8) et gérer le déchargement des modèles lourds.
    """

    _lock = threading.Lock()
    _active_heavy_model: Optional[str] = None

    @classmethod
    def get_vram_stats(cls) -> Dict[str, Any]:
        """Retourne les métriques VRAM en direct pour /api/health et le monitoring."""
        if not torch.cuda.is_available():
            return {
                "cuda_available": False,
                "active_heavy_model": cls._active_heavy_model,
            }

        try:
            free_bytes, total_bytes = torch.cuda.mem_get_info()
            allocated_bytes = torch.cuda.memory_allocated(0)
            reserved_bytes = torch.cuda.memory_reserved(0)
            return {
                "cuda_available": True,
                "device_name": torch.cuda.get_device_name(0),
                "allocated_mb": round(allocated_bytes / (1024 ** 2), 1),
                "reserved_mb": round(reserved_bytes / (1024 ** 2), 1),
                "free_mb": round(free_bytes / (1024 ** 2), 1),
                "total_mb": round(total_bytes / (1024 ** 2), 1),
                "active_heavy_model": cls._active_heavy_model,
            }
        except Exception as exc:
            logger.warning("Impossible de lire les métriques VRAM : %s", exc)
            return {
                "cuda_available": True,
                "error": str(exc),
                "active_heavy_model": cls._active_heavy_model,
            }

    @classmethod
    def has_enough_free_vram(cls, required_mb: float) -> bool:
        """Vérifie si la VRAM réellement libre suffit avant un chargement."""
        if not torch.cuda.is_available():
            return False
        try:
            free_bytes, _ = torch.cuda.mem_get_info()
            return (free_bytes / (1024 ** 2)) >= required_mb
        except Exception:
            return False

    @classmethod
    def release_vram(cls, model: Any = None, offload_to_cpu: bool = True) -> None:
        """
        Décharge proprement un modèle PyTorch vers la RAM système (ou libère le cache CUDA).
        """
        if model is not None and offload_to_cpu and hasattr(model, "to"):
            try:
                model.to("cpu")
            except Exception as exc:
                logger.debug("Offload CPU ignoré pour %s : %s", type(model).__name__, exc)

        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            try:
                torch.cuda.ipc_collect()
            except Exception:
                pass

    @classmethod
    @contextmanager
    def exclusive_gpu_slot(
        cls,
        task_name: str,
        model: Any = None,
        offload_after: Optional[bool] = None,
    ) -> Generator[str, None, None]:
        """
        Acquiert un slot GPU exclusif pour une tâche lourde (Docling, LLM, batch GLiNER).
        - Sur GPU_ENTRY / GPU_MID : sérialise via threading.Lock et décharge vers CPU en sortie.
        - Sur GPU_HIGH / CPU_HIGH : pas de verrou bloquant.
        Retourne le device cible ('cuda' | 'mps' | 'cpu').
        """
        profile = get_hardware_profile()
        should_offload = profile.offload_heavy_models if offload_after is None else offload_after
        lock_ctx = cls._lock if profile.use_gpu_lock else nullcontext()

        with lock_ctx:
            cls._active_heavy_model = task_name
            target_device = profile.device
            if model is not None and target_device != "cpu" and hasattr(model, "to"):
                try:
                    model.to(target_device)
                except torch.cuda.OutOfMemoryError:
                    logger.warning(
                        "CUDA OOM lors du chargement de '%s' -> bascule CPU.", task_name
                    )
                    cls.release_vram(model=model, offload_to_cpu=True)
                    target_device = "cpu"
            try:
                yield target_device
            finally:
                cls._active_heavy_model = None
                if should_offload:
                    cls.release_vram(model=model, offload_to_cpu=True)

    @classmethod
    def run_with_cuda_fallback(
        cls,
        gpu_fn: Callable[[], T],
        cpu_fallback_fn: Callable[[], T],
        task_name: str = "inference",
    ) -> T:
        """
        Exécute gpu_fn ; en cas de torch.cuda.OutOfMemoryError, vide la VRAM
        et bascule proprement sur cpu_fallback_fn au lieu de renvoyer une erreur 500.
        """
        try:
            return gpu_fn()
        except torch.cuda.OutOfMemoryError:
            logger.warning(
                "CUDA OutOfMemoryError pendant '%s' -> nettoyage VRAM et fallback CPU.",
                task_name,
            )
            cls.release_vram()
            return cpu_fallback_fn()

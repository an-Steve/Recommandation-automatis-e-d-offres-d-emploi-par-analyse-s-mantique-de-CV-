"""
src/utils/hardware_profiler.py
Détection matérielle automatique (CUDA / Apple MPS / CPU) et sélection
d'un profil d'exécution optimal (tiers) pour toute machine.
"""
from __future__ import annotations

import logging
import os
import platform
from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Optional

import torch

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class HardwareProfile:
    """Profil matériel calculé au démarrage pour piloter tous les moteurs IA."""

    tier: str  # cpu_low | cpu_high | apple_mps | gpu_entry | gpu_mid | gpu_high
    device: str  # cuda | mps | cpu
    device_name: str
    vram_total_gb: float
    ram_total_gb: float
    cpu_cores: int
    bf16_supported: bool
    torch_dtype_name: str  # bfloat16 | float16 | float32
    onnx_providers: List[str]
    gliner_batch_size: int
    embed_batch_size: int
    docling_batch_size: int
    use_gpu_lock: bool
    offload_heavy_models: bool
    recommended_llm: str

    @property
    def torch_dtype(self) -> torch.dtype:
        mapping = {
            "bfloat16": torch.bfloat16,
            "float16": torch.float16,
            "float32": torch.float32,
        }
        return mapping.get(self.torch_dtype_name, torch.float32)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _get_system_ram_gb() -> float:
    """Retourne la RAM totale système en Go (via psutil ou /proc/meminfo)."""
    try:
        import psutil  # type: ignore

        return round(psutil.virtual_memory().total / (1024 ** 3), 2)
    except Exception:
        pass

    try:
        with open("/proc/meminfo", "r", encoding="utf-8") as f:
            for line in f:
                if line.startswith("MemTotal:"):
                    kb = int(line.split()[1])
                    return round(kb / (1024 ** 2), 2)
    except Exception:
        pass

    return 8.0


def _detect_onnx_providers(target_device: str) -> List[str]:
    """Retourne la liste ordonnée des providers ONNX réellement disponibles."""
    available: List[str] = []
    try:
        import onnxruntime as ort  # type: ignore

        available = list(ort.get_available_providers())
    except Exception:
        return ["CPUExecutionProvider"]

    if target_device == "cuda" and "CUDAExecutionProvider" in available:
        return ["CUDAExecutionProvider", "CPUExecutionProvider"]
    return ["CPUExecutionProvider"]


def _build_profile_for_tier(
    tier: str,
    device: str,
    device_name: str,
    vram_total_gb: float,
    ram_total_gb: float,
    cpu_cores: int,
    bf16_supported: bool,
    swap_override: Optional[bool] = None,
) -> HardwareProfile:
    onnx_providers = _detect_onnx_providers(device)

    if tier == "gpu_high":
        dtype_name = "bfloat16" if bf16_supported else "float16"
        return HardwareProfile(
            tier=tier,
            device="cuda",
            device_name=device_name,
            vram_total_gb=vram_total_gb,
            ram_total_gb=ram_total_gb,
            cpu_cores=cpu_cores,
            bf16_supported=bf16_supported,
            torch_dtype_name=dtype_name,
            onnx_providers=onnx_providers,
            gliner_batch_size=32,
            embed_batch_size=64,
            docling_batch_size=32,
            use_gpu_lock=False,
            offload_heavy_models=swap_override if swap_override is not None else False,
            recommended_llm="Qwen/Qwen2.5-7B-Instruct",
        )

    if tier == "gpu_mid":
        dtype_name = "bfloat16" if bf16_supported else "float16"
        return HardwareProfile(
            tier=tier,
            device="cuda",
            device_name=device_name,
            vram_total_gb=vram_total_gb,
            ram_total_gb=ram_total_gb,
            cpu_cores=cpu_cores,
            bf16_supported=bf16_supported,
            torch_dtype_name=dtype_name,
            onnx_providers=onnx_providers,
            gliner_batch_size=8,
            embed_batch_size=32,
            docling_batch_size=16,
            use_gpu_lock=True,
            offload_heavy_models=swap_override if swap_override is not None else True,
            recommended_llm="Qwen/Qwen2.5-3B-Instruct",
        )

    if tier == "gpu_entry":
        return HardwareProfile(
            tier=tier,
            device="cuda",
            device_name=device_name,
            vram_total_gb=vram_total_gb,
            ram_total_gb=ram_total_gb,
            cpu_cores=cpu_cores,
            bf16_supported=bf16_supported,
            torch_dtype_name="float16",
            onnx_providers=onnx_providers,
            gliner_batch_size=4,
            embed_batch_size=16,
            docling_batch_size=8,
            use_gpu_lock=True,
            offload_heavy_models=swap_override if swap_override is not None else True,
            recommended_llm="Qwen/Qwen2.5-1.5B-Instruct",
        )

    if tier == "apple_mps":
        return HardwareProfile(
            tier=tier,
            device="mps",
            device_name=device_name,
            vram_total_gb=0.0,
            ram_total_gb=ram_total_gb,
            cpu_cores=cpu_cores,
            bf16_supported=False,
            torch_dtype_name="float16",
            onnx_providers=["CPUExecutionProvider"],
            gliner_batch_size=4,
            embed_batch_size=16,
            docling_batch_size=8,
            use_gpu_lock=True,
            offload_heavy_models=swap_override if swap_override is not None else False,
            recommended_llm="Qwen/Qwen2.5-3B-Instruct",
        )

    if tier == "cpu_high":
        return HardwareProfile(
            tier=tier,
            device="cpu",
            device_name=device_name,
            vram_total_gb=0.0,
            ram_total_gb=ram_total_gb,
            cpu_cores=cpu_cores,
            bf16_supported=False,
            torch_dtype_name="float32",
            onnx_providers=["CPUExecutionProvider"],
            gliner_batch_size=4,
            embed_batch_size=16,
            docling_batch_size=4,
            use_gpu_lock=False,
            offload_heavy_models=swap_override if swap_override is not None else False,
            recommended_llm="Qwen/Qwen2.5-0.5B-Instruct",
        )

    # Fallback sécurisé : cpu_low
    return HardwareProfile(
        tier="cpu_low",
        device="cpu",
        device_name=device_name,
        vram_total_gb=0.0,
        ram_total_gb=ram_total_gb,
        cpu_cores=cpu_cores,
        bf16_supported=False,
        torch_dtype_name="float32",
        onnx_providers=["CPUExecutionProvider"],
        gliner_batch_size=1,
        embed_batch_size=4,
        docling_batch_size=2,
        use_gpu_lock=False,
        offload_heavy_models=swap_override if swap_override is not None else True,
        recommended_llm="Qwen/Qwen2.5-0.5B-Instruct",
    )


_CACHED_PROFILE: Optional[HardwareProfile] = None


def get_hardware_profile(force_refresh: bool = False) -> HardwareProfile:
    """
    Sonde le matériel une seule fois (singleton) et retourne le HardwareProfile optimal.
    Respecte FORCE_DEVICE, HARDWARE_PROFILE et GPU_SWAP_ENABLED dans l'environnement.
    """
    global _CACHED_PROFILE
    if _CACHED_PROFILE is not None and not force_refresh:
        return _CACHED_PROFILE

    cpu_cores = os.cpu_count() or 4
    ram_total_gb = _get_system_ram_gb()
    force_device = (os.getenv("FORCE_DEVICE") or "").strip().lower()
    forced_tier = (os.getenv("HARDWARE_PROFILE") or "auto").strip().lower()

    swap_env = (os.getenv("GPU_SWAP_ENABLED") or "").strip().lower()
    swap_override: Optional[bool] = None
    if swap_env in ("1", "true", "yes"):
        swap_override = True
    elif swap_env in ("0", "false", "no"):
        swap_override = False

    has_cuda = torch.cuda.is_available() and force_device != "cpu"
    has_mps = (
        hasattr(torch.backends, "mps")
        and torch.backends.mps.is_available()
        and force_device not in ("cpu", "cuda")
    )

    device = "cpu"
    device_name = platform.processor() or platform.machine() or "CPU"
    vram_total_gb = 0.0
    bf16_supported = False

    if has_cuda:
        device = "cuda"
        props = torch.cuda.get_device_properties(0)
        device_name = props.name
        vram_total_gb = round(props.total_memory / (1024 ** 3), 2)
        bf16_supported = props.major >= 8
    elif has_mps:
        device = "mps"
        device_name = "Apple Silicon MPS"

    valid_tiers = {"cpu_low", "cpu_high", "apple_mps", "gpu_entry", "gpu_mid", "gpu_high"}
    if forced_tier in valid_tiers:
        tier = forced_tier
        if tier.startswith("gpu_") and not has_cuda:
            logger.warning(
                "HARDWARE_PROFILE='%s' demandé mais CUDA indisponible -> bascule CPU.",
                tier,
            )
            tier = "cpu_high" if (cpu_cores >= 8 and ram_total_gb >= 14.0) else "cpu_low"
            device = "cpu"
    else:
        if device == "cuda":
            if vram_total_gb >= 15.0:
                tier = "gpu_high"
            elif vram_total_gb >= 7.0:
                tier = "gpu_mid"
            else:
                tier = "gpu_entry"
        elif device == "mps":
            tier = "apple_mps"
        else:
            tier = "cpu_high" if (cpu_cores >= 8 and ram_total_gb >= 14.0) else "cpu_low"

    _CACHED_PROFILE = _build_profile_for_tier(
        tier=tier,
        device=device,
        device_name=device_name,
        vram_total_gb=vram_total_gb,
        ram_total_gb=ram_total_gb,
        cpu_cores=cpu_cores,
        bf16_supported=bf16_supported,
        swap_override=swap_override,
    )

    logger.info(
        "HardwareProfile détecté : tier=%s | device=%s (%s) | VRAM=%.2f Go | RAM=%.2f Go | ONNX=%s",
        _CACHED_PROFILE.tier,
        _CACHED_PROFILE.device,
        _CACHED_PROFILE.device_name,
        _CACHED_PROFILE.vram_total_gb,
        _CACHED_PROFILE.ram_total_gb,
        _CACHED_PROFILE.onnx_providers,
    )
    return _CACHED_PROFILE

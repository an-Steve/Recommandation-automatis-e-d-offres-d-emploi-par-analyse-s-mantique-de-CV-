# Plan d'Implémentation : Architecture Auto-Adaptative CPU/GPU & Optimisation CUDA (RTX 4060 8 Go + Ryzen 7 5800X)

> **Cible matérielle principale** : AMD Ryzen 7 5800X (8c/16t) + NVIDIA GeForce RTX 4060 (8 Go VRAM, architecture Ada Lovelace, Tensor Cores FP16/BF16/INT8) sous Windows 11 + WSL2 (`Ubuntu-IA`) + Docker Compose.  
> **Portabilité équipe** : Auto-adaptation transparente sur **toute machine** (PC portable CPU-only, Mac Apple Silicon M1–M4, GPU 4–6 Go, GPU 8–12 Go, GPU ≥ 16 Go).  
> **Branche de référence** : `develop`  
> **Principe directeur** : Accélération GPU maximale **sans casser la compatibilité CPU** des autres membres de l'équipe (détection matérielle centralisée + override `docker-compose.gpu.yml` + lanceur unique `scripts/start.sh`).

---

## 1. Audit de l'Existant (Goulots d'Étranglement Identifiés dans `develop`)

L'inspection du code actuel sur `develop` montre **6 blocages CPU** concrets :

| Composant | Fichier concerné | État actuel | Impact |
| :--- | :--- | :--- | :--- |
| **Image Docker** | `Dockerfile.backend` (L.23) | Installe `torch` + `torchvision` depuis `whl/cpu` et `onnxruntime` CPU | Aucun accès CUDA possible dans le conteneur |
| **Docker Compose** | `docker-compose.yml` | Aucune réservation GPU (`deploy.resources.reservations.devices`) | La RTX 4060 est invisible depuis le conteneur `backend` |
| **Embeddings** | `src/database/vector_store.py` (L.32) | `TextEmbedding(model_name=...)` sans `providers=["CUDAExecutionProvider"]` | Vectorisation sur CPU uniquement |
| **NER GLiNER** | `src/parsers/gliner_extractor.py` (L.127) | `GLiNER.from_pretrained(..., load_onnx_model=True)` en CPU | Goulot principal lors du scraping/enrichissement batch |
| **Parsing PDF** | `src/parsers/docling_parser.py` (L.77) | `DocumentConverter(...)` sans `AcceleratorOptions(device=CUDA)` | Parsing & OCR lents sur CPU |
| **LLM Local (Qwen)** | `src/matching/explainer.py` (L.63) & `src/agents/cover_letter.py` (L.126) | `device="cpu"` **codé en dur** + **2 instances séparées** de `Qwen2.5-0.5B-Instruct` | Double consommation mémoire + génération lente + qualité limitée au 0.5B |

> **Point positif déjà en place** : `Dockerfile.backend` lance Gunicorn avec `--workers 1 --threads 8`, ce qui évite la duplication du contexte CUDA (~400 Mo par processus).

---

## 2. Architecture Auto-Adaptative (`HardwareProfiler` + 5 Profils Matériels)

Au lieu de disperser des `if torch.cuda.is_available():` dans tout le code, un module unique **`src/utils/hardware_profiler.py`** sonde la machine au démarrage (~50 ms) :
- **Accélérateur disponible** : `cuda` (NVIDIA), `mps` (Mac Apple Silicon), ou `cpu`.
- **Capacités réelles** : VRAM totale & libre (`torch.cuda.mem_get_info()`), support natif `bfloat16` (compute capability ≥ 8.0), RAM système libre (`psutil.virtual_memory().available`) et nombre de cœurs CPU (`os.cpu_count()`).
- **Override manuel** : variable `.env` `HARDWARE_PROFILE=auto|cpu_low|cpu_high|gpu_entry|gpu_mid|gpu_high|apple_mps`.

### 2.1 Matrice des Profils Automatiques (Tiers)

| Profil détecté | Condition | Précision / Backend | Stratégie Mémoire | Batch Size (GLiNER / Embed) | LLM Local recommandé |
| :--- | :--- | :--- | :--- | :---: | :--- |
| **`CPU_LOW`** | CPU seul, < 12 Go RAM | ONNX CPU INT8 / FP32 | Déchargement agressif RAM après chaque tâche | 1 / 4 | `Qwen2.5-0.5B` (ou fallback déterministe) |
| **`CPU_HIGH`** | CPU ≥ 8 cœurs, ≥ 16 Go RAM | ONNX CPU multi-thread | Modèles gardés en RAM (lazy load) | 4 / 16 | `Qwen2.5-0.5B` ou `1.5B` GGUF (`llama.cpp`) |
| **`APPLE_MPS`** | Mac Apple Silicon (M1–M4) | PyTorch `mps` FP16 + ONNX CPU | Mémoire unifiée, lazy load | 4 / 16 | `Qwen2.5-3B` / `7B` `Q4_K_M` |
| **`GPU_ENTRY`** | CUDA 4–6 Go VRAM | PyTorch FP16 + ONNX CUDA | Swapping strict : 1 seul modèle moyen/lourd en VRAM (`Lock`) | 4 / 16 | `Qwen2.5-1.5B` / `3B` `Q4_K_M` |
| **`GPU_MID`** *(RTX 4060 8 Go)* | CUDA 8–12 Go VRAM | PyTorch BF16/FP16 + ONNX CUDA | **Hybride** : légers résidents (~1,8 Go) + Docling/LLM à la demande | 8–16 / 32–64 | **`Qwen2.5-7B` `Q4_K_M`** (`llama-swap`/Ollama) ou `3B` 4-bit |
| **`GPU_HIGH`** | CUDA ≥ 16 Go VRAM | PyTorch BF16 + ONNX CUDA | Tout résident en VRAM (0 swapping, pas de `Lock`) | 32 / 64 | `Qwen2.5-7B` / `14B` toujours chaud |

### 2.2 Schéma de Gestion Hybride VRAM (Profil `GPU_MID` — 8 Go)

```mermaid
flowchart TD
    BOOT["Démarrage Backend"] --> PROF["HardwareProfiler\nDétection CUDA / MPS / CPU + VRAM/RAM"]
    PROF -->|"Sélection Tier"| LOCK["GPUModelManager (threading.Lock)"]
    
    subgraph VRAM_RESIDENT["Résidents Permanents en VRAM (~1.8 Go)"]
        FE["FastEmbed ONNX CUDA\nnomic-embed-text-v1.5 (~0.5 Go)"]
        GL["GLiNER FP16 CUDA\ngliner_multi-v2.1 (~1.0 Go)"]
        RR["Reranker CUDA\nTinyBERT (~0.3 Go)"]
    end

    subgraph VRAM_ONDEMAND["Chargement à la Demande (~4.5 - 5.0 Go max, mutuellement exclusifs)"]
        DOC["Docling CUDA\nParsing CV PDF (~2.0 Go)\n-> .to('cpu') après parsing"]
        LLM["LLM Local Qwen2.5-7B Q4_K_M\n(llama.cpp + llama-swap / Ollama, ~4.7 Go)\n-> TTL / keep_alive: 30s"]
    end

    LOCK --> VRAM_RESIDENT
    LOCK -->|"1 seul gros modèle à la fois"| VRAM_ONDEMAND
    VRAM_ONDEMAND -.->|"Si OutOfMemoryError"| FALLBACK["Fallback Anti-OOM\nempty_cache -> batch/2 -> CPU"]
```

### 2.3 Budget VRAM Prévisionnel (RTX 4060 8 Go)

| Catégorie | Modèle | VRAM estimée | Stratégie de cycle de vie |
| :--- | :--- | :---: | :--- |
| **Overhead CUDA** | Contexte PyTorch + ONNX (1 worker) | ~0,5 Go | Fixe |
| **Résident 1** | FastEmbed ONNX (`nomic-embed-text-v1.5`) | ~0,5 Go | Toujours en VRAM (évite les fuites `BFCArena` ONNX) |
| **Résident 2** | GLiNER (`gliner_multi-v2.1` FP16) | ~1,0 Go | Toujours en VRAM (ou `.to("cpu")` pendant inférence 7B) |
| **Résident 3** | Reranker (`ms-marco-TinyBERT-L-2-v2`) | ~0,3 Go | Toujours en VRAM |
| **À la demande A** | Docling (`AcceleratorDevice.CUDA`) | ~1,8–2,2 Go | Chargé pour le parsing PDF, puis `.to("cpu")` + `empty_cache()` |
| **À la demande B** | **Qwen2.5-7B-Instruct** (`Q4_K_M`) ou **Qwen2.5-3B** (`Q4_K_M`) | ~4,7 Go (7B) / ~2,2 Go (3B) | Chargé à la demande, déchargé après TTL (`keep_alive`) |
| **Pic maximal** | Résidents + 1 modèle lourd | **~6,5–7,0 Go** | **Marge de sécurité ~1,0–1,5 Go** (anti-OOM Windows/WSL2) |

---

## 3. Sources & Dépôts GitHub Utilisés (État de l'Art & Intégration)

Pour sourcer la documentation du mémoire / soutenance Master 2 et éviter de réinventer la roue, voici la liste exacte des dépôts open-source retenus, **avec leur mode d'intégration précis** (PyPI, Docker, ou référence d'architecture) :

### 3.1 Dépôts Intégrés dans le Projet (Installation `pip` / Docker — pas besoin de `git clone` manuel)

| Dépôt GitHub | Mode d'intégration | Rôle dans notre architecture |
| :--- | :--- | :--- |
| **[`huggingface/accelerate`](https://github.com/huggingface/accelerate)** | `pip install accelerate` | Placement automatique GPU/CPU (`device_map="auto"`, `max_memory`) pour les modèles Hugging Face / Transformers (Qwen, Reranker). |
| **[`deepbeepmeep/mmgp`](https://github.com/deepbeepmeep/mmgp)** | `pip install mmgp` *(optionnel, profils PyTorch avancés)* | *Memory Management for the GPU Poor* : profils prêts à l'emploi (`HighRAM_LowVRAM_Fast`, `LowRAM_LowVRAM`) pour le swapping RAM↔VRAM multi-modèles PyTorch sur 8 Go. |
| **[`qdrant/fastembed`](https://github.com/qdrant/fastembed)** | `pip install fastembed-gpu onnxruntime-gpu` | Embeddings `nomic-ai/nomic-embed-text-v1.5` en ONNX Runtime C++ avec `CUDAExecutionProvider`. |
| **[`urchade/GLiNER`](https://github.com/urchade/GLiNER)** | Déjà dans `requirements.txt` (`gliner>=0.2.13`) | NER Zero-Shot multi-secteurs : passage en CUDA FP16 + `batch_predict_entities`. |
| **[`talmago/fast_gliner`](https://github.com/talmago/fast_gliner)** | `pip install fast-gliner` *(alternative ONNX/Rust CUDA)* | Moteur Rust + ONNX Runtime CUDA pour GLiNER (×4 CPU et accélération CUDA sans overhead PyTorch). |
| **[`docling-project/docling`](https://github.com/docling-project/docling)** | Déjà dans `requirements.txt` (`docling>=2.0.0`) | Parsing CV PDF avec `AcceleratorOptions(device=AcceleratorDevice.CUDA)` et RapidOCR ONNX GPU. |
| **[`ggml-org/llama.cpp`](https://github.com/ggml-org/llama.cpp)** | Image Docker officielle / Ollama | Inférence GGUF quantifiée `Q4_K_M` sur RTX 4060 8 Go (**35–45 tok/s** sur `Qwen2.5-7B-Instruct`, plébiscité sur `r/LocalLLaMA` face à `vLLM` qui OOM sur 8 Go). |
| **[`mostlygeek/llama-swap`](https://github.com/mostlygeek/llama-swap)** | Binaire / Image Docker *(optionnel si `llama-server` utilisé)* | Proxy transparent devant `llama.cpp` : chargement à la demande des modèles GGUF et **déchargement automatique par TTL** pour libérer la VRAM. |

### 3.2 Dépôts de Référence Documentaire (Benchmarks & Veille — non installés)

| Dépôt GitHub | Pourquoi il est cité (et non retenu en dépendance directe) |
| :--- | :--- |
| **[`michaelfeil/infinity`](https://github.com/michaelfeil/infinity)** | Serveur d'embeddings/reranking GPU haute concurrence (OpenAI-compatible). Idéal en prod multi-utilisateurs, mais `fastembed-gpu` in-process consomme moins de VRAM sur 8 Go. |
| **[`huggingface/text-embeddings-inference`](https://github.com/huggingface/text-embeddings-inference)** | Serveur Rust + FlashAttention CUDA pour embeddings/reranking (même raison : plus lourd en conteneur dédié que `fastembed-gpu` pour notre budget 8 Go). |
| **[`lmoe/gliner2-onnx`](https://github.com/lmoe/gliner2-onnx)** & **[`Knowledgator/GLiNER.cpp`](https://github.com/Knowledgator/GLiNER.cpp)** | Références pour l'export ONNX FP16 et l'inférence C++/cuDNN de GLiNER. |
| **[`ValerioDolci/vramble`](https://github.com/ValerioDolci/vramble)** & **[`T-Crypt/berth`](https://github.com/T-Crypt/berth)** | Ordonnanceurs VRAM communautaires (`r/LocalLLaMA`) inspirant notre `GPUModelManager` (file d'attente + exclusion mutuelle sur 1 GPU). |
| **[`unslothai/unsloth`](https://github.com/unslothai/unsloth)** | Référence si le projet évolue vers du fine-tuning LoRA/QLoRA de `Qwen2.5` sur RTX 4060 8 Go (×2 vitesse, -70 % VRAM). |

---

## 4. Phase 1 — Socle Docker CUDA & Auto-Détection (Non-Destructif)

### 4.1 Prérequis WSL2 (`Ubuntu-IA`)
1. Pilote NVIDIA à jour côté **Windows** (ne jamais installer de pilote graphique Linux dans WSL2).
2. Vérifier la visibilité du GPU dans WSL :
   ```bash
   nvidia-smi
   ```
3. Installer `nvidia-container-toolkit` dans `Ubuntu-IA` :
   ```bash
   sudo apt-get update && sudo apt-get install -y nvidia-container-toolkit
   sudo nvidia-ctk runtime configure --runtime=docker
   sudo service docker restart
   docker run --rm --gpus all nvidia/cuda:12.4.1-base-ubuntu22.04 nvidia-smi
   ```

### 4.2 Créer `Dockerfile.backend.gpu` (sans modifier `Dockerfile.backend` CPU)
Différences clés :
- Roues PyTorch + TorchVision CUDA 12.4 (`--index-url https://download.pytorch.org/whl/cu124`).
- Désinstallation explicite d'`onnxruntime` (CPU) puis installation d'`onnxruntime-gpu`, `fastembed-gpu` et `accelerate`.

```dockerfile
# Extraits clés pour Dockerfile.backend.gpu
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --index-url https://download.pytorch.org/whl/cu124 torch torchvision

COPY requirements.txt /tmp/requirements.txt
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install -r /tmp/requirements.txt gunicorn accelerate \
    && pip uninstall -y onnxruntime fastembed \
    && pip install --no-cache-dir onnxruntime-gpu fastembed-gpu
```

### 4.3 Créer `docker-compose.gpu.yml` (Override) & Lanceur Universel `scripts/start.sh`

`docker-compose.gpu.yml` :
```yaml
services:
  backend:
    build:
      context: .
      dockerfile: Dockerfile.backend.gpu
    image: cv-reco-backend-gpu:latest
    environment:
      HARDWARE_PROFILE: auto
      PYTORCH_CUDA_ALLOC_CONF: expandable_segments:True
      GPU_SWAP_ENABLED: "true"
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]
```

`scripts/start.sh` (une seule commande pour toute l'équipe, CPU ou GPU) :
```bash
#!/usr/bin/env bash
set -e
if command -v nvidia-smi >/dev/null 2>&1 && docker info 2>/dev/null | grep -qi nvidia; then
    echo "GPU NVIDIA détecté -> démarrage en mode CUDA (docker-compose.gpu.yml)"
    docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d "$@"
else
    echo "Aucun GPU NVIDIA Docker détecté -> démarrage en mode CPU standard"
    docker compose up -d "$@"
fi
```

---

## 5. Phase 2 — `HardwareProfiler` & `GPUModelManager` (`src/utils/`)

### 5.1 `src/utils/hardware_profiler.py`
Sonde la machine au démarrage et retourne une dataclass immuable `HardwareConfig` contenant :
- `tier`: `"cpu_low" | "cpu_high" | "apple_mps" | "gpu_entry" | "gpu_mid" | "gpu_high"`
- `device`: `"cuda" | "mps" | "cpu"`
- `torch_dtype`: `torch.bfloat16 | torch.float16 | torch.float32`
- `onnx_providers`: `["CUDAExecutionProvider", "CPUExecutionProvider"]` ou `["CPUExecutionProvider"]`
- `gliner_batch_size`, `embed_batch_size`, `use_gpu_lock`, `offload_heavy_models`, `recommended_llm`

### 5.2 `src/utils/gpu_manager.py` (Gestionnaire VRAM Thread-Safe + Anti-OOM)
1. **Verrou exclusif (`threading.Lock`)** : actif sur `GPU_ENTRY` et `GPU_MID` (no-op sur `GPU_HIGH` et `CPU_HIGH`).
2. **Swapping RAM ↔ VRAM** : `.to("cuda")` / `.to("cpu")` (~100–300 ms en PCIe 4.0) + `gc.collect()` + `torch.cuda.empty_cache()`.
3. **Décorateur `@with_cuda_fallback`** : en cas de `torch.cuda.OutOfMemoryError`, libère le cache, divise le `batch_size` par 2 et réessaie ; si second échec, bascule proprement sur CPU sans renvoyer d'erreur HTTP 500.
4. **Observabilité** : exposer `tier`, `device`, `vram_allocated_mb`, `vram_total_mb` dans `GET /api/health`.

---

## 6. Phase 3 — Migration CUDA Brique par Brique

### 6.1 FastEmbed (`src/database/vector_store.py`)
- Injecter `providers=hw.onnx_providers` dans `TextEmbedding(model_name=model_name, providers=hw.onnx_providers, **kwargs)`.
- Garder la session résidente en VRAM (~500 Mo) pour éviter la fragmentation `BFCArena`.

### 6.2 GLiNER (`src/parsers/gliner_extractor.py`)
- Si `hw.device == "cuda"` : charger en PyTorch CUDA FP16 (`model.to("cuda").half()`), ou via `fast-gliner` ONNX CUDA.
- Si `hw.device == "cpu"` : conserver `load_onnx_model=True` (ONNX CPU rapide).
- Dans `src/pipeline/batch_enrich_jobs.py` : traiter par lots (`batch_size=hw.gliner_batch_size`) via `batch_predict_entities`.

### 6.3 Docling (`src/parsers/docling_parser.py`)
- Configurer `AcceleratorOptions(device=AcceleratorDevice.CUDA if hw.device == "cuda" else AcceleratorDevice.CPU)` dans `PdfPipelineOptions`.
- Encapsuler `converter.convert(pdf_path)` dans `GPUModelManager.exclusive_gpu_slot("docling")` pour libérer la VRAM dès la fin du parsing.

### 6.4 Unification & Upgrade du LLM Local (`src/matching/explainer.py` & `src/agents/cover_letter.py`)
- **Étape A (Correctif immédiat)** :
  1. Supprimer les deux `device="cpu"` codés en dur (`explainer.py:63` et `cover_letter.py:126`).
  2. Unifier `MatchExplainer` et `LocalQwenClient` autour d'un **singleton unique** piloté par `HardwareProfiler` + `accelerate` (`device_map="auto"`).
  3. Encapsuler la génération dans `exclusive_gpu_slot("llm")` avec déchargement `.to("cpu")` si `hw.offload_heavy_models` est actif.
- **Étape B (Upgrade qualitatif sur `GPU_MID` / `GPU_HIGH`)** :
  - Brancher `llama.cpp` (`llama-server` + `mostlygeek/llama-swap` ou Ollama) avec **`Qwen2.5-7B-Instruct` `Q4_K_M`** (~4,7 Go VRAM, **35–45 tok/s**) et `keep_alive: "30s"` / TTL auto.

### 6.5 Reranker (`src/matching/reranker.py`)
- Utiliser `device=hw.device` et `torch_dtype=hw.torch_dtype` (~0,3 Go VRAM pour `ms-marco-TinyBERT-L-2-v2`, inférence < 25 ms).

---

## 7. Phase 4 — Optimisation du Pipeline Batch & Gains Attendus

Dans `scrape-daily`, découper strictement en 3 phases séquentielles pour éviter le swapping par offre :
1. **Collecte & Normalisation (CPU)** : Scraping multi-sources → Déduplication MD5 → spaCy → PostgreSQL.
2. **Enrichissement GLiNER (GPU Batch)** : `exclusive_gpu_slot("gliner_batch")` → lots de `hw.gliner_batch_size` → PostgreSQL.
3. **Indexation FastEmbed (GPU Batch)** : lots de `hw.embed_batch_size` → ChromaDB → `is_indexed = True`.

### Gains Attendus (CPU Ryzen 7 5800X vs RTX 4060 8 Go)
- **GLiNER** : ~300–600 ms/offre (CPU) → **~20–40 ms/offre** (GPU FP16 batché) — **×10 à ×15**
- **FastEmbed** : ~500 ms/offre (CPU) → **~10–25 ms/offre** (ONNX CUDA batché) — **×20+**
- **Docling PDF** : ~10–20 s (CPU) → **~1,5–3 s** (GPU CUDA) — **×5 à ×7**
- **LLM Qwen** : `0.5B` lent en CPU → **`7B Q4_K_M` à 35–45 tok/s** — **qualité nettement supérieure + latence divisée par 3–5**

---

## 8. Phase 5 — Validation, Benchmarks & Feuille de Route

### Commandes de Vérification
```bash
# 1. PyTorch CUDA + RTX 4060
docker compose exec -T backend python -c "import torch; print(torch.cuda.is_available(), torch.cuda.get_device_name(0))"

# 2. ONNX Runtime CUDAExecutionProvider
docker compose exec -T backend python -c "import onnxruntime as ort; print(ort.get_available_providers())"

# 3. Profil matériel détecté et VRAM en direct
curl -s http://localhost:5001/api/health
watch -n 1 nvidia-smi
```

### Checklist d'Exécution
- [ ] **Étape 1** : Vérifier `nvidia-smi` et installer `nvidia-container-toolkit` dans WSL2 (`Ubuntu-IA`).
- [ ] **Étape 2** : Créer `Dockerfile.backend.gpu`, `docker-compose.gpu.yml` et `scripts/start.sh`.
- [ ] **Étape 3** : Implémenter `src/utils/hardware_profiler.py` (5 profils auto) + `src/utils/gpu_manager.py` (verrou + fallback anti-OOM) et exposer le profil dans `/api/health`.
- [ ] **Étape 4** : Unifier le client Qwen (`explainer.py` + `cover_letter.py`), supprimer `device="cpu"` codé en dur, brancher `accelerate` + déchargement VRAM.
- [ ] **Étape 5** : Brancher `HardwareProfiler` dans `vector_store.py`, `gliner_extractor.py`, `reranker.py` et `docling_parser.py`.
- [ ] **Étape 6** : (Optionnel) Ajouter le service `llama.cpp` + `llama-swap` (ou Ollama) pour `Qwen2.5-7B-Instruct` `Q4_K_M`.
- [ ] **Étape 7** : Exécuter les tests (anti-OOM séquentiel, concurrence, non-régression CPU) et consigner les benchmarks CPU vs RTX 4060 via `scripts/audit_pipeline_robustness.py`.

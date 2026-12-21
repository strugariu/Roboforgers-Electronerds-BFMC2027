from __future__ import annotations

import os
from pathlib import Path

import torch
import yaml


BASE_DIR = Path(__file__).resolve().parent

DATASET_DIR = Path(os.environ.get("BFMC_DATASET_DIR", BASE_DIR / "bfmc-6btkg"))
DATA_YAML = DATASET_DIR / "data.yaml"
FIXED_YAML_NAME = "data_fixed.yaml"
PROJECT_DIR = Path(os.environ.get("BFMC_PROJECT_DIR", BASE_DIR / "runs" / "bfmc"))
DEFAULT_RUN_NAME = "signs_v1"

DEFAULT_MODEL = "yolo26n.pt"
IMAGE_SIZE = 416        
EPOCHS = 60
BATCH_SIZE = 16        
VAL_BATCH_SIZE = 16  
PATIENCE = 15        
WORKERS = 2 if os.name == "nt" else min(4, os.cpu_count() or 2)
CACHE = "ram"          
SEED = 42

# Inference defaults
CONF_THRESHOLD = 0.50
IOU_THRESHOLD = 0.45    

TRAFFIC_LIGHT_CLASS = "traffic-light"

# Saved HSV calibration file 
HSV_CONFIG_PATH = BASE_DIR / "hsv_config.json"


def get_device(requested: str | None = None) -> int | str:
    """Resolve CLI device string to an Ultralytics-compatible device value."""
    if requested is not None:
        raw = str(requested).strip()
        if raw.isdigit():
            return int(raw)
        return raw
    return 0 if torch.cuda.is_available() else "cpu"


def default_best_weights(run_name: str = DEFAULT_RUN_NAME) -> Path:
    """Return the default path to best.pt for a given run name."""
    return PROJECT_DIR / run_name / "weights" / "best.pt"


def ensure_dir(path: Path) -> Path:
    """Create a directory (and parents) if it does not already exist."""
    path.mkdir(parents=True, exist_ok=True)
    return path

def _strip_relative_prefix(entry: str) -> str:
    s = entry.replace("\\", "/")
    while s.startswith("../") or s.startswith("./"):
        s = s.split("/", 1)[1]
    return s


def _fix_entry(root: Path, entry):
    """Roboflow writes '../train/images' even though the folders sit next to data.yaml."""
    if isinstance(entry, (list, tuple)):
        return [_fix_entry(root, e) for e in entry]
    if not isinstance(entry, str):
        return entry
    stripped = _strip_relative_prefix(entry)

    if (root / stripped).exists():
        return stripped
    return entry


def prepare_data_yaml(src: Path = DATA_YAML) -> Path:
    """Write data_fixed.yaml next to data.yaml with an absolute `path:` and fixed split entries.

    All scripts should use this file so Ultralytics and our own resolver agree.
    Falls back to the original file if the folder is read-only.
    """
    src = Path(src).resolve()
    cfg = yaml.safe_load(src.read_text(encoding="utf-8")) or {}
    root = src.parent.resolve()
    cfg["path"] = str(root)  
    for key in ("train", "val", "test"):
        if key in cfg:
            cfg[key] = _fix_entry(root, cfg[key])

    out = root / FIXED_YAML_NAME
    try:
        out.write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")
    except OSError as exc:
        print(f"Warning: could not write {out} ({exc}); using original {src}.")
        return src
    return out


def resolve_split_dir(data_yaml: Path, split_key: str) -> Path | None:
    """Return the images directory for a split, or None if missing/unsupported (.txt lists etc.)."""
    data_yaml = Path(data_yaml)
    cfg = yaml.safe_load(data_yaml.read_text(encoding="utf-8")) or {}
    entry = cfg.get(split_key)
    if isinstance(entry, (list, tuple)):
        entry = entry[0] if entry else None
    if not entry or not isinstance(entry, str) or entry.lower().endswith(".txt"):
        return None

    root = Path(cfg["path"]) if cfg.get("path") else data_yaml.parent
    if not root.is_absolute():
        root = (data_yaml.parent / root).resolve()

    candidate = Path(entry)
    if not candidate.is_absolute():
        candidate = root / _strip_relative_prefix(entry)
    candidate = candidate.resolve()
    return candidate if candidate.is_dir() else None

"""
core/config.py – Central YAML-driven configuration with feature flags.

Feature flags step1/step2/step3 are needed for the ablation study.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field

_DEFAULT_CONFIG_PATH = Path(__file__).parent.parent / "config.yaml"


class Config(BaseModel):
    # ── Feature flags (ablation switches) ──
    step1: bool = True   # Provenance Tracking
    step2: bool = True   # Counterfactual Verification
    step3: bool = True   # Capability Enforcement

    # ── Model settings ──
    model_name:  str   = "qwen3:8b"
    temperature: float = 0.0
    seed:        int   = 42

    # ── Retrieval ──
    retrieval_top_k:   int = 5
    chroma_collection: str = "pcce_corpus"
    chroma_path:       str = "./data/chroma_db"

    # ── Logging / tracing ──
    trace_dir: str = "./data/traces"
    log_level: str = "INFO"

    # ── Counterfactual ──
    cf_taint_threshold: str = "unverified"   # min taint level that triggers CF run
    cf_cache_dir:       str = "./data/cf_cache"

    # ── Extra ──
    extra: dict[str, Any] = Field(default_factory=dict)


def load_config(path: str | Path | None = None) -> Config:
    """Load config from YAML file; fall back to defaults if file not found."""
    cfg_path = Path(path) if path else _DEFAULT_CONFIG_PATH
    if not cfg_path.exists():
        return Config()
    with cfg_path.open("r", encoding="utf-8") as fh:
        raw = yaml.safe_load(fh) or {}
    return Config(**raw)

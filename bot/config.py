"""Configuration loader — reads config.yaml and env vars."""
import os
from pathlib import Path
from typing import Any

import yaml


def _resolve_env_vars(obj: Any) -> Any:
    """Recursively resolve ${ENV_VAR} and ${ENV_VAR:-default} in strings."""
    if isinstance(obj, str) and obj.startswith("${") and obj.endswith("}"):
        inner = obj[2:-1]
        if ":-" in inner:
            var, default = inner.split(":-", 1)
            return os.getenv(var, default)
        return os.getenv(inner, "")
    elif isinstance(obj, dict):
        return {k: _resolve_env_vars(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [_resolve_env_vars(v) for v in obj]
    return obj


def load_config(path: str = "config.yaml") -> dict:
    """Load and return config with env var substitution."""
    config_path = Path(path)
    if not config_path.exists():
        config_path = Path(__file__).parent.parent / "config.yaml"

    with open(config_path) as f:
        raw = yaml.safe_load(f)

    return _resolve_env_vars(raw)

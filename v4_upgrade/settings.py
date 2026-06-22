"""Configuration loader — reads config.yaml + environment variables."""
from __future__ import annotations

import os
import re
from pathlib import Path
from pydantic import BaseModel
import yaml


class LLMConfig(BaseModel):
    api_key: str = ""
    base_url: str = "https://api.openai.com/v1"
    model: str = "gpt-4o"
    temperature: float = 0.3
    max_tokens: int = 2048


class VerificationConfig(BaseModel):
    max_loops: int = 2
    enable_web_search: bool = False


class MemoryConfig(BaseModel):
    persist_dir: str = "./chroma_data"
    short_term_ttl_hours: int = 24
    long_term_enabled: bool = True
    embedding_model: str = "text-embedding-3-small"


class BlipConfig(BaseModel):
    enabled: bool = True
    model_dir: str = "../v1_blip_vqa/hf_tmp_blip_vqa"
    max_new_tokens: int = 40


class ServerConfig(BaseModel):
    host: str = "127.0.0.1"
    port: int = 8010


class AppConfig(BaseModel):
    llm: LLMConfig = LLMConfig()
    verification: VerificationConfig = VerificationConfig()
    memory: MemoryConfig = MemoryConfig()
    blip: BlipConfig = BlipConfig()
    server: ServerConfig = ServerConfig()


def _resolve_env_vars(value: str) -> str:
    """Replace ${VAR_NAME} patterns with environment variable values."""
    pattern = re.compile(r"\$\{(\w+)\}")

    def _replace(match: re.Match) -> str:
        var_name = match.group(1)
        return os.environ.get(var_name, "")

    return pattern.sub(_replace, value)


def _resolve_dict(d: dict) -> dict:
    """Recursively resolve env vars in a dict."""
    result = {}
    for k, v in d.items():
        if isinstance(v, dict):
            result[k] = _resolve_dict(v)
        elif isinstance(v, str):
            result[k] = _resolve_env_vars(v)
        else:
            result[k] = v
    return result


def load_config(config_path: str | Path = "config.yaml") -> AppConfig:
    """Load config from YAML file, resolving environment variables."""
    path = Path(config_path)
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            raw = yaml.safe_load(f) or {}
    else:
        raw = {}

    # Also try config.local.yaml (overrides)
    local_path = path.with_name("config.local.yaml")
    if local_path.exists():
        with open(local_path, "r", encoding="utf-8") as f:
            local_raw = yaml.safe_load(f) or {}
        # Merge: local overrides top-level keys
        for section, values in local_raw.items():
            if isinstance(values, dict) and section in raw:
                raw[section].update(values)
            else:
                raw[section] = values

    resolved = _resolve_dict(raw)
    return AppConfig(**resolved)


# Global singleton
_config: AppConfig | None = None


def get_config(config_path: str | Path = "config.yaml") -> AppConfig:
    global _config
    if _config is None:
        _config = load_config(config_path)
    return _config

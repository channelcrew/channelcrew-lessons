"""Language profiles. Users can add or change one under `languages:` in config.yaml."""

from __future__ import annotations

import re
from functools import lru_cache
from importlib.resources import files

import yaml

from channelcrew_core.config import merge

NEEDED = ("name", "image", "file", "run")


@lru_cache(maxsize=1)
def _built_in() -> dict:
    return yaml.safe_load(files(__package__).joinpath("languages.yaml").read_text(encoding="utf-8"))


def load(cfg: dict) -> dict:
    return merge(_built_in(), cfg.get("languages"))


def get(cfg: dict, key: str) -> dict:
    known = load(cfg)
    if key not in known:
        raise ValueError(f"unknown language '{key}'. Known: {', '.join(known)}. You can add your own in config.yaml")
    lang = {"hashtags": [], "keywords": [], "comment": "#", "docs": "", "version": "", "error": "", "seconds": 20,
            "max_lines": 12, **known[key]}
    missing = [field for field in NEEDED if not lang.get(field)]
    if missing:
        raise ValueError(f"language '{key}' in config.yaml needs: {', '.join(missing)}")
    if not re.fullmatch(r"[\w.-]+", lang["file"]) or lang["file"].startswith("."):
        raise ValueError(f"language '{key}': file must be a plain file name")
    if not re.fullmatch(r"[a-z0-9][\w./:@-]*", lang["image"]):
        raise ValueError(f"language '{key}': image is not a valid Docker image name")
    return {**lang, "version": lang["version"] or lang["name"], "key": key}

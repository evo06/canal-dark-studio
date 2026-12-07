"""Carregador hierárquico de configuração: style.json <- channel.json <- video.json."""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any


def find_repo_root(start: Path | None = None) -> Path:
    """Sobe na árvore de diretórios até encontrar styles/CATALOG.json."""
    cur = (start or Path.cwd()).resolve()
    if cur.is_file():
        cur = cur.parent
    for cand in [cur, *cur.parents]:
        if (cand / "styles" / "CATALOG.json").is_file():
            return cand
    raise FileNotFoundError(
        f"Não foi possível localizar styles/CATALOG.json a partir de {start or Path.cwd()}"
    )


def deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """Mescla dois dicionários recursivamente sem mutar os originais."""
    out = copy.deepcopy(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def _read_json_if_exists(path: Path) -> dict[str, Any]:
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return {}


def load_effective_config(
    video_dir: Path | None = None,
    repo_root: Path | None = None,
    style_id_override: str | None = None,
) -> dict[str, Any]:
    """Mescla style.json <- channel.json <- video.json em uma única estrutura."""
    root = repo_root or find_repo_root(video_dir or Path.cwd())
    channel_cfg = _read_json_if_exists(root / "channel.json")
    video_cfg = _read_json_if_exists(video_dir / "video.json") if video_dir else {}

    style_id = (
        style_id_override
        or video_cfg.get("style_id")
        or channel_cfg.get("style_id")
        or "01-palito-3d"
    )
    style_cfg = _read_json_if_exists(root / "styles" / style_id / "style.json")

    merged = deep_merge(style_cfg, channel_cfg)
    merged = deep_merge(merged, video_cfg)
    merged["_repo_root"] = str(root)
    merged["_style_id"] = style_id
    return merged

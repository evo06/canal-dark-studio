"""Core engine package for Canal Dark Studio."""
from .config_loader import deep_merge, find_repo_root, load_effective_config

__all__ = ["deep_merge", "find_repo_root", "load_effective_config"]

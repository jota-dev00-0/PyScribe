"""Configuração do documentador."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping

GROQ_MODEL = "openai/gpt-oss-20b"
DEFAULT_MAX_STEPS = 20
IGNORED_DIRS = frozenset({".git", ".venv", "venv", "node_modules", "logs"})
DEFAULT_EXTENSIONS = (".py", ".md")
README_NAME = "README.md"
README_SECTIONS = ("Visão geral", "Instalação", "Uso", "Estrutura", "Testes")
LOG_DIR_NAME = "logs"


@dataclass(frozen=True)
class Settings:
    repo_root: Path
    max_steps: int
    model: str
    api_key: str | None
    log_dir: Path
    extensoes: tuple[str, ...] = DEFAULT_EXTENSIONS


def _extensoes(valor: str | None) -> tuple[str, ...]:
    if not valor:
        return DEFAULT_EXTENSIONS
    itens = tuple(item.strip() for item in valor.split(",") if item.strip())
    return itens or DEFAULT_EXTENSIONS


def load_settings(
    repo: str | None = None,
    max_steps: int | None = None,
    model: str | None = None,
    env: Mapping[str, str] | None = None,
) -> Settings:
    ambiente = os.environ if env is None else env
    repo_valor = repo if repo is not None else ambiente.get("DOC_REPO", ".")
    passos = max_steps if max_steps is not None else int(
        ambiente.get("DOC_MAX_STEPS", DEFAULT_MAX_STEPS)
    )
    if passos < 1:
        raise ValueError("max_steps deve ser maior ou igual a 1")
    modelo = model if model is not None else ambiente.get("GROQ_MODEL", GROQ_MODEL)
    api_key = ambiente.get("GROQ_API_KEY") or None
    raiz = Path(repo_valor).expanduser().resolve()
    return Settings(
        repo_root=raiz,
        max_steps=passos,
        model=modelo,
        api_key=api_key,
        log_dir=Path.cwd() / LOG_DIR_NAME,
        extensoes=_extensoes(ambiente.get("DOC_EXTENSIONS")),
    )

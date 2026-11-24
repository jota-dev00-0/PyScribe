"""Agente de documentação."""

from __future__ import annotations

from pathlib import Path

from langchain_groq import ChatGroq

from src.config import Settings

DIRETORIO_PROMPTS = Path(__file__).resolve().parent.parent / "prompts"
ARQUIVOS_PROMPT = ("sistema.md", "padrao_docstring.md", "padrao_readme.md")


class ChaveAusente(Exception):
    """A chave da Groq não foi configurada."""


def carregar_prompt_sistema(base: Path | None = None) -> str:
    diretorio = Path(base) if base is not None else DIRETORIO_PROMPTS
    partes = [
        (diretorio / nome).read_text(encoding="utf-8") for nome in ARQUIVOS_PROMPT
    ]
    return "\n\n".join(partes)


def criar_modelo(settings: Settings) -> ChatGroq:
    if not settings.api_key:
        raise ChaveAusente(
            "GROQ_API_KEY não definida; configure a variável de ambiente ou o arquivo .env"
        )
    return ChatGroq(model=settings.model, api_key=settings.api_key, temperature=0)

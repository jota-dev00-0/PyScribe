"""Guardrails de escrita."""

from __future__ import annotations

from pathlib import Path

NOMES_BLOQUEADOS = frozenset({".env"})
DIRETORIOS_BLOQUEADOS = frozenset({".git", ".venv", "venv", "node_modules", "logs"})


class CaminhoForaDaRaiz(Exception):
    """O caminho resolve para fora do repositório alvo."""


class CaminhoBloqueado(Exception):
    """O caminho aponta para um arquivo ou diretório proibido."""


class ConteudoInvalido(Exception):
    """O conteúdo proposto viola um guardrail."""

    def __init__(self, motivo: str) -> None:
        super().__init__(motivo)
        self.motivo = motivo


def resolver_caminho(raiz: Path, caminho: str) -> Path:
    raiz = Path(raiz).resolve()
    alvo = Path(caminho)
    if not alvo.is_absolute():
        alvo = raiz / alvo
    resolvido = alvo.resolve()
    try:
        relativo = resolvido.relative_to(raiz)
    except ValueError as exc:
        raise CaminhoForaDaRaiz(f"{caminho} resolve para fora de {raiz}") from exc
    if resolvido.name in NOMES_BLOQUEADOS:
        raise CaminhoBloqueado(f"{caminho} aponta para um nome bloqueado")
    for parte in relativo.parts:
        if parte in DIRETORIOS_BLOQUEADOS or parte in NOMES_BLOQUEADOS:
            raise CaminhoBloqueado(f"{caminho} está em um diretório bloqueado")
    return resolvido

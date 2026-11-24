"""Guardrails de escrita."""

from __future__ import annotations

import ast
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


def _sem_docstrings(arvore: ast.AST) -> ast.AST:
    for no in ast.walk(arvore):
        if isinstance(no, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            corpo = no.body
            if (
                corpo
                and isinstance(corpo[0], ast.Expr)
                and isinstance(corpo[0].value, ast.Constant)
                and isinstance(corpo[0].value.value, str)
            ):
                corpo = corpo[1:]
            if not corpo:
                corpo = [ast.Pass()]
            no.body = corpo
    return arvore


def validar_python(original: str | None, proposto: str) -> None:
    try:
        arvore_proposta = ast.parse(proposto)
    except SyntaxError as exc:
        raise ConteudoInvalido(f"sintaxe inválida: {exc.msg}") from exc
    if original is None:
        return
    try:
        arvore_original = ast.parse(original)
    except SyntaxError as exc:
        raise ConteudoInvalido(f"original inválido: {exc.msg}") from exc
    if ast.dump(_sem_docstrings(arvore_original)) != ast.dump(_sem_docstrings(arvore_proposta)):
        raise ConteudoInvalido("a proposta altera lógica além de docstrings")


def validar_readme(original: str | None, proposto: str) -> None:
    if original is None:
        return
    originais = original.splitlines()
    propostas = proposto.splitlines()
    indice = 0
    for linha in propostas:
        if indice < len(originais) and linha == originais[indice]:
            indice += 1
    if indice != len(originais):
        raise ConteudoInvalido("o README remove, reordena ou altera uma linha original")

"""Descoberta determinística de alvos sem documentação."""

from __future__ import annotations

import ast
import os
from dataclasses import dataclass
from pathlib import Path

from src.config import IGNORED_DIRS


@dataclass(frozen=True)
class Candidato:
    caminho: str
    nome_qualificado: str
    linha: int
    tipo: str
    detalhe: str = ""


def _tem_docstring(no: ast.AST) -> bool:
    corpo = getattr(no, "body", [])
    return bool(
        corpo
        and isinstance(corpo[0], ast.Expr)
        and isinstance(corpo[0].value, ast.Constant)
        and isinstance(corpo[0].value.value, str)
    )


def _visitar(
    no: ast.AST,
    prefixo: str,
    dentro_de_classe: bool,
    caminho: str,
    saida: list[Candidato],
) -> None:
    for filho in ast.iter_child_nodes(no):
        if isinstance(filho, (ast.FunctionDef, ast.AsyncFunctionDef)):
            nome = f"{prefixo}{filho.name}"
            if not _tem_docstring(filho):
                tipo = "method" if dentro_de_classe else "function"
                saida.append(Candidato(caminho, nome, filho.lineno, tipo))
            _visitar(filho, f"{nome}.", False, caminho, saida)
        elif isinstance(filho, ast.ClassDef):
            nome = f"{prefixo}{filho.name}"
            if not _tem_docstring(filho):
                saida.append(Candidato(caminho, nome, filho.lineno, "class"))
            _visitar(filho, f"{nome}.", True, caminho, saida)
        else:
            _visitar(filho, prefixo, dentro_de_classe, caminho, saida)


def _candidatos_python(arquivo: Path, raiz: Path) -> list[Candidato]:
    relativo = arquivo.relative_to(raiz).as_posix()
    try:
        conteudo = arquivo.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError) as exc:
        return [Candidato(relativo, "", 0, "ilegivel", str(exc))]
    try:
        arvore = ast.parse(conteudo)
    except SyntaxError as exc:
        return [Candidato(relativo, "", exc.lineno or 0, "syntax_error", exc.msg or "sintaxe inválida")]
    saida: list[Candidato] = []
    _visitar(arvore, "", False, relativo, saida)
    return saida


def _arquivos(raiz: Path):
    for base, dirs, arquivos in os.walk(raiz):
        dirs[:] = sorted(d for d in dirs if d not in IGNORED_DIRS)
        for nome in sorted(arquivos):
            yield Path(base) / nome


def descobrir_candidatos(raiz: Path) -> list[Candidato]:
    raiz = Path(raiz).resolve()
    candidatos: list[Candidato] = []
    for arquivo in _arquivos(raiz):
        if arquivo.suffix == ".py":
            candidatos.extend(_candidatos_python(arquivo, raiz))
    return candidatos

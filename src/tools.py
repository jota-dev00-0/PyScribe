"""Ferramentas do agente e estado da execução."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from src.descoberta import Candidato, descobrir_candidatos
from src.guardrails import (
    CaminhoBloqueado,
    CaminhoForaDaRaiz,
    ConteudoInvalido,
    resolver_caminho,
    validar_python,
    validar_readme,
)
from src.log import RegistroExecucao


@dataclass(frozen=True)
class Proposta:
    caminho: str
    original: str | None
    conteudo: str
    tipo: str


@dataclass(frozen=True)
class Rejeicao:
    caminho: str
    motivo: str


@dataclass
class EstadoExecucao:
    raiz: Path
    registro: RegistroExecucao
    propostas: list[Proposta] = field(default_factory=list)
    rejeicoes: list[Rejeicao] = field(default_factory=list)
    falhas_por_arquivo: dict[str, int] = field(default_factory=dict)
    candidatos: list[Candidato] = field(default_factory=list)

    def proposta_de(self, caminho: str) -> Proposta | None:
        for proposta in self.propostas:
            if proposta.caminho == caminho:
                return proposta
        return None


def criar_estado(raiz: Path, registro: RegistroExecucao) -> EstadoExecucao:
    raiz = Path(raiz).resolve()
    return EstadoExecucao(raiz=raiz, registro=registro, candidatos=descobrir_candidatos(raiz))


def _tipo(caminho: str) -> str:
    return "readme" if Path(caminho).name.casefold() == "readme.md" else "python"


def _motivo(exc: Exception) -> str:
    return getattr(exc, "motivo", None) or str(exc)


def propor_escrita(estado: EstadoExecucao, caminho: str, conteudo: str) -> str:
    tipo = _tipo(caminho)
    try:
        absoluto = resolver_caminho(estado.raiz, caminho)
        original = absoluto.read_text(encoding="utf-8") if absoluto.exists() else None
        if tipo == "python":
            validar_python(original, conteudo)
        else:
            validar_readme(original, conteudo)
    except (
        CaminhoForaDaRaiz,
        CaminhoBloqueado,
        ConteudoInvalido,
        UnicodeDecodeError,
        OSError,
    ) as exc:
        motivo = _motivo(exc)
        estado.rejeicoes = [r for r in estado.rejeicoes if r.caminho != caminho]
        estado.rejeicoes.append(Rejeicao(caminho, motivo))
        estado.propostas = [p for p in estado.propostas if p.caminho != caminho]
        estado.falhas_por_arquivo[caminho] = estado.falhas_por_arquivo.get(caminho, 0) + 1
        return f"REJEITADO: {motivo}"
    estado.rejeicoes = [r for r in estado.rejeicoes if r.caminho != caminho]
    estado.propostas = [p for p in estado.propostas if p.caminho != caminho]
    estado.propostas.append(Proposta(caminho, original, conteudo, tipo))
    estado.falhas_por_arquivo.pop(caminho, None)
    return "ACEITO: proposta válida registrada em memória; nada foi gravado"


def ler_arquivo(estado: EstadoExecucao, caminho: str) -> str:
    try:
        absoluto = resolver_caminho(estado.raiz, caminho)
        return absoluto.read_text(encoding="utf-8")
    except (CaminhoForaDaRaiz, CaminhoBloqueado, UnicodeDecodeError, OSError) as exc:
        return f"ERRO: {_motivo(exc)}"


def listar_candidatos(estado: EstadoExecucao) -> str:
    estado.candidatos = descobrir_candidatos(estado.raiz)
    return json.dumps([asdict(c) for c in estado.candidatos], ensure_ascii=False)


class _EscreverArgs(BaseModel):
    caminho: str = Field(description="Caminho relativo do arquivo dentro do repositório alvo.")
    conteudo: str = Field(description="Conteúdo completo proposto para o arquivo.")


class _LerArgs(BaseModel):
    caminho: str = Field(description="Caminho relativo do arquivo a ler.")


def criar_ferramentas(estado: EstadoExecucao) -> list[StructuredTool]:
    def escrever(caminho: str, conteudo: str) -> str:
        resultado = propor_escrita(estado, caminho, conteudo)
        estado.registro.registrar(
            "escrever_arquivo",
            {"caminho": caminho, "conteudo": conteudo},
            resultado,
        )
        return resultado

    def ler(caminho: str) -> str:
        conteudo = ler_arquivo(estado, caminho)
        resultado = conteudo if conteudo.startswith("ERRO:") else f"lidos {len(conteudo)} caracteres"
        estado.registro.registrar("ler_arquivo", {"caminho": caminho}, resultado)
        return conteudo

    def encontrar() -> str:
        resultado = listar_candidatos(estado)
        estado.registro.registrar("encontrar_sem_docstring", {}, resultado)
        return resultado

    return [
        StructuredTool.from_function(
            func=escrever,
            name="escrever_arquivo",
            description=(
                "Propõe o conteúdo completo de um arquivo do repositório. "
                "Valida caminho, AST de Python e preservação de README; não grava no disco."
            ),
            args_schema=_EscreverArgs,
        ),
        StructuredTool.from_function(
            func=ler,
            name="ler_arquivo",
            description="Lê um arquivo do repositório alvo pelo caminho relativo.",
            args_schema=_LerArgs,
        ),
        StructuredTool.from_function(
            func=encontrar,
            name="encontrar_sem_docstring",
            description="Lista funções, classes, métodos e READMEs que precisam de documentação.",
        ),
    ]

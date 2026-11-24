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


from dataclasses import dataclass

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage

from src.descoberta import Candidato
from src.tools import (
    EstadoExecucao,
    Rejeicao,
    criar_ferramentas,
    ler_arquivo,
)

TIPOS_DOCUMENTAVEIS = frozenset({"function", "method", "class", "readme"})


@dataclass
class ResultadoExecucao:
    passos: int
    restantes: list[Candidato]
    erros: list[Rejeicao]


def _eh_429(exc: Exception) -> bool:
    codigo = getattr(exc, "status_code", None)
    if codigo is None:
        codigo = getattr(getattr(exc, "response", None), "status_code", None)
    return codigo == 429 or "429" in str(exc)


def _mensagem_candidato(estado: EstadoExecucao, candidato: Candidato) -> str:
    conteudo = ler_arquivo(estado, candidato.caminho)
    if conteudo.startswith("ERRO:"):
        conteudo = "(arquivo não existe)"
    if candidato.tipo == "readme":
        pedido = (
            f"Complete o README em {candidato.caminho}. "
            f"Seções ausentes: {candidato.detalhe}. Use as cinco seções obrigatórias."
        )
    else:
        pedido = (
            f"Documente o {candidato.tipo} {candidato.nome_qualificado} em "
            f"{candidato.caminho} (linha {candidato.linha})."
        )
    return (
        f"{pedido}\n\nConteúdo atual:\n```\n{conteudo}\n```\n\n"
        "Chame escrever_arquivo com o conteúdo completo do arquivo, preservando toda a lógica."
    )


def _executar_chamadas(
    chamadas: list[dict],
    ferramentas: dict,
    mensagens: list,
) -> None:
    for chamada in chamadas:
        nome = chamada.get("name", "")
        ferramenta = ferramentas.get(nome)
        if ferramenta is None:
            resultado = f"ERRO: ferramenta desconhecida {nome}"
        else:
            try:
                resultado = ferramenta.invoke(chamada.get("args", {}))
            except Exception as exc:  # entrada malformada vinda do modelo
                resultado = f"ERRO: {exc}"
        mensagens.append(
            ToolMessage(content=str(resultado), tool_call_id=chamada.get("id", ""))
        )


def executar_agente(
    modelo,
    estado: EstadoExecucao,
    candidatos: list[Candidato],
    max_steps: int,
) -> ResultadoExecucao:
    ferramentas_lista = criar_ferramentas(estado)
    ferramentas = {ferramenta.name: ferramenta for ferramenta in ferramentas_lista}
    modelo_ligado = modelo.bind_tools(ferramentas_lista)
    mensagens: list = [SystemMessage(content=carregar_prompt_sistema())]

    fila = [c for c in candidatos if c.tipo in TIPOS_DOCUMENTAVEIS]
    for candidato in candidatos:
        if candidato.tipo not in TIPOS_DOCUMENTAVEIS:
            estado.rejeicoes.append(
                Rejeicao(candidato.caminho, candidato.detalhe or candidato.tipo)
            )

    passos = 0
    pulados: set[str] = set()
    while passos < max_steps and fila:
        candidato = fila[0]
        if candidato.caminho in pulados:
            fila.pop(0)
            continue
        mensagens.append(HumanMessage(content=_mensagem_candidato(estado, candidato)))
        passos += 1
        try:
            resposta = modelo_ligado.invoke(mensagens)
        except Exception as exc:
            if not _eh_429(exc):
                raise
            estado.rejeicoes.append(
                Rejeicao(candidato.caminho, "HTTP 429: limite de taxa da Groq")
            )
            fila.pop(0)
            mensagens.append(AIMessage(content=f"429 ao processar {candidato.caminho}"))
            continue
        mensagens.append(resposta)
        chamadas = getattr(resposta, "tool_calls", None) or []
        if not chamadas:
            estado.rejeicoes.append(
                Rejeicao(candidato.caminho, "o modelo não propôs alteração")
            )
            fila.pop(0)
            continue
        executaveis = [
            chamada
            for chamada in chamadas
            if chamada.get("args", {}).get("caminho") not in pulados
        ]
        _executar_chamadas(executaveis, ferramentas, mensagens)
        if estado.proposta_de(candidato.caminho) is not None:
            fila.pop(0)
        elif estado.falhas_por_arquivo.get(candidato.caminho, 0) >= 2:
            pulados.add(candidato.caminho)
            fila.pop(0)
    return ResultadoExecucao(passos=passos, restantes=list(fila), erros=list(estado.rejeicoes))

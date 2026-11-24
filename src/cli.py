"""Interface de linha de comando do documentador."""

from __future__ import annotations

import argparse
import difflib
import sys
from typing import Callable, Mapping

from dotenv import load_dotenv

from src.agente import ResultadoExecucao, criar_modelo, executar_agente
from src.config import load_settings
from src.descoberta import Candidato
from src.guardrails import (
    CaminhoBloqueado,
    CaminhoForaDaRaiz,
    ConteudoInvalido,
    resolver_caminho,
    validar_python,
    validar_readme,
)
from src.log import RegistroExecucao
from src.tools import EstadoExecucao, Proposta, Rejeicao, criar_estado


def formatar_diff(proposta: Proposta) -> str:
    original = [] if proposta.original is None else proposta.original.splitlines(keepends=True)
    proposto = proposta.conteudo.splitlines(keepends=True)
    origem = "/dev/null" if proposta.original is None else f"a/{proposta.caminho}"
    linhas = difflib.unified_diff(original, proposto, fromfile=origem, tofile=f"b/{proposta.caminho}")
    return "".join(linhas)


def _documentaveis(candidatos: list[Candidato]) -> list[Candidato]:
    from src.agente import TIPOS_DOCUMENTAVEIS

    return [c for c in candidatos if c.tipo in TIPOS_DOCUMENTAVEIS]


def _confirmar(entrada: Callable[[str], str]) -> bool:
    return entrada("Aplicar as mudanças? [s/N] ").strip().casefold() in {"s", "sim", "y", "yes"}


def _aplicar_propostas(estado: EstadoExecucao) -> None:
    for proposta in estado.propostas:
        try:
            absoluto = resolver_caminho(estado.raiz, proposta.caminho)
            atual = absoluto.read_text(encoding="utf-8") if absoluto.exists() else None
            if atual != proposta.original:
                raise ConteudoInvalido("arquivo mudou desde a proposta")
            if proposta.tipo == "python":
                validar_python(atual, proposta.conteudo)
            else:
                validar_readme(atual, proposta.conteudo)
        except (
            CaminhoForaDaRaiz,
            CaminhoBloqueado,
            ConteudoInvalido,
            UnicodeDecodeError,
            OSError,
        ) as exc:
            motivo = getattr(exc, "motivo", None) or str(exc)
            estado.rejeicoes.append(Rejeicao(proposta.caminho, motivo))
            print(f"REJEITADO: {proposta.caminho} - {motivo}")
            continue
        absoluto.write_text(proposta.conteudo, encoding="utf-8")
        print(f"APLICADO: {proposta.caminho}")


def _parse(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="documentador")
    parser.add_argument("--repo", default=None, help="Raiz do repositório alvo (padrão: .)")
    parser.add_argument("--apply", action="store_true", help="Grava as mudanças após confirmação")
    parser.add_argument("--yes", action="store_true", help="Dispensa a confirmação com --apply")
    parser.add_argument("--max-steps", type=int, default=None, help="Máximo de chamadas ao modelo")
    parser.add_argument("--model", default=None, help="Modelo Groq")
    return parser.parse_args(argv)


def _resumo(estado: EstadoExecucao, resultado: ResultadoExecucao | None) -> dict:
    return {
        "propostas": len(estado.propostas),
        "rejeicoes": [{"arquivo": r.caminho, "motivo": r.motivo} for r in estado.rejeicoes],
        "restantes": [] if resultado is None else [c.caminho for c in resultado.restantes],
    }


def _imprimir_resumo(estado: EstadoExecucao, resultado: ResultadoExecucao) -> None:
    print("Resumo")
    print(f"Propostas: {len(estado.propostas)}")
    if estado.rejeicoes:
        print("Rejeições:")
        for rejeicao in estado.rejeicoes:
            print(f"- {rejeicao.caminho}: {rejeicao.motivo}")
    if resultado.restantes:
        print("Restantes:")
        for candidato in resultado.restantes:
            print(f"- {candidato.caminho}")


def main(
    argv: list[str] | None = None,
    env: Mapping[str, str] | None = None,
    modelo=None,
    entrada: Callable[[str], str] = input,
) -> int:
    args = _parse(argv)
    if env is None:
        load_dotenv()
    settings = load_settings(
        repo=args.repo,
        max_steps=args.max_steps,
        model=args.model,
        env=env,
    )
    if not settings.api_key:
        print("GROQ_API_KEY não definida; configure a variável de ambiente ou o arquivo .env", file=sys.stderr)
        return 2
    registro = RegistroExecucao(settings.log_dir)
    estado = criar_estado(settings.repo_root, registro)
    if not _documentaveis(estado.candidatos):
        print("Nada para documentar")
        registro.finalizar(_resumo(estado, None))
        return 0
    if modelo is None:
        modelo = criar_modelo(settings)
    resultado = executar_agente(modelo, estado, estado.candidatos, settings.max_steps)
    for proposta in estado.propostas:
        diff = formatar_diff(proposta)
        if diff:
            print(diff, end="" if diff.endswith("\n") else "\n")
    if args.apply:
        if args.yes or _confirmar(entrada):
            _aplicar_propostas(estado)
        else:
            print("Execução cancelada; nenhum arquivo foi gravado")
    _imprimir_resumo(estado, resultado)
    registro.finalizar(_resumo(estado, resultado))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

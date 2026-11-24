from pathlib import Path

import pytest

from src.agente import ChaveAusente, carregar_prompt_sistema, criar_modelo, executar_agente
from src.config import Settings


def _settings(tmp_path, api_key=None):
    return Settings(
        repo_root=tmp_path,
        max_steps=5,
        model="openai/gpt-oss-20b",
        api_key=api_key,
        log_dir=tmp_path / "logs",
    )


def test_prompts_carregados_no_sistema():
    prompt = carregar_prompt_sistema()

    assert "documenta o repositório, nunca altera lógica" in prompt
    assert "Padrão de docstring" in prompt
    assert "Padrão de README" in prompt


def test_docstring_google_style_no_prompt():
    prompt = carregar_prompt_sistema()

    assert "Google style" in prompt
    assert "Resumo em uma linha" in prompt
    assert "`Args`" in prompt
    assert "`Returns`" in prompt
    assert "`Raises`" in prompt


def test_sem_api_key_falha_antes_do_modelo(tmp_path):
    settings = _settings(tmp_path, api_key=None)

    with pytest.raises(ChaveAusente) as excinfo:
        criar_modelo(settings)

    assert "GROQ_API_KEY" in str(excinfo.value)



import json

from langchain_core.messages import AIMessage

from src.descoberta import Candidato
from src.log import RegistroExecucao
from src.tools import EstadoExecucao

DOC_A = 'def soma():\n    """Soma um."""\n    return 1\n'
DOC_B = 'def soma():\n    """Soma dois."""\n    return 2\n'


class ModeloFalso:
    def __init__(self, respostas):
        self.respostas = list(respostas)
        self.chamadas = []

    def bind_tools(self, ferramentas):
        self.ferramentas = ferramentas
        return self

    def invoke(self, mensagens):
        self.chamadas.append(list(mensagens))
        resposta = self.respostas.pop(0)
        if isinstance(resposta, Exception):
            raise resposta
        return resposta


def _estado(tmp_path):
    return EstadoExecucao(raiz=tmp_path, registro=RegistroExecucao(tmp_path / "logs"))


def _chamada(nome, argumentos, identificador="c1"):
    return AIMessage(content="", tool_calls=[{"name": nome, "args": argumentos, "id": identificador}])


def test_chamada_de_ferramenta_registrada_em_jsonl(tmp_path):
    (tmp_path / "a.py").write_text("def soma():\n    return 1\n", encoding="utf-8")
    estado = _estado(tmp_path)
    candidato = Candidato("a.py", "soma", 1, "function")
    modelo = ModeloFalso([_chamada("escrever_arquivo", {"caminho": "a.py", "conteudo": DOC_A})])

    resultado = executar_agente(modelo, estado, [candidato], max_steps=2)

    assert resultado.passos == 1
    assert resultado.restantes == []
    assert estado.propostas[0].caminho == "a.py"
    registros = [
        json.loads(linha)
        for linha in estado.registro.caminho.read_text(encoding="utf-8").splitlines()
    ]
    assert registros[0]["timestamp"]
    assert registros[0]["ferramenta"] == "escrever_arquivo"
    assert registros[0]["argumentos"]["caminho"] == "a.py"
    assert registros[0]["resultado"].startswith("ACEITO")


def test_max_steps_para_e_reporta_restantes(tmp_path):
    for nome in ("a.py", "b.py", "c.py"):
        (tmp_path / nome).write_text("def soma():\n    return 1\n", encoding="utf-8")
    estado = _estado(tmp_path)
    candidatos = [Candidato(n, "soma", 1, "function") for n in ("a.py", "b.py", "c.py")]
    modelo = ModeloFalso(
        [
            _chamada("escrever_arquivo", {"caminho": "a.py", "conteudo": DOC_A}, "c1"),
            _chamada("ler_arquivo", {"caminho": "b.py"}, "c2"),
        ]
    )

    resultado = executar_agente(modelo, estado, candidatos, max_steps=2)

    assert len(modelo.chamadas) == 2
    assert resultado.passos == 2
    assert [c.caminho for c in resultado.restantes] == ["b.py", "c.py"]
    assert [c.caminho for c in estado.propostas] == ["a.py"]


def test_http_429_registrado_e_continua(tmp_path):
    (tmp_path / "a.py").write_text("def soma():\n    return 1\n", encoding="utf-8")
    (tmp_path / "b.py").write_text("def soma():\n    return 2\n", encoding="utf-8")
    estado = _estado(tmp_path)
    candidatos = [
        Candidato("a.py", "soma", 1, "function"),
        Candidato("b.py", "soma", 1, "function"),
    ]
    modelo = ModeloFalso(
        [
            RuntimeError("Error code: 429 - rate limit"),
            _chamada("escrever_arquivo", {"caminho": "b.py", "conteudo": DOC_B}, "c2"),
        ]
    )

    resultado = executar_agente(modelo, estado, candidatos, max_steps=3)

    assert resultado.passos == 2
    assert resultado.restantes == []
    assert estado.rejeicoes[0].caminho == "a.py"
    assert "429" in estado.rejeicoes[0].motivo
    assert [p.caminho for p in estado.propostas] == ["b.py"]


DOC_INVALIDO = 'def soma():\n    """Soma.\n\n    Returns:\n        int: Valor.\n    """\n    return 99\n'
ORIGINAL_DUAS = "def um():\n    return 1\n\ndef dois():\n    return 2\n"
INV_UM = 'def um():\n    """Uma.\n\n    Returns:\n        int: Valor.\n    """\n    return 99\n\ndef dois():\n    return 2\n'
VAL_UM = 'def um():\n    """Uma.\n\n    Returns:\n        int: Valor.\n    """\n    return 1\n\ndef dois():\n    return 2\n'
INV_DOIS = 'def um():\n    """Uma.\n\n    Returns:\n        int: Valor.\n    """\n    return 99\n\ndef dois():\n    """Dois."""\n    return 2\n'
VAL_DOIS = 'def um():\n    """Uma.\n\n    Returns:\n        int: Valor.\n    """\n    return 1\n\ndef dois():\n    """Dois."""\n    return 2\n'


def test_docstring_invalida_tenta_novamente(tmp_path):
    (tmp_path / "a.py").write_text(ORIGINAL_DUAS, encoding="utf-8")
    estado = _estado(tmp_path)
    candidatos = [
        Candidato("a.py", "um", 1, "function"),
        Candidato("a.py", "dois", 4, "function"),
    ]
    modelo = ModeloFalso(
        [
            _chamada("escrever_arquivo", {"caminho": "a.py", "conteudo": INV_UM}, "c1"),
            _chamada("escrever_arquivo", {"caminho": "a.py", "conteudo": VAL_UM}, "c2"),
            _chamada("escrever_arquivo", {"caminho": "a.py", "conteudo": INV_DOIS}, "c3"),
            _chamada("escrever_arquivo", {"caminho": "a.py", "conteudo": VAL_DOIS}, "c4"),
        ]
    )

    resultado = executar_agente(modelo, estado, candidatos, max_steps=5)

    assert len(modelo.chamadas) == 4
    assert resultado.passos == 4
    assert resultado.restantes == []
    assert [p.conteudo for p in estado.propostas] == [VAL_DOIS]
    assert estado.rejeicoes == []
    registros = [
        json.loads(linha)
        for linha in estado.registro.caminho.read_text(encoding="utf-8").splitlines()
    ]
    escritas = [r for r in registros if r["ferramenta"] == "escrever_arquivo"]
    assert [r["resultado"].split(":")[0] for r in escritas] == [
        "REJEITADO",
        "ACEITO",
        "REJEITADO",
        "ACEITO",
    ]


def test_duas_falhas_pulam_arquivo_e_continuam(tmp_path):
    (tmp_path / "a.py").write_text("def soma():\n    return 1\n", encoding="utf-8")
    (tmp_path / "b.py").write_text("def soma():\n    return 2\n", encoding="utf-8")
    estado = _estado(tmp_path)
    candidatos = [
        Candidato("a.py", "soma", 1, "function"),
        Candidato("a.py", "outro", 1, "function"),
        Candidato("b.py", "soma", 1, "function"),
    ]
    modelo = ModeloFalso(
        [
            _chamada("escrever_arquivo", {"caminho": "a.py", "conteudo": DOC_INVALIDO}, "c1"),
            _chamada("escrever_arquivo", {"caminho": "a.py", "conteudo": DOC_INVALIDO}, "c2"),
            _chamada("escrever_arquivo", {"caminho": "b.py", "conteudo": DOC_B}, "c3"),
        ]
    )

    resultado = executar_agente(modelo, estado, candidatos, max_steps=4)

    assert len(modelo.chamadas) == 3
    assert resultado.passos == 3
    assert resultado.restantes == []
    assert [p.caminho for p in estado.propostas] == ["b.py"]
    assert len(estado.rejeicoes) == 1
    assert estado.rejeicoes[0].caminho == "a.py"
    assert "lógica" in estado.rejeicoes[0].motivo

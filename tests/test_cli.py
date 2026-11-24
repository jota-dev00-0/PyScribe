from langchain_core.messages import AIMessage

import json

from src.cli import _aplicar_propostas, main
from src.log import RegistroExecucao
from src.tools import EstadoExecucao, Proposta

DOC_A = 'def soma():\n    """Soma um."""\n    return 1\n'
README_COMPLETO = (
    "# Projeto\n\n## Visão geral\n\nDescrição.\n\n## Instalação\n\npip install.\n\n"
    "## Uso\n\nRodar.\n\n## Estrutura\n\nsrc.\n\n## Testes\n\npytest.\n"
)


class ModeloFalso:
    def __init__(self, respostas):
        self.respostas = list(respostas)
        self.chamadas = []

    def bind_tools(self, ferramentas):
        self.ferramentas = ferramentas
        return self

    def invoke(self, mensagens):
        self.chamadas.append(list(mensagens))
        return self.respostas.pop(0)


def _escrita(caminho, conteudo):
    return AIMessage(
        content="",
        tool_calls=[{"name": "escrever_arquivo", "args": {"caminho": caminho, "conteudo": conteudo}, "id": "c1"}],
    )


def test_dry_run_imprime_diff_sem_gravar(tmp_path, capsys):
    original = "def soma():\n    return 1\n"
    (tmp_path / "a.py").write_text(original, encoding="utf-8")
    (tmp_path / "README.md").write_text(README_COMPLETO, encoding="utf-8")
    modelo = ModeloFalso([_escrita("a.py", DOC_A)])

    codigo = main(
        ["--repo", str(tmp_path), "--max-steps", "1"],
        env={"GROQ_API_KEY": "teste"},
        modelo=modelo,
    )

    saida = capsys.readouterr().out
    assert codigo == 0
    assert "--- a/a.py" in saida
    assert "+++ b/a.py" in saida
    assert '+    """Soma um."""' in saida
    assert (tmp_path / "a.py").read_text(encoding="utf-8") == original


def test_nada_para_documentar(tmp_path, capsys):
    (tmp_path / "a.py").write_text(
        'def soma():\n    """Soma."""\n    return 1\n', encoding="utf-8"
    )
    (tmp_path / "README.md").write_text(README_COMPLETO, encoding="utf-8")
    modelo = ModeloFalso([])

    codigo = main(
        ["--repo", str(tmp_path)],
        env={"GROQ_API_KEY": "teste"},
        modelo=modelo,
    )

    assert codigo == 0
    assert capsys.readouterr().out.strip() == "Nada para documentar"
    assert modelo.chamadas == []


def test_apply_pede_confirmacao(tmp_path, capsys):
    original = "def soma():\n    return 1\n"
    (tmp_path / "a.py").write_text(original, encoding="utf-8")
    (tmp_path / "README.md").write_text(README_COMPLETO, encoding="utf-8")
    modelo = ModeloFalso([_escrita("a.py", DOC_A)])
    prompts = []

    codigo = main(
        ["--repo", str(tmp_path), "--apply", "--max-steps", "1"],
        env={"GROQ_API_KEY": "teste"},
        modelo=modelo,
        entrada=lambda prompt: prompts.append(prompt) or "s",
    )

    saida = capsys.readouterr().out
    assert codigo == 0
    assert prompts == ["Aplicar as mudanças? [s/N] "]
    assert "APLICADO: a.py" in saida
    assert (tmp_path / "a.py").read_text(encoding="utf-8") == DOC_A

    prompts.clear()
    (tmp_path / "a.py").write_text(original, encoding="utf-8")
    codigo = main(
        ["--repo", str(tmp_path), "--apply", "--max-steps", "1"],
        env={"GROQ_API_KEY": "teste"},
        modelo=ModeloFalso([_escrita("a.py", DOC_A)]),
        entrada=lambda prompt: prompts.append(prompt) or "n",
    )

    saida = capsys.readouterr().out
    assert codigo == 0
    assert prompts == ["Aplicar as mudanças? [s/N] "]
    assert "Execução cancelada" in saida
    assert "APLICADO" not in saida
    assert (tmp_path / "a.py").read_text(encoding="utf-8") == original


def test_apply_confirmacao_negada_nao_grava(tmp_path, capsys):
    original = "def soma():\n    return 1\n"
    (tmp_path / "a.py").write_text(original, encoding="utf-8")
    (tmp_path / "README.md").write_text(README_COMPLETO, encoding="utf-8")
    modelo = ModeloFalso([_escrita("a.py", DOC_A)])

    codigo = main(
        ["--repo", str(tmp_path), "--apply", "--max-steps", "1"],
        env={"GROQ_API_KEY": "teste"},
        modelo=modelo,
        entrada=lambda prompt: "n",
    )

    saida = capsys.readouterr().out
    assert codigo == 0
    assert "Execução cancelada" in saida
    assert "APLICADO" not in saida
    assert (tmp_path / "a.py").read_text(encoding="utf-8") == original


def test_apply_yes_grava_sem_prompt(tmp_path, capsys):
    (tmp_path / "a.py").write_text("def soma():\n    return 1\n", encoding="utf-8")
    (tmp_path / "README.md").write_text(README_COMPLETO, encoding="utf-8")
    modelo = ModeloFalso([_escrita("a.py", DOC_A)])

    def entrada(prompt):
        raise AssertionError("prompt não deveria ser pedido com --yes")

    codigo = main(
        ["--repo", str(tmp_path), "--apply", "--yes", "--max-steps", "1"],
        env={"GROQ_API_KEY": "teste"},
        modelo=modelo,
        entrada=entrada,
    )

    assert codigo == 0
    assert "APLICADO: a.py" in capsys.readouterr().out
    assert (tmp_path / "a.py").read_text(encoding="utf-8") == DOC_A



def test_apply_rejeita_arquivo_alterado(tmp_path, capsys):
    original = "def soma():\n    return 1\n"
    alterado = "def soma():\n    return 99\n"
    (tmp_path / "a.py").write_text(alterado, encoding="utf-8")
    estado = EstadoExecucao(raiz=tmp_path, registro=RegistroExecucao(tmp_path / "logs"))
    estado.propostas.append(Proposta("a.py", original, DOC_A, "python"))

    _aplicar_propostas(estado)

    assert "REJEITADO: a.py - arquivo mudou desde a proposta" in capsys.readouterr().out
    assert estado.rejeicoes[0].caminho == "a.py"
    assert estado.rejeicoes[0].motivo == "arquivo mudou desde a proposta"
    assert (tmp_path / "a.py").read_text(encoding="utf-8") == alterado


INVALIDO = 'def soma():\n    """Soma.\n\n    Returns:\n        int: Valor.\n    """\n    return 99\n'


def test_resumo_lista_rejeicoes(tmp_path, capsys):
    (tmp_path / "a.py").write_text("def soma():\n    return 1\n", encoding="utf-8")
    (tmp_path / "README.md").write_text(README_COMPLETO, encoding="utf-8")
    modelo = ModeloFalso(
        [
            _escrita("a.py", INVALIDO),
            _escrita("a.py", INVALIDO),
        ]
    )

    codigo = main(
        ["--repo", str(tmp_path), "--max-steps", "2"],
        env={"GROQ_API_KEY": "teste"},
        modelo=modelo,
    )

    saida = capsys.readouterr().out
    assert codigo == 0
    assert "Rejeições:" in saida
    assert "- a.py: a proposta altera lógica além de docstrings" in saida
    assert (tmp_path / "a.py").read_text(encoding="utf-8") == "def soma():\n    return 1\n"


def test_resumo_inclui_candidatos_restantes(tmp_path, capsys):
    for nome in ("a.py", "b.py", "c.py"):
        (tmp_path / nome).write_text("def soma():\n    return 1\n", encoding="utf-8")
    (tmp_path / "README.md").write_text(README_COMPLETO, encoding="utf-8")
    modelo = ModeloFalso([_escrita("a.py", DOC_A)])

    codigo = main(
        ["--repo", str(tmp_path), "--max-steps", "1"],
        env={"GROQ_API_KEY": "teste"},
        modelo=modelo,
    )

    saida = capsys.readouterr().out
    assert codigo == 0
    assert "Restantes:" in saida
    assert "- b.py" in saida
    assert "- c.py" in saida
    assert "- a.py" not in saida.split("Restantes:")[1]


def test_execucao_grava_log_com_resumo(tmp_path, monkeypatch):
    (tmp_path / "a.py").write_text("def soma():\n    return 1\n", encoding="utf-8")
    (tmp_path / "README.md").write_text(README_COMPLETO, encoding="utf-8")
    modelo = ModeloFalso([_escrita("a.py", DOC_A)])

    class RegistroTemporario(RegistroExecucao):
        def __init__(self, diretorio):
            super().__init__(tmp_path / "logs")

    monkeypatch.setattr("src.cli.RegistroExecucao", RegistroTemporario)
    codigo = main(
        ["--repo", str(tmp_path), "--max-steps", "1"],
        env={"GROQ_API_KEY": "teste"},
        modelo=modelo,
    )

    assert codigo == 0
    arquivos = list((tmp_path / "logs").glob("*.jsonl"))
    assert len(arquivos) == 1
    registros = [json.loads(linha) for linha in arquivos[0].read_text(encoding="utf-8").splitlines()]
    assert any(r.get("ferramenta") == "escrever_arquivo" for r in registros)
    assert registros[-1]["tipo"] == "resumo"
    assert registros[-1]["propostas"] == 1

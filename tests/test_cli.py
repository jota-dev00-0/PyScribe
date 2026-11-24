from langchain_core.messages import AIMessage

from src.cli import main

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

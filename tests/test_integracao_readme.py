from langchain_core.messages import AIMessage

from src.cli import main

README_CINCO = (
    "# Projeto\n\n## Visão geral\n\nDescrição.\n\n## Instalação\n\npip install.\n\n"
    "## Uso\n\nRodar.\n\n## Estrutura\n\nsrc.\n\n## Testes\n\npytest.\n"
)
README_DUAS = "# Projeto\n\n## Visão geral\n\nDescrição.\n\n## Uso\n\nRodar.\n"
README_COMPLETO = (
    "# Projeto\n\n## Visão geral\n\nDescrição.\n\n## Instalação\n\npip install.\n\n"
    "## Uso\n\nRodar.\n\n## Estrutura\n\nsrc.\n\n## Testes\n\npytest.\n"
)


class ModeloFalso:
    def __init__(self, respostas):
        self.respostas = list(respostas)

    def bind_tools(self, ferramentas):
        return self

    def invoke(self, mensagens):
        return self.respostas.pop(0)


def _escrita(caminho, conteudo):
    return AIMessage(
        content="",
        tool_calls=[{"name": "escrever_arquivo", "args": {"caminho": caminho, "conteudo": conteudo}, "id": "r1"}],
    )


def _executar(tmp_path, modelo, capsys):
    codigo = main(
        ["--repo", str(tmp_path), "--apply", "--yes", "--max-steps", "1"],
        env={"GROQ_API_KEY": "teste"},
        modelo=modelo,
    )
    return codigo, capsys.readouterr().out


def test_readme_criado_com_cinco_secoes(tmp_path, capsys):
    (tmp_path / "a.py").write_text("def soma():\n    return 1\n", encoding="utf-8")

    codigo, saida = _executar(tmp_path, ModeloFalso([_escrita("README.md", README_CINCO)]), capsys)

    assert codigo == 0
    assert "APLICADO: README.md" in saida
    conteudo = (tmp_path / "README.md").read_text(encoding="utf-8")
    assert conteudo == README_CINCO
    for secao in ("Visão geral", "Instalação", "Uso", "Estrutura", "Testes"):
        assert f"## {secao}" in conteudo


def test_readme_insere_apenas_secoes_ausentes(tmp_path, capsys):
    (tmp_path / "a.py").write_text("def soma():\n    return 1\n", encoding="utf-8")
    (tmp_path / "README.md").write_text(README_DUAS, encoding="utf-8")
    proposto = (
        "# Projeto\n\n## Visão geral\n\nDescrição.\n\n## Instalação\n\npip install.\n\n"
        "## Uso\n\nRodar.\n\n## Estrutura\n\nsrc.\n\n## Testes\n\npytest.\n"
    )

    codigo, saida = _executar(tmp_path, ModeloFalso([_escrita("README.md", proposto)]), capsys)

    assert codigo == 0
    assert "APLICADO: README.md" in saida
    conteudo = (tmp_path / "README.md").read_text(encoding="utf-8")
    assert conteudo == proposto
    assert conteudo.count("## ") == 5
    for secao in ("Visão geral", "Uso"):
        assert conteudo.count(f"## {secao}") == 1
    for secao in ("Instalação", "Estrutura", "Testes"):
        assert f"## {secao}" in conteudo


def test_readme_completo_inalterado(tmp_path, capsys):
    (tmp_path / "a.py").write_text(
        'def soma():\n    """Soma."""\n    return 1\n', encoding="utf-8"
    )
    (tmp_path / "README.md").write_text(README_COMPLETO, encoding="utf-8")
    modelo = ModeloFalso([])

    codigo, saida = _executar(tmp_path, modelo, capsys)

    assert codigo == 0
    assert "Nada para documentar" in saida
    assert (tmp_path / "README.md").read_text(encoding="utf-8") == README_COMPLETO

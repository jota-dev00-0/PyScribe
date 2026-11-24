import json

from src.log import RegistroExecucao
from src.tools import EstadoExecucao, criar_ferramentas, propor_escrita

DOCSTRING = (
    'def soma(a, b):\n'
    '    """Soma dois valores.\n'
    "\n"
    "    Args:\n"
    "        a (int): Primeiro valor.\n"
    "        b (int): Segundo valor.\n"
    "\n"
    "    Returns:\n"
    "        int: A soma.\n"
    '    """\n'
    "    return a + b\n"
)

README_CINCO = (
    "# Projeto\n\n## Visão geral\n\nDescrição.\n\n## Instalação\n\npip install.\n\n"
    "## Uso\n\nRodar.\n\n## Estrutura\n\nsrc.\n\n## Testes\n\npytest.\n"
)


def _estado(tmp_path):
    return EstadoExecucao(raiz=tmp_path, registro=RegistroExecucao(tmp_path / "logs"))


def test_escrever_arquivo_apenas_encena_proposta(tmp_path):
    original = "def soma(a, b):\n    return a + b\n"
    (tmp_path / "a.py").write_text(original, encoding="utf-8")
    estado = _estado(tmp_path)
    ferramentas = {t.name: t for t in criar_ferramentas(estado)}

    resultado = ferramentas["escrever_arquivo"].invoke(
        {"caminho": "a.py", "conteudo": DOCSTRING}
    )

    assert resultado.startswith("ACEITO")
    assert (tmp_path / "a.py").read_text(encoding="utf-8") == original
    assert len(estado.propostas) == 1
    assert estado.propostas[0].caminho == "a.py"
    linha = json.loads(estado.registro.caminho.read_text(encoding="utf-8").splitlines()[0])
    assert linha["ferramenta"] == "escrever_arquivo"
    assert linha["argumentos"]["caminho"] == "a.py"


def test_escrever_arquivo_rejeita_fora_da_raiz(tmp_path):
    estado = _estado(tmp_path)

    resultado = propor_escrita(estado, "../fora.py", DOCSTRING)

    assert resultado.startswith("REJEITADO")
    assert estado.propostas == []
    assert estado.rejeicoes[0].caminho == "../fora.py"
    assert "fora" in estado.rejeicoes[0].motivo


def test_escrever_arquivo_rejeita_diretorio_bloqueado(tmp_path):
    (tmp_path / ".env").write_text("SEGREDO=1\n", encoding="utf-8")
    estado = _estado(tmp_path)

    resultado = propor_escrita(estado, ".env", "SEGREDO=2\n")

    assert resultado.startswith("REJEITADO")
    assert estado.propostas == []
    assert "bloqueado" in estado.rejeicoes[0].motivo


def test_escrever_arquivo_rejeita_python_invalido(tmp_path):
    original = "def soma(a, b):\n    return a + b\n"
    (tmp_path / "a.py").write_text(original, encoding="utf-8")
    estado = _estado(tmp_path)
    proposto = DOCSTRING.replace("return a + b", "return a - b")

    resultado = propor_escrita(estado, "a.py", proposto)

    assert resultado.startswith("REJEITADO")
    assert (tmp_path / "a.py").read_text(encoding="utf-8") == original
    assert estado.propostas == []
    assert "lógica" in estado.rejeicoes[0].motivo


def test_escrever_arquivo_rejeita_readme_invalido(tmp_path):
    original = "# Projeto\n\nDescrição.\n"
    (tmp_path / "README.md").write_text(original, encoding="utf-8")
    estado = _estado(tmp_path)

    resultado = propor_escrita(estado, "README.md", "# Projeto\n")

    assert resultado.startswith("REJEITADO")
    assert (tmp_path / "README.md").read_text(encoding="utf-8") == original
    assert estado.propostas == []
    assert "README" in estado.rejeicoes[0].motivo


def test_escrever_readme_novo_aceito(tmp_path):
    estado = _estado(tmp_path)

    resultado = propor_escrita(estado, "README.md", README_CINCO)

    assert resultado.startswith("ACEITO")
    assert not (tmp_path / "README.md").exists()
    assert estado.propostas[0].original is None
    assert estado.propostas[0].tipo == "readme"

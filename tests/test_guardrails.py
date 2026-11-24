from pathlib import Path

import pytest

from src.guardrails import (
    CaminhoBloqueado,
    CaminhoForaDaRaiz,
    resolver_caminho,
)


def test_caminho_fora_da_raiz_rejeitado(tmp_path, monkeypatch):
    raiz = tmp_path / "repo"
    raiz.mkdir()

    def leitura_proibida(self, *args, **kwargs):
        raise AssertionError("o guardrail não deve ler o arquivo")

    monkeypatch.setattr(Path, "read_text", leitura_proibida)

    with pytest.raises(CaminhoForaDaRaiz):
        resolver_caminho(raiz, str(raiz / ".." / "fora.py"))


def test_caminho_relativo_fora_rejeitado(tmp_path):
    raiz = tmp_path / "repo"
    raiz.mkdir()

    with pytest.raises(CaminhoForaDaRaiz):
        resolver_caminho(raiz, "../fora.py")


def test_caminho_absoluto_fora_rejeitado(tmp_path, monkeypatch):
    raiz = tmp_path / "repo"
    raiz.mkdir()
    fora = tmp_path / "segredo.txt"
    fora.write_text("segredo", encoding="utf-8")

    def leitura_proibida(self, *args, **kwargs):
        raise AssertionError("o guardrail não deve ler o arquivo")

    monkeypatch.setattr(Path, "read_text", leitura_proibida)

    with pytest.raises(CaminhoForaDaRaiz):
        resolver_caminho(raiz, str(fora))


def test_symlink_para_fora_rejeitado(tmp_path):
    raiz = tmp_path / "repo"
    raiz.mkdir()
    fora = tmp_path / "externo"
    fora.mkdir()
    (raiz / "atalho.py").symlink_to(fora / "arquivo.py")

    with pytest.raises(CaminhoForaDaRaiz):
        resolver_caminho(raiz, "atalho.py")


def test_arquivos_bloqueados_rejeitados(tmp_path):
    raiz = tmp_path / "repo"
    raiz.mkdir()
    bloqueados = [
        ".env",
        ".git/config",
        ".venv/lib/arquivo.py",
        "venv/arquivo.py",
        "node_modules/pacote/index.js",
        "logs/execucao.jsonl",
    ]

    for caminho in bloqueados:
        arquivo = raiz / caminho
        arquivo.parent.mkdir(parents=True, exist_ok=True)
        arquivo.write_text("original", encoding="utf-8")
        with pytest.raises(CaminhoBloqueado):
            resolver_caminho(raiz, caminho)


from src.guardrails import ConteudoInvalido, validar_python


def test_insercao_de_docstring_aceita():
    original = "def soma(a, b):\n    return a + b\n"
    proposto = (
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

    validar_python(original, proposto)


def test_insercao_de_docstring_em_corpo_pass_aceita():
    original = "def vazia():\n    pass\n"
    proposto = 'def vazia():\n    """Não faz nada."""\n'

    validar_python(original, proposto)


def test_substituicao_de_docstring_aceita():
    original = 'def soma(a, b):\n    """Antiga."""\n    return a + b\n'
    proposto = 'def soma(a, b):\n    """Nova.\n\n    Args:\n        a (int): Primeiro.\n        b (int): Segundo.\n\n    Returns:\n        int: A soma.\n    """\n    return a + b\n'

    validar_python(original, proposto)


def test_mudanca_de_corpo_rejeitada():
    original = "def soma(a, b):\n    return a + b\n"
    proposto = 'def soma(a, b):\n    """Soma."""\n    return a - b\n'

    with pytest.raises(ConteudoInvalido):
        validar_python(original, proposto)


def test_mudanca_de_assinatura_rejeitada():
    original = "def soma(a, b):\n    return a + b\n"
    proposto = 'def soma(a, b, c=0):\n    """Soma."""\n    return a + b\n'

    with pytest.raises(ConteudoInvalido):
        validar_python(original, proposto)


def test_python_invalido_rejeitado():
    with pytest.raises(ConteudoInvalido):
        validar_python("def soma(a, b):\n    return a + b\n", "def soma(a, b:\n")


from src.guardrails import validar_readme


def test_readme_com_linhas_originais_aceito():
    original = "# Projeto\n\nDescrição.\n"
    proposto = "# Projeto\n\nDescrição.\n\n## Instalação\n\nPassos.\n"

    validar_readme(original, proposto)


def test_readme_com_linhas_reordenadas_rejeitado():
    original = "# Projeto\n\nDescrição.\n"
    proposto = "\nDescrição.\n# Projeto\n"

    with pytest.raises(ConteudoInvalido):
        validar_readme(original, proposto)

    with pytest.raises(ConteudoInvalido):
        validar_readme(original, "\nDescrição.\n# Projeto\n")


def test_readme_com_linha_removida_rejeitado():
    original = "# Projeto\n\nDescrição.\n"
    proposto = "# Projeto\n"

    with pytest.raises(ConteudoInvalido):
        validar_readme(original, proposto)


def test_readme_com_linha_alterada_rejeitado():
    original = "# Projeto\n\nDescrição.\n"
    proposto = "# Projeto\n\nDescrição alterada.\n"

    with pytest.raises(ConteudoInvalido):
        validar_readme(original, proposto)

from src.descoberta import Candidato, descobrir_candidatos


def _nomes(candidatos):
    return {c.nome_qualificado for c in candidatos}


def _python(candidatos):
    return [c for c in candidatos if c.caminho.endswith(".py")]


def test_descobre_funcoes_classes_e_metodos(tmp_path):
    (tmp_path / "modulo.py").write_text(
        'def documentada():\n    """Já documentada."""\n\n'
        "def publica():\n    return 1\n\n"
        "class Servico:\n"
        "    def _privado(self):\n        return 2\n\n"
        "    def documentado(self):\n"
        '        """Já documentado."""\n        return 3\n\n'
        "class Documentada:\n"
        '    """Já documentada."""\n',
        encoding="utf-8",
    )

    candidatos = _python(descobrir_candidatos(tmp_path))

    assert _nomes(candidatos) == {"publica", "Servico", "Servico._privado"}
    tipos = {c.nome_qualificado: c.tipo for c in candidatos}
    assert tipos["publica"] == "function"
    assert tipos["Servico"] == "class"
    assert tipos["Servico._privado"] == "method"


def test_ignora_diretorios_de_terceiros(tmp_path):
    (tmp_path / "alvo.py").write_text("def alvo():\n    return 1\n", encoding="utf-8")
    for ignorado in (".git", ".venv", "venv", "node_modules", "logs"):
        pasta = tmp_path / ignorado
        pasta.mkdir()
        (pasta / "ignorado.py").write_text("def ignorado():\n    return 0\n", encoding="utf-8")

    candidatos = _python(descobrir_candidatos(tmp_path))

    assert _nomes(candidatos) == {"alvo"}


def test_candidato_tem_caminho_nome_linha_tipo(tmp_path):
    (tmp_path / "pacote").mkdir()
    (tmp_path / "pacote" / "modulo.py").write_text(
        "x = 1\n\ndef minha_funcao():\n    return x\n",
        encoding="utf-8",
    )

    candidato, = _python(descobrir_candidatos(tmp_path))

    assert candidato == Candidato("pacote/modulo.py", "minha_funcao", 3, "function")
    assert candidato.caminho == "pacote/modulo.py"
    assert candidato.linha == 3


def test_arquivo_com_sintaxe_invalida_reportado(tmp_path):
    (tmp_path / "quebrado.py").write_text("def quebrado(:\n", encoding="utf-8")
    (tmp_path / "bom.py").write_text("def bom():\n    return 1\n", encoding="utf-8")

    candidatos = descobrir_candidatos(tmp_path)
    por_caminho = {c.caminho: c for c in candidatos}

    assert por_caminho["quebrado.py"].tipo == "syntax_error"
    assert por_caminho["quebrado.py"].linha == 1
    assert por_caminho["bom.py"].tipo == "function"


def test_arquivo_vazio_sem_candidatos(tmp_path):
    (tmp_path / "vazio.py").write_text("", encoding="utf-8")

    candidatos = descobrir_candidatos(tmp_path)

    assert [c for c in candidatos if c.caminho == "vazio.py"] == []


def test_arquivo_nao_utf8_reportado(tmp_path):
    (tmp_path / "binario.py").write_bytes(b"\xff\xfe\x00def ruim():")
    (tmp_path / "bom.py").write_text("def bom():\n    return 1\n", encoding="utf-8")

    candidatos = descobrir_candidatos(tmp_path)
    por_caminho = {c.caminho: c for c in candidatos}

    assert por_caminho["binario.py"].tipo == "ilegivel"
    assert por_caminho["bom.py"].tipo == "function"


def test_uma_candidatura_por_definicao(tmp_path):
    (tmp_path / "a.py").write_text("def foo():\n    return 1\n", encoding="utf-8")
    (tmp_path / "b.py").write_text(
        "from a import foo\n\ndef foo():\n    return 2\n",
        encoding="utf-8",
    )

    candidatos = _python(descobrir_candidatos(tmp_path))

    assert len(candidatos) == 2
    assert sorted(c.caminho for c in candidatos) == ["a.py", "b.py"]
    assert _nomes(candidatos) == {"foo"}


def test_readmes_sem_secoes_listados(tmp_path):
    (tmp_path / "README.md").write_text(
        "# Projeto\n\n## Visão geral\n\nDescrição.\n", encoding="utf-8"
    )
    (tmp_path / "pacote").mkdir()
    (tmp_path / "pacote" / "README.md").write_text(
        "# Pacote\n\n## Uso\n\nExemplo.\n", encoding="utf-8"
    )

    candidatos = [c for c in descobrir_candidatos(tmp_path) if c.tipo == "readme"]
    por_caminho = {c.caminho: c for c in candidatos}

    assert set(por_caminho) == {"README.md", "pacote/README.md"}
    assert "Instalação" in por_caminho["README.md"].detalhe
    assert "Visão geral" in por_caminho["pacote/README.md"].detalhe


def test_readme_completo_sem_candidatos(tmp_path):
    (tmp_path / "README.md").write_text(
        "# Projeto\n\n## Visão geral\n\nUso.\n\n## Instalação\n\npip.\n\n"
        "## Uso\n\nRodar.\n\n## Estrutura\n\nsrc.\n\n## Testes\n\npytest.\n",
        encoding="utf-8",
    )
    (tmp_path / "modulo.py").write_text(
        'def documentada():\n    """Já documentada."""\n', encoding="utf-8"
    )

    assert descobrir_candidatos(tmp_path) == []


def test_readme_lista_secoes_ausentes(tmp_path):
    (tmp_path / "README.md").write_text(
        "# Projeto\n\n## Visão geral\n\nDescrição.\n\n## Instalação\n\npip.\n\n## Uso\n\nRodar.\n",
        encoding="utf-8",
    )

    candidato, = [c for c in descobrir_candidatos(tmp_path) if c.tipo == "readme"]

    assert candidato.detalhe == "Estrutura, Testes"


def test_readme_ausente_em_pasta_com_codigo_listado(tmp_path):
    (tmp_path / "raiz.py").write_text(
        'def documentada():\n    """Já documentada."""\n', encoding="utf-8"
    )
    (tmp_path / "pacote").mkdir()
    (tmp_path / "pacote" / "modulo.py").write_text(
        'def documentada():\n    """Já documentada."""\n', encoding="utf-8"
    )
    (tmp_path / "imagens").mkdir()

    candidatos = [c for c in descobrir_candidatos(tmp_path) if c.tipo == "readme"]
    caminhos = {c.caminho for c in candidatos}

    assert caminhos == {"README.md", "pacote/README.md"}
    assert all(c.detalhe == "Visão geral, Instalação, Uso, Estrutura, Testes" for c in candidatos)

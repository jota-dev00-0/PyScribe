from pathlib import Path

import pytest

from src.guardrails import (
    CaminhoBloqueado,
    CaminhoForaDaRaiz,
    resolver_caminho,
)


def test_caminho_fora_da_raiz_rejeitado(tmp_path):
    raiz = tmp_path / "repo"
    raiz.mkdir()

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

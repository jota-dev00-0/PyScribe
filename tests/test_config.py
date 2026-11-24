from pathlib import Path

from src.config import DEFAULT_EXTENSIONS, GROQ_MODEL, load_settings


def test_settings_padrao():
    settings = load_settings(env={})

    assert settings.repo_root == Path(".").resolve()
    assert settings.max_steps == 20
    assert settings.model == GROQ_MODEL
    assert settings.api_key is None
    assert settings.extensoes == DEFAULT_EXTENSIONS
    assert settings.log_dir == Path.cwd() / "logs"


def test_settings_sobrescreve_com_ambiente(tmp_path):
    settings = load_settings(
        env={
            "DOC_REPO": str(tmp_path),
            "DOC_MAX_STEPS": "5",
            "GROQ_MODEL": "outro-modelo",
            "GROQ_API_KEY": "chave",
            "DOC_EXTENSIONS": ".py,.md,.txt",
        }
    )

    assert settings.repo_root == tmp_path.resolve()
    assert settings.max_steps == 5
    assert settings.model == "outro-modelo"
    assert settings.api_key == "chave"
    assert settings.extensoes == (".py", ".md", ".txt")

    por_argumento = load_settings(
        repo=str(tmp_path),
        max_steps=3,
        model="argumento",
        env={"DOC_REPO": "/ignorado", "DOC_MAX_STEPS": "9", "GROQ_MODEL": "ambiente"},
    )
    assert por_argumento.repo_root == tmp_path.resolve()
    assert por_argumento.max_steps == 3
    assert por_argumento.model == "argumento"


def test_settings_max_steps_por_argumento(tmp_path):
    settings = load_settings(
        repo=str(tmp_path),
        max_steps=3,
        model="argumento",
        env={
            "DOC_REPO": "/caminho/ignorado",
            "DOC_MAX_STEPS": "9",
            "GROQ_MODEL": "ambiente",
        },
    )

    assert settings.repo_root == tmp_path.resolve()
    assert settings.max_steps == 3
    assert settings.model == "argumento"


def test_settings_resolve_repo(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "repo").mkdir()

    settings = load_settings(repo="repo", env={})

    assert settings.repo_root == (tmp_path / "repo").resolve()
    assert settings.repo_root.is_absolute()

from pathlib import Path

import pytest

from src.agente import ChaveAusente, carregar_prompt_sistema, criar_modelo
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


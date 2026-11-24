import json
from datetime import datetime, timezone

from src.log import RegistroExecucao


def _agora_fixa() -> datetime:
    return datetime(2026, 11, 24, 12, 0, 0, tzinfo=timezone.utc)


def _linhas(caminho):
    return [json.loads(linha) for linha in caminho.read_text(encoding="utf-8").splitlines()]


def test_registro_tool_call_tem_campos(tmp_path):
    registro = RegistroExecucao(tmp_path, agora=_agora_fixa)

    registro.registrar("escrever_arquivo", {"caminho": "a.py"}, "proposta aceita")

    linhas = _linhas(registro.caminho)
    assert len(linhas) == 1
    assert linhas[0]["timestamp"] == "2026-11-24T12:00:00+00:00"
    assert linhas[0]["ferramenta"] == "escrever_arquivo"
    assert linhas[0]["argumentos"] == {"caminho": "a.py"}
    assert linhas[0]["resultado"] == "proposta aceita"


def test_resumo_final_no_jsonl(tmp_path):
    registro = RegistroExecucao(tmp_path, agora=_agora_fixa)
    registro.registrar("encontrar_sem_docstring", {}, "2 candidatos")

    registro.finalizar({"propostas": 1, "rejeicoes": 0})

    linhas = _linhas(registro.caminho)
    assert linhas[-1]["tipo"] == "resumo"
    assert linhas[-1]["propostas"] == 1
    assert linhas[-1]["rejeicoes"] == 0
    assert linhas[-1]["timestamp"] == "2026-11-24T12:00:00+00:00"


def test_arquivos_de_log_distintos_por_execucao(tmp_path):
    primeiro = RegistroExecucao(tmp_path, agora=_agora_fixa)
    segundo = RegistroExecucao(tmp_path, agora=_agora_fixa)

    assert primeiro.caminho != segundo.caminho
    assert primeiro.caminho.exists()
    assert segundo.caminho.exists()
    assert primeiro.caminho.name.endswith(".jsonl")

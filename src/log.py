"""Registro de execução em JSONL."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable


def _agora_utc() -> datetime:
    return datetime.now(timezone.utc)


class RegistroExecucao:
    def __init__(
        self,
        diretorio: Path,
        agora: Callable[[], datetime] | None = None,
    ) -> None:
        self.diretorio = Path(diretorio)
        self._agora = agora or _agora_utc
        self.diretorio.mkdir(parents=True, exist_ok=True)
        self.caminho = self._reservar_caminho()

    def _reservar_caminho(self) -> Path:
        base = self._agora().strftime("%Y%m%dT%H%M%S%f")
        indice = 0
        while True:
            sufixo = "" if indice == 0 else f"-{indice}"
            caminho = self.diretorio / f"{base}{sufixo}.jsonl"
            try:
                caminho.open("x", encoding="utf-8").close()
                return caminho
            except FileExistsError:
                indice += 1

    def _acrescentar(self, registro: dict) -> None:
        with self.caminho.open("a", encoding="utf-8") as arquivo:
            arquivo.write(json.dumps(registro, ensure_ascii=False) + "\n")

    def registrar(self, ferramenta: str, argumentos: dict, resultado: str) -> None:
        self._acrescentar(
            {
                "timestamp": self._agora().isoformat(),
                "ferramenta": ferramenta,
                "argumentos": argumentos,
                "resultado": resultado,
            }
        )

    def finalizar(self, resumo: dict) -> None:
        self._acrescentar(
            {
                "timestamp": self._agora().isoformat(),
                "tipo": "resumo",
                **resumo,
            }
        )

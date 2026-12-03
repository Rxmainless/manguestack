import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any


def escrever(destino: Path, arquivos: Mapping[str, Any]) -> None:
    destino.mkdir(parents=True, exist_ok=True)
    for nome, conteudo in arquivos.items():
        texto = json.dumps(conteudo, ensure_ascii=False, indent=2, sort_keys=True)
        (destino / nome).write_text(texto + "\n", encoding="utf-8")


def embarcadas_publicadas(panorama: Path | None) -> int | None:
    if panorama is None or not panorama.is_file():
        return None
    try:
        dados = json.loads(panorama.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    valor = dados.get("ecossistema", {}).get("embarcadas_no_diretorio")
    return valor if isinstance(valor, int) else None


def empresas_publicadas(arquivo: Path | None) -> list[dict[str, Any]] | None:
    if arquivo is None or not arquivo.is_file():
        return None
    try:
        dados = json.loads(arquivo.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return [e for e in dados if isinstance(e, dict)] if isinstance(dados, list) else None

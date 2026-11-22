from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import Any

import requests
from PIL import Image, UnidentifiedImageError

LADO_MAXIMO = 160
LIMITE_DE_BYTES = 8_000_000
PASTA = "logos"
CAMINHO_PUBLICO = f"/data/{PASTA}/"
_TEMPO_LIMITE = (8, 30)
_PARALELISMO = 8


@dataclass(frozen=True, slots=True)
class LogosOtimizados:
    empresas: list[dict[str, Any]]
    arquivos: dict[str, bytes]
    falhas: int


def reduzir_logo(conteudo: bytes, lado: int = LADO_MAXIMO) -> bytes | None:
    try:
        with Image.open(BytesIO(conteudo)) as original:
            original.load()
            imagem = original.convert("RGBA")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, ValueError):
        return None
    imagem.thumbnail((lado, lado), Image.Resampling.LANCZOS)
    saida = BytesIO()
    imagem.save(saida, format="WEBP", quality=85, method=6)
    return saida.getvalue()


def baixar_logo(endereco: str) -> bytes | None:
    try:
        with requests.get(
            endereco, headers={"User-Agent": "manguestack-etl"}, timeout=_TEMPO_LIMITE, stream=True
        ) as resposta:
            if resposta.status_code >= 400:
                return None
            conteudo = resposta.raw.read(LIMITE_DE_BYTES + 1, decode_content=True)
    except (requests.RequestException, OSError):
        return None
    return conteudo if len(conteudo) <= LIMITE_DE_BYTES else None


def otimizar_logos(
    empresas: Sequence[Mapping[str, Any]], baixar: Callable[[str], bytes | None] = baixar_logo
) -> LogosOtimizados:
    def processar(empresa: Mapping[str, Any]) -> tuple[dict[str, Any], tuple[str, bytes] | None, bool]:
        endereco = empresa.get("logo")
        if not isinstance(endereco, str) or not endereco.startswith("https://"):
            return dict(empresa), None, False
        conteudo = baixar(endereco)
        reduzido = reduzir_logo(conteudo) if conteudo else None
        if reduzido is None:
            return {**empresa, "logo": None}, None, True
        nome = f"{empresa['id']}.webp"
        return {**empresa, "logo": f"{CAMINHO_PUBLICO}{nome}"}, (nome, reduzido), False

    with ThreadPoolExecutor(max_workers=_PARALELISMO) as fila:
        resultados = list(fila.map(processar, empresas))
    arquivos = dict(arquivo for _, arquivo, _ in resultados if arquivo)
    falhas = sum(1 for _, _, falhou in resultados if falhou)
    return LogosOtimizados([empresa for empresa, _, _ in resultados], arquivos, falhas)


def escrever_logos(destino: Path, arquivos: Mapping[str, bytes]) -> None:
    pasta = destino / PASTA
    pasta.mkdir(parents=True, exist_ok=True)
    for antigo in pasta.glob("*.webp"):
        if antigo.name not in arquivos:
            antigo.unlink()
    for nome, conteudo in arquivos.items():
        (pasta / nome).write_bytes(conteudo)

import csv
import io
from collections.abc import Iterator, Mapping
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass
from typing import IO, Any, Protocol, cast
from urllib.parse import urlparse

import requests
import urllib3
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .erros import ErroFonte

TEMPO_LIMITE = (10, 60)
Parametros = Mapping[str, str | int]


@dataclass(frozen=True, slots=True)
class RespostaJson:
    corpo: Any
    cabecalhos: Mapping[str, str]


class ClienteHttp(Protocol):
    def obter(
        self, url: str, parametros: Parametros, cabecalhos: Mapping[str, str] | None = None
    ) -> RespostaJson: ...

    def abrir_texto(self, url: str) -> AbstractContextManager[IO[str]]: ...


class ClienteRequests:
    def __init__(self, sessao: requests.Session | None = None) -> None:
        self._sessao = sessao or _sessao_com_tentativas()

    def obter(
        self, url: str, parametros: Parametros, cabecalhos: Mapping[str, str] | None = None
    ) -> RespostaJson:
        try:
            resposta = self._sessao.get(
                url, params=dict(parametros), headers=dict(cabecalhos or {}), timeout=TEMPO_LIMITE
            )
            resposta.raise_for_status()
            return RespostaJson(corpo=resposta.json(), cabecalhos=resposta.headers)
        except (requests.RequestException, ValueError) as erro:
            raise ErroFonte(f"Falha ao consultar {urlparse(url).netloc}: {erro}") from erro

    @contextmanager
    def abrir_texto(self, url: str) -> Iterator[IO[str]]:
        try:
            with self._sessao.get(url, stream=True, timeout=TEMPO_LIMITE) as resposta:
                resposta.raise_for_status()
                resposta.raw.decode_content = True
                resposta.raw.auto_close = False
                yield io.TextIOWrapper(cast("IO[bytes]", resposta.raw), encoding="utf-8-sig", newline="")
        except (
            requests.RequestException,
            urllib3.exceptions.HTTPError,
            OSError,
            ValueError,
            csv.Error,
        ) as erro:
            raise ErroFonte(f"Falha ao ler o arquivo de {urlparse(url).netloc}: {erro}") from erro


def _sessao_com_tentativas() -> requests.Session:
    tentativas = Retry(
        total=4,
        backoff_factor=1.5,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset({"GET"}),
    )
    sessao = requests.Session()
    sessao.mount("https://", HTTPAdapter(max_retries=tentativas))
    sessao.headers["User-Agent"] = "manguestack-etl"
    return sessao

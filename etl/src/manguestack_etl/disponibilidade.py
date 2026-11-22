from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

import requests

_TEMPO_LIMITE = (8, 15)
_PARALELISMO = 10


@dataclass(frozen=True, slots=True)
class SiteVerificado:
    endereco: str
    responde: bool
    seguro: bool


def responde(endereco: str) -> bool:
    try:
        with requests.get(
            endereco,
            headers={"User-Agent": "manguestack-etl"},
            timeout=_TEMPO_LIMITE,
            allow_redirects=True,
            stream=True,
        ) as resposta:
            return resposta.status_code < 400
    except requests.RequestException:
        return False


def verificar_site(endereco: str, testar: Callable[[str], bool] = responde) -> SiteVerificado:
    seguro = endereco.replace("http://", "https://", 1)
    if testar(seguro):
        return SiteVerificado(seguro, True, True)
    inseguro = seguro.replace("https://", "http://", 1)
    if testar(inseguro):
        return SiteVerificado(inseguro, True, False)
    return SiteVerificado(seguro, False, True)


def verificar_sites(
    enderecos: Iterable[str], testar: Callable[[str], bool] = responde
) -> dict[str, SiteVerificado]:
    unicos = sorted(set(enderecos))
    with ThreadPoolExecutor(max_workers=_PARALELISMO) as fila:
        resultados = fila.map(lambda endereco: verificar_site(endereco, testar), unicos)
    return dict(zip(unicos, resultados, strict=True))

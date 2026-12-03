from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

from .saude import classificar, obter

_PARALELISMO = 10


@dataclass(frozen=True, slots=True)
class SiteVerificado:
    endereco: str
    responde: bool
    seguro: bool


def responde(endereco: str) -> bool | str:
    """Situação do site: "ok", "falha" (erro definitivo) ou "incerto" (recusa, demora, erro do servidor)."""
    return str(classificar(endereco, obter(endereco)))


def _situacao(valor: bool | str) -> str:
    if isinstance(valor, bool):
        return "ok" if valor else "falha"
    return valor


def verificar_site(endereco: str, testar: Callable[[str], bool | str] = responde) -> SiteVerificado:
    """Só tira o site do ar quando o erro é definitivo; recusa a robôs não conta como fora do ar."""
    seguro = endereco.replace("http://", "https://", 1)
    via_https = _situacao(testar(seguro))
    if via_https == "ok":
        return SiteVerificado(seguro, True, True)
    inseguro = seguro.replace("https://", "http://", 1)
    via_http = _situacao(testar(inseguro))
    if via_http == "ok":
        return SiteVerificado(inseguro, True, False)
    if "incerto" in (via_https, via_http):
        return SiteVerificado(seguro, True, True)
    return SiteVerificado(seguro, False, True)


def verificar_sites(
    enderecos: Iterable[str], testar: Callable[[str], bool | str] = responde
) -> dict[str, SiteVerificado]:
    unicos = sorted(set(enderecos))
    with ThreadPoolExecutor(max_workers=_PARALELISMO) as fila:
        resultados = fila.map(lambda endereco: verificar_site(endereco, testar), unicos)
    return dict(zip(unicos, resultados, strict=True))

from collections.abc import Mapping, Sequence
from typing import Any

from . import config
from .erros import MudancaBrusca, QuedaBrusca


def verificar_queda(atual: int, anterior: int | None, limite: float = config.QUEDA_MAXIMA_DIRETORIO) -> None:
    if not anterior:
        return
    queda = (anterior - atual) / anterior
    if queda > limite:
        raise QuedaBrusca(
            f"O diretório caiu de {anterior} para {atual} empresas ({queda:.0%}). "
            "A publicação foi bloqueada para evitar erro na fonte."
        )


def _assinatura(empresa: Mapping[str, Any]) -> tuple[Any, ...]:
    links = empresa.get("links") or {}
    return (
        tuple(sorted((k, v) for k, v in links.items() if isinstance(v, str))),
        empresa.get("verificacao") is not None,
    )


def contar_mudancas(
    anteriores: Sequence[Mapping[str, Any]], novas: Sequence[Mapping[str, Any]]
) -> tuple[int, int]:
    """Quantas empresas entraram, saíram ou mudaram de links ou selo; e a base de comparação."""
    # Empresas registradas (Proposta 003) entram em lotes e têm disjuntor próprio.
    antes = {str(e.get("id")): _assinatura(e) for e in anteriores if not str(e.get("id")).startswith("rg-")}
    depois = {str(e.get("id")): _assinatura(e) for e in novas if not str(e.get("id")).startswith("rg-")}
    ids = set(antes) | set(depois)
    mudadas = sum(1 for i in ids if antes.get(i) != depois.get(i))
    return mudadas, len(antes)


def verificar_mudancas(
    anteriores: Sequence[Mapping[str, Any]] | None,
    novas: Sequence[Mapping[str, Any]],
    limite: float = config.MUDANCA_MAXIMA_EMPRESAS,
) -> None:
    if not anteriores or len(anteriores) < config.MINIMO_PARA_LIMITE_DE_MUDANCAS:
        return
    mudadas, base = contar_mudancas(anteriores, novas)
    if mudadas / base > limite:
        raise MudancaBrusca(
            f"{mudadas} de {base} empresas mudariam nesta publicação ({mudadas / base:.0%}), "
            f"acima do limite de {limite:.0%}. A publicação foi bloqueada. Se a mudança for esperada, "
            "rode o workflow à mão marcando 'aceitar mudanças grandes'."
        )

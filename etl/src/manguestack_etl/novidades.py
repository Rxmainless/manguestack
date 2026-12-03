"""Novidades dos dados (Proposta 002, seção 7.2, e Proposta 003, seção 6.3).

A cada publicação, compara as empresas novas com as publicadas antes e acrescenta a semana
ao histórico. Boas notícias citam as empresas do Porto Digital pelo nome; as empresas
registradas aparecem como número, e saídas também só como número.
"""

import json
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

LIMITE_DE_ENTRADAS = 104
CAMPOS_COM_NOMES = ("chegaram", "verificadas", "vagas", "linkedin")
CAMPOS_DE_CONTAGEM = ("registradas", "sairam_empresas", "sairam_links")


def _registrada(empresa: Mapping[str, Any]) -> bool:
    return empresa.get("origem") == "registro"


def _citacao(empresa: Mapping[str, Any]) -> dict[str, Any]:
    return {"id": empresa["id"], "nome": empresa["nome"]}


def _tem(empresa: Mapping[str, Any] | None, campo: str) -> bool:
    if empresa is None:
        return False
    if campo == "verificacao":
        return empresa.get("verificacao") is not None
    links = empresa.get("links") or {}
    return bool(links.get(campo))


def calcular(
    anteriores: Sequence[Mapping[str, Any]],
    novas: Sequence[Mapping[str, Any]],
    hoje: str,
    nao_citar: Iterable[str] = (),
) -> dict[str, Any] | None:
    """O que mudou desde a última publicação; None se nada mudou.

    Empresas com `citar: false` na curadoria nunca aparecem pelo nome (Proposta 002, seção 8.5).
    """
    sem_nome = {str(i) for i in nao_citar}
    antes = {str(e["id"]): e for e in anteriores if "id" in e}
    depois = {str(e["id"]): e for e in novas if "id" in e}
    ordem = sorted(depois.values(), key=lambda e: str(e.get("nome", "")).lower())

    entrada: dict[str, Any] = {"data": hoje}
    entrada["chegaram"] = [
        _citacao(e)
        for e in ordem
        if str(e["id"]) not in antes and not _registrada(e) and str(e["id"]) not in sem_nome
    ]
    entrada["registradas"] = sum(1 for e in ordem if str(e["id"]) not in antes and _registrada(e))
    ficaram = [e for e in ordem if str(e["id"]) in antes]
    citaveis = [e for e in ficaram if str(e["id"]) not in sem_nome]
    entrada["verificadas"] = [
        _citacao(e)
        for e in citaveis
        if not _registrada(e) and _tem(e, "verificacao") and not _tem(antes[str(e["id"])], "verificacao")
    ]
    for campo in ("vagas", "linkedin"):
        entrada[campo] = [
            _citacao(e) for e in citaveis if _tem(e, campo) and not _tem(antes[str(e["id"])], campo)
        ]
    entrada["sairam_empresas"] = sum(1 for i in antes if i not in depois)
    entrada["sairam_links"] = sum(
        1
        for e in ficaram
        for campo in ("vagas", "linkedin")
        if _tem(antes[str(e["id"])], campo) and not _tem(e, campo)
    )
    if not any(entrada[c] for c in (*CAMPOS_COM_NOMES, *CAMPOS_DE_CONTAGEM)):
        return None
    return entrada


def acumular(
    historico: Sequence[Mapping[str, Any]], entrada: Mapping[str, Any] | None
) -> list[dict[str, Any]]:
    """A semana nova vai para o topo; duas publicações no mesmo dia viram uma entrada só."""
    lista = [dict(e) for e in historico]
    if entrada is None:
        return lista[:LIMITE_DE_ENTRADAS]
    if lista and lista[0].get("data") == entrada["data"]:
        mesma = lista[0]
        for campo in CAMPOS_COM_NOMES:
            vistos = {str(c["id"]) for c in mesma.get(campo, [])}
            mesma[campo] = [*mesma.get(campo, []), *(c for c in entrada[campo] if str(c["id"]) not in vistos)]
        for campo in CAMPOS_DE_CONTAGEM:
            mesma[campo] = int(mesma.get(campo, 0)) + int(entrada[campo])
        return lista[:LIMITE_DE_ENTRADAS]
    return [dict(entrada), *lista][:LIMITE_DE_ENTRADAS]


def ler_historico(arquivo: Path | None) -> list[dict[str, Any]]:
    if arquivo is None or not arquivo.is_file():
        return []
    try:
        dados = json.loads(arquivo.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    if not isinstance(dados, list):
        return []
    return [e for e in dados if isinstance(e, dict) and isinstance(e.get("data"), str)]

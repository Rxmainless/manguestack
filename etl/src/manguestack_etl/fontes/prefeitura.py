import json
from collections.abc import Mapping
from datetime import date
from typing import Any

from .. import config
from ..cliente_http import ClienteHttp
from ..erros import ErroFonte
from ..modelos import RegistroEmpresa

CAMPOS_ACEITOS = frozenset((*config.PREFEITURA_CAMPOS, "_id"))


def buscar_empresas(cliente: ClienteHttp, recurso: str) -> list[RegistroEmpresa]:
    filtros = json.dumps({"cnae": list(config.CNAES_TECNOLOGIA), "atividade_principal": "S"})
    registros: list[RegistroEmpresa] = []
    deslocamento = 0

    while True:
        resposta = cliente.obter(
            config.PREFEITURA_API,
            {
                "resource_id": recurso,
                "filters": filtros,
                "fields": ",".join(config.PREFEITURA_CAMPOS),
                "sort": "_id asc",
                "limit": config.TAMANHO_PAGINA,
                "offset": deslocamento,
            },
        )
        resultado = _resultado(resposta.corpo)
        lote: list[Mapping[str, Any]] = resultado["records"]
        for bruto in lote:
            _validar_campos(bruto)
            registro = converter_registro(bruto)
            if registro is not None:
                registros.append(registro)

        deslocamento += len(lote)
        if not lote or deslocamento >= int(resultado["total"]):
            return registros


def converter_registro(bruto: Mapping[str, Any]) -> RegistroEmpresa | None:
    cnpj = str(bruto.get("cnpj") or "").strip()
    if not cnpj:
        return None
    return RegistroEmpresa(
        cnpj=cnpj,
        cnae=str(bruto.get("cnae") or "").strip(),
        bairro=str(bruto.get("nome_bairro") or "").strip(),
        abertura=_data(bruto.get("data_abertura_empresa")),
        encerramento=_data(bruto.get("data_encerramento")),
    )


def _resultado(corpo: Any) -> Mapping[str, Any]:
    if not isinstance(corpo, Mapping) or not corpo.get("success"):
        raise ErroFonte("O portal de dados da Prefeitura respondeu sem sucesso.")
    resultado = corpo.get("result")
    if not isinstance(resultado, Mapping) or "records" not in resultado or "total" not in resultado:
        raise ErroFonte("Resposta da Prefeitura fora do formato esperado.")
    return resultado


def _validar_campos(bruto: Mapping[str, Any]) -> None:
    extras = set(bruto) - CAMPOS_ACEITOS
    if extras:
        raise ErroFonte(f"A Prefeitura devolveu colunas fora da lista permitida: {sorted(extras)}")


def _data(valor: Any) -> date | None:
    if not isinstance(valor, str) or len(valor) < 10:
        return None
    try:
        return date.fromisoformat(valor[:10])
    except ValueError:
        return None

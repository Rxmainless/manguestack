import csv
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from typing import Any
from urllib.parse import urlparse

from .. import config
from ..cliente_http import ClienteHttp
from ..erros import ErroFonte
from ..modelos import RegistroEmpresa

CAMPOS_ACEITOS = frozenset((*config.PREFEITURA_CAMPOS, "_id"))
COLUNAS_DO_ARQUIVO = (*config.PREFEITURA_CAMPOS, "atividade_principal")


class ModoColeta(StrEnum):
    ARQUIVO = "arquivo completo"
    API = "API de consulta"


@dataclass(frozen=True, slots=True)
class ColetaPrefeitura:
    registros: list[RegistroEmpresa]
    modo: ModoColeta
    falha_do_arquivo: str | None = None


def coletar_empresas(cliente: ClienteHttp, recurso: str) -> ColetaPrefeitura:
    try:
        return ColetaPrefeitura(buscar_empresas_no_arquivo(cliente, recurso), ModoColeta.ARQUIVO)
    except ErroFonte as erro:
        return ColetaPrefeitura(buscar_empresas_na_api(cliente, recurso), ModoColeta.API, str(erro))


def buscar_empresas_no_arquivo(cliente: ClienteHttp, recurso: str) -> list[RegistroEmpresa]:
    cnaes = frozenset(config.CNAES_TECNOLOGIA)
    registros: list[RegistroEmpresa] = []

    with cliente.abrir_texto(endereco_do_arquivo(cliente, recurso)) as texto:
        leitor = csv.reader(texto, delimiter=";")
        indices = _indices_das_colunas(next(leitor, []))
        ultimo_indice = max(indices.values())

        for linha in leitor:
            if len(linha) <= ultimo_indice:
                continue
            if linha[indices["atividade_principal"]].strip() != "S":
                continue
            if linha[indices["cnae"]].strip() not in cnaes:
                continue
            registro = converter_registro(
                {campo: linha[indices[campo]] for campo in config.PREFEITURA_CAMPOS}
            )
            if registro is not None:
                registros.append(registro)

    if not registros:
        raise ErroFonte("O arquivo da Prefeitura não trouxe nenhuma empresa de tecnologia.")
    return registros


def endereco_do_arquivo(cliente: ClienteHttp, recurso: str) -> str:
    corpo = cliente.obter(config.PREFEITURA_RECURSO, {"id": recurso}).corpo
    resultado = corpo.get("result") if isinstance(corpo, Mapping) else None
    url = resultado.get("url") if isinstance(resultado, Mapping) else None
    if not isinstance(url, str):
        raise ErroFonte("O portal da Prefeitura não informou o endereço do arquivo.")
    endereco = urlparse(url)
    if endereco.scheme != "https" or endereco.hostname != config.PREFEITURA_HOST:
        raise ErroFonte("O endereço do arquivo aponta para fora do portal da Prefeitura.")
    return url


def buscar_empresas_na_api(cliente: ClienteHttp, recurso: str) -> list[RegistroEmpresa]:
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


def _indices_das_colunas(cabecalho: Sequence[str]) -> dict[str, int]:
    posicoes = {nome.strip(): indice for indice, nome in enumerate(cabecalho)}
    faltando = [coluna for coluna in COLUNAS_DO_ARQUIVO if coluna not in posicoes]
    if faltando:
        raise ErroFonte(f"O arquivo da Prefeitura mudou de formato. Colunas ausentes: {faltando}")
    return {coluna: posicoes[coluna] for coluna in COLUNAS_DO_ARQUIVO}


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

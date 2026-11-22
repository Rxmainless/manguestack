import io
from collections.abc import Mapping
from contextlib import AbstractContextManager, nullcontext
from dataclasses import dataclass, field
from typing import IO, Any

import pytest

from manguestack_etl import config
from manguestack_etl.cliente_http import Parametros, RespostaJson
from manguestack_etl.erros import ErroFonte

COLUNAS_CSV = (
    "cnpj",
    "razao_social",
    "nome_logradouro",
    "nome_bairro",
    "data_abertura_empresa",
    "data_encerramento",
    "cnae",
    "atividade_principal",
)


def registro_prefeitura(**campos: Any) -> dict[str, Any]:
    padrao = {
        "_id": 1,
        "cnpj": "11111111000101",
        "cnae": 6201501,
        "nome_bairro": "Recife",
        "data_abertura_empresa": "2021-03-10T00:00:00",
        "data_encerramento": "",
    }
    return {**padrao, **campos}


def linha_csv(**campos: str) -> dict[str, str]:
    padrao = {
        "cnpj": "11111111000101",
        "razao_social": "Pessoa Fictícia 12345678909",
        "nome_logradouro": "Rua Fictícia",
        "nome_bairro": "Recife",
        "data_abertura_empresa": "2021-03-10",
        "data_encerramento": "",
        "cnae": "6201501",
        "atividade_principal": "S",
    }
    return {**padrao, **campos}


def montar_csv(linhas: list[dict[str, str]], colunas: tuple[str, ...] = COLUNAS_CSV) -> str:
    cabecalho = ";".join(colunas)
    corpo = "\n".join(";".join(linha.get(c, "") for c in colunas) for linha in linhas)
    return f"{cabecalho}\n{corpo}\n"


def embarcada_bruta(**campos: Any) -> dict[str, Any]:
    padrao = {
        "id": 1,
        "name": "Empresa Exemplo",
        "logo": "https://exemplo.test/logo.png",
        "description": "Plataforma de exemplo.",
        "primary_area": "Educação",
        "secondary_area": None,
        "company_type": "Startup",
    }
    return {**padrao, **campos}


def resposta_brasilapi(**campos: Any) -> dict[str, Any]:
    padrao = {
        "descricao_situacao_cadastral": "ATIVA",
        "municipio": "RECIFE",
        "uf": "PE",
        "cnae_fiscal": 6201501,
        "data_inicio_atividade": "2015-03-02",
        "razao_social": "Pessoa Fictícia 12345678909",
        "qsa": [{"nome_socio": "Pessoa Fictícia", "cnpj_cpf_do_socio": "***123456**"}],
    }
    return {**padrao, **campos}


def endereco_do_csv(recurso: str) -> str:
    return f"https://{config.PREFEITURA_HOST}/arquivos/{recurso}.csv"


@dataclass
class ClienteFalso:
    prefeitura: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    arquivos: dict[str, str] = field(default_factory=dict)
    endereco_alterado: str | None = None
    embarcadas: list[dict[str, Any]] = field(default_factory=list)
    cnpjs: dict[str, Any] = field(default_factory=dict)
    chamadas: list[tuple[str, dict[str, str | int]]] = field(default_factory=list)

    def obter(
        self, url: str, parametros: Parametros, cabecalhos: Mapping[str, str] | None = None
    ) -> RespostaJson:
        self.chamadas.append((url, dict(parametros)))
        if url.startswith(config.BRASILAPI_CNPJ):
            cnpj = url.removeprefix(config.BRASILAPI_CNPJ)
            if cnpj not in self.cnpjs:
                raise ErroFonte("CNPJ não encontrado.")
            return RespostaJson(corpo=self.cnpjs[cnpj], cabecalhos={})
        if url == config.PREFEITURA_RECURSO:
            endereco = self.endereco_alterado or endereco_do_csv(str(parametros["id"]))
            return RespostaJson(corpo={"success": True, "result": {"url": endereco}}, cabecalhos={})

        inicio = int(parametros["offset"])
        fim = inicio + int(parametros["limit"])
        if url == config.PREFEITURA_API:
            registros = self.prefeitura.get(str(parametros["resource_id"]), [])
            corpo = {"success": True, "result": {"records": registros[inicio:fim], "total": len(registros)}}
            return RespostaJson(corpo=corpo, cabecalhos={})

        lote = self.embarcadas[inicio:fim]
        intervalo = f"{inicio}-{inicio + len(lote) - 1}/{len(self.embarcadas)}"
        return RespostaJson(corpo=lote, cabecalhos={"Content-Range": intervalo})

    def abrir_texto(self, url: str) -> AbstractContextManager[IO[str]]:
        for recurso, conteudo in self.arquivos.items():
            if url == endereco_do_csv(recurso):
                return nullcontext(io.StringIO(conteudo))
        raise ErroFonte("Arquivo indisponível.")


@pytest.fixture
def cliente() -> ClienteFalso:
    return ClienteFalso()


@pytest.fixture
def cliente_completo(cliente: ClienteFalso) -> ClienteFalso:
    cliente.prefeitura[config.PREFEITURA_EMPRESAS_ATIVAS] = [
        registro_prefeitura(_id=1, cnpj="1", nome_bairro="Recife"),
        registro_prefeitura(_id=2, cnpj="2", nome_bairro="Boa Viagem"),
        registro_prefeitura(_id=3, cnpj="2", nome_bairro="Boa Viagem"),
    ]
    cliente.prefeitura[config.PREFEITURA_EMPRESAS_INATIVAS] = [
        registro_prefeitura(_id=4, cnpj="3", data_encerramento="2024-02-01T00:00:00"),
    ]
    cliente.embarcadas = [embarcada_bruta(id=2, name="B"), embarcada_bruta(id=1, name="A")]
    return cliente

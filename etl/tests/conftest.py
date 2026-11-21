from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

import pytest

from manguestack_etl import config
from manguestack_etl.cliente_http import Parametros, RespostaJson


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


@dataclass
class ClienteFalso:
    prefeitura: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    embarcadas: list[dict[str, Any]] = field(default_factory=list)
    chamadas: list[tuple[str, dict[str, str | int]]] = field(default_factory=list)

    def obter(
        self, url: str, parametros: Parametros, cabecalhos: Mapping[str, str] | None = None
    ) -> RespostaJson:
        self.chamadas.append((url, dict(parametros)))
        inicio = int(parametros["offset"])
        fim = inicio + int(parametros["limit"])
        if url == config.PREFEITURA_API:
            registros = self.prefeitura.get(str(parametros["resource_id"]), [])
            corpo = {"success": True, "result": {"records": registros[inicio:fim], "total": len(registros)}}
            return RespostaJson(corpo=corpo, cabecalhos={})
        lote = self.embarcadas[inicio:fim]
        intervalo = f"{inicio}-{inicio + len(lote) - 1}/{len(self.embarcadas)}"
        return RespostaJson(corpo=lote, cabecalhos={"Content-Range": intervalo})


@pytest.fixture
def cliente() -> ClienteFalso:
    return ClienteFalso()

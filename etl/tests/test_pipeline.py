import json
from datetime import date
from pathlib import Path

import pytest

from manguestack_etl import config
from manguestack_etl.erros import DadoPessoalEncontrado, QuedaBrusca
from manguestack_etl.pipeline import executar

from .conftest import ClienteFalso, embarcada_bruta, registro_prefeitura

HOJE = date(2026, 11, 21)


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


def ler(pasta: Path, nome: str) -> object:
    return json.loads((pasta / nome).read_text(encoding="utf-8"))


def test_pipeline_publica_agregados_e_fichas(cliente_completo: ClienteFalso, tmp_path: Path) -> None:
    executar(tmp_path, None, "chave-de-teste", cliente_completo, HOJE)

    panorama = ler(tmp_path, "panorama.json")
    assert isinstance(panorama, dict)
    assert panorama["empresas_ti"]["ativas"] == 2
    assert panorama["empresas_ti"]["no_polo"] == 1
    assert panorama["ecossistema"]["embarcadas_no_diretorio"] == 2
    assert {f["licenca"] for f in panorama["fontes"]} == {"ODbL", None}

    empresas = ler(tmp_path, "empresas.json")
    assert isinstance(empresas, list)
    assert [e["id"] for e in empresas] == [1, 2]
    assert all("cnpj" not in e for e in empresas)


def test_pipeline_nao_publica_quando_o_diretorio_cai_demais(
    cliente_completo: ClienteFalso, tmp_path: Path
) -> None:
    anterior = tmp_path / "anterior.json"
    anterior.write_text(json.dumps({"ecossistema": {"embarcadas_no_diretorio": 100}}), encoding="utf-8")
    saida = tmp_path / "saida"
    with pytest.raises(QuedaBrusca):
        executar(saida, anterior, "chave-de-teste", cliente_completo, HOJE)
    assert not saida.exists()


def test_pipeline_nao_publica_dado_pessoal(cliente_completo: ClienteFalso, tmp_path: Path) -> None:
    cliente_completo.embarcadas = [embarcada_bruta(name="Empresa 123.456.789-09")]
    saida = tmp_path / "saida"
    with pytest.raises(DadoPessoalEncontrado):
        executar(saida, None, "chave-de-teste", cliente_completo, HOJE)
    assert not saida.exists()
